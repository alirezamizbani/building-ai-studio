"""Re-read CAD entities and independently compare their geometry and area to the model."""

from pathlib import Path

from .plan_check import TOL, shape

APPID = "BUILDING_AI_PLAN"  # Independent CAD readback protocol identifier.


def verify_dxf(plan, source: Path):
    import ezdxf
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    errors = []
    doc = ezdxf.readfile(source)
    audit = doc.audit()
    if audit.errors or audit.fixes:
        errors.append("DXF audit reported errors or repairs")
    if doc.units != 6:
        errors.append("DXF units are not metres")
    layers = {name: {} for name in ("ROOMS", "OPENINGS", "SITE", "WALLS")}
    allowed = {("LWPOLYLINE", layer) for layer in layers} | {("HATCH", "WALLS"), ("TEXT", "LABELS"),
        ("LINE", "DIMENSIONS"), ("TEXT", "DIMENSIONS"),
        ("LINE", "DOOR_SYMBOLS"), ("ARC", "DOOR_SYMBOLS")}
    for entity in doc.modelspace():
        if (entity.dxftype(), entity.dxf.layer) not in allowed:
            errors.append(f"Unexpected CAD entity {entity.dxftype()} on {entity.dxf.layer}")
    for entity in doc.modelspace().query("LWPOLYLINE"):
        layer = entity.dxf.layer
        if layer not in layers:
            continue
        expected_z = 0 if layer == "SITE" else float(plan.floor.elevation_m)
        if abs(entity.dxf.elevation - expected_z) > TOL:
            errors.append(f"DXF elevation mismatch on {layer}")
        if not entity.closed:
            errors.append(f"Unclosed polyline on {layer}")
        try:
            identifier = entity.get_xdata(APPID)[0].value
        except ezdxf.DXFValueError:
            errors.append(f"Missing stable ID on {layer}")
            continue
        if identifier in layers[layer]:
            errors.append(f"Duplicate exported ID on {layer}")
        if any(
            abs(value) > TOL for point in entity.get_points() for value in point[2:]
        ):
            errors.append(f"Unsupported DXF arc/bulge or vertex width on {layer}")
        if abs(entity.dxf.const_width) > TOL or tuple(entity.dxf.extrusion) != (
            0,
            0,
            1,
        ):
            errors.append(f"Unsupported DXF polyline width/extrusion on {layer}")
        layers[layer][identifier] = Polygon([(p[0], p[1]) for p in entity.get_points()])
    expected_rooms = {
        s.element.element_id: shape(s.boundary) for s in plan.floor.spaces
    }
    expected_doors = {
        a.opening.element.element_id: shape(a.opening) for a in plan.floor.accesses
    }
    measured = []
    for layer, expected in (
        ("ROOMS", expected_rooms),
        ("OPENINGS", expected_doors),
        ("SITE", {plan.site_boundary.element.element_id: shape(plan.site_boundary)}),
    ):
        if set(layers[layer]) != set(expected):
            errors.append(f"DXF {layer} identities or count differ from model")
        for identifier, p in expected.items():
            actual = layers[layer].get(identifier)
            if actual is None:
                continue
            if (
                not actual.is_valid
                or actual.symmetric_difference(p).area > TOL
                or abs(actual.area - p.area) > TOL
            ):
                errors.append(f"DXF geometry mismatch on {layer}: {identifier}")
            if layer == "ROOMS":
                measured.append(
                    {
                        "element_id": identifier,
                        "dxf_area_m2": actual.area,
                        "model_area_m2": p.area,
                    }
                )
    groups = {}
    for key, p in layers["WALLS"].items():
        fields = key.split(":")
        if len(fields) not in (2, 3) or (len(fields) == 2 and fields[1] != "outer") or (len(fields) == 3 and fields[1] != "hole"):
            errors.append("Malformed wall boundary identifier")
            continue
        # Invalid identity is a defect, but retain measurable geometry to
        # independently detect obstruction or unexpected wall material.
        if not fields[0].isdigit() or (len(fields) == 3 and not fields[2].isdigit()):
            errors.append("Malformed wall boundary identifier")
        component, kind, *_ = fields
        groups.setdefault(component, {"holes": []})
        if kind == "outer":
            groups[component]["outer"] = list(p.exterior.coords)
        else:
            groups[component]["holes"].append(list(p.exterior.coords))
    walls = unary_union(
        [Polygon(g["outer"], g["holes"]) for g in groups.values() if "outer" in g]
    )
    expected_wall = unary_union([shape(w) for w in plan.floor.walls]).difference(
        unary_union(list(expected_doors.values()))
    )
    fills, fill_ids = [], set()
    for hatch in doc.modelspace().query("HATCH"):
        if hatch.dxf.layer != "WALLS":
            continue
        try:
            identifier = hatch.get_xdata(APPID)[0].value
        except (ezdxf.DXFValueError, IndexError):
            errors.append("Missing wall hatch identity")
            continue
        if identifier in fill_ids:
            errors.append("Duplicate wall hatch identity")
        fill_ids.add(identifier)
        rings = []
        for path in hatch.paths:
            if not hasattr(path, "vertices") or not path.is_closed:
                errors.append("Unsupported wall hatch path")
                continue
            if any(abs(v[2]) > TOL for v in path.vertices):
                errors.append("Unsupported arc in wall hatch")
            rings.append([(v[0], v[1]) for v in path.vertices])
        if rings:
            fills.append(Polygon(rings[0], rings[1:]))
        if abs(hatch.dxf.elevation.z - float(plan.floor.elevation_m)) > TOL:
            errors.append("Wall hatch elevation differs from model")
    if not fills or unary_union(fills).symmetric_difference(expected_wall).area > TOL:
        errors.append("DXF rendered wall hatch material differs from model")
    if walls.symmetric_difference(expected_wall).area > TOL:
        errors.append("DXF wall material differs from model")
    if any(walls.intersection(p).area > TOL for p in layers["OPENINGS"].values()):
        errors.append("DXF wall material blocks a declared opening")
    return {
        "status": "DXF_PASS" if not errors else "INVALID",
        "errors": errors,
        "dxf_units": "m" if doc.units == 6 else str(doc.units),
        "measured_rooms": measured,
        "audit_error_count": len(audit.errors),
        "audit_repair_count": len(audit.fixes),
    }

