"""Inspect LINE and LWPOLYLINE geometry in a text DXF drawing's modelspace."""

from collections import Counter
from fractions import Fraction
from io import StringIO
from itertools import pairwise
from math import dist, fsum, isfinite
from typing import Any

import ezdxf
from ezdxf.lldxf.const import DXFError
from ezdxf.lldxf.loader import load_dxf_structure
from ezdxf.lldxf.tagger import ascii_tags_loader
from ezdxf.math import Vec3

__all__ = ["inspect_dxf_bytes"]


def _coordinates(vector: Vec3) -> tuple[float, float, float]:
    coordinates = vector.x, vector.y, vector.z
    if not all(map(isfinite, coordinates)):
        raise ValueError("LINE coordinates must be finite")
    return coordinates


_MAX_RING_VERTICES = 256
_MAX_INTERSECTION_CHECKS = 200_000


def _bounds(points):
    axes = tuple(zip(*points, strict=True))
    return {"min": [min(axis) for axis in axes], "max": [max(axis) for axis in axes]}


def _orientation(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _segments_intersect(a, b, c, d):
    if any(
        max(min(a[i], b[i]), min(c[i], d[i])) > min(max(a[i], b[i]), max(c[i], d[i]))
        for i in (0, 1)
    ):
        return False
    return _orientation(a, b, c) * _orientation(a, b, d) <= 0 and (
        _orientation(c, d, a) * _orientation(c, d, b) <= 0
    )


def _closed_area(vertices):
    points = [(Fraction(x), Fraction(y)) for x, y in vertices]
    edges = list(pairwise([*points, points[0]]))
    for index, (a, b) in enumerate(edges):
        c = edges[(index + 1) % len(edges)][1]
        if _orientation(a, b, c) == 0 and sum(
            (a[i] - b[i]) * (c[i] - b[i]) for i in (0, 1)
        ) > 0:
            return None, "self_intersection"
        for other in range(index + 2, len(edges)):
            if index == 0 and other == len(edges) - 1:
                continue
            if _segments_intersect(a, b, *edges[other]):
                return None, "self_intersection"
    twice_area = sum(a[0] * b[1] - a[1] * b[0] for a, b in edges)
    if not twice_area:
        return None, "zero_area"
    try:
        area = float(abs(twice_area) / 2)
    except OverflowError:
        return None, "numeric_range"
    return (area, None) if area else (None, "numeric_range")


def _inspect_polyline(entity, source_handles, remaining_checks):
    points = [tuple(map(float, point)) for point in entity.get_points("xyb")]
    elevation = entity.dxf.elevation
    extrusion = tuple(entity.dxf.extrusion)
    if not all(isfinite(value) for point in points for value in point) or not all(
        map(isfinite, (elevation, *extrusion))
    ):
        raise ValueError("LWPOLYLINE coordinates and attributes must be finite")

    vertices = [[x, y] for x, y, _ in points]
    closed = entity.closed
    handle = entity.dxf.handle
    planar = elevation == 0 and extrusion == (0, 0, 1)
    curved = any(bulge != 0 for _, _, bulge in (points if closed else points[:-1]))
    result = {
        "layer": entity.dxf.layer,
        "handle": handle if handle and handle.upper() in source_handles else None,
        "vertex_count": len(vertices),
        "vertices": vertices,
        "closed": closed,
        "previewable": planar and not curved,
        "bounding_box": _bounds(vertices) if vertices and planar and not curved else None,
        "segment_lengths": None,
        "length": None,
        "perimeter": None,
        "area": None,
        "status": "UNSUPPORTED",
        "reason": None,
    }
    if not planar:
        result["reason"] = "nonstandard_plane"
    elif curved:
        result["reason"] = "arc_bulge"
    elif len(vertices) < (3 if closed else 2):
        result.update(status="INVALID", reason="too_few_vertices")
    else:
        segments = list(pairwise([*vertices, vertices[0]] if closed else vertices))
        lengths = [dist(a, b) for a, b in segments]
        try:
            total = fsum(lengths)
        except OverflowError:
            total = float("inf")
        if not isfinite(total):
            result["reason"] = "numeric_range"
        else:
            result.update(segment_lengths=lengths, length=total)
            if not all(lengths):
                result.update(status="INVALID", reason="zero_length_segment")
            elif not closed:
                result.update(status="VALID_OPEN")
            elif len(vertices) > _MAX_RING_VERTICES or len(vertices) ** 2 > remaining_checks:
                result["reason"] = "intersection_check_limit"
            else:
                remaining_checks -= len(vertices) ** 2
                area, reason = _closed_area(vertices)
                if reason:
                    status = "UNSUPPORTED" if reason == "numeric_range" else "INVALID"
                    result.update(status=status, reason=reason)
                else:
                    result.update(status="VALID_CLOSED", area=area, perimeter=total)
    return result, remaining_checks


def inspect_dxf_bytes(data: bytes) -> dict[str, Any]:
    """Read supported geometry without repairing the DXF or converting drawing units."""
    if not isinstance(data, bytes):
        raise TypeError("DXF input must be bytes")
    try:
        text = data.decode("utf-8-sig")
        if "\x00" in text:
            raise ValueError("Binary or NUL-containing DXF is unsupported")
        closing_tags = [line.strip() for line in text.rstrip().rsplit("\n", 2)[-2:]]
        if closing_tags != ["0", "EOF"]:
            raise ValueError("Missing final DXF EOF tag")
        sections = load_dxf_structure(ascii_tags_loader(StringIO(text, newline=None)))
        # ezdxf may assign an internal handle to a record that had no source handle.
        source_handles = {
            tag.value.upper()
            for group in sections.get("ENTITIES", [])
            if group.dxftype() in {"LINE", "LWPOLYLINE"}
            for tag in group
            if tag.code == 5
        }
        drawing = ezdxf.read(StringIO(text, newline=None))
    except (DXFError, ValueError, OverflowError, IndexError) as error:
        raise ValueError(f"Invalid or unsupported text DXF: {error}") from error

    modelspace = drawing.modelspace()
    layers: Counter[str] = Counter()
    unsupported: Counter[str] = Counter()
    lines = []
    polylines = []
    remaining_checks = _MAX_INTERSECTION_CHECKS
    bounding_box = None
    for entity in modelspace:
        if entity.dxftype() == "LWPOLYLINE":
            polyline, remaining_checks = _inspect_polyline(entity, source_handles, remaining_checks)
            polylines.append(polyline)
            continue
        if entity.dxftype() != "LINE":
            unsupported[entity.dxftype()] += 1
            continue
        if not entity.dxf.hasattr("start") or not entity.dxf.hasattr("end"):
            raise ValueError("LINE requires start and end coordinates")
        start = _coordinates(entity.dxf.start)
        end = _coordinates(entity.dxf.end)
        length = dist(start, end)
        if not isfinite(length):
            raise ValueError("LINE length must be finite")
        layer = entity.dxf.layer
        handle = entity.dxf.handle
        layers[layer] += 1
        lines.append({
            "handle": handle if handle and handle.upper() in source_handles else None,
            "layer": layer,
            "start": list(start),
            "end": list(end),
            "length": length,
        })
        minimum = [min(a, b) for a, b in zip(start, end, strict=True)]
        maximum = [max(a, b) for a, b in zip(start, end, strict=True)]
        if bounding_box is not None:
            minimum = [
                min(a, b) for a, b in zip(bounding_box["min"], minimum, strict=True)
            ]
            maximum = [
                max(a, b) for a, b in zip(bounding_box["max"], maximum, strict=True)
            ]
        bounding_box = {"min": minimum, "max": maximum}

    try:
        total_length = fsum(line["length"] for line in lines)
    except OverflowError as error:
        raise ValueError("Total LINE length exceeds float range") from error

    preview_bounds = [
        polyline["bounding_box"] for polyline in polylines
        if polyline["bounding_box"] and polyline["vertex_count"] >= 2
    ]
    if bounding_box:
        preview_bounds.append({key: point[:2] for key, point in bounding_box.items()})
    preview_points = [point for bounds in preview_bounds for point in bounds.values()]
    closed_count = sum(polyline["closed"] for polyline in polylines)
    units = drawing.header.get("$INSUNITS", 0)
    if not 0 <= units <= 24:
        raise ValueError("Unsupported DXF drawing unit code")
    return {
        "modelspace_entity_count": len(modelspace),
        "line_count": len(lines),
        "polylines": polylines,
        "polyline_counts": {"closed": closed_count, "open": len(polylines) - closed_count},
        "preview_bounding_box": _bounds(preview_points) if preview_points else None,
        "lines_by_layer": dict(sorted(layers.items())),
        "lines": lines,
        "total_line_length": total_length,
        "bounding_box": bounding_box,
        "unsupported_entity_counts": dict(sorted(unsupported.items())),
        "drawing_units": {
            "status": "DECLARED" if units else "UNKNOWN",
            "insunits_code": units or None,
            "length_basis": "RAW_DRAWING_UNITS",
        },
        "numeric_precision": "binary64_float",
    }
