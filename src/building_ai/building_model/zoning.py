"""Explicit computational envelope for the first multi-level zoning slice."""
from decimal import Decimal
from typing import Annotated, Self

from pydantic import Field, model_validator

from .brief import FrozenModel, Measure

Dimension = Annotated[Measure, Field(ge=1, le=100, multiple_of=Decimal("0.5"))]


class CoreReservation(FrozenModel):
    """Explicit footprint reservation, not a designed stair or lift."""

    width_m: Dimension
    length_m: Dimension


class ZoningEnvelope(FrozenModel):
    width_m: Dimension
    length_m: Dimension
    core: CoreReservation | None = None

    @model_validator(mode="after")
    def core_inside(self) -> Self:
        if self.core and (self.core.width_m > self.width_m or self.core.length_m > self.length_m):
            raise ValueError("Core exceeds zoning envelope")
        return self

    @property
    def grid_size(self):
        return int(self.width_m * 2), int(self.length_m * 2)
