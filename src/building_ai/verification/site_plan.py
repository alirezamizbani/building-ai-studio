"""Independent source/local-site binding checks; not architectural approval."""

import hashlib
from decimal import Decimal

from building_ai.building_model.plan import BuildingPlan


def check_site_binding(brief, context, models, *, original_bytes=None):
    """Recompute the source transform and compare every published canonical site."""
    errors = []
    if hashlib.sha256(brief.model_dump_json().encode()).hexdigest() != context["brief_sha256"]:
        errors.append("Brief digest mismatch")
    confirmed = context["confirmed_site"]
    width, length = (Decimal(confirmed[k]) for k in ("width_m", "length_m"))
    if (brief.project.site.width_m, brief.project.site.length_m) != (width, length):
        errors.append("Confirmed dimensions differ from executed Brief")
    expected = {(Decimal(0), Decimal(0)), (width, Decimal(0)), (width, length), (Decimal(0), length)}
    source = context["source"]
    if source.get("kind") == "dxf":
        if original_bytes is None:
            errors.append("Original DXF is required for independent source verification")
        else:
            from building_ai.drawing.site_boundary import inspect_rectangular_plot

            try:
                metadata = source["source"]
                actual_source = inspect_rectangular_plot(
                    original_bytes, filename=metadata["filename"],
                    unit_override=source["unit"] if metadata["insunits"] == 0 else None,
                )
                if any(source.get(k) != v for k, v in actual_source.items()):
                    errors.append("Source inspection differs from original DXF bytes")
            except (ValueError, KeyError, TypeError):
                errors.append("Original DXF cannot be independently verified")
        if not source.get("raw_vertices"):
            errors.append("DXF source vertices are required")
    if source.get("raw_vertices"):
        scale = Decimal(source["scale_to_m"])
        ox, oy = map(Decimal, source["origin_raw"])
        transformed = {( (Decimal(x)-ox)*scale, (Decimal(y)-oy)*scale) for x, y in source["raw_vertices"]}
        if transformed != expected or len(source["raw_vertices"]) != 4:
            errors.append("Raw source transform differs from confirmed rectangle")
        declared = source.get("unit")
        if scale != {"m": Decimal(1), "cm": Decimal("0.01"), "mm": Decimal("0.001")}.get(declared):
            errors.append("Unit/scale mismatch")
    checked = []
    for path in models:
        model = BuildingPlan.model_validate_json(path.read_text(encoding="utf-8"))
        polygon = model.site_boundary.polygon
        actual = {(p.x, p.y) for p in polygon.vertices}
        if actual != expected or len(polygon.vertices) != 4:
            errors.append(f"{path.parent.name}: canonical site differs from source")
        if model.project != brief.project:
            errors.append(f"{path.parent.name}: project mismatch")
        checked.append(path.parent.name)
    return {"status": "PASS" if not errors else "FAIL", "errors": errors,
            "checked_versions": checked, "source_sha256": source.get("source", {}).get("sha256"),
            "coordinate_output": "LOCAL_XY_METRES; translation/scale are in source.json",
            "architecture_quality": "NEEDS_DESIGN_REVIEW", "north_daylight_regulations": "UNVERIFIED"}
