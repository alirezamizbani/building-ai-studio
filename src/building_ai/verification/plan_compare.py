"""Spatial diversity independent of names, colours, mirrors and interchangeable bedrooms."""

from collections import deque
from decimal import Decimal
from itertools import combinations

from .plan_check import shape


def _metrics(a, b):
    changed = 0
    for left, right in combinations(sorted(a), 2):
        def relation(shapes, left=left, right=right):
            x0, y0, x1, y1 = shapes[left].bounds
            u0, v0, u1, v1 = shapes[right].bounds
            return (x1 <= u0, u1 <= x0, y1 <= v0, v1 <= y0)
        changed += relation(a) != relation(b)
    difference = sum(a[role].symmetric_difference(b[role]).area for role in a)
    return difference, changed


def compare_options(models, brief):
    from shapely.affinity import scale

    pairs = []
    origin = (float(brief.project.site.width_m)/2, float(brief.project.site.length_m)/2)
    for first, second in combinations(models, 2):
        a = {s.role: shape(s.boundary) for s in first.floor.spaces}
        original_b = {s.role: shape(s.boundary) for s in second.floor.spaces}
        metrics = []
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            b = {role: scale(p, xfact=sx, yfact=sy, origin=origin) for role, p in original_b.items()}
            metrics.append(_metrics(a, b))
            swapped = {**b, "bedroom_a": b["bedroom_b"], "bedroom_b": b["bedroom_a"]}
            metrics.append(_metrics(a, swapped))
        difference, changed = min(metrics)
        pairs.append({"first": first.family, "second": second.family,
                      "changed_spatial_relations": changed, "sum_space_symmetric_difference_m2": difference,
                      "distinct": changed >= brief.min_changed_spatial_relations
                      and difference >= float(brief.min_layout_difference_m2)})
    return {"option_count": len(models), "pairs": pairs,
            "comparison_policy": "Best match after whole-site reflections and interchangeable bedroom swap",
            "three_options_acceptance": "PASS" if len(models) == 3 and all(p["distinct"] for p in pairs) else "NOT_MET"}


def review_layouts(models, brief):
    """Transparent concept-level metrics on already accepted canonical models."""
    options = []
    for model in models:
        by_role = {space.role: space for space in model.floor.spaces}
        total = sum(space.area_m2() for space in by_role.values())
        envelope = model.floor.boundary.area_m2()
        floor_vertices = model.floor.boundary.polygon.vertices
        floor_width = max(p.x for p in floor_vertices)
        floor_length = max(p.y for p in floor_vertices)
        target_error = sum(
            abs(space.area_m2() - brief.rule(role).target_area_m2)
            for role, space in by_role.items()
        )
        aspects = []
        frontage = {}
        for role, space in by_role.items():
            vertices = space.boundary.polygon.vertices
            x0, x1 = min(p.x for p in vertices), max(p.x for p in vertices)
            y0, y1 = min(p.y for p in vertices), max(p.y for p in vertices)
            dx, dy = x1 - x0, y1 - y0
            if role != "circulation":
                aspects.append(max(dx, dy) / min(dx, dy))
            t = brief.exterior_wall_m
            frontage[role] = (
                dy * (int(x0 == t) + int(x1 == floor_width - t))
                + dx * (int(y0 == t) + int(y1 == floor_length - t))
            )
        habitable = ("living", "bedroom_a", "bedroom_b")
        no_frontage = sum(frontage[role] == 0 for role in habitable)
        entry = next(access for access in model.floor.accesses if access.exterior)
        entry_role = next(
            s.role for s in by_role.values()
            if s.element.element_id == entry.relation.target_element_id
        )
        roles_by_id = {s.element.element_id: s.role for s in model.floor.spaces}
        graph = {"exterior": set(), **{role: set() for role in by_role}}
        for access in model.floor.accesses:
            a = roles_by_id.get(access.relation.source_element_id, "exterior")
            b = roles_by_id.get(access.relation.target_element_id, "exterior")
            graph[a].add(b)
            graph[b].add(a)
        depth, pending = {"exterior": 0}, deque(["exterior"])
        while pending:
            node = pending.popleft()
            for neighbor in sorted(graph[node]):
                if neighbor not in depth:
                    depth[neighbor] = depth[node] + 1
                    pending.append(neighbor)
        options.append({
            "family": model.family,
            "version_id": model.design_version.version_id,
            "model_digest": model.digest(),
            "area_target_deviation_m2": str(target_error),
            "worst_noncirculation_aspect": str(max(aspects)),
            "circulation_ratio": str(by_role["circulation"].area_m2() / envelope),
            "net_clear_ratio": str(total / envelope),
            "facade_contact_m": {role: str(value) for role, value in frontage.items()},
            "habitable_rooms_without_facade_contact": no_frontage,
            "entry_role": entry_role,
            "access_depth_by_role": {role: depth.get(role) for role in by_role},
            "direct_private_entry": entry_role.startswith("bedroom"),
        })
    # Only comparable measured proxies; no inferred aesthetic or regulatory score.
    def vector(item):
        return (
            Decimal(item["area_target_deviation_m2"]),
            Decimal(item["worst_noncirculation_aspect"]),
            item["habitable_rooms_without_facade_contact"],
        )

    for option in options:
        own = vector(option)
        option["nondominated"] = not any(
            all(a <= b for a, b in zip(vector(other), own, strict=True))
            and any(a < b for a, b in zip(vector(other), own, strict=True))
            for other in options
        )
    return {
        "status": "CONCEPT_METRICS_ONLY" if options else "NO_ACCEPTED_OPTIONS",
        "metrics": options,
        "selection_policy": "Pareto on area deviation, worst room aspect and missing habitable facade contact; no universal winner",
        "limitations": [
            "Facade contact is not verified windows, daylight or ventilation.",
            "Room aspect is a compactness proxy, not an aesthetic judgement.",
            "Circulation ratio, entry role and access graph depth are descriptive proxies, not travel distance or sightline verification.",
            "Furniture, privacy, professional quality and regulations remain unverified.",
        ],
    }
