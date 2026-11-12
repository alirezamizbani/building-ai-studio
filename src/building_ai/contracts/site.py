"""Site metadata and boundary references in a local coordinate frame."""

import re
from decimal import (
    MAX_EMAX,
    MIN_EMIN,
    Context,
    Decimal,
    Inexact,
    InvalidOperation,
    Overflow,
)
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    StrictStr,
    field_validator,
    model_validator,
)

from building_ai.foundation.identifiers import normalize_uuid
from building_ai.foundation.units import to_si

_CanonicalUUID = Annotated[StrictStr, AfterValidator(normalize_uuid)]
_DECIMAL_TEXT = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


class SiteSpec(BaseModel):
    """An immutable site specification with an explicit boundary kind."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    site_id: _CanonicalUUID
    frame_id: _CanonicalUUID
    boundary_kind: Literal["UNKNOWN", "RECTANGLE", "POLYGON_REF"]
    width_m: Decimal | None = None
    length_m: Decimal | None = None
    boundary_artifact_id: _CanonicalUUID | None = None
    location_description: StrictStr | None = None

    @field_validator("width_m", "length_m", mode="before")
    @classmethod
    def _validate_dimension(cls, value: object) -> Decimal | None:
        if value is None:
            return None
        if isinstance(value, str) and _DECIMAL_TEXT.fullmatch(value):
            try:
                value = Decimal(value)
            except InvalidOperation as error:
                raise ValueError("Invalid decimal dimension") from error
        if not isinstance(value, Decimal):
            # Pydantic wraps ValueError in a field ValidationError.
            raise ValueError("Dimensions must be Decimal values or numeric strings")  # noqa: TRY004

        dimension = to_si(value, "m")
        if dimension <= 0:
            raise ValueError("Dimensions must be positive")
        return dimension

    @model_validator(mode="after")
    def _validate_boundary(self) -> Self:
        has_dimensions = self.width_m is not None or self.length_m is not None
        if self.boundary_kind == "RECTANGLE":
            if self.width_m is None or self.length_m is None:
                raise ValueError("RECTANGLE requires both width_m and length_m")
            if self.boundary_artifact_id is not None:
                raise ValueError("RECTANGLE does not accept boundary_artifact_id")
        elif self.boundary_kind == "POLYGON_REF":
            if self.boundary_artifact_id is None or has_dimensions:
                raise ValueError("POLYGON_REF requires a boundary artifact and forbids dimensions")
        elif has_dimensions or self.boundary_artifact_id is not None:
            raise ValueError("UNKNOWN does not accept dimensions or a boundary artifact")
        return self

    def area_m2(self) -> Decimal | None:
        """Return the exact rectangular area, or None when no area is specified."""
        if self.width_m is None or self.length_m is None:
            return None
        precision = len(self.width_m.as_tuple().digits) + len(self.length_m.as_tuple().digits)
        context = Context(
            prec=precision,
            Emin=MIN_EMIN,
            Emax=MAX_EMAX,
            traps=[Inexact, InvalidOperation, Overflow],
        )
        return context.multiply(self.width_m, self.length_m)
