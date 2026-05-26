"""Exceptions for sentry_uav."""

from __future__ import annotations


class SentryError(Exception):
    """Raised for sentry_uav runtime failures with user-facing messages.

    Examples include network failures during ``from_pretrained`` without a
    populated cache, persistent SHA-256 mismatches after redownload, and
    manifests missing the requested model entry.
    """

    def __init__(self, message: str, *, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


__all__ = ["SentryError"]
