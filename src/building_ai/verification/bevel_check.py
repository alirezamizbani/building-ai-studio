"""Reopen the CAD and compare to the raw-tag parcel and concept geometry."""

from decimal import Decimal
from io import StringIO

import ezdxf

ROLES = {"living", "kitchen", "circulation", "bedroom_a", "bedroom_b", "bathroom"}
EPS = 1e-6


def verify(witness, site, option, entry, content):
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union

    def require(ok):
        if not ok:
            raise ValueError("Six-edge geometry or DXF readback failed")

    origin = list(map(Decimal, site["origin_raw"]))
    scale = Decimal(witness["scale_to_m"])

    def local(points):
        return Polygon(
            [
                [float((Decimal(str(v)) - o) * scale) for v, o in zip(p, origin)]
                for p in points
            ]
        )

    parcel = local(witness["parcel_vertices_raw"])
    require(parcel.is_valid and len(parcel.exterior.coords) == 7)
    require(abs(parcel.area - float(witness["parcel_area_m2"])) < EPS)
    require(set(option["rooms"]) == ROLES)
    require(set(option["doors"]) == ROLES - {"circulation"} | {"entry"})
    expected = {"SITE": site["ring"]}
    expected.update({"SPACE_" + k.upper(): p for k, p in option["rooms"].items()})
    expected.update({"OPENING_" + k.upper(): p for k, p in option["doors"].items()})
    doc = ezdxf.read(StringIO(content))
    require(doc.units == witness["insunits"])
    read = {}
    for e in doc.modelspace():
        layer = e.dxf.layer
        require(e.dxftype() == "LWPOLYLINE" and e.closed and not e.has_arc)
        require(layer in expected and layer not in read)
        poly = local(e.get_points("xy"))
        require(poly.is_valid and poly.area > 0.08)
        require(poly.exterior.equals_exact(Polygon(expected[layer]).exterior, EPS))
        require(parcel.buffer(EPS).covers(poly))
        read[layer] = poly
    require(set(read) == set(expected))
    require(parcel.symmetric_difference(read["SITE"]).area < EPS)
    rooms = {k: read["SPACE_" + k.upper()] for k in ROLES}
    doors = {k: read["OPENING_" + k.upper()] for k in option["doors"]}
    parts = [*rooms.values(), *doors.values()]
    require(abs(sum(p.area for p in parts) - unary_union(parts).area) < EPS)
    require(
        all(
            parcel.buffer(-0.2 + EPS, join_style="mitre").covers(r)
            for r in rooms.values()
        )
    )
    require(sum(p.area for p in rooms.values()) > 0.8 * parcel.area)
    # Both sloping edges must actually be used by the flanking rooms.
    ring = site["ring"]
    for role, a, b in [("bedroom_a", 4, 5), ("bedroom_b", 2, 3)]:
        edge = LineString([ring[a], ring[b]])
        require(rooms[role].boundary.intersection(edge.buffer(0.201)).length > 0.5)
    for key, door in doors.items():
        neighbors = (
            [rooms["living"], parcel]
            if key == "entry"
            else [rooms[key], rooms["circulation"]]
        )
        for room in neighbors:
            require(room.boundary.intersection(door.buffer(EPS)).length >= 0.999)
    require(abs(doors["entry"].centroid.x - entry) < EPS)
    # The walking surface must remain connected for a 60 cm wide probe.
    walkable = unary_union([p.buffer(EPS, join_style="mitre") for p in parts]).buffer(
        -0.3
    )
    require(
        walkable.geom_type == "Polygon"
        and all(walkable.intersects(p) for p in rooms.values())
    )
    return {k: round(p.area, 2) for k, p in rooms.items()}
