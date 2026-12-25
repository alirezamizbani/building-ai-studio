"""Promote independently read parcel vertices, not an inscribed rectangle."""
from decimal import ROUND_CEILING, Decimal

from shapely.geometry import LineString, Polygon


def polygon_binding(binding, witness):
    raw = [(Decimal(x), Decimal(y)) for x, y in witness["parcel_vertices_raw"]]
    origin = min(x for x, _ in raw), min(y for _, y in raw)
    scale = Decimal(binding["scale_to_m"])
    ring = [((x-origin[0])*scale, (y-origin[1])*scale) for x, y in raw]
    parcel = Polygon(ring)
    q = Decimal("0.1")
    dims = [max(p[i] for p in ring).quantize(q, rounding=ROUND_CEILING) for i in (0, 1)]
    if not parcel.is_valid or not all(4 <= d <= 30 for d in dims):
        return None
    # Slightly sloping south boundaries need a grid-aligned entrance on the
    # building face, not a fictional horizontal parcel edge.
    entry = None
    for step in range(min(21, int(dims[1]/q))):
        y = q*step
        cut = parcel.intersection(LineString([(0, float(y)), (float(dims[0]), float(y))]))
        segments = list(cut.geoms) if hasattr(cut, "geoms") else [cut]
        segment = max(segments, key=lambda g: g.length)
        if segment.length >= max(4, float(dims[0])/2):
            entry = Decimal(str(segment.centroid.x)).quantize(q), y
            break
    if entry is None:
        return None
    result = {**binding, "origin_raw": list(map(str, origin)),
              "width_m": str(dims[0]), "length_m": str(dims[1]),
              "parcel_vertices_m": [[str(x), str(y)] for x, y in ring]}
    evidence = {**witness, "origin_raw": result["origin_raw"],
                "width_m": result["width_m"], "length_m": result["length_m"],
                "scope": "POLYGON_DOMAIN"}
    return result, evidence, tuple(map(str, entry))
