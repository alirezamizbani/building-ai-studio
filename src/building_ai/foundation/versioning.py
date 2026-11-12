"""Compatibility policy for data contract versions."""

import re

CONTRACT_SCHEMA_VERSION = "1.0.0"
_SCHEMA_VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


def parse_schema_version(value: str) -> tuple[int, int, int]:
    """Parse a numeric schema version into an immutable triple."""
    match = _SCHEMA_VERSION.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise ValueError(f"Invalid schema version {value!r}; expected MAJOR.MINOR.PATCH")
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch)


def is_schema_compatible(document_version: str, supported_version: str) -> bool:
    """Accept the same major and a document minor no greater than supported."""
    document_major, document_minor, _ = parse_schema_version(document_version)
    supported_major, supported_minor, _ = parse_schema_version(supported_version)
    return document_major == supported_major and document_minor <= supported_minor


def require_schema_compatible(document_version: str, supported_version: str) -> None:
    """Raise ValueError when the document schema version is incompatible."""
    if not is_schema_compatible(document_version, supported_version):
        raise ValueError(
            f"Document schema version {document_version!r} is incompatible with "
            f"supported schema version {supported_version!r}"
        )
