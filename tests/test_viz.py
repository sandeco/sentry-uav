"""Smoke tests for the overlay renderer (RF-10)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from sentry_uav.io.detections import VideoMeta
from sentry_uav.io.result import FramePrediction, ProbeParams, Result, SignalBox
from sentry_uav.viz import (
    ELLIPSE_SCALES,
    draw_overlay,
    ellipse_axes,
    render_frame,
)


def _fp(t0: int = 60) -> FramePrediction:
    return FramePrediction(
        t0=t0,
        signal=SignalBox(x=400.0, y=300.0, w=40.0, h=30.0),
        probe=ProbeParams(
            mu_x=420.0, mu_y=315.0, sigma_x=8.0, sigma_y=5.0, rho=0.2
        ),
    )


def _meta() -> VideoMeta:
    return VideoMeta(width=1280, height=720, fps=30.0)


def test_ellipse_axes_isotropic():
    a, b, angle = ellipse_axes(2.0, 2.0, 0.0)
    assert a == pytest.approx(b)
    assert abs(angle) < 1e-6


def test_ellipse_axes_anisotropic():
    a, b, angle = ellipse_axes(4.0, 1.0, 0.0)
    assert a > b
    assert abs(angle) < 1e-6


def test_ellipse_axes_rotated_45():
    # rho close to 1 with equal sigmas should rotate the ellipse ~45 degrees.
    a, b, angle = ellipse_axes(1.0, 1.0, 0.95)
    assert a > b
    assert abs(angle) == pytest.approx(math.pi / 4.0, abs=1e-6)


def test_render_frame_from_result_saves_png(tmp_path):
    result = Result(video_meta=_meta(), horizon=30, frames=[_fp()])
    out = tmp_path / "frame.png"
    pil = result.render_frame(idx=0, out=out)
    assert out.exists()
    assert pil.size == (1280, 720)


def test_render_frame_from_image(tmp_path):
    image = np.full((720, 1280, 3), 32, dtype=np.uint8)
    pil = render_frame(image, fp=_fp())
    assert pil.size == (1280, 720)


def test_draw_overlay_returns_unique_pixels(tmp_path):
    base = np.zeros((720, 1280, 3), dtype=np.uint8)
    pil = draw_overlay(base, _fp())
    arr = np.asarray(pil)
    # The overlay must have drawn some non-black pixels.
    assert (arr > 0).any()


def test_ellipse_scales_length():
    assert len(ELLIPSE_SCALES) == 3
    assert ELLIPSE_SCALES == (0.5, 0.85, 1.25)
