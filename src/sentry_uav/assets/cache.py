"""Cache directory resolution for downloaded assets.

Resolution order (highest priority first):

1. Explicit ``cache_dir`` argument to ``get_cache_dir``.
2. Environment variable ``SENTRY_UAV_CACHE``.
3. Default ``~/.cache/sentry_uav``.
"""

from __future__ import annotations

import os
from pathlib import Path

from sentry_uav.errors import SentryError

CACHE_ENV_VAR = "SENTRY_UAV_CACHE"
DEFAULT_SUBDIR = Path(".cache") / "sentry_uav"


def get_cache_dir(cache_dir: str | os.PathLike[str] | None = None) -> Path:
    """Resolve and return the cache root, creating it if needed.

    Raises ``SentryError`` when the resolved path exists but is not writable
    (EC-09 in the spec).
    """
    if cache_dir is not None:
        root = Path(cache_dir).expanduser().resolve()
    else:
        env_val = os.environ.get(CACHE_ENV_VAR)
        if env_val:
            root = Path(env_val).expanduser().resolve()
        else:
            root = (Path.home() / DEFAULT_SUBDIR).resolve()

    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SentryError(
            f"Falha ao criar cache em '{root}': {exc}. "
            f"Defina {CACHE_ENV_VAR}=... ou passe cache_dir=... para um diretorio gravavel.",
            exit_code=9,
        ) from exc

    if not os.access(root, os.W_OK):
        raise SentryError(
            f"Cache em '{root}' nao tem permissao de escrita. "
            f"Defina {CACHE_ENV_VAR}=... ou passe cache_dir=... para um diretorio gravavel.",
            exit_code=9,
        )

    return root


def model_cache_dir(name: str, cache_dir: str | os.PathLike[str] | None = None) -> Path:
    """Return the per-model subdirectory inside the cache root."""
    root = get_cache_dir(cache_dir)
    sub = root / name
    sub.mkdir(parents=True, exist_ok=True)
    return sub


__all__ = ["CACHE_ENV_VAR", "DEFAULT_SUBDIR", "get_cache_dir", "model_cache_dir"]
