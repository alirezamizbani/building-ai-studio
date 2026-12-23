"""Explicit experimental constraints; no building-code defaults are inferred."""

from decimal import Decimal, InvalidOperation
from typing import Annotated, Literal, Self

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from building_ai.contracts.geometry import Point2D
from building_ai.contracts.project import ProjectSpec


def decimal_input(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("SI quantities require decimal strings, integers or Decimal")  # noqa: TRY004
    try:
        result = Decimal(value)
    except InvalidOperation as error:
        raise ValueError("Invalid SI decimal") from error
    if not result.is_finite():
        raise ValueError("SI quantities must be finite")
    return result


Measure = Annotated[Decimal, BeforeValidator(decimal_input)]
Positive = Annotated[Measure, Field(gt=0)]


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SpaceRule(FrozenModel):
    role: str
    label: str
    min_area_m2: Positive
    target_area_m2: Positive
    max_area_m2: Positive
    min_side_m: Positive
    max_aspect: Positive
    required_access: bool = True

    @model_validator(mode="after")
    def ordered_areas(self) -> Self:
        if not self.min_area_m2 <= self.target_area_m2 <= self.max_area_m2:
            raise ValueError("Area target must lie between minimum and maximum")
        if self.max_aspect < 1:
            raise ValueError("Aspect ratio cannot be below one")
        return self


class SiteBinding(FrozenModel):
    source_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    filename: str
    layer: str
    origin_raw: tuple[Measure, Measure]
    scale_to_m: Positive
    width_m: Positive
    length_m: Positive
    parcel_vertices_m: tuple[tuple[Measure, Measure], ...] | None = Field(default=None, exclude_if=lambda value: value is None)
    orientation: Literal["NORTH_POSITIVE_Y"]


class PlanBrief(FrozenModel):
    brief_version: Literal["mvp-plan-01.1"] = "mvp-plan-01.1"
    project: ProjectSpec
    floor_elevation_m: Measure
    grid_m: Positive
    exterior_wall_m: Positive
    partition_m: Positive
    corridor_clear_width_m: Positive
    door_clear_width_m: Positive
    entry_center: Point2D
    entry_clear_width_m: Positive
    passage_probe_diameter_m: Positive
    outside_approach_depth_m: Positive
    solve_seconds_per_family: Annotated[float, Field(gt=0, le=10)]
    spaces: tuple[SpaceRule, ...]
    assumptions: tuple[str, ...]
    min_changed_spatial_relations: Annotated[int, Field(ge=1)] = 3
    min_layout_difference_m2: Positive = Decimal(5)
    regulatory_approval: bool = False
    site_binding: SiteBinding | None = None
    layout_strategy: Literal[
        "BASELINE", "SPLIT_BEDROOMS", "GRAPH_SEARCH", "COMPACT_SEARCH",
        "POLYGON_SEARCH", "RESPLAN_SEARCH", "POLYGON_RESPLAN_SEARCH",
    ] = "BASELINE"

    @property
    def polygon_search(self) -> bool:
        return self.layout_strategy in {"POLYGON_SEARCH", "POLYGON_RESPLAN_SEARCH"}

    @property
    def compact_search(self) -> bool:
        return self.polygon_search or self.layout_strategy == "COMPACT_SEARCH"

    @property
    def reference_search(self) -> bool:
        return self.layout_strategy in {"RESPLAN_SEARCH", "POLYGON_RESPLAN_SEARCH"}

    @model_validator(mode="after")
    def scope(self) -> Self:
        expected = {
            "living",
            "bedroom_a",
            "bedroom_b",
            "kitchen",
            "bathroom",
            "circulation",
        }
        if {s.role for s in self.spaces} != expected or len(self.spaces) != len(
            expected
        ):
            raise ValueError(
                "MVP supports exactly living, two bedrooms, kitchen, bathroom and circulation"
            )
        site = self.project.site
        if self.site_binding is not None and (
            self.site_binding.width_m != site.width_m
            or self.site_binding.length_m != site.length_m
        ):
            raise ValueError("Source boundary and Brief dimensions differ")
        polygon = self.site_binding is not None and self.site_binding.parcel_vertices_m is not None
        if polygon != self.polygon_search:
            raise ValueError("Polygon search requires a server-bound parcel ring")
        if site.boundary_kind != "RECTANGLE" or self.project.storey_count != 1:
            raise ValueError("MVP supports one floor in an explicitly rectangular site")
        if (not polygon and self.entry_center.y != 0) or not (0 <= self.entry_center.y < site.length_m and 0 < self.entry_center.x < site.width_m):
            raise ValueError(
                "MVP entrance must be explicitly located on the south site edge"
            )
        if self.regulatory_approval:
            raise ValueError("This MVP cannot assert regulatory approval")
        for value in (
            site.width_m,
            site.length_m,
            self.exterior_wall_m,
            self.partition_m,
            self.corridor_clear_width_m,
        ):
            if value / self.grid_m != (value / self.grid_m).to_integral_value():
                raise ValueError(
                    "Site and wall dimensions must be exactly representable on the solver grid"
                )
        if self.passage_probe_diameter_m >= min(
            self.door_clear_width_m,
            self.entry_clear_width_m,
            self.corridor_clear_width_m,
        ):
            raise ValueError("Passage probe must fit through doors and circulation")
        return self

    def rule(self, role: str) -> SpaceRule:
        return next(r for r in self.spaces if r.role == role)

