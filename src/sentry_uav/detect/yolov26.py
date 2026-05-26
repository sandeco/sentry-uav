"""YOLOv26-UAV detector wrapper (RF-13, Should-have).

v0.1.0 ships the plumbing but the real Ultralytics integration depends on
extras not pinned in the base install. The wrapper checks for ``ultralytics``
at runtime and surfaces a clean ``SentryError`` if the dependency is not
available, so the rest of the pipeline (``predict_detections`` and the
streaming API) stays usable on machines without the extra.
"""

from __future__ import annotations

from pathlib import Path

from sentry_uav.assets import fetch_model
from sentry_uav.errors import SentryError
from sentry_uav.io.detections import Detection, DetectionsBundle, VideoMeta


class YOLOv26UAV:
    """Lightweight handle around the optional Ultralytics backend."""

    def __init__(self, ckpt_path: Path) -> None:
        self.ckpt_path = Path(ckpt_path)
        self._model = self._load()

    def _load(self):
        try:
            from ultralytics import YOLO  # type: ignore[import-untyped]
        except ImportError as exc:
            raise SentryError(
                "ultralytics nao instalado. "
                "Instale com 'pip install ultralytics' para usar o detector embutido.",
                exit_code=2,
            ) from exc
        return YOLO(str(self.ckpt_path))

    def detect(self, video_path: str | Path) -> DetectionsBundle:
        from sentry_uav.io.video import read_video_meta

        meta = read_video_meta(video_path)
        results = self._model(str(video_path), stream=True, verbose=False)
        detections: list[Detection] = []
        for idx, res in enumerate(results):
            boxes = getattr(res, "boxes", None)
            if boxes is None or len(boxes) == 0:
                continue
            # Pick the highest-confidence box per frame (single drone, EC-12).
            conf = boxes.conf.cpu().numpy()
            top = int(conf.argmax())
            xywh = boxes.xywh[top].cpu().numpy()
            cx, cy, w, h = float(xywh[0]), float(xywh[1]), float(xywh[2]), float(xywh[3])
            detections.append(
                Detection(
                    frame=idx,
                    x=cx - 0.5 * w,
                    y=cy - 0.5 * h,
                    w=w,
                    h=h,
                    conf=float(conf[top]),
                )
            )
        return DetectionsBundle(video_meta=meta, detections=detections)


def load_yolov26(
    *, cache_dir: str | Path | None = None
) -> YOLOv26UAV:
    paths = fetch_model("yolov26-uav", cache_dir=cache_dir)
    candidates = list(paths.values())
    if not candidates:
        raise SentryError(
            "Manifest de 'yolov26-uav' nao contem arquivos de checkpoint.",
            exit_code=15,
        )
    return YOLOv26UAV(candidates[0])


def detect_video(
    path: str | Path,
    *,
    detector: str = "yolov26-uav",
    cache_dir: str | Path | None = None,
) -> DetectionsBundle:
    if detector != "yolov26-uav":
        raise ValueError(
            f"Detector '{detector}' nao suportado. Disponivel: 'yolov26-uav'."
        )
    backend = load_yolov26(cache_dir=cache_dir)
    return backend.detect(path)


__all__ = [
    "YOLOv26UAV",
    "detect_video",
    "load_yolov26",
]
