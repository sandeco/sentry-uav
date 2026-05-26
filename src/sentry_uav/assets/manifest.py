"""Pydantic schemas for the asset manifest.

The manifest lives at the GitHub Release for a given package version and
enumerates the model checkpoints distributed by that release. Each file
carries the SHA-256 the local loader must verify after download.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SCHEMA_VERSION = "1.0"


class FileEntry(BaseModel):
    """One downloadable artifact inside a model entry."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)
    sha256: str
    size_bytes: int = Field(ge=0)

    @field_validator("sha256")
    @classmethod
    def _sha256_lower_hex(cls, value: str) -> str:
        v = value.strip().lower()
        if not _SHA256_RE.match(v):
            raise ValueError("sha256 must be 64 lowercase hex characters")
        return v

    @field_validator("name")
    @classmethod
    def _name_no_path(cls, value: str) -> str:
        if "/" in value or "\\" in value or value in {".", ".."}:
            raise ValueError("file name must not contain path separators")
        return value


class ModelEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    files: tuple[FileEntry, ...] = Field(min_length=1)


class Manifest(BaseModel):
    """Top-level manifest fetched from the GitHub Release."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = SCHEMA_VERSION
    version: str
    models: dict[str, ModelEntry] = Field(min_length=1)

    @field_validator("schema_version")
    @classmethod
    def _check_schema_version(cls, value: str) -> str:
        if value != SCHEMA_VERSION:
            raise ValueError(
                f"unsupported manifest schema_version '{value}', expected '{SCHEMA_VERSION}'"
            )
        return value

    def model_names(self) -> tuple[str, ...]:
        return tuple(sorted(self.models.keys()))

    def entry(self, name: str) -> ModelEntry:
        return self.models[name]

    @classmethod
    def parse(cls, payload: Any) -> "Manifest":
        return cls.model_validate(payload)


__all__ = ["FileEntry", "ModelEntry", "Manifest", "SCHEMA_VERSION"]
