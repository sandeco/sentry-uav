"""Overlay rendering: SIGNAL polyline and PROBE ellipse cone (RF-10).

The ``render_frame`` entry point accepts either a ``Result`` (for a single
frame index) or an image array plus an explicit ``FramePrediction``. Output
is a PIL image. The function refuses to import OpenCV; only Pillow is
needed because we draw on top of a pre-decoded numpy frame.

Ellipse scales (0.5, 0.85, 1.25) come from section 8 of the spec; they
correspond to the three covariance levels rendered by SENTRY paper figures.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from sentry_uav.eval.metrics import CHI2_95_DF2
from sentry_uav.io.result import FramePrediction, Result

if TYPE_CHECKING:  # pragma: no cover
    from PIL.Image import Image

ELLIPSE_SCALES: tuple[float, ...] = (0.5, 0.85, 1.25)
_PROBE_COLORS = ((255, 64, 64), (255, 160, 64), (255, 224, 96))
_SIGNAL_COLOR = (64, 255, 96)


def _require_pillow():
    try:
        from PIL import Image, ImageDraw  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "Pillow nao esta instalado. Instale com 'pip install pillow'."
        ) from exc
    return Image, ImageDraw


def ellipse_axes(
    sigma_x: float, sigma_y: float, rho: float, *, chi2: float = CHI2_95_DF2
) -> tuple[float, float, float]:
    """Return (semi_major, semi_minor, angle_rad) of the ``chi2`` ellipse.

    Covariance matrix is ``[[sx**2, rho*sx*sy], [rho*sx*sy, sy**2]]``. The
    semi-axes scale by ``sqrt(chi2)``.
    """
    sx, sy = float(sigma_x), float(sigma_y)
    r = float(np.clip(rho, -0.9999, 0.9999))
    sxx = sx * sx
    syy = sy * sy
    sxy = r * sx * sy
    trace = sxx + syy
    diff = math.sqrt(max(((sxx - syy) ** 2) + 4.0 * sxy * sxy, 0.0))
    lam1 = 0.5 * (trace + diff)
    lam2 = 0.5 * (trace - diff)
    if abs(sxy) < 1e-12 and sxx >= syy:
        angle = 0.0
    elif abs(sxy) < 1e-12:
        angle = math.pi / 2.0
    else:
        angle = 0.5 * math.atan2(2.0 * sxy, sxx - syy)
    a = math.sqrt(max(lam1, 0.0) * chi2)
    b = math.sqrt(max(lam2, 0.0) * chi2)
    return a, b, angle


def _draw_signal_polyline(draw, points: list[tuple[float, float]]) -> None:
    if len(points) < 2:
        return
    draw.line(points, fill=_SIGNAL_COLOR, width=3)


def _draw_ellipse(draw, cx: float, cy: float, a: float, b: float, angle: float, color):
    n = 64
    pts = []
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    for k in range(n + 1):
        t = (2.0 * math.pi * k) / n
        x = a * math.cos(t)
        y = b * math.sin(t)
        xr = cos_a * x - sin_a * y
        yr = sin_a * x + cos_a * y
        pts.append((cx + xr, cy + yr))
    draw.line(pts, fill=color, width=2)


def draw_overlay(
    image: np.ndarray,
    fp: FramePrediction,
    *,
    history: list[tuple[float, float]] | None = None,
    scales: tuple[float, ...] = ELLIPSE_SCALES,
) -> "Image":
    """Draw the SIGNAL polyline and PROBE ellipses on a copy of ``image``."""
    Image, ImageDraw = _require_pillow()
    if image.ndim == 3 and image.shape[2] == 3:
        # OpenCV gives BGR; convert to RGB for Pillow.
        rgb = image[..., ::-1]
    else:
        rgb = image
    pil = Image.fromarray(rgb.astype(np.uint8))
    draw = ImageDraw.Draw(pil)

    history = history or []
    centroid = (
        fp.signal.x + 0.5 * fp.signal.w,
        fp.signal.y + 0.5 * fp.signal.h,
    )
    _draw_signal_polyline(draw, [*history, centroid])

    a, b, angle = ellipse_axes(fp.probe.sigma_x, fp.probe.sigma_y, fp.probe.rho)
    for scale, color in zip(scales, _PROBE_COLORS, strict=False):
        _draw_ellipse(
            draw, fp.probe.mu_x, fp.probe.mu_y, a * scale, b * scale, angle, color
        )

    return pil


def render_frame(
    result_or_image: Result | np.ndarray,
    *,
    idx: int | None = None,
    fp: FramePrediction | None = None,
    image: np.ndarray | None = None,
    out: str | Path | None = None,
) -> "Image":
    """Two calling conventions.

    Either pass a ``Result`` + ``idx`` (and we will pull the bbox image from
    a black canvas) or pass an explicit ``image`` array plus a
    ``FramePrediction``. Saves to ``out`` if provided.
    """
    Image, _ = _require_pillow()
    if isinstance(result_or_image, Result):
        if idx is None:
            raise ValueError("idx is required when passing a Result")
        if idx < 0 or idx >= len(result_or_image.frames):
            raise IndexError(
                f"frame idx {idx} out of range [0; {len(result_or_image.frames) - 1}]"
            )
        the_fp = result_or_image.frames[idx]
        meta = result_or_image.video_meta
        canvas = (
            image
            if image is not None
            else np.zeros((meta.height, meta.width, 3), dtype=np.uint8)
        )
        pil = draw_overlay(canvas, the_fp)
    else:
        if fp is None:
            raise ValueError("fp is required when passing an image array")
        pil = draw_overlay(result_or_image, fp)

    if out is not None:
        out_p = Path(out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        pil.save(out_p)
    return pil


__all__ = [
    "ELLIPSE_SCALES",
    "draw_overlay",
    "ellipse_axes",
    "render_frame",
]
