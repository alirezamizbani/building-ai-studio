"""Spatial diversity independent of names, colours, mirrors and interchangeable bedrooms."""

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
