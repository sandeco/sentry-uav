"""Integration tests for sentry_uav.assets.loader.

Covers RF-02 (download + SHA-256 verify + cache reuse), EC-05 (no network +
no cache), EC-06 (SHA-256 mismatch retry), EC-10 (unknown model name) and
EC-15 (manifest missing model entry). Uses an in-process HTTP server from
conftest, never reaches the real GitHub Release.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from sentry_uav.assets import (
    Manifest,
    clear,
    fetch_model,
    list_cached,
    manifest_url,
    release_base_url,
)
from sentry_uav.assets.cache import model_cache_dir
from sentry_uav.errors import SentryError


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _build_manifest(release, *, model: str, files: dict[str, bytes]) -> dict:
    file_entries = []
    for fname, data in files.items():
        sha, size = release.write_file(f"{model}/{fname}", data)
        file_entries.append({"name": fname, "sha256": sha, "size_bytes": size})
    manifest = {
        "schema_version": "1.0",
        "version": release.version,
        "models": {model: {"files": file_entries}},
    }
    release.write_manifest(manifest)
    return manifest


def test_release_base_env_var_overrides(point_release_at):
    point_release_at("http://example.invalid/relbase")
    assert release_base_url() == "http://example.invalid/relbase"
    assert manifest_url("9.9.9") == (
        "http://example.invalid/relbase/v9.9.9/manifest.json"
    )


def test_fetch_model_downloads_and_caches(
    http_release, isolated_cache: Path, point_release_at
):
    signal_bytes = b"\x00\x01SIGNAL_FAKE\x02\x03"
    probe_bytes = b"\x00PROBE_FAKE\x01"
    _build_manifest(
        http_release.release,
        model="sentry-base",
        files={"signal.pt": signal_bytes, "probe.pt": probe_bytes},
    )
    point_release_at(http_release.base_url)

    paths = fetch_model("sentry-base", version="0.0.0")

    assert set(paths.keys()) == {"signal.pt", "probe.pt"}
    assert paths["signal.pt"].read_bytes() == signal_bytes
    assert paths["probe.pt"].read_bytes() == probe_bytes
    assert paths["signal.pt"].parent == isolated_cache / "sentry-base"

    cached_manifest = isolated_cache / "manifest_sentry-base_v0.0.0.json"
    assert cached_manifest.exists()
    Manifest.parse(json.loads(cached_manifest.read_text(encoding="utf-8")))


def test_second_call_uses_cache(
    http_release, isolated_cache: Path, point_release_at, monkeypatch
):
    payload = b"signal-bytes"
    _build_manifest(
        http_release.release,
        model="sentry-base",
        files={"signal.pt": payload},
    )
    point_release_at(http_release.base_url)

    fetch_model("sentry-base", version="0.0.0")

    # Tear down the HTTP server so any new fetch attempt would fail.
    http_release.httpd.shutdown()
    http_release.httpd.server_close()

    paths = fetch_model("sentry-base", version="0.0.0")
    assert paths["signal.pt"].read_bytes() == payload


def test_ec05_network_failure_without_cache(
    isolated_cache: Path, point_release_at
):
    # Point at an unroutable / closed port.
    point_release_at("http://127.0.0.1:1")
    with pytest.raises(SentryError) as exc:
        fetch_model("sentry-base", version="0.0.0")
    assert exc.value.exit_code == 3
    assert "download indisponivel" in str(exc.value)


def test_ec05_network_failure_after_cache_keeps_working(
    http_release, isolated_cache: Path, point_release_at
):
    payload = b"signal-bytes"
    _build_manifest(
        http_release.release,
        model="sentry-base",
        files={"signal.pt": payload},
    )
    point_release_at(http_release.base_url)
    fetch_model("sentry-base", version="0.0.0")

    # Now break network.
    http_release.httpd.shutdown()
    http_release.httpd.server_close()

    paths = fetch_model("sentry-base", version="0.0.0")
    assert paths["signal.pt"].read_bytes() == payload


def test_ec06_sha256_mismatch_raises_after_retry(
    http_release, isolated_cache: Path, point_release_at
):
    real = b"real-signal-bytes"
    _build_manifest(
        http_release.release,
        model="sentry-base",
        files={"signal.pt": real},
    )
    # Overwrite the served file with corrupted bytes so SHA never matches.
    served = (
        http_release.release.root
        / f"v{http_release.release.version}"
        / "sentry-base"
        / "signal.pt"
    )
    served.write_bytes(b"CORRUPTED")
    point_release_at(http_release.base_url)

    with pytest.raises(SentryError) as exc:
        fetch_model("sentry-base", version="0.0.0")
    assert "Checksum" in str(exc.value)
    assert exc.value.exit_code == 4


def test_ec10_unknown_model_with_empty_cache(
    isolated_cache: Path, point_release_at
):
    point_release_at("http://127.0.0.1:1")
    with pytest.raises(ValueError, match="Modelo 'foobar' nao conhecido"):
        fetch_model("foobar", version="0.0.0")


def test_ec15_manifest_missing_model(
    http_release, isolated_cache: Path, point_release_at
):
    # Manifest only declares 'sentry-base'; asking for 'yolov26-uav' (which is
    # in KNOWN_MODELS but absent from this manifest) must hit EC-15.
    _build_manifest(
        http_release.release,
        model="sentry-base",
        files={"signal.pt": b"x"},
    )
    point_release_at(http_release.base_url)

    with pytest.raises(SentryError) as exc:
        fetch_model("yolov26-uav", version="0.0.0")
    assert "nao contem modelo" in str(exc.value)
    assert exc.value.exit_code == 15


def test_list_cached_after_fetch(
    http_release, isolated_cache: Path, point_release_at
):
    _build_manifest(
        http_release.release,
        model="sentry-base",
        files={"signal.pt": b"x", "probe.pt": b"y"},
    )
    point_release_at(http_release.base_url)
    fetch_model("sentry-base", version="0.0.0")

    cached = list_cached()
    assert len(cached) == 1
    cm = cached[0]
    assert cm.name == "sentry-base"
    assert cm.version == "0.0.0"
    assert set(cm.files.keys()) == {"signal.pt", "probe.pt"}
    hashes = cm.sha256()
    assert hashes["signal.pt"] == _sha256(b"x")
    assert hashes["probe.pt"] == _sha256(b"y")


def test_clear_specific_model(
    http_release, isolated_cache: Path, point_release_at
):
    _build_manifest(
        http_release.release,
        model="sentry-base",
        files={"signal.pt": b"x"},
    )
    point_release_at(http_release.base_url)
    fetch_model("sentry-base", version="0.0.0")

    removed = clear("sentry-base")
    assert removed == ["sentry-base"]
    assert list_cached() == []


def test_clear_all(http_release, isolated_cache: Path, point_release_at):
    _build_manifest(
        http_release.release,
        model="sentry-base",
        files={"signal.pt": b"x"},
    )
    point_release_at(http_release.base_url)
    fetch_model("sentry-base", version="0.0.0")

    removed = clear()
    assert "sentry-base" in removed
    assert list_cached() == []


def test_model_cache_dir_creates_subdir(isolated_cache: Path):
    sub = model_cache_dir("sentry-base")
    assert sub == isolated_cache / "sentry-base"
    assert sub.exists()
