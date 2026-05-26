"""Asset management: download, verify, cache and list model checkpoints."""

from __future__ import annotations

from sentry_uav.assets.cache import (
    CACHE_ENV_VAR,
    get_cache_dir,
    model_cache_dir,
)
from sentry_uav.assets.loader import (
    CachedModel,
    DEFAULT_RELEASE_BASE,
    RELEASE_BASE_ENV_VAR,
    clear,
    fetch_model,
    file_url,
    list_cached,
    manifest_url,
    release_base_url,
)
from sentry_uav.assets.manifest import (
    FileEntry,
    Manifest,
    ModelEntry,
    SCHEMA_VERSION,
)

__all__ = [
    "CACHE_ENV_VAR",
    "CachedModel",
    "DEFAULT_RELEASE_BASE",
    "FileEntry",
    "Manifest",
    "ModelEntry",
    "RELEASE_BASE_ENV_VAR",
    "SCHEMA_VERSION",
    "clear",
    "fetch_model",
    "file_url",
    "get_cache_dir",
    "list_cached",
    "manifest_url",
    "model_cache_dir",
    "release_base_url",
]
