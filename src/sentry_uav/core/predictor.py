"""``SentryPredictor``: orchestration of SIGNAL and PROBE.

Implements the public predictor described in section 8 of the spec. Loads
checkpoints through ``sentry_uav.assets.fetch_model``, accepts either a video
path (with a detector) or a pre-computed ``DetectionsBundle``, walks a 60
frame window over the input and emits one prediction per slide step.

Bounding boxes go in and come out in absolute pixel coordinates of the
source video. Internally everything is normalized to ``[0, 1]`` by frame
width and height before being fed to the networks, then denormalized back
for the ``Result`` payload.
"""

from __future__ import annotations

import logging
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch

from sentry_uav.assets import fetch_model
from sentry_uav.calibration import DEFAULT_TAU
from sentry_uav.errors import SentryError
from sentry_uav.io.detections import Detection, DetectionsBundle, VideoMeta
from sentry_uav.io.result import (
    FramePrediction,
    Prediction,
    ProbeParams,
    Result,
    SignalBox,
)
from sentry_uav.probe import PROBE
from sentry_uav.signal import SIGNAL

log = logging.getLogger("sentry_uav.core")

BUFFER_SIZE: int = 60
HORIZON: int = 30


@dataclass
class _LoadedCheckpoints:
    signal: SIGNAL
    probe: PROBE
    sha256: dict[str, str]


def _resolve_device(device: str) -> torch.device:
    """Resolve the ``device`` argument, honouring EC-07 (CUDA fallback)."""
    if device == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device == "cpu":
        return torch.device("cpu")
    if device == "cuda" or device.startswith("cuda:"):
        if not torch.cuda.is_available():
            warnings.warn(
                "CUDA indisponivel, caindo para CPU.",
                RuntimeWarning,
                stacklevel=3,
            )
            return torch.device("cpu")
        return torch.device(device)
    raise ValueError(
        f"device '{device}' nao reconhecido. Use 'auto', 'cpu', 'cuda' ou 'cuda:N'."
    )


def _load_checkpoint(
    path: Path, module: torch.nn.Module
) -> None:
    state = torch.load(path, map_location="cpu", weights_only=True)
    if isinstance(state, dict) and "state_dict" in state:
        state = state["state_dict"]
    module.load_state_dict(state)


def _hash_file(path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _bbox_to_normalized(
    det: Detection, meta: VideoMeta
) -> tuple[float, float, float, float]:
    return (
        det.cx / meta.width,
        det.cy / meta.height,
        det.w / meta.width,
        det.h / meta.height,
    )


def _denormalize_signal(
    signal_norm: tuple[float, float, float, float], meta: VideoMeta
) -> SignalBox:
    cx_n, cy_n, w_n, h_n = signal_norm
    w = w_n * meta.width
    h = h_n * meta.height
    cx = cx_n * meta.width
    cy = cy_n * meta.height
    return SignalBox(x=cx - 0.5 * w, y=cy - 0.5 * h, w=w, h=h)


def _denormalize_probe(
    mu_x_n: float,
    mu_y_n: float,
    sig_x_n: float,
    sig_y_n: float,
    rho: float,
    meta: VideoMeta,
) -> ProbeParams:
    return ProbeParams(
        mu_x=mu_x_n * meta.width,
        mu_y=mu_y_n * meta.height,
        sigma_x=sig_x_n * meta.width,
        sigma_y=sig_y_n * meta.height,
        rho=float(np.clip(rho, -0.9999, 0.9999)),
    )


class SentryPredictor:
    """SIGNAL + PROBE ensemble with sliding 60-frame buffer."""

    def __init__(
        self,
        *,
        signal: SIGNAL,
        probe: PROBE,
        device: torch.device | str = "cpu",
        tau: float = DEFAULT_TAU,
        horizon: int = HORIZON,
        buffer_size: int = BUFFER_SIZE,
        model_name: str = "sentry-base",
        model_version: str = "0.0.0",
        ckpt_sha256: dict[str, str] | None = None,
    ) -> None:
        self.device = torch.device(device) if isinstance(device, str) else device
        self.signal = signal.to(self.device).eval()
        self.probe = probe.to(self.device).eval()
        self.tau = float(tau)
        self.horizon = int(horizon)
        self.buffer_size = int(buffer_size)
        self.model_name = model_name
        self.model_version = model_version
        self.ckpt_sha256 = dict(ckpt_sha256 or {})

    @classmethod
    def from_pretrained(
        cls,
        model: str = "sentry-base",
        *,
        device: str = "auto",
        cache_dir: str | Path | None = None,
        tau: float = DEFAULT_TAU,
        horizon: int = HORIZON,
    ) -> "SentryPredictor":
        """Load SIGNAL and PROBE from the cached or downloaded release.

        ``model`` is currently fixed to ``"sentry-base"``; the loader still
        accepts the asset name to leave the door open for future variants.
        """
        if model != "sentry-base":
            raise ValueError(
                f"Modelo '{model}' nao suportado em v0.1.0. "
                f"Disponivel: 'sentry-base'."
            )

        paths = fetch_model(model, cache_dir=cache_dir)
        if "signal.pt" not in paths or "probe.pt" not in paths:
            raise SentryError(
                "Manifest de 'sentry-base' nao contem signal.pt e probe.pt.",
                exit_code=15,
            )

        signal_model = SIGNAL()
        probe_model = PROBE()
        _load_checkpoint(paths["signal.pt"], signal_model)
        _load_checkpoint(paths["probe.pt"], probe_model)

        sha = {
            "signal": _hash_file(paths["signal.pt"]),
            "probe": _hash_file(paths["probe.pt"]),
        }

        resolved_device = _resolve_device(device)
        from sentry_uav.assets.loader import _package_version  # local import

        return cls(
            signal=signal_model,
            probe=probe_model,
            device=resolved_device,
            tau=tau,
            horizon=horizon,
            model_name=model,
            model_version=_package_version(),
            ckpt_sha256=sha,
        )

    @torch.inference_mode()
    def _infer(
        self, buffer: np.ndarray
    ) -> tuple[tuple[float, float, float, float], tuple[float, float, float, float, float]]:
        """Run SIGNAL and PROBE on a single buffer of shape (60, 4)."""
        x = torch.from_numpy(buffer.astype(np.float32)).unsqueeze(0).to(self.device)
        signal_out = self.signal(x)            # (1, 60, 4)
        last_signal = signal_out[0, -1, :].cpu().numpy()
        mu_x, mu_y, sig_x, sig_y, rho = self.probe(x)
        sig_x = sig_x * self.tau
        sig_y = sig_y * self.tau
        return (
            (
                float(last_signal[0]),
                float(last_signal[1]),
                float(last_signal[2]),
                float(last_signal[3]),
            ),
            (
                float(mu_x.item()),
                float(mu_y.item()),
                float(sig_x.item()),
                float(sig_y.item()),
                float(rho.item()),
            ),
        )

    def predict_detections(
        self, bundle: DetectionsBundle, *, horizon: int | None = None
    ) -> Result:
        h = int(horizon) if horizon is not None else self.horizon
        meta = bundle.video_meta
        dets = sorted(bundle.detections, key=lambda d: d.frame)
        if len(dets) < self.buffer_size:
            raise SentryError(
                f"Video precisa de ao menos {self.buffer_size} frames; "
                f"recebeu {len(dets)}.",
                exit_code=5,
            )

        frames_out: list[FramePrediction] = []
        buffer: list[tuple[float, float, float, float]] = []
        last_frame: int | None = None

        for det in dets:
            if last_frame is not None and det.frame != last_frame + 1:
                # gap, policy=skip: discard buffer, restart accumulation.
                buffer.clear()
            buffer.append(_bbox_to_normalized(det, meta))
            last_frame = det.frame
            if len(buffer) > self.buffer_size:
                buffer.pop(0)
            if len(buffer) == self.buffer_size:
                arr = np.asarray(buffer, dtype=np.float32)
                signal_norm, probe_norm = self._infer(arr)
                frames_out.append(
                    FramePrediction(
                        t0=det.frame,
                        signal=_denormalize_signal(signal_norm, meta),
                        probe=_denormalize_probe(*probe_norm, meta=meta),
                    )
                )

        return Result(
            model=self.model_name,
            model_version=self.model_version,
            ckpt_sha256=self.ckpt_sha256,
            video_meta=meta,
            horizon=h,
            frames=frames_out,
        )

    def predict_video(
        self,
        path: str | Path,
        *,
        detector: str | None = "yolov26-uav",
        detections: DetectionsBundle | None = None,
        horizon: int | None = None,
    ) -> Result:
        if detections is not None:
            return self.predict_detections(detections, horizon=horizon)
        if detector is None:
            raise ValueError("Forneca detections= ou habilite detector=.")

        from sentry_uav.detect import detect_video  # local import

        bundle = detect_video(path, detector=detector, cache_dir=None)
        return self.predict_detections(bundle, horizon=horizon)


def predict_single(
    predictor: SentryPredictor, buffer: np.ndarray, *, frame: int
) -> Prediction:
    """Convenience wrapper used by the streaming API."""
    signal_norm, probe_norm = predictor._infer(buffer)
    # The streaming API stays in normalized space; the streaming caller has
    # the original ``VideoMeta`` and can denormalize if needed. Returning
    # raw normalized values keeps the function light-weight.
    return Prediction(
        t0=frame,
        signal=SignalBox(
            x=signal_norm[0] - 0.5 * signal_norm[2],
            y=signal_norm[1] - 0.5 * signal_norm[3],
            w=signal_norm[2],
            h=signal_norm[3],
        ),
        probe=ProbeParams(
            mu_x=probe_norm[0],
            mu_y=probe_norm[1],
            sigma_x=probe_norm[2],
            sigma_y=probe_norm[3],
            rho=float(np.clip(probe_norm[4], -0.9999, 0.9999)),
        ),
    )


__all__ = [
    "BUFFER_SIZE",
    "HORIZON",
    "SentryPredictor",
    "predict_single",
]
