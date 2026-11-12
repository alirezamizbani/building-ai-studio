"""Artifact metadata, provenance references, and in-memory integrity checks."""

import re
from hashlib import sha256
from hmac import compare_digest
from typing import Annotated, Self
from unicodedata import category

from pydantic import Field, StrictStr, field_validator, model_validator

from .elements import _CanonicalUUID, _VersionedRecord
from .jobs import _UTCTimestamp

__all__ = ["ArtifactManifest", "artifact_matches_content", "sha256_bytes"]

_MIME_NAME = r"[A-Za-z0-9][A-Za-z0-9!#$&^_.+-]{0,126}"
_MEDIA_TYPE = re.compile(rf"{_MIME_NAME}/{_MIME_NAME}")
_STORAGE_COMPONENT = re.compile(r"[A-Za-z0-9._-]+")
_SHA256_HEX = re.compile(r"[0-9a-f]{64}")


class ArtifactManifest(_VersionedRecord):
    """An immutable description of expected content and its provenance."""

    artifact_id: _CanonicalUUID
    project_id: _CanonicalUUID
    job_id: _CanonicalUUID | None = None
    producer_task_id: _CanonicalUUID | None = None
    filename: StrictStr
    media_type: StrictStr
    storage_key: StrictStr
    size_bytes: Annotated[int, Field(strict=True, ge=0)]
    sha256_hex: StrictStr
    created_at: _UTCTimestamp
    source_artifact_ids: tuple[_CanonicalUUID, ...] = ()

    @field_validator("filename")
    @classmethod
    def _validate_filename(cls, value: str) -> str:
        if (
            not value.strip()
            or value in {".", ".."}
            or any(character in value for character in "/\\:")
            or any(category(character) in {"Cc", "Cf", "Cs"} for character in value)
        ):
            raise ValueError("Filename must be a nonblank name without paths or control characters")
        return value

    @field_validator("media_type")
    @classmethod
    def _validate_media_type(cls, value: str) -> str:
        if _MEDIA_TYPE.fullmatch(value) is None:
            raise ValueError("Media type must be a MIME type/subtype without parameters")
        return value

    @field_validator("storage_key")
    @classmethod
    def _validate_storage_key(cls, value: str) -> str:
        if any(
            part in {".", ".."} or _STORAGE_COMPONENT.fullmatch(part) is None
            for part in value.split("/")
        ):
            raise ValueError("Storage key must be a relative logical path with valid components")
        return value

    @field_validator("sha256_hex")
    @classmethod
    def _validate_sha256(cls, value: str) -> str:
        if _SHA256_HEX.fullmatch(value) is None:
            raise ValueError("SHA-256 must contain exactly 64 lowercase hexadecimal characters")
        return value

    @field_validator("source_artifact_ids")
    @classmethod
    def _sort_unique_sources(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("Duplicate source artifact IDs are not allowed")
        return tuple(sorted(value))

    @model_validator(mode="after")
    def _validate_provenance(self) -> Self:
        if self.producer_task_id is not None and self.job_id is None:
            raise ValueError("producer_task_id requires job_id")
        if self.artifact_id in self.source_artifact_ids:
            raise ValueError("An artifact cannot reference itself as a source")
        return self


def sha256_bytes(data: bytes) -> str:
    """Return the lowercase SHA-256 digest of bytes."""
    if not isinstance(data, bytes):
        raise TypeError("Artifact content must be bytes")
    return sha256(data).hexdigest()


def artifact_matches_content(manifest: ArtifactManifest, data: bytes) -> bool:
    """Compare the supplied bytes with the expected length and digest."""
    actual_digest = sha256_bytes(data)
    return len(data) == manifest.size_bytes and compare_digest(actual_digest, manifest.sha256_hex)
