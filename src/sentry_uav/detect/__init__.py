"""Optional detector wrappers (RF-13). v0.1.0 ships a stub for yolov26-uav."""

from __future__ import annotations

from sentry_uav.detect.yolov26 import (
    YOLOv26UAV,
    detect_video,
    load_yolov26,
)

__all__ = [
    "YOLOv26UAV",
    "detect_video",
    "load_yolov26",
]
