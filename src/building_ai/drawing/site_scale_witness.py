"""Independent raw ASCII DXF witness for the one-rectangle site profile.

No normalized analysis coordinates or inferred units are used to measure the source.
"""
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from itertools import pairwise

UNIT_SCALES = {
    1: Decimal("0.0254"), 2: Decimal("0.3048"),
    4: Decimal("0.001"), 5: Decimal("0.01"), 6: Decimal(1),
}


def inspect_scale_witness(data, candidate, *, unit_override=None, interior=False, measurement_only=False):
    digest = sha256(data).hexdigest()
    result = {"source_sha256": digest, "method": "raw_ascii_group_tags_v1",
              "status": "BLOCKED"}
    if candidate is None and not measurement_only:
        return {**result, "reason": "No eligible normalized site proposal"}
    try:
        lines = data.decode("utf-8-sig").splitlines()
        if len(lines) % 2:
            raise ValueError("Unpaired group tags")
        tags = [(int(lines[n].strip()), lines[n + 1].strip()) for n in range(0, len(lines), 2)]
        section, active = None, None
        units, records, line_records = [], [], []
        kind = None
        for n, (code, value) in enumerate(tags):
            if code == 0:
                if active is not None:
                    (records if kind == "LWPOLYLINE" else line_records).append(active)
                    active = None
                if value == "SECTION" and n + 1 < len(tags) and tags[n + 1][0] == 2:
                    section = tags[n + 1][1]
                elif value == "ENDSEC":
                    section = None
                elif section == "ENTITIES" and value in {"LWPOLYLINE", "LINE"}:
                    kind = value
                    active = []
            elif active is not None:
                active.append((code, value))
            elif (section == "HEADER" and code == 9 and value == "$INSUNITS"
                    and n + 1 < len(tags) and tags[n + 1][0] == 70):
                units.append(int(tags[n + 1][1]))
        if len(units) > 1 or (unit_override is None and (len(units) != 1 or units[0] not in UNIT_SCALES)):
            raise ValueError("Source units are not unambiguous")
        declared = units[0] if units else None
        effective = unit_override if unit_override is not None else declared
        if effective not in UNIT_SCALES:
            raise ValueError("Unsupported effective drawing unit")

        def one(record, code, default):
            values = [v for k, v in record if k == code]
            if len(values) > 1:
                raise ValueError("Duplicate boundary property")
            return values[0] if values else default

        def modelspace(record):
            return int(one(record, 67, "0")) == 0 and one(record, 410, "Model").lower() == "model"

        records = [record for record in records if modelspace(record)]
        line_records = [record for record in line_records if modelspace(record)]
        if len(records) == 1:
            poly = records[0]
            count = int(one(poly, 90, "0"))
            if (int(one(poly, 70, "0")) & 1 == 0 or (not 3 <= count <= 128 if interior else count != 4)
                    or Decimal(one(poly, 38, "0")) != 0
                    or tuple(Decimal(one(poly, k, v)) for k, v in ((210, "0"), (220, "0"), (230, "1"))) != (0, 0, 1)
                    or any(Decimal(v) != 0 for k, v in poly if k in (40, 41, 42, 43))):
                raise ValueError("Source boundary outside straight planar modelspace rectangle profile")
            xy = [(k, Decimal(v)) for k, v in poly if k in (10, 20)]
            if [k for k, _ in xy] != [10, 20] * count or not all(v.is_finite() for _, v in xy):
                raise ValueError("Invalid raw boundary vertices")
            points = [(xy[n][1], xy[n + 1][1]) for n in range(0, 2 * count, 2)]
            layer = one(poly, 8, "0")
        elif not records and (3 <= len(line_records) <= 128 if interior else len(line_records) == 4):
            edges = []
            layers = set()
            for line in line_records:
                if (Decimal(one(line, 30, "0")) != 0 or Decimal(one(line, 31, "0")) != 0
                        or Decimal(one(line, 39, "0")) != 0
                        or tuple(Decimal(one(line, k, v)) for k, v in ((210, "0"), (220, "0"), (230, "1"))) != (0, 0, 1)):
                    raise ValueError("Source lines are not planar")
                a = tuple(Decimal(one(line, k, "NaN")) for k in (10, 20))
                b = tuple(Decimal(one(line, k, "NaN")) for k in (11, 21))
                if not all(v.is_finite() for v in (*a, *b)):
                    raise ValueError("Invalid raw line vertices")
                edges.append((a, b))
                layers.add(one(line, 8, "0"))
            if len(layers) != 1:
                raise ValueError("Boundary lines have different layers")
            layer = layers.pop()
            corners = {point for edge in edges for point in edge}
            if interior:
                # Independent raw-tag walk: consume every edge exactly once.
                # A branch, isolated cycle, duplicate or gap cannot pass.
                first, current = edges[0]
                pending = edges[1:]
                points = [first]
                while current != first:
                    if current in points:
                        raise ValueError("Boundary line cycle revisits a vertex")
                    points.append(current)
                    onward = [(i, b if a == current else a)
                              for i, (a, b) in enumerate(pending) if current in (a, b)]
                    if len(onward) != 1:
                        raise ValueError("Boundary lines do not form one exact closed cycle")
                    i, current = onward[0]
                    pending.pop(i)
                if pending or len(points) != len(edges) or len(corners) != len(points):
                    raise ValueError("Boundary lines do not form one exact closed cycle")
            else:
                if len(corners) != 4:
                    raise ValueError("Boundary lines do not form four corners")
                x0, x1 = min(p[0] for p in corners), max(p[0] for p in corners)
                y0, y1 = min(p[1] for p in corners), max(p[1] for p in corners)
                points = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                if {frozenset(edge) for edge in edges} != {frozenset(edge) for edge in pairwise(points + points[:1])}:
                    raise ValueError("Boundary lines do not form a closed rectangle")
        else:
            raise ValueError("Source boundary is not unambiguous")
        if measurement_only:
            # Unit calibration is independent of the planner's size, grid,
            # rectangular envelope and entrance restrictions. Re-read the
            # exact source boundary; never round its coordinates to a grid.
            scale = UNIT_SCALES[effective]
            origin = min(x for x, _ in points), min(y for _, y in points)
            width, length = ((max(p[i] for p in points)-origin[i])*scale for i in (0, 1))
            if min(width, length) <= 0:
                raise ValueError("Degenerate source boundary")
            if interior:
                from shapely.geometry import Polygon

                parcel = Polygon([(float((x-origin[0])*scale), float((y-origin[1])*scale)) for x, y in points])
                if not parcel.is_valid or parcel.area <= 0:
                    raise ValueError("Invalid closed source parcel")
                area = str(parcel.area)
            else:
                if (len({x for x, _ in points}) != 2 or len({y for _, y in points}) != 2
                        or len(set(points)) != 4 or any((a[0] == b[0]) == (a[1] == b[1])
                        for a, b in pairwise(points + points[:1]))):
                    raise ValueError("Source rectangle geometry invalid")
                area = str(width*length)
            return {**result, "status": "PASS", "scope": "PARCEL_MEASUREMENT_ONLY",
                    "parcel_vertices_raw": [list(map(str, point)) for point in points],
                    "parcel_area_m2": area, "insunits": effective, "declared_insunits": declared,
                    "unit_basis": "USER_CONFIRMED" if unit_override is not None else "DECLARED",
                    "origin_raw": list(map(str, origin)), "scale_to_m": str(scale),
                    "width_m": str(width), "length_m": str(length), "layer": layer}
        if interior:
            from shapely.geometry import Polygon, box

            scale = UNIT_SCALES[effective]
            origin = tuple(Decimal(v) for v in candidate["origin_raw"])
            width, length = (Decimal(candidate[k]) for k in ("width_m", "length_m"))
            if (scale != Decimal(candidate["scale_to_m"]) or candidate["layer"] != layer
                    or min(width, length) <= 0):
                raise ValueError("Invalid envelope scale or dimensions")
            # Independently re-read raw coordinates, relative to the proposed
            # envelope origin to avoid large CAD-coordinate cancellation.
            parcel = Polygon([(float((x-origin[0])*scale), float((y-origin[1])*scale)) for x, y in points])
            envelope = box(0, 0, float(width), float(length))
            if not parcel.is_valid or not parcel.covers(envelope):
                raise ValueError("Proposed envelope is not wholly inside the original parcel")
            return {**result, "status": "PASS", "method": "raw_ascii_polygon_containment_v1",
                    "scope": "INTERIOR_RECTANGLE_ONLY", "parcel_vertices_raw": [list(map(str, point)) for point in points],
                    "parcel_area_m2": str(parcel.area), "insunits": effective, "declared_insunits": declared,
                    "unit_basis": "USER_CONFIRMED" if unit_override is not None else "DECLARED",
                    "origin_raw": list(map(str, origin)), "scale_to_m": str(scale),
                    "width_m": str(width), "length_m": str(length), "layer": layer}
        xs, ys = {x for x, _ in points}, {y for _, y in points}
        if len(xs) != 2 or len(ys) != 2 or len(set(points)) != 4:
            raise ValueError("Source rectangle geometry invalid")
        if any((a[0] == b[0]) == (a[1] == b[1]) for a, b in pairwise(points + points[:1])):
            raise ValueError("Source edges are not axis aligned")
        scale = UNIT_SCALES[effective]
        origin = min(xs), min(ys)
        width, length = (max(xs) - origin[0]) * scale, (max(ys) - origin[1]) * scale
        report = {**result, "insunits": effective, "declared_insunits": declared,
                  "unit_basis": "USER_CONFIRMED" if unit_override is not None else "DECLARED", "origin_raw": list(map(str, origin)),
                  "scale_to_m": str(scale), "width_m": str(width), "length_m": str(length),
                  "layer": layer}
        if (scale != Decimal(candidate["scale_to_m"])
                or origin != tuple(Decimal(v) for v in candidate["origin_raw"])
                or width != Decimal(candidate["width_m"])
                or length != Decimal(candidate["length_m"])
                or report["layer"] != candidate["layer"]):
            return {**report, "status": "FAIL", "reason": "Normalized proposal differs from original source units or coordinates"}
        return {**report, "status": "PASS"}
    except (ValueError, InvalidOperation, OverflowError, KeyError, TypeError, ImportError) as error:
        return {**result, "reason": str(error)}

