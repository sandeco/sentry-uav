"""``SentryInferenceStream``: streaming variant for incremental detection feeds.

Designed for the sentry-workbench timeline (artigo 4): one ``update(bbox)``
call per incoming frame, ``None`` until the 60-frame buffer fills, then a
``Prediction`` per call. The streaming API speaks pixels, so the caller
supplies the ``VideoMeta`` at construction time and gets pixel-space
predictions back.
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Iterable

import numpy as np

from sentry_uav.core.predictor import (
    BUFFER_SIZE,
    HORIZON,
    SentryPredictor,
)
from sentry_uav.io.detections import VideoMeta
from sentry_uav.io.result import Prediction, ProbeParams, SignalBox


class SentryInferenceStream:
    """Frame-by-frame predictor that mirrors ``SentryPredictor`` internally."""

    def __init__(
        self,
        *,
        predictor: SentryPredictor,
        video_meta: VideoMeta,
        buffer_size: int = BUFFER_SIZE,
        horizon: int = HORIZON,
    ) -> None:
        self._predictor = predictor
        self._meta = video_meta
        self._buffer: deque[tuple[float, float, float, float]] = deque(
            maxlen=buffer_size
        )
        self._buffer_size = buffer_size
        self._horizon = horizon
        self._frame_idx = -1
        self._last_frame_in_buffer: int | None = None

    @classmethod
    def from_pretrained(
        cls,
        model: str = "sentry-base",
        *,
        video_meta: VideoMeta,
        device: str = "auto",
        cache_dir: str | Path | None = None,
    ) -> "SentryInferenceStream":
        predictor = SentryPredictor.from_pretrained(
            model, device=device, cache_dir=cache_dir
        )
        return cls(predictor=predictor, video_meta=video_meta)

    @property
    def buffer_size(self) -> int:
        return self._buffer_size

    @property
    def horizon(self) -> int:
        return self._horizon

    def reset(self) -> None:
        self._buffer.clear()
        self._frame_idx = -1
        self._last_frame_in_buffer = None

    def update(
        self,
        bbox: tuple[float, float, float, float] | None = None,
        *,
        frame: int | None = None,
    ) -> Prediction | None:
        """Push one detection (top-left ``x, y, w, h`` in pixels) and predict.

        Returns ``None`` while the buffer is still warming up. Passing
        ``None`` represents a frame with no detection: the buffer is cleared
        (policy ``skip``, matching ``predict_detections``).
        """
        idx = (self._frame_idx + 1) if frame is None else int(frame)
        self._frame_idx = idx

        if bbox is None:
            self._buffer.clear()
            self._last_frame_in_buffer = None
            return None

        if (
            self._last_frame_in_buffer is not None
            and idx != self._last_frame_in_buffer + 1
        ):
            self._buffer.clear()

        x, y, w, h = bbox
        cx_n = (x + 0.5 * w) / self._meta.width
        cy_n = (y + 0.5 * h) / self._meta.height
        w_n = w / self._meta.width
        h_n = h / self._meta.height
        self._buffer.append((cx_n, cy_n, w_n, h_n))
        self._last_frame_in_buffer = idx

        if len(self._buffer) < self._buffer_size:
            return None

        arr = np.asarray(self._buffer, dtype=np.float32)
        signal_norm, probe_norm = self._predictor._infer(arr)
        meta = self._meta
        cx_pix = signal_norm[0] * meta.width
        cy_pix = signal_norm[1] * meta.height
        w_pix = signal_norm[2] * meta.width
        h_pix = signal_norm[3] * meta.height
        return Prediction(
            t0=idx,
            signal=SignalBox(
                x=cx_pix - 0.5 * w_pix, y=cy_pix - 0.5 * h_pix, w=w_pix, h=h_pix
            ),
            probe=ProbeParams(
                mu_x=probe_norm[0] * meta.width,
                mu_y=probe_norm[1] * meta.height,
                sigma_x=probe_norm[2] * meta.width,
                sigma_y=probe_norm[3] * meta.height,
                rho=float(np.clip(probe_norm[4], -0.9999, 0.9999)),
            ),
        )

    def batch_update(
        self, bboxes: Iterable[tuple[float, float, float, float] | None]
    ) -> list[Prediction | None]:
        return [self.update(b) for b in bboxes]


__all__ = ["SentryInferenceStream"]
