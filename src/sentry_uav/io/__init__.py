"""Input and output for sentry_uav: detections, results, video metadata."""

from __future__ import annotations

from sentry_uav.io.detections import (
    Detection,
    DetectionsBundle,
    VideoMeta,
    load_detections,
    save_detections,
)
from sentry_uav.io.result import (
    FramePrediction,
    Prediction,
    ProbeParams,
    Result,
    SignalBox,
    load_result,
    save_result,
)
from sentry_uav.io.video import (
    VideoOpenError,
    iter_frames,
    read_video_meta,
)

__all__ = [
    "Detection",
    "DetectionsBundle",
    "FramePrediction",
    "Prediction",
    "ProbeParams",
    "Result",
    "SignalBox",
    "VideoMeta",
    "VideoOpenError",
    "iter_frames",
    "load_detections",
    "load_result",
    "read_video_meta",
    "save_detections",
    "save_result",
]
