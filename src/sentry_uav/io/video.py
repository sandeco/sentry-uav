"""Video I/O helpers built on OpenCV (RF-14, EC-08).

The package only needs metadata (width, height, fps, frame count) and a
frame iterator to drive a detector. Heavyweight preprocessing lives in the
predictor module.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from sentry_uav.errors import SentryError
from sentry_uav.io.detections import VideoMeta


class VideoOpenError(SentryError):
    def __init__(self, path: str | Path, opencv_msg: str = "") -> None:
        message = f"Falha ao abrir video em '{path}': {opencv_msg}".rstrip(": ")
        super().__init__(message, exit_code=2)


def _import_cv2():
    try:
        import cv2  # type: ignore[import-untyped]
    except ImportError as exc:
        raise SentryError(
            "opencv-python nao esta instalado. "
            "Instale com 'pip install opencv-python' para usar predict_video.",
            exit_code=2,
        ) from exc
    return cv2


def read_video_meta(path: str | Path) -> VideoMeta:
    """Open the video, read width/height/fps/duration and close immediately."""
    cv2 = _import_cv2()
    p = str(path)
    cap = cv2.VideoCapture(p)
    if not cap.isOpened():
        cap.release()
        raise VideoOpenError(path)
    try:
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        cap.release()
    if width <= 0 or height <= 0:
        raise VideoOpenError(path, "metadados invalidos")
    if fps <= 0:
        fps = 30.0
    duration = n_frames / fps if n_frames > 0 else None
    return VideoMeta(width=width, height=height, fps=fps, duration_s=duration)


def iter_frames(
    path: str | Path, *, max_frames: int | None = None
) -> Iterator[tuple[int, Any]]:
    """Yield ``(frame_index, frame_array)`` pairs, BGR uint8, until EOF."""
    cv2 = _import_cv2()
    p = str(path)
    cap = cv2.VideoCapture(p)
    if not cap.isOpened():
        cap.release()
        raise VideoOpenError(path)
    try:
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            yield idx, frame
            idx += 1
            if max_frames is not None and idx >= max_frames:
                break
    finally:
        cap.release()


__all__ = [
    "VideoOpenError",
    "iter_frames",
    "read_video_meta",
]
