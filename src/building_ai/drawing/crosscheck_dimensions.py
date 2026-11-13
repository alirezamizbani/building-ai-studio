"""Compare aligned dimension definitions against independent modelspace LINEs."""

from math import dist, isfinite

from .extract_dimensions import extract_dxf_dimensions_bytes
from .inspect_dxf import inspect_dxf_bytes

_MAX_COMPARISONS = 100_000


def _endpoint_distances(first, second, start, end, tolerance):
    matches = []
    for a, b in ((start, end), (end, start)):
        if first[2] != a[2] or second[2] != b[2]:
            continue
        distances = (dist(first, a), dist(second, b))
        if max(distances) <= tolerance:
            matches.append(distances)
    return min(matches, key=max, default=None)


def crosscheck_dimension_lines_bytes(
    data: bytes, *, association_tolerance: float, measurement_tolerance: float,
) -> dict:
    """Return candidate-level findings in raw drawing units."""
    for name, value in (
        ("association_tolerance", association_tolerance),
        ("measurement_tolerance", measurement_tolerance),
    ):
        if isinstance(value, bool) or not isinstance(value, (float, int)):
            raise TypeError(f"{name} must be a finite nonnegative number")
        try:
            valid = isfinite(value) and value >= 0
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError(f"{name} must be a finite nonnegative number")

    geometry = inspect_dxf_bytes(data)
    dimensions = extract_dxf_dimensions_bytes(data)
    lines = geometry["lines"]
    comparisons = 0
    findings = []
    for dimension in dimensions["dimensions"]:
        finding = {
            "dimension": dimension,
            "status": "NOT_EVALUATED",
            "reason": None,
            "candidates": [],
        }
        findings.append(finding)
        if dimension["layout_type"] != "MODELSPACE":
            finding["reason"] = "layout_outside_scope"
            continue
        if dimension["dimension_type"] != "ALIGNED":
            finding["reason"] = "dimension_type_outside_scope"
            continue
        if dimension["measurement_status"] != "MEASURED":
            finding["reason"] = "dimension_geometry_unavailable"
            continue
        points = dimension["definition_points"]
        first = points["defpoint2"]["xyz"]
        second = points["defpoint3"]["xyz"]
        if first[2] != second[2]:
            finding["reason"] = "nonplanar_definition_points"
            continue
        if comparisons + len(lines) > _MAX_COMPARISONS:
            finding.update(status="LIMIT_EXCEEDED", reason="comparison_budget_exhausted")
            continue
        comparisons += len(lines)
        for index, line in enumerate(lines):
            distances = _endpoint_distances(
                first, second, line["start"], line["end"], association_tolerance,
            )
            if distances is not None:
                finding["candidates"].append({
                    "modelspace_line_index": index,
                    "line": line,
                    "endpoint_distances": list(distances),
                    "absolute_length_difference": abs(
                        line["length"] - dimension["geometry_measurement"]
                    ),
                })
        candidates = finding["candidates"]
        if not candidates:
            finding["status"] = "NO_CANDIDATE"
        elif len(candidates) > 1:
            finding["status"] = "MULTIPLE_CANDIDATES"
        elif candidates[0]["absolute_length_difference"] <= measurement_tolerance:
            finding["status"] = "CANDIDATE_CONSISTENT"
        else:
            finding["status"] = "CANDIDATE_DISCREPANCY"

    return {
        "artifact_id": dimensions["artifact_id"],
        "sha256_hex": dimensions["sha256_hex"],
        "drawing_units": geometry["drawing_units"],
        "association_tolerance": association_tolerance,
        "measurement_tolerance": measurement_tolerance,
        "comparison_limit": _MAX_COMPARISONS,
        "comparisons": comparisons,
        "findings": findings,
    }
