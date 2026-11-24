"""External Text2Floorplan adapter, not a vendored model or a trusted CAD plan."""

import hashlib
import json
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from building_ai.building_model.plan import Boundary, Space
from building_ai.building_model.proposal import (
    ArchitecturalProposal,
    ProposalOpening,
    ProposalWall,
)
from building_ai.contracts.elements import ElementRecord
from building_ai.contracts.geometry import LineSegment2D, Point2D, Polygon2D

from .engines import EngineResult

GAPS = (
    "No surveyed site boundary or site placement is supplied",
    "No PlanBrief binding, circulation role or independently verified regulatory constraints",
    "Room polygons include wall footprints; source clear areas are not polygon areas",
    "Doors/windows are source postprocessing; no canonical Access/Adjacency conversion yet",
    "Railings retained in raw output only; BuildingPlan has no window/railing contract",
    "Scale is the source model estimate, not a surveyed dimension",
)


def import_text2floorplan(raw: bytes) -> ArchitecturalProposal:
    if len(raw) > 4 * 1024**2:
        raise ValueError("Source JSON exceeds 4 MiB")

    def reject_constant(value):
        raise ValueError(f"Non-finite JSON number: {value}")

    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    data = json.loads(
        raw,
        parse_float=Decimal,
        parse_constant=reject_constant,
        object_pairs_hook=unique_keys,
    )
    if not isinstance(data, dict):
        raise TypeError("Expected JSON object")
    if (
        data.get("schema_version") != "1.0"
        or data.get("coordinate_system") != "raw_canvas_px"
    ):
        raise ValueError("Unsupported Text2Floorplan schema/coordinate system")
    scale = Decimal(str(data["pixel_to_meter"]))
    if not scale.is_finite() or not 0 < scale <= 10:
        raise ValueError("Invalid source scale")
    digest = hashlib.sha256(raw).hexdigest()
    namespace = uuid5(NAMESPACE_URL, "text2floorplan:" + digest)

    def ident(kind, key):
        return str(uuid5(namespace, f"{kind}:{key}"))

    def point(value):
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError("Expected XY pair")
        coordinates = tuple(Decimal(str(v)) for v in value)
        if any(not v.is_finite() or v.copy_abs() > 10000 for v in coordinates):
            raise ValueError("Source coordinate outside bounded canvas range")
        return Point2D(x=coordinates[0] * scale, y=-coordinates[1] * scale)

    def line(value):
        if len(value) != 2:
            raise ValueError("Expected two segment endpoints")
        return LineSegment2D(start=point(value[0]), end=point(value[1]))

    rooms = data["rooms"]
    if (
        not 1 <= len(rooms) <= 100
        or len(data["walls"]) > 1000
        or len(data["openings"]) > 1000
    ):
        raise ValueError("Geometry count exceeds bounded import")
    room_ids = [str(r["room_id"]) for r in rooms]
    if len(room_ids) != len(set(room_ids)):
        raise ValueError("Duplicate source room ID")
    spaces = []
    for room in rooms:
        # The front_door polygon is a marker, not a room. Keep it in raw source.
        if room["type"] == "front_door":
            continue
        key = str(room["room_id"])
        if not 3 <= len(room["polygon"]) <= 1000:
            raise ValueError("Invalid room vertex count")
        boundary_id = ident("boundary", key)
        spaces.append(
            Space(
                element=ElementRecord(
                    element_id=ident("space", key),
                    element_kind="building.space",
                    geometry_ref=boundary_id,
                ),
                role=f"{room['type']}_{key}",
                label=str(room["type"]),
                boundary=Boundary(
                    element=ElementRecord(
                        element_id=boundary_id, element_kind="geometry.boundary"
                    ),
                    polygon=Polygon2D(
                        vertices=tuple(point(v) for v in room["polygon"])
                    ),
                ),
            )
        )

    def room_id(key):
        return ident("space", str(key))

    walls = tuple(
        ProposalWall(
            source_id=w["wall_id"],
            line=line(w["reference_line"]),
            owner_ids=tuple(room_id(i) for i in w["owner_room_ids"]),
            thickness_m=w["thickness_m"],
            height_m=w["height_m"],
        )
        for w in data["walls"]
    )
    openings = tuple(
        ProposalOpening(
            source_id=f"opening_{i:04d}",
            kind=o["type"],
            wall_id=o["wall_id"],
            line=line(o["reference_line"]),
            owner_id=room_id(o["owner_room_id"]),
            target_id=room_id(o["target_room_id"])
            if o["target_room_id"] is not None
            else None,
            width_m=o["width_m"],
            height_m=o["height_m"],
            sill_m=o["sill_m"],
        )
        for i, o in enumerate(data["openings"])
    )
    return ArchitecturalProposal(
        coordinate_transform="x=raw_x*scale;y=-raw_y*scale",
        metres_per_source_unit=scale,
        source_sha256=digest,
        spaces=tuple(spaces),
        walls=walls,
        openings=openings,
        gaps=GAPS,
    )


class Text2FloorplanEngine:
    engine_id = "text2floorplan"

    def __init__(self, runner: Callable[[str, Path], Path]):
        # Transport/permissions/timeouts are owned by 02, not this domain adapter.
        self.runner = runner

    def run(self, request: str, output: Path) -> EngineResult:
        if not isinstance(request, str) or not request.strip() or len(request) > 1000:
            raise ValueError("Expected bounded English residential prompt")
        path = self.runner(request, output)
        proposal = import_text2floorplan(path.read_bytes())
        return EngineResult(self.engine_id, "PROPOSED_NOT_VALIDATED", output, proposal)
