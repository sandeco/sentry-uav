"""End-to-end tests for SentryPredictor with synthetic checkpoints.

The tests construct ``SIGNAL`` and ``PROBE`` modules with random weights,
hand them to ``SentryPredictor`` directly, and validate that
``predict_detections`` produces a well-formed ``Result``. A second test
builds a fake GitHub Release with the same modules' state dicts and
exercises ``SentryPredictor.from_pretrained`` end to end.
"""

from __future__ import annotations

import hashlib
import http.server
import json
import socketserver
import threading
from pathlib import Path

import numpy as np
import pytest
import torch

from sentry_uav.assets import CACHE_ENV_VAR, RELEASE_BASE_ENV_VAR
from sentry_uav.core import SentryPredictor
from sentry_uav.io.detections import Detection, DetectionsBundle, VideoMeta
from sentry_uav.probe import PROBE
from sentry_uav.signal import SIGNAL


@pytest.fixture
def deterministic_models():
    torch.manual_seed(42)
    return SIGNAL(), PROBE()


def _synth_detections(n: int = 80) -> DetectionsBundle:
    meta = VideoMeta(width=1280, height=720, fps=30.0)
    dets = [
        Detection(
            frame=i,
            x=400.0 + 0.5 * i,
            y=300.0 + 0.3 * i,
            w=40.0,
            h=30.0,
            conf=0.9,
        )
        for i in range(n)
    ]
    return DetectionsBundle(video_meta=meta, detections=dets)


def test_predictor_predict_detections_shape(deterministic_models):
    signal_m, probe_m = deterministic_models
    predictor = SentryPredictor(signal=signal_m, probe=probe_m, device="cpu")
    bundle = _synth_detections(n=80)
    result = predictor.predict_detections(bundle)

    # Buffer size 60, 80 detections -> 21 sliding predictions.
    assert len(result.frames) == 80 - 60 + 1
    assert result.frames[0].t0 == 59
    assert result.horizon == 30
    # Random-weight modules can output any sign; only structural invariants
    # are guaranteed in this test.
    for fp in result.frames:
        assert np.isfinite(fp.signal.x)
        assert np.isfinite(fp.signal.y)
        assert fp.probe.sigma_x >= 0
        assert fp.probe.sigma_y >= 0
        assert -1.0 < fp.probe.rho < 1.0


def test_predictor_raises_when_too_few_frames(deterministic_models):
    signal_m, probe_m = deterministic_models
    predictor = SentryPredictor(signal=signal_m, probe=probe_m, device="cpu")
    bundle = _synth_detections(n=30)
    from sentry_uav.errors import SentryError

    with pytest.raises(SentryError) as exc:
        predictor.predict_detections(bundle)
    assert exc.value.exit_code == 5


def test_predict_video_requires_source(deterministic_models):
    signal_m, probe_m = deterministic_models
    predictor = SentryPredictor(signal=signal_m, probe=probe_m, device="cpu")
    with pytest.raises(ValueError, match="Forneca detections="):
        predictor.predict_video("does-not-matter.mp4", detector=None)


def test_predict_video_with_explicit_detections(deterministic_models):
    signal_m, probe_m = deterministic_models
    predictor = SentryPredictor(signal=signal_m, probe=probe_m, device="cpu")
    bundle = _synth_detections(n=80)
    result = predictor.predict_video(
        "ignored.mp4", detector=None, detections=bundle
    )
    assert len(result.frames) == 21


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _make_handler(root: Path):
    class _H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(root), **kw)

        def log_message(self, *a, **kw):
            return

    return _H


def test_from_pretrained_loads_state_dicts(tmp_path: Path, monkeypatch):
    torch.manual_seed(7)
    signal_m = SIGNAL()
    probe_m = PROBE()

    release_root = tmp_path / "release"
    (release_root / "v0.0.0" / "sentry-base").mkdir(parents=True)
    signal_path = release_root / "v0.0.0" / "sentry-base" / "signal.pt"
    probe_path = release_root / "v0.0.0" / "sentry-base" / "probe.pt"
    torch.save(signal_m.state_dict(), signal_path)
    torch.save(probe_m.state_dict(), probe_path)
    signal_bytes = signal_path.read_bytes()
    probe_bytes = probe_path.read_bytes()
    manifest = {
        "schema_version": "1.0",
        "version": "0.0.0",
        "models": {
            "sentry-base": {
                "files": [
                    {
                        "name": "signal.pt",
                        "sha256": _sha256(signal_bytes),
                        "size_bytes": len(signal_bytes),
                    },
                    {
                        "name": "probe.pt",
                        "sha256": _sha256(probe_bytes),
                        "size_bytes": len(probe_bytes),
                    },
                ]
            }
        },
    }
    (release_root / "v0.0.0" / "manifest.json").write_text(json.dumps(manifest))

    handler = _make_handler(release_root)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    host, port = httpd.server_address[0], httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setenv(CACHE_ENV_VAR, str(tmp_path / "cache"))
        monkeypatch.setenv(RELEASE_BASE_ENV_VAR, f"http://{host}:{port}")

        predictor = SentryPredictor.from_pretrained(device="cpu")
        assert isinstance(predictor.signal, SIGNAL)
        assert isinstance(predictor.probe, PROBE)
        assert "signal" in predictor.ckpt_sha256
        assert predictor.ckpt_sha256["signal"] == _sha256(signal_bytes)
    finally:
        httpd.shutdown()
        httpd.server_close()
        t.join(timeout=2.0)
