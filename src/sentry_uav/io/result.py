"""``Result`` schema and serialization (RF-04, section 9 of the spec).

The on-disk JSON layout matches the spec exactly: pixel coordinates, signal
boxes in top-left + width/height, probe parameters as the bivariate Gaussian
``(mu_x, mu_y, sigma_x, sigma_y, rho)`` at the centroid in pixels.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from sentry_uav.io.detections import VideoMeta

SCHEMA_VERSION = "1.0"


class SignalBox(BaseModel):
    """Deterministic SIGNAL bbox at the prediction horizon, in pixels."""

    model_config = ConfigDict(extra="forbid")
    x: float
    y: float
    w: float
    h: float


class ProbeParams(BaseModel):
    """Bivariate Gaussian for PROBE at the prediction horizon, in pixels."""

    model_config = ConfigDict(extra="forbid")
    mu_x: float
    mu_y: float
    sigma_x: float = Field(ge=0.0)
    sigma_y: float = Field(ge=0.0)
    rho: float = Field(ge=-1.0, le=1.0)


class FramePrediction(BaseModel):
    """One prediction tied to a buffer ending at frame ``t0``.

    The targeted frame is ``t0 + horizon``. The frame is referred to by its
    index in the source video (0-based).
    """

    model_config = ConfigDict(extra="forbid")
    t0: int = Field(ge=0)
    signal: SignalBox
    probe: ProbeParams


class Prediction(BaseModel):
    """Single emission of the streaming API (RF-05)."""

    model_config = ConfigDict(extra="forbid")
    t0: int = Field(ge=0)
    signal: SignalBox
    probe: ProbeParams


class Result(BaseModel):
    """Top-level result returned by ``predict_video`` and ``predict_detections``."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = SCHEMA_VERSION
    model: str = "sentry-base"
    model_version: str = "0.1.0"
    ckpt_sha256: dict[str, str] = Field(default_factory=dict)
    video_meta: VideoMeta
    horizon: int = Field(default=30, gt=0)
    frames: list[FramePrediction] = Field(default_factory=list)

    @property
    def fps(self) -> int:
        return int(self.video_meta.fps)

    def to_json(self, path: str | Path, *, indent: int = 2) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = self.model_dump(mode="json")
        out.write_text(json.dumps(payload, indent=indent), encoding="utf-8")
        return out

    def to_csv(self, path: str | Path) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(
                [
                    "t0",
                    "signal_x",
                    "signal_y",
                    "signal_w",
                    "signal_h",
                    "probe_mu_x",
                    "probe_mu_y",
                    "probe_sigma_x",
                    "probe_sigma_y",
                    "probe_rho",
                ]
            )
            for fp in self.frames:
                writer.writerow(
                    [
                        fp.t0,
                        fp.signal.x,
                        fp.signal.y,
                        fp.signal.w,
                        fp.signal.h,
                        fp.probe.mu_x,
                        fp.probe.mu_y,
                        fp.probe.sigma_x,
                        fp.probe.sigma_y,
                        fp.probe.rho,
                    ]
                )
        return out

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Result":
        return cls.model_validate(payload)

    @classmethod
    def from_json(cls, path: str | Path) -> "Result":
        text = Path(path).read_text(encoding="utf-8")
        return cls.model_validate_json(text)

    def render_frame(self, idx: int, out: str | Path | None = None) -> Any:
        """Sugar over ``sentry_uav.viz.render_frame``.

        Importing viz lazily keeps the io layer Pillow-free for headless
        workloads (CI runs that only consume JSON).
        """
        from sentry_uav.viz import render_frame  # local import

        if idx < 0 or idx >= len(self.frames):
            raise IndexError(
                f"frame idx {idx} out of range [0; {len(self.frames) - 1}]"
            )
        return render_frame(self, idx=idx, out=out)


def save_result(result: Result, path: str | Path) -> Path:
    return result.to_json(path)


def load_result(path: str | Path) -> Result:
    return Result.from_json(path)


__all__ = [
    "FramePrediction",
    "Prediction",
    "ProbeParams",
    "Result",
    "SCHEMA_VERSION",
    "SignalBox",
    "load_result",
    "save_result",
]
