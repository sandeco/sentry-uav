"""Schema and serialization round-trips for sentry_uav.io."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sentry_uav.io import (
    Detection,
    DetectionsBundle,
    FramePrediction,
    ProbeParams,
    Result,
    SignalBox,
    VideoMeta,
    load_detections,
    load_result,
    save_detections,
    save_result,
)


def _meta() -> VideoMeta:
    return VideoMeta(width=1280, height=720, fps=30.0, duration_s=4.0)


def _detection(frame: int) -> Detection:
    return Detection(frame=frame, x=100.0, y=200.0, w=50.0, h=40.0, conf=0.9)


def _frame_prediction(t0: int) -> FramePrediction:
    return FramePrediction(
        t0=t0,
        signal=SignalBox(x=412.0, y=318.5, w=24.0, h=22.0),
        probe=ProbeParams(
            mu_x=412.1, mu_y=318.7, sigma_x=4.2, sigma_y=3.8, rho=0.12
        ),
    )


def test_detections_bundle_round_trip(tmp_path: Path):
    bundle = DetectionsBundle(
        video_meta=_meta(),
        detections=[_detection(i) for i in range(3)],
    )
    out = tmp_path / "dets.json"
    save_detections(bundle, out)
    loaded = load_detections(out)
    assert loaded.model_dump() == bundle.model_dump()


def test_result_to_json_bytes_idempotent(tmp_path: Path):
    result = Result(
        video_meta=_meta(),
        horizon=30,
        frames=[_frame_prediction(60 + i) for i in range(5)],
    )
    out = tmp_path / "result.json"
    save_result(result, out)
    reloaded = load_result(out)
    out2 = tmp_path / "result2.json"
    save_result(reloaded, out2)
    assert out.read_text(encoding="utf-8") == out2.read_text(encoding="utf-8")


def test_result_to_csv_header_and_rows(tmp_path: Path):
    result = Result(
        video_meta=_meta(),
        horizon=30,
        frames=[_frame_prediction(60 + i) for i in range(3)],
    )
    out = tmp_path / "result.csv"
    result.to_csv(out)
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines[0] == (
        "t0,signal_x,signal_y,signal_w,signal_h,"
        "probe_mu_x,probe_mu_y,probe_sigma_x,probe_sigma_y,probe_rho"
    )
    assert len(lines) == 4
    assert lines[1].startswith("60,412.0,")


def test_detection_centroid_helpers():
    det = Detection(frame=0, x=10.0, y=20.0, w=4.0, h=6.0)
    assert det.cx == pytest.approx(12.0)
    assert det.cy == pytest.approx(23.0)


def test_probe_params_rho_bounds():
    with pytest.raises(ValueError):
        ProbeParams(mu_x=0, mu_y=0, sigma_x=1, sigma_y=1, rho=1.5)
    with pytest.raises(ValueError):
        ProbeParams(mu_x=0, mu_y=0, sigma_x=-0.1, sigma_y=1, rho=0)


def test_result_render_frame_idx_out_of_range(tmp_path: Path):
    result = Result(video_meta=_meta(), horizon=30, frames=[_frame_prediction(60)])
    with pytest.raises(IndexError):
        result.render_frame(idx=5)


def test_video_meta_rejects_zero_dims():
    with pytest.raises(ValueError):
        VideoMeta(width=0, height=720, fps=30.0)
