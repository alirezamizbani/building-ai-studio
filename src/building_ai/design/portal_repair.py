"""One bounded, deterministic repair for rectangular portal defects.

No requirement relaxation, solver rerun, or arbitrary geometry mutation.
"""

import hashlib
from decimal import Decimal

from building_ai.building_model.plan import BuildingPlan, rectangle, stable_id
from building_ai.verification.plan_check import rectangular_bounds, verify_plan


def _candidate_opening(access, spaces, brief):
    target = spaces.get(access.relation.target_element_id)
    if target is None:
        return None
    a, b, c, d = target
    width = brief.entry_clear_width_m if access.exterior else brief.door_clear_width_m
    if access.exterior:
        if access.relation.source_element_id != brief.project.site.site_id:
            return None
        lo, hi = brief.entry_center.x - width / 2, brief.entry_center.x + width / 2
        if a <= lo < hi <= c and b == brief.exterior_wall_m:
            return rectangle(lo, Decimal(0), hi, b)
        return None
    first = spaces.get(access.relation.source_element_id)
    if first is None:
        return None
    e, f, g, h = first
    t = brief.partition_m
    if a - g == t or e - c == t:
        lo, hi = max(b, f), min(d, h)
        if hi - lo >= width:
            mid = (lo + hi) / 2
            return rectangle(min(c, g), mid - width / 2, max(a, e), mid + width / 2)
    if b - h == t or f - d == t:
        lo, hi = max(a, e), min(c, g)
        if hi - lo >= width:
            mid = (lo + hi) / 2
            return rectangle(mid - width / 2, min(d, h), mid + width / 2, max(b, f))
    return None


def repair_portal_defect(model, brief):
    """Return immutable same-brief child only if independent full check passes."""
    report = verify_plan(model, brief)
    evidence = {
        "status": "NOT_NEEDED" if report["status"] == "GEOMETRY_PASS" else "NOT_REPAIRED",
        "operator": "REBUILD_RECTANGULAR_APERTURES",
        "parent_digest": model.digest(),
        "problem_hash": model.brief_sha256,
        "before": report,
        "changed_openings": [],
    }
    if report["status"] == "GEOMETRY_PASS":
        return None, evidence
    expected = hashlib.sha256(brief.model_dump_json().encode()).hexdigest()
    if model.brief_sha256 != expected or model.project != brief.project:
        return None, evidence
    affected = {
        issue["opening_id"]
        for issue in report["issues"]
        if issue["code"] == "ACCESS_CLEAR_WIDTH_INVALID"
    }
    if not affected:
        return None, evidence
    spaces = {s.element.element_id: rectangular_bounds(s.boundary) for s in model.floor.spaces}
    if any(value is None for value in spaces.values()):
        return None, evidence
    updated = []
    for access in model.floor.accesses:
        if access.opening.element.element_id not in affected:
            updated.append(access)
            continue
        polygon = _candidate_opening(access, spaces, brief)
        if polygon is None:
            return None, evidence
        expected_width = brief.entry_clear_width_m if access.exterior else brief.door_clear_width_m
        new = access.model_copy(update={
            "opening": access.opening.model_copy(update={"polygon": polygon}),
            "clear_width_m": expected_width,
        })
        if rectangular_bounds(new.opening) == rectangular_bounds(access.opening) and new.clear_width_m == access.clear_width_m:
            new = access
        if new != access:
            evidence["changed_openings"].append(access.opening.element.element_id)
        updated.append(new)
    if not evidence["changed_openings"]:
        return None, evidence
    child = model.model_copy(update={
        "floor": model.floor.model_copy(update={"accesses": tuple(updated)}),
        "design_version": model.design_version.model_copy(update={
            "version_id": stable_id(
                model.project.project_id, "portal_repair", model.digest()
            ),
            "parent_version_id": model.design_version.version_id,
        }),
    })
    child = BuildingPlan.model_validate_json(child.model_dump_json())
    checked = verify_plan(child, brief)
    evidence["after"] = checked
    evidence["child_digest"] = child.digest()
    if checked["status"] != "GEOMETRY_PASS":
        return None, evidence
    evidence["status"] = "SCOPED_REPAIR_PASS"
    return child, evidence
