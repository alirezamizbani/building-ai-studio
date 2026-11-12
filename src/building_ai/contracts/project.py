"""Project metadata and explicitly supplied regulatory references."""

from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictStr,
    StringConstraints,
    field_serializer,
    field_validator,
)

from building_ai.foundation.time_utils import (
    from_utc_iso,
    normalize_utc_datetime,
    to_utc_iso,
)
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

from .site import SiteSpec, _CanonicalUUID

_NonblankText = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1)]


class DesignCodeReference(BaseModel):
    """Identify a regulation by its code, jurisdiction, and edition."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    code_id: _NonblankText
    jurisdiction: _NonblankText
    edition: _NonblankText


class ProjectSpec(BaseModel):
    """An immutable, versioned project specification."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    project_id: _CanonicalUUID
    schema_version: StrictStr = CONTRACT_SCHEMA_VERSION
    name: _NonblankText
    created_at: datetime
    site: SiteSpec
    occupancy_description: StrictStr | None = None
    storey_count: Annotated[int, Field(strict=True, gt=0)] | None = None
    design_code_references: tuple[DesignCodeReference, ...] = ()

    @field_validator("schema_version")
    @classmethod
    def _require_current_schema(cls, value: str) -> str:
        if value != CONTRACT_SCHEMA_VERSION:
            raise ValueError(f"ProjectSpec requires schema version {CONTRACT_SCHEMA_VERSION}")
        return value

    @field_validator("created_at", mode="before")
    @classmethod
    def _validate_created_at(cls, value: object) -> datetime:
        if isinstance(value, str):
            return from_utc_iso(value)
        if isinstance(value, datetime):
            return normalize_utc_datetime(value)
        raise ValueError("created_at must be an aware datetime or ISO 8601 timestamp")

    @field_serializer("created_at", when_used="json")
    def _serialize_created_at(self, value: datetime) -> str:
        return to_utc_iso(value)
