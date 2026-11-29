"""Bounded 2D display geometry; independent of the engineering verifier."""

from collections import Counter
from itertools import islice
from math import isfinite

from ezdxf.lldxf.const import DXFError
from ezdxf.path import make_path

from .extract_evidence import _read_document

MAX_ENTITIES = 2000
MAX_POINTS = 12000


def supplementary_preview(data):
    doc, _ = _read_document(data)
    paths, omitted = [], Counter()
    visited, points = 0, 0

    def visit(entity, depth=0, inherited=None):
        nonlocal visited, points
        if visited >= MAX_ENTITIES or points >= MAX_POINTS:
            omitted["budget"] += 1
            return
        visited += 1
        kind = entity.dxftype()
        layer = entity.dxf.layer
        if layer == "0" and inherited:
            layer = inherited
        try:
            if kind == "INSERT":
                if depth >= 5:
                    omitted["block_depth"] += 1
                    return
                if entity.mcount > 1:
                    omitted["array_insert"] += 1
                    return
                for child in entity.virtual_entities():
                    if visited >= MAX_ENTITIES or points >= MAX_POINTS:
                        omitted["budget"] += 1
                        break
                    visit(child, depth + 1, layer)
                return
            if depth == 0 and kind == "LINE":
                return
            if (depth == 0 and kind == "LWPOLYLINE" and not entity.has_arc
                    and entity.dxf.elevation == 0
                    and tuple(entity.dxf.extrusion) == (0, 0, 1)):
                return
            if kind not in {"LINE", "LWPOLYLINE", "POLYLINE", "ARC", "CIRCLE", "ELLIPSE"}:
                omitted[kind] += 1
                return
            if ((kind == "LWPOLYLINE" and len(entity) > 512)
                    or (kind == "POLYLINE" and len(entity.vertices) > 512)):
                omitted["vertex_budget"] += 1
                return
            path = make_path(entity)
            control = list(path.control_vertices())
            if not control or len(control) > 2048:
                omitted["path_budget"] += 1
                return
            extent = max(max(p.x for p in control) - min(p.x for p in control),
                         max(p.y for p in control) - min(p.y for p in control))
            if not isfinite(extent) or extent > 1e9:
                omitted["numeric_range"] += 1
                return
            vertices = list(islice(path.flattening(max(extent / 400, 1e-8), segments=4), 513))
            if len(vertices) > 512 or points + len(vertices) > MAX_POINTS:
                omitted["point_budget"] += 1
                return
            if len(vertices) < 2 or any(
                not all(isfinite(v) and abs(v) <= 1e9 for v in (p.x, p.y, p.z))
                or abs(p.z) > 1e-6 for p in vertices
            ):
                omitted["nonplanar_or_invalid"] += 1
                return
            paths.append({"layer": layer, "points": [[p.x, p.y] for p in vertices], "kind": kind})
            points += len(vertices)
        except (DXFError, ValueError, TypeError, AttributeError, OverflowError, IndexError, ZeroDivisionError):
            omitted[kind] += 1

    for entity in doc.modelspace():
        if visited >= MAX_ENTITIES or points >= MAX_POINTS:
            omitted["budget"] += 1
            break
        visit(entity)
    return {"paths": paths, "omitted": dict(omitted), "point_count": points}
