"""Canonical and deterministic identifiers for shared data."""

import json
from uuid import UUID, uuid4, uuid5


def new_uuid() -> str:
    """Return a new canonical UUID4."""
    return str(uuid4())


def normalize_uuid(value: str) -> str:
    """Validate and return a lowercase, hyphenated UUID4 or UUID5."""
    message = "Expected a canonical, lowercase UUID version 4 or 5"
    if not isinstance(value, str):
        raise TypeError(message)
    try:
        identifier = UUID(value)
    except ValueError as error:
        raise ValueError(message) from error
    if identifier.version not in (4, 5) or str(identifier) != value:
        raise ValueError(message)
    return value


def derive_uuid(namespace_uuid: str, source_type: str, source_key: str) -> str:
    """Derive a UUID5 from a canonical namespace and an ordered source pair."""
    namespace = UUID(normalize_uuid(namespace_uuid))
    if not isinstance(source_type, str) or not isinstance(source_key, str):
        raise TypeError("Source type and source key must be strings")
    name = json.dumps([source_type, source_key], ensure_ascii=False, separators=(",", ":"))
    return str(uuid5(namespace, name))
