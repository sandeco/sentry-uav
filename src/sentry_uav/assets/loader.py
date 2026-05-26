"""Asset loader: fetch, verify, cache and list model checkpoints.

The base URL of the GitHub Release that hosts the manifest and checkpoints
is derived from the package version. The environment variable
``SENTRY_UAV_RELEASE_BASE`` overrides it (used by tests and mirrors).

The manifest layout and cache layout match section 9 of the spec.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version as _pkg_version
from pathlib import Path
from typing import Any

import requests

from sentry_uav.assets.cache import get_cache_dir, model_cache_dir
from sentry_uav.assets.manifest import Manifest
from sentry_uav.errors import SentryError


def _package_version() -> str:
    try:
        return _pkg_version("sentry-uav")
    except PackageNotFoundError:
        return "0.1.0"

log = logging.getLogger("sentry_uav.assets")

RELEASE_BASE_ENV_VAR = "SENTRY_UAV_RELEASE_BASE"
DEFAULT_RELEASE_BASE = (
    "https://github.com/sandeco/sentry-uav/releases/download"
)
MANIFEST_FILENAME = "manifest.json"
_CHUNK_SIZE = 1 << 20  # 1 MiB

KNOWN_MODELS: tuple[str, ...] = ("sentry-base", "yolov26-uav")


@dataclass(frozen=True)
class CachedModel:
    """Snapshot of a model present in the local cache."""

    name: str
    files: dict[str, Path]
    manifest_path: Path
    version: str

    def sha256(self) -> dict[str, str]:
        return {name: _sha256_of_file(p) for name, p in self.files.items()}


def release_base_url() -> str:
    return os.environ.get(RELEASE_BASE_ENV_VAR) or DEFAULT_RELEASE_BASE


def manifest_url(version: str | None = None) -> str:
    ver = version or _package_version()
    return f"{release_base_url().rstrip('/')}/v{ver}/{MANIFEST_FILENAME}"


def file_url(version: str, file_name: str) -> str:
    return f"{release_base_url().rstrip('/')}/v{version}/{file_name}"


def _sha256_of_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK_SIZE), b""):
            h.update(chunk)
    return h.hexdigest()


def _download(url: str, dest: Path, *, timeout: float = 30.0) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with requests.get(url, stream=True, timeout=timeout) as resp:
            resp.raise_for_status()
            with tmp.open("wb") as fh:
                for chunk in resp.iter_content(chunk_size=_CHUNK_SIZE):
                    if chunk:
                        fh.write(chunk)
        tmp.replace(dest)
    except requests.RequestException as exc:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
        raise SentryError(
            f"Falha de rede ao baixar '{url}': {exc}",
            exit_code=5,
        ) from exc


def _local_manifest_path(cache_root: Path, name: str, version: str) -> Path:
    return cache_root / f"manifest_{name}_v{version}.json"


def _load_or_fetch_manifest(
    name: str, cache_root: Path, *, version: str | None
) -> Manifest:
    ver = version or _package_version()
    local_mf = _local_manifest_path(cache_root, name, ver)
    if local_mf.exists():
        try:
            payload = json.loads(local_mf.read_text(encoding="utf-8"))
            mf = Manifest.parse(payload)
            if name in mf.models:
                return mf
        except (json.JSONDecodeError, ValueError) as exc:
            log.warning("cached manifest invalid, refetching: %s", exc)

    url = manifest_url(ver)
    try:
        resp = requests.get(url, timeout=30.0)
        resp.raise_for_status()
        payload = resp.json()
    except requests.RequestException as exc:
        raise SentryError(
            f"Modelo '{name}' nao encontrado no cache e download indisponivel: {exc}. "
            f"Conecte e tente novamente.",
            exit_code=3,
        ) from exc

    mf = Manifest.parse(payload)
    if name not in mf.models:
        raise SentryError(
            f"Manifest na tag v{ver} nao contem modelo '{name}'. "
            f"Disponiveis: {', '.join(mf.model_names())}.",
            exit_code=15,
        )

    local_mf.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return mf


def _ensure_file(
    *, url: str, dest: Path, expected_sha256: str, expected_size: int
) -> Path:
    """Download (if needed) and verify a single file. Retries once on SHA mismatch (EC-06)."""
    attempts = 0
    while True:
        attempts += 1
        if not dest.exists():
            _download(url, dest)

        if expected_size and dest.stat().st_size != expected_size:
            log.warning(
                "size mismatch for %s (expected %d, got %d)",
                dest.name,
                expected_size,
                dest.stat().st_size,
            )

        got = _sha256_of_file(dest)
        if got == expected_sha256:
            return dest

        log.warning(
            "sha256 mismatch for %s (expected %s, got %s); attempt=%d",
            dest.name,
            expected_sha256,
            got,
            attempts,
        )
        dest.unlink(missing_ok=True)
        if attempts >= 2:
            raise SentryError(
                f"Checksum de ckpt invalido apos nova tentativa em '{dest.name}'. "
                f"Rode 'sentry-uav assets clear --name <name>'.",
                exit_code=4,
            )


def fetch_model(
    name: str,
    *,
    version: str | None = None,
    cache_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Path]:
    """Fetch and validate a model bundle, returning ``{file_name: path}``.

    Looks at the local cache first; falls back to the configured GitHub
    Release. SHA-256 is enforced against the manifest; size mismatch is a
    warning. Network failures raise ``SentryError`` (EC-05) unless the cache
    can satisfy the request. Unknown model names raise ``ValueError``
    (EC-10).
    """
    if not name or not isinstance(name, str):
        raise ValueError("model name must be a non-empty string")

    if name not in KNOWN_MODELS:
        raise ValueError(
            f"Modelo '{name}' nao conhecido. Disponiveis: {', '.join(KNOWN_MODELS)}."
        )

    cache_root = get_cache_dir(cache_dir)
    mf = _load_or_fetch_manifest(name, cache_root, version=version)

    model_dir = model_cache_dir(name, cache_root)
    entry = mf.entry(name)
    out: dict[str, Path] = {}
    for f in entry.files:
        dest = model_dir / f.name
        url = file_url(mf.version, f"{name}/{f.name}")
        _ensure_file(
            url=url,
            dest=dest,
            expected_sha256=f.sha256,
            expected_size=f.size_bytes,
        )
        out[f.name] = dest
    return out


def list_cached(
    cache_dir: str | os.PathLike[str] | None = None,
) -> list[CachedModel]:
    """Return ``CachedModel`` records for every model currently cached."""
    cache_root = get_cache_dir(cache_dir)
    out: list[CachedModel] = []
    for sub in sorted(p for p in cache_root.iterdir() if p.is_dir()):
        manifests = sorted(cache_root.glob(f"manifest_{sub.name}_v*.json"))
        if not manifests:
            continue
        mf_path = manifests[-1]
        try:
            payload: Any = json.loads(mf_path.read_text(encoding="utf-8"))
            mf = Manifest.parse(payload)
        except (json.JSONDecodeError, ValueError):
            continue
        if sub.name not in mf.models:
            continue
        files = {
            f.name: sub / f.name
            for f in mf.entry(sub.name).files
            if (sub / f.name).exists()
        }
        if not files:
            continue
        out.append(
            CachedModel(
                name=sub.name,
                files=files,
                manifest_path=mf_path,
                version=mf.version,
            )
        )
    return out


def clear(
    name: str | None = None,
    *,
    cache_dir: str | os.PathLike[str] | None = None,
) -> list[str]:
    """Delete cached models. Without ``name``, wipes every cached model.

    Returns the list of model names actually removed.
    """
    cache_root = get_cache_dir(cache_dir)
    if name is not None:
        sub = cache_root / name
        if not sub.exists():
            return []
        shutil.rmtree(sub)
        for mf in cache_root.glob(f"manifest_{name}_v*.json"):
            mf.unlink(missing_ok=True)
        return [name]

    removed: list[str] = []
    for sub in [p for p in cache_root.iterdir() if p.is_dir()]:
        shutil.rmtree(sub)
        removed.append(sub.name)
    for mf in cache_root.glob("manifest_*_v*.json"):
        mf.unlink(missing_ok=True)
    return sorted(removed)


__all__ = [
    "CachedModel",
    "RELEASE_BASE_ENV_VAR",
    "DEFAULT_RELEASE_BASE",
    "release_base_url",
    "manifest_url",
    "file_url",
    "fetch_model",
    "list_cached",
    "clear",
]
