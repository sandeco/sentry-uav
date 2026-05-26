"""Smoke tests for the Typer CLI (RF-09, RF-16)."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from sentry_uav.assets import CACHE_ENV_VAR
from sentry_uav.cli.app import app
from sentry_uav.io.detections import (
    Detection,
    DetectionsBundle,
    VideoMeta,
    save_detections,
)
from sentry_uav.io.result import (
    FramePrediction,
    ProbeParams,
    Result,
    SignalBox,
    save_result,
)


def _meta() -> VideoMeta:
    return VideoMeta(width=1280, height=720, fps=30.0)


def _result_with_frames() -> Result:
    frames = [
        FramePrediction(
            t0=60 + i,
            signal=SignalBox(x=100.0 + i, y=120.0 + i, w=40.0, h=30.0),
            probe=ProbeParams(
                mu_x=120.0 + i,
                mu_y=135.0 + i,
                sigma_x=4.0,
                sigma_y=3.0,
                rho=0.1,
            ),
        )
        for i in range(5)
    ]
    return Result(video_meta=_meta(), horizon=30, frames=frames)


def _gt_bundle() -> DetectionsBundle:
    dets = [
        Detection(
            frame=60 + i + 30,
            x=100.0 + i,
            y=120.0 + i,
            w=40.0,
            h=30.0,
            conf=1.0,
        )
        for i in range(5)
    ]
    return DetectionsBundle(video_meta=_meta(), detections=dets)


def test_version_runs_no_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv(CACHE_ENV_VAR, str(tmp_path / "cache"))
    runner = CliRunner()
    res = runner.invoke(app, ["--version"])
    assert res.exit_code == 0
    assert "sentry-uav" in res.stdout


def test_assets_list_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv(CACHE_ENV_VAR, str(tmp_path / "cache"))
    runner = CliRunner()
    res = runner.invoke(app, ["assets", "list"])
    assert res.exit_code == 0
    assert "nenhum" in res.stdout


def test_eval_command_produces_csv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv(CACHE_ENV_VAR, str(tmp_path / "cache"))
    result = _result_with_frames()
    pred_path = tmp_path / "pred.json"
    save_result(result, pred_path)
    gt_path = tmp_path / "gt.json"
    save_detections(_gt_bundle(), gt_path)

    metrics_path = tmp_path / "metrics.csv"
    runner = CliRunner()
    res = runner.invoke(
        app,
        ["eval", str(pred_path), str(gt_path), "--out", str(metrics_path)],
    )
    assert res.exit_code == 0, res.stdout
    assert metrics_path.exists()
    text = metrics_path.read_text(encoding="utf-8")
    assert "iou_hit_rate" in text
    assert "mahalanobis_hit_rate" in text


def test_assets_clear_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv(CACHE_ENV_VAR, str(tmp_path / "cache"))
    runner = CliRunner()
    res = runner.invoke(app, ["assets", "clear"])
    assert res.exit_code == 0
    assert "nada" in res.stdout
