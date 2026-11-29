"""Identify explicit rectangle hypotheses, not inferred boundaries or bounding boxes."""

from collections import defaultdict
from decimal import Decimal, DecimalException


def rectangle(vertices, scale, layer, kind, index):
    try:
        points = [(Decimal(str(x)), Decimal(str(y))) for x, y in vertices]
        if len(points) != 4 or len(set(points)) != 4:
            return None
        if any(not v.is_finite() or abs(v) > 10**9 for p in points for v in p):
            return None
        xs, ys = {p[0] for p in points}, {p[1] for p in points}
        if len(xs) != 2 or len(ys) != 2:
            return None
        if any((a[0] == b[0]) == (a[1] == b[1])
               for a, b in zip(points, points[1:] + points[:1], strict=True)):
            return None
        width, length = (max(xs) - min(xs)) * scale, (max(ys) - min(ys)) * scale
        if not all(4 <= v <= 20 and v % Decimal("0.1") == 0 for v in (width, length)):
            return None
        return {"width_m": str(width), "length_m": str(length), "status": "NEEDS_CONFIRMATION",
                "origin_raw": [str(min(xs)), str(min(ys))], "scale_to_m": str(scale),
                "layer": layer, "orientation": "NORTH_POSITIVE_Y",
                "preview_kind": kind, "preview_indices": index}
    except (DecimalException, ValueError, TypeError):
        return None


def site_candidates(analysis):
    scale = {4: Decimal("0.001"), 5: Decimal("0.01"), 6: Decimal(1)}.get(
        analysis["drawing_units"]["insunits_code"])
    if scale is None:
        return []
    result = []
    for i, p in enumerate(analysis["polylines"]):
        if p["status"] == "VALID_CLOSED" and p["previewable"]:
            candidate = rectangle(p["vertices"], scale, p["layer"], "polyline", [i])
            if candidate:
                result.append(candidate)
        if len(result) >= 32:
            return result
    layers = defaultdict(list)
    for i, line in enumerate(analysis["lines"]):
        layers[line["layer"]].append((i, line))
    for layer, records in layers.items():
        if len(records) != 4 or any(p[2] != 0 for _, line in records for p in (line["start"], line["end"])):
            continue
        edges = [(tuple(line["start"][:2]), tuple(line["end"][:2])) for _, line in records]
        chain = [edges[0][0], edges[0][1]]
        remaining = edges[1:]
        while remaining:
            match = next((edge for edge in remaining if chain[-1] in edge), None)
            if match is None:
                break
            remaining.remove(match)
            chain.append(match[1] if chain[-1] == match[0] else match[0])
        if not remaining and len(chain) == 5 and chain[0] == chain[-1]:
            candidate = rectangle(chain[:-1], scale, layer, "line", [i for i, _ in records])
            if candidate:
                result.append(candidate)
        if len(result) >= 32:
            break
    return result
