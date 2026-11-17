"""Strict, bounded rectangular plot extraction; no repair or unit inference."""

from decimal import Decimal, InvalidOperation, localcontext
from hashlib import sha256

from .extract_evidence import _read_document

_UNITS = {4: "mm", 5: "cm", 6: "m"}
_SCALES = {"mm": Decimal("0.001"), "cm": Decimal("0.01"), "m": Decimal(1)}


def _number(text):
    try:
        value = Decimal(text)
        if (not value.is_finite() or abs(value) > Decimal("1e9")
                or len(value.as_tuple().digits) > 15
                or Decimal(str(float(value))) != value):
            raise ValueError("Coordinate exceeds safe precision or numeric range")
        return value
    except (InvalidOperation, OverflowError) as error:
        raise ValueError("Invalid numeric coordinate") from error


def _entity_tags(data):
    # Coordinates are retained from lexical tags, before ezdxf's binary64 parsing.
    try:
        lines = data.decode("utf-8-sig").splitlines()
        if len(lines) % 2:
            raise ValueError("Incomplete DXF tag")
        tags = [(int(lines[i].strip()), lines[i + 1].strip())
                for i in range(0, len(lines), 2)]
    except (UnicodeError, ValueError) as error:
        raise ValueError("Expected UTF-8 text DXF tags") from error
    inside = False
    groups = []
    current = None
    for index, (code, value) in enumerate(tags):
        if code == 0 and value == "SECTION":
            inside = index + 1 < len(tags) and tags[index + 1] == (2, "ENTITIES")
        elif code == 0 and value == "ENDSEC":
            inside = False
        elif inside and code == 0:
            current = [(code, value)]
            groups.append(current)
        elif inside and current is not None:
            current.append((code, value))
    return groups


def inspect_rectangular_plot(data: bytes, filename: str = "site.dxf",
                             unit_override: str | None = None) -> dict:
    """Return source evidence and a translation/scale into local metres.

    Only a single closed modelspace four-vertex LWPOLYLINE is supported.
    Unit confirmation and downstream Brief/grid/resource limits belong to callers.
    """
    if not isinstance(data, bytes) or not data or len(data) > 2_000_000:
        raise ValueError("DXF must be nonempty bytes, at most 2000000 bytes")
    if not isinstance(filename, str) or not filename:
        raise ValueError("A source filename is required")
    document, _ = _read_document(data, handle_types={"LWPOLYLINE"})
    entities = list(document.modelspace())
    if len(entities) > 10_000:
        raise ValueError("Modelspace entity limit exceeded")
    if any(entity.dxftype() == "POLYLINE" for entity in entities):
        raise ValueError("POLYLINE is unsupported; use a closed LWPOLYLINE")
    candidates = [e for e in entities if e.dxftype() == "LWPOLYLINE" and e.closed]
    if len(candidates) != 1:
        raise ValueError("Expected exactly one closed modelspace LWPOLYLINE plot")
    entity = candidates[0]
    groups = _entity_tags(data)
    raw_candidates = [g for g in groups if g[0][1] == "LWPOLYLINE"
                      and not any(c == 67 and v != "0" for c, v in g)
                      and any(c == 70 and int(v) & 1 for c, v in g)]
    if len(raw_candidates) != 1:
        raise ValueError("Ambiguous raw source entity")
    tags = raw_candidates[0]
    values = {}
    for code, value in tags:
        values.setdefault(code, []).append(value)
    for code in (5, 8, 67, 70, 90):
        if len(values.get(code, [])) > 1:
            raise ValueError("Duplicate source entity attributes")
    if int(values.get(70, ["0"])[0]) not in (1, 129):
        raise ValueError("Unsupported LWPOLYLINE flags")
    for code, default in ((38, "0"), (39, "0"), (43, "0"), (210, "0"),
                          (220, "0"), (230, "1")):
        actual = values.get(code, [default])
        if len(actual) != 1 or _number(actual[0]) != Decimal(default):
            raise ValueError("Unsupported elevation, thickness, width or extrusion")
    if any(_number(v) != 0 for c in (40, 41, 42, 30) for v in values.get(c, [])):
        raise ValueError("Bulges, widths and nonzero Z are unsupported")
    xs, ys = values.get(10, []), values.get(20, [])
    if len(xs) != 4 or len(ys) != 4 or len(entity) != 4:
        raise ValueError("Rectangle requires exactly four distinct vertices")
    coordinate_codes = [c for c, _ in tags if c in (10, 20)]
    if coordinate_codes != [10, 20] * 4:
        raise ValueError("Malformed vertex coordinate ordering")
    raw = list(zip(xs, ys, strict=True))
    points = [(_number(x), _number(y)) for x, y in raw]
    xmin, ymin = min(x for x, _ in points), min(y for _, y in points)
    xmax, ymax = max(x for x, _ in points), max(y for _, y in points)
    if xmin == xmax or ymin == ymax or set(points) != {
        (xmin, ymin), (xmax, ymin), (xmax, ymax), (xmin, ymax)
    }:
        raise ValueError("Plot must be a nondegenerate axis-aligned rectangle")
    for a, b in zip(points, points[1:] + points[:1], strict=True):
        if (a[0] == b[0]) == (a[1] == b[1]):
            raise ValueError("Rectangle edges must be straight, axis-aligned and nonzero")
    insunits = document.header.get("$INSUNITS", 0)
    unit = _UNITS.get(insunits)
    if insunits not in (0, 4, 5, 6):
        raise ValueError("Unsupported INSUNITS; supported codes are 0, 4, 5, 6")
    if unit_override is not None:
        if unit_override not in _SCALES:
            raise ValueError("Unit override must be mm, cm or m")
        if insunits != 0:
            raise ValueError("Unit override is permitted only for unknown INSUNITS 0")
        unit = unit_override
    result = {
        "policy_version": "rectangular-plot-01.1",
        "source": {"filename": filename, "sha256": sha256(data).hexdigest(),
                   "size_bytes": len(data), "insunits": insunits,
                   "entity_type": "LWPOLYLINE", "handle": values.get(5, [None])[0],
                   "layer": entity.dxf.layer},
        "raw_vertices": [list(p) for p in raw], "unit": unit,
        "origin_raw": [str(xmin), str(ymin)], "scale_to_m": None,
        "local_vertices": [], "width_m": None, "length_m": None,
        "status": "NEEDS_INPUT" if unit is None else "READY_FOR_CONFIRMATION",
        "ignored_entities": len(entities) - 1,
    }
    if unit is not None:
        scale = _SCALES[unit]
        with localcontext() as context:
            context.prec = 80
            result.update(scale_to_m=str(scale), width_m=str((xmax - xmin) * scale),
                          length_m=str((ymax - ymin) * scale),
                          local_vertices=[[str((x - xmin) * scale), str((y - ymin) * scale)]
                                          for x, y in points])
    return result
