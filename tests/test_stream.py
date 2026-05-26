"""Tests for SentryInferenceStream (RF-05)."""

from __future__ import annotations

import torch

from sentry_uav.core import SentryInferenceStream, SentryPredictor
from sentry_uav.io.detections import VideoMeta
from sentry_uav.io.result import Prediction
from sentry_uav.probe import PROBE
from sentry_uav.signal import SIGNAL


def _stream() -> SentryInferenceStream:
    torch.manual_seed(11)
    predictor = SentryPredictor(signal=SIGNAL(), probe=PROBE(), device="cpu")
    meta = VideoMeta(width=1280, height=720, fps=30.0)
    return SentryInferenceStream(predictor=predictor, video_meta=meta)


def test_stream_none_until_buffer_fills():
    stream = _stream()
    n_predictions = 0
    out_first_pred = None
    for i in range(90):
        out = stream.update((400.0 + 0.5 * i, 300.0 + 0.3 * i, 40.0, 30.0))
        if out is not None:
            if n_predictions == 0:
                out_first_pred = i
            n_predictions += 1
    # First prediction must arrive on the 60th update (i = 59).
    assert out_first_pred == 59
    # Then 30 additional predictions through i = 89.
    assert n_predictions == 90 - 60 + 1


def test_stream_reset_clears_buffer():
    stream = _stream()
    for i in range(70):
        stream.update((400.0, 300.0, 40.0, 30.0))
    stream.reset()
    out = stream.update((400.0, 300.0, 40.0, 30.0))
    assert out is None


def test_stream_returns_prediction_type():
    stream = _stream()
    out = None
    for i in range(61):
        out = stream.update((400.0 + i, 300.0 + i, 40.0, 30.0))
    assert isinstance(out, Prediction)
    assert out.signal.w > 0
    assert -1 < out.probe.rho < 1


def test_stream_none_bbox_clears_buffer():
    stream = _stream()
    for i in range(59):
        stream.update((400.0, 300.0, 40.0, 30.0))
    # A None bbox represents a frame with no detection -> buffer reset.
    stream.update(None)
    out = stream.update((400.0, 300.0, 40.0, 30.0))
    assert out is None
