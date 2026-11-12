"""Metadata for a local building coordinate frame."""

from dataclasses import dataclass, field

from .identifiers import normalize_uuid


@dataclass(frozen=True, slots=True)
class LocalCoordinateSystem:
    """A local right-handed Cartesian frame in metres with Z up."""

    frame_id: str
    origin_description: str | None = None
    dimensions: int = field(default=3, init=False)
    handedness: str = field(default="right-handed", init=False)
    up_axis: str = field(default="Z", init=False)
    unit: str = field(default="m", init=False)

    def __post_init__(self) -> None:
        normalize_uuid(self.frame_id)
        if self.origin_description is not None and not isinstance(self.origin_description, str):
            raise TypeError("Origin description must be a string or None")
