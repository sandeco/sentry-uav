"""Detection schema (RF-14, section 9 of the spec).

Pixel-space top-left bounding boxes with an optional confidence. The
``DetectionsBundle`` keeps ``video_meta`` alongside the detection list so
``predict_detections`` can run without ever opening the source video.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.0"


class VideoMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fps: float = Field(gt=0.0)
    duration_s: float | None = Field(default=None, ge=0.0)


class Detection(BaseModel):
    """One bbox detection in pixel coordinates.

    ``(x, y)`` is the top-left corner; ``(w, h)`` is width and height. ``conf``
    is optional and defaults to 1.0 for synthetic detections.
    """

    model_config = ConfigDict(extra="forbid")
    frame: int = Field(ge=0)
    x: float
    y: float
    w: float = Field(gt=0.0)
    h: float = Field(gt=0.0)
    conf: float = Field(default=1.0, ge=0.0, le=1.0)

    @property
    def cx(self) -> float:
        return self.x + 0.5 * self.w

    @property
    def cy(self) -> float:
        return self.y + 0.5 * self.h


class DetectionsBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str = SCHEMA_VERSION
    video_meta: VideoMeta
    detections: list[Detection]

    def to_json(self, path: str | Path, *, indent: int = 2) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(self.model_dump(mode="json"), indent=indent),
            encoding="utf-8",
        )
        return out

    @classmethod
    def from_json(cls, path: str | Path) -> "DetectionsBundle":
        return cls.model_validate_json(Path(path).read_text(encoding="utf-8"))

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "DetectionsBundle":
        return cls.model_validate(payload)


def load_detections(path: str | Path) -> DetectionsBundle:
    return DetectionsBundle.from_json(path)


def save_detections(bundle: DetectionsBundle, path: str | Path) -> Path:
    return bundle.to_json(path)


__all__ = [
    "Detection",
    "DetectionsBundle",
    "SCHEMA_VERSION",
    "VideoMeta",
    "load_detections",
    "save_detections",
]
