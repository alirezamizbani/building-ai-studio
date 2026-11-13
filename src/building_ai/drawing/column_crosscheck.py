"""Compare DXF boundaries explicitly designated as column footprints."""

from fractions import Fraction
from hashlib import sha256
from math import dist, isfinite

from building_ai.foundation.identifiers import derive_uuid

from .extract_evidence import _read_document
from .inspect_dxf import inspect_dxf_bytes

_NAMESPACE = "4c04bb80-8617-4ca0-b733-ea438730c12f"


def _rectangle(vertices):
    if len(vertices) != 4:
        return False
    points = [tuple(map(Fraction, vertex)) for vertex in vertices]
    edges = [
        (b[0] - a[0], b[1] - a[1])
        for a, b in zip(points, points[1:] + points[:1], strict=True)
    ]
    return all(
        x * u + y * v == 0
        for (x, y), (u, v) in zip(edges, edges[1:] + edges[:1], strict=True)
    )


def _read(data, layers):
    document, _ = _read_document(data, handle_types=())
    if document.dxfversion != "AC1015":
        raise ValueError("Expected a text R2000 DXF")
    report = inspect_dxf_bytes(data)
    digest = sha256(data).hexdigest()
    source = {
        "artifact_id": derive_uuid(_NAMESPACE, "dxf_content", digest),
        "sha256_hex": digest,
        "drawing_units": report["drawing_units"],
    }
    boundaries = []
    for index, shape in enumerate(report["polylines"]):
        if shape["layer"].casefold() not in layers:
            continue
        points = shape["vertices"]
        valid = shape["status"] == "VALID_CLOSED" and _rectangle(points)
        boundary = {
            "artifact_id": source["artifact_id"],
            "layout": "Modelspace",
            "layer": shape["layer"],
            "handle": shape["handle"],
            "polyline_index": index,
            "vertices_xy": points,
            "reason": None if valid else shape["reason"] or "not_a_closed_rectangle",
        }
        if valid:
            width, length = sorted(shape["segment_lengths"][:2])
            boundary.update(
                center_xy=[a / 2 + b / 2 for a, b in zip(points[0], points[2], strict=True)],
                width=width, length=length,
            )
        boundaries.append(boundary)
    return source, boundaries


def _differences(left, right, position_tolerance, size_tolerance):
    a, b = left["vertices_xy"], right["vertices_xy"]
    corner_offset = min(
        max(dist(point, b[(offset + direction * i) % 4]) for i, point in enumerate(a))
        for offset in range(4)
        for direction in (1, -1)
    )
    center = dist(left["center_xy"], right["center_xy"])
    width = abs(left["width"] - right["width"])
    length = abs(left["length"] - right["length"])
    position_ok = center <= position_tolerance
    size_ok = max(width, length) <= size_tolerance
    aligned = corner_offset <= position_tolerance
    if not position_ok:
        status, reason = "POSITION_DISCREPANCY", "center_offset"
    elif not size_ok:
        status, reason = "SIZE_DISCREPANCY", "side_length_difference"
    elif not aligned:
        status, reason = "POSITION_DISCREPANCY", "corner_offset"
    else:
        status, reason = "MATCH", "within_tolerances"
    return {
        "boundary": right,
        "center_distance": center,
        "center_offset_xy": [
            b - a for a, b in zip(left["center_xy"], right["center_xy"], strict=True)
        ],
        "width_difference": width,
        "length_difference": length,
        "max_paired_corner_distance": corner_offset if isfinite(corner_offset) else None,
        "boundaries_align": aligned,
        "status": status,
        "reason": reason,
    }


def compare_column_boundaries(architecture: bytes, structure: bytes, settings: dict) -> dict:
    """Compare mapped Modelspace rectangles using documented input assumptions."""
    mappings = settings["layers"]
    layers = {}
    for role in ("architecture", "structure"):
        names = mappings[role]
        if not isinstance(names, list) or not names or any(
            not isinstance(name, str) or not name.strip() for name in names
        ):
            raise ValueError("Each drawing requires an explicit list of layer names")
        layers[role] = {name.casefold() for name in names}

    radius = settings["candidate_radius"]
    position = settings["position_tolerance"]
    size = settings["size_tolerance"]
    for value in (radius, position, size):
        if type(value) not in (int, float):
            raise TypeError("Tolerances must be numbers")
        if not isfinite(value) or value < 0:
            raise ValueError("Tolerances must be finite and nonnegative")
    if position > radius:
        raise ValueError("Candidate radius must cover the position tolerance")

    arch_source, arch = _read(architecture, layers["architecture"])
    struct_source, struct = _read(structure, layers["structure"])
    unit = settings.get("confirmed_insunits_code")
    frames = settings.get("coordinate_confirmation") or {}
    frame = frames.get("architecture_frame")
    evidence = frames.get("evidence")
    reason = None
    if type(unit) is not int or not 1 <= unit <= 24 or any(
        source["drawing_units"]["insunits_code"] != unit
        for source in (arch_source, struct_source)
    ):
        reason = "drawing_units_unknown_unconfirmed_or_different"
    elif not isinstance(frame, str) or not frame.strip() or frame != frames.get("structure_frame") or (
        not isinstance(evidence, str) or not evidence.strip()
    ):
        reason = "shared_coordinate_frame_unconfirmed"

    findings = []
    candidates_by_index = {}
    claimed = {}
    if reason is None:
        if len(arch) * len(struct) > 100_000:
            reason = "comparison_budget_exceeded"
        else:
            for i, left in enumerate(arch):
                if left["reason"]:
                    continue
                hits = []
                for j, right in enumerate(struct):
                    if not right["reason"] and dist(left["center_xy"], right["center_xy"]) <= radius:
                        hits.append(j)
                        claimed[j] = claimed.get(j, 0) + 1
                candidates_by_index[i] = hits

    for i, left in enumerate(arch):
        limitation = reason or left["reason"]
        hits = candidates_by_index.get(i, [])
        candidates = [_differences(left, struct[j], position, size) for j in hits]
        if limitation:
            status = "NOT_EVALUATED"
        elif not hits:
            status, limitation = "NO_MATCH", "no_candidate_within_radius"
        elif len(hits) > 1 or claimed[hits[0]] > 1:
            status, limitation = "MULTIPLE_CANDIDATES", "ambiguous_boundary_association"
        else:
            status, limitation = candidates[0]["status"], candidates[0]["reason"]
        findings.append({
            "architecture_boundary": left, "status": status, "reason": limitation,
            "candidates": candidates,
        })

    return {
        "scope": "boundaries_designated_as_columns",
        "sources": {"architecture": arch_source, "structure": struct_source},
        "settings": {
            "layers": mappings, "confirmed_insunits_code": unit, "coordinate_confirmation": frames,
            "candidate_radius": radius, "position_tolerance": position, "size_tolerance": size,
            "tolerance_basis": "experimental_raw_drawing_units",
        },
        "comparison_limitation": reason,
        "findings": findings,
        "unassociated_structure_boundaries": [
            right for j, right in enumerate(struct) if j not in claimed
        ],
    }
