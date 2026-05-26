"""Shared fixtures for assets tests.

Spins up an in-process HTTP server serving a fake GitHub Release layout,
points ``SENTRY_UAV_RELEASE_BASE`` at it, and gives each test an isolated
cache directory via ``SENTRY_UAV_CACHE``.
"""

from __future__ import annotations

import hashlib
import http.server
import json
import socket
import socketserver
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from sentry_uav.assets import (
    CACHE_ENV_VAR,
    RELEASE_BASE_ENV_VAR,
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class FakeRelease:
    """Holds the bytes that the fake GitHub Release serves at ``/v{ver}/...``."""

    version: str
    root: Path
    files: dict[str, bytes] = field(default_factory=dict)

    def write_file(self, rel_path: str, data: bytes) -> tuple[str, int]:
        dest = self.root / f"v{self.version}" / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        self.files[rel_path] = data
        return _sha256(data), len(data)

    def write_manifest(self, manifest: dict) -> None:
        payload = json.dumps(manifest, indent=2).encode("utf-8")
        dest = self.root / f"v{self.version}" / "manifest.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(payload)


@dataclass
class ServerHandle:
    base_url: str
    release: FakeRelease
    httpd: socketserver.TCPServer
    thread: threading.Thread


def _make_handler(release_root: Path) -> type[http.server.SimpleHTTPRequestHandler]:
    class _H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(release_root), **kwargs)

        def log_message(self, format, *args):  # noqa: A002
            return  # silence test logs

    return _H


@pytest.fixture
def http_release(tmp_path: Path) -> Iterator[ServerHandle]:
    release_root = tmp_path / "release"
    release_root.mkdir()
    release = FakeRelease(version="0.0.0", root=release_root)
    handler_cls = _make_handler(release_root)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler_cls)
    host, port = httpd.server_address[0], httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield ServerHandle(
            base_url=f"http://{host}:{port}",
            release=release,
            httpd=httpd,
            thread=thread,
        )
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2.0)


@pytest.fixture
def isolated_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Path:
    cache = tmp_path / "cache"
    cache.mkdir()
    monkeypatch.setenv(CACHE_ENV_VAR, str(cache))
    return cache


@pytest.fixture
def point_release_at(
    monkeypatch: pytest.MonkeyPatch,
) -> Callable[[str], None]:
    def _setter(url: str) -> None:
        monkeypatch.setenv(RELEASE_BASE_ENV_VAR, url)

    return _setter


def find_free_port() -> int:
    """Helper kept for tests that want to provoke connection errors."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


__all__ = [
    "FakeRelease",
    "ServerHandle",
    "find_free_port",
]
