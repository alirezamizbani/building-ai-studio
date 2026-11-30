"""Explicit computational envelope for the first multi-level zoning slice."""
from decimal import Decimal
from typing import Annotated

from pydantic import Field

from .brief import FrozenModel, Measure

Dimension = Annotated[Measure, Field(ge=1, le=100, multiple_of=Decimal("0.5"))]


class ZoningEnvelope(FrozenModel):
    width_m: Dimension
    length_m: Dimension

    @property
    def grid_size(self):
        return int(self.width_m * 2), int(self.length_m * 2)
