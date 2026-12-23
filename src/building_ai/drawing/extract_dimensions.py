"""Extract DXF dimensions independently of rendered annotation text."""

from hashlib import sha256
from math import cos, hypot, isfinite, radians, sin

import ezdxf
from ezdxf.math import Z_AXIS

from building_ai.foundation.identifiers import derive_uuid

from .extract_evidence import _read_document

_DIMENSIONS = {"DIMENSION", "ARC_DIMENSION"}
_TYPES = {
    0: ("LINEAR_ROTATED", "LENGTH"),
    1: ("ALIGNED", "LENGTH"),
    2: ("ANGULAR", "ANGLE"),
    3: ("DIAMETER", "LENGTH"),
    4: ("RADIUS", "LENGTH"),
    5: ("ANGULAR_3_POINT", "ANGLE"),
    6: ("ORDINATE", "COORDINATE"),
    8: ("ARC_LENGTH", "LENGTH"),
}
_POINT_FIELDS = {
    "defpoint": "WCS",
    "defpoint2": "WCS",
    "defpoint3": "WCS",
    "defpoint4": "WCS",
    "defpoint5": "OCS",
    "text_midpoint": "OCS",
    "insert": "OCS",
}
_STYLE_FIELDS = ("dimlfac", "dimrnd", "dimdec", "dimlunit", "dimalt", "dimaltf", "dimpost", "dimapost")
_NAMESPACE = "2cdce81e-3b46-462d-8349-d9bd240275ce"


def _points(entity):
    result = {}
    for name, frame in _POINT_FIELDS.items():
        if entity.dxf.is_supported(name) and entity.dxf.hasattr(name):
            values = list(entity.dxf.get(name))
            finite = all(map(isfinite, values))
            result[name] = {
                "coordinate_system": frame,
                "xyz": values if finite else None,
            }
    return result


def _measure(entity, code, points, angle, extrusion):
    if entity.is_dimensional_constraint:
        return None, "UNSUPPORTED", "dimensional_constraint"
    if code not in (0, 1):
        return None, "UNSUPPORTED", "dimension_type_outside_scope"
    if any(name not in points for name in ("defpoint", "defpoint2", "defpoint3")):
        return None, "NEEDS_REVIEW", "missing_definition_points"
    if any(point["xyz"] is None for point in points.values()) or not all(
        map(isfinite, [angle, *extrusion])
    ):
        return None, "NEEDS_REVIEW", "nonfinite_geometry"
    # This profile measures only XY-plane dimensions; tilted extrusion
    # requires a separate coordinate-system implementation.
    if tuple(extrusion) != tuple(Z_AXIS):
        return None, "UNSUPPORTED", "nonstandard_dimension_plane"
    if points["defpoint2"] == points["defpoint3"]:
        return None, "NEEDS_REVIEW", "coincident_measurement_points"
    # Compute the supported planar measurements directly from definition
    # points. Some ezdxf releases project ALIGNED dimensions onto X when
    # group 50 is absent; the aligned length is the Euclidean XY distance.
    first, second = (points[name]["xyz"] for name in ("defpoint2", "defpoint3"))
    if first[2] != second[2]:
        return None, "UNSUPPORTED", "nonplanar_definition_points"
    try:
        dx, dy = second[0] - first[0], second[1] - first[1]
        if code == 1:
            value = hypot(dx, dy)
        else:
            theta = radians(angle % 360)
            value = abs(dx * cos(theta) + dy * sin(theta))
    except (ArithmeticError, ValueError):
        return None, "NEEDS_REVIEW", "invalid_measurement"
    if not isfinite(value):
        return None, "NEEDS_REVIEW", "nonfinite_measurement"
    return value, "MEASURED", None


def _style_settings(entity):
    if not entity.doc.dimstyles.has_entry(entity.dxf.dimstyle):
        return {"status": "STYLE_NOT_FOUND", "style": {}, "entity_overrides": {}}
    style = entity.get_dim_style().dxf
    overrides = entity.override().dimstyle_attribs

    def selected(values):
        return {
            name: value for name, value in values.items()
            if name in _STYLE_FIELDS and (not isinstance(value, float) or isfinite(value))
        }

    return {
        "status": "RECORDED",
        "style": selected(style.all_existing_dxf_attribs()),
        "entity_overrides": selected(overrides),
    }


def _observation(entity, layout, handles, digest):
    dxf = entity.dxf
    code = 8 if entity.dxftype() == "ARC_DIMENSION" else entity.dimtype
    kind, quantity = _TYPES.get(code, ("UNKNOWN", "UNKNOWN"))
    points = _points(entity)
    angle = dxf.get("angle", 0) if dxf.is_supported("angle") else 0
    extrusion = list(dxf.extrusion)
    if code == 0 and isfinite(angle):
        kind = "LINEAR" if angle % 360 == 0 else "ROTATED"
    value, status, limitation = _measure(entity, code, points, angle, extrusion)
    raw_text = dxf.get("text")
    if raw_text is None:
        mode = "UNKNOWN"
    elif raw_text in ("", "<>"):
        mode = "AUTOMATIC"
    elif raw_text == " ":
        mode = "HIDDEN"
    else:
        mode = "MANUAL_OVERRIDE"
    manual = mode == "MANUAL_OVERRIDE"
    return {
        "entity_type": entity.dxftype(),
        "dimension_type": kind,
        "dimension_type_code": code,
        "raw_dimtype": dxf.dimtype,
        "dimension_flags": dxf.dimtype & ~15,
        "layout": layout.name,
        "layout_type": "MODELSPACE" if layout.is_modelspace else "PAPERSPACE",
        "layer": dxf.layer,
        "source_handle": dxf.handle if (entity.dxftype(), dxf.handle.upper()) in handles else None,
        "sha256_hex": digest,
        "definition_points": points,
        "extrusion": extrusion if all(map(isfinite, extrusion)) else None,
        "dimension_angle_degrees": angle if code == 0 and isfinite(angle) else None,
        "dimstyle_name": dxf.dimstyle,
        "display_settings": _style_settings(entity),
        "raw_dimension_text": raw_text,
        "dimension_text_mode": mode,
        "geometry_measurement": value,
        "quantity_kind": quantity,
        "measurement_unit_basis": "RAW_DRAWING_UNITS" if value is not None else None,
        "measurement_status": status,
        "limitations": [limitation] if limitation else [],
        "display_value_status": "TEXT_OVERRIDE_REVIEW_REQUIRED" if manual else "NOT_EVALUATED",
        "review_reason": "explicit_dimension_text_override" if manual else limitation,
    }


def extract_dxf_dimensions_bytes(data: bytes) -> dict:
    """Read layout dimensions and report geometry and display evidence separately."""
    drawing, handles = _read_document(data, handle_types=_DIMENSIONS)
    digest = sha256(data).hexdigest()
    units = drawing.header.get("$INSUNITS", 0)
    return {
        "artifact_id": derive_uuid(_NAMESPACE, "dxf_content", digest),
        "sha256_hex": digest,
        "dxf_version": drawing.dxfversion,
        "drawing_units": {
            "status": "DECLARED" if 1 <= units <= 24 else "UNKNOWN",
            "insunits_code": units if 1 <= units <= 24 else None,
        },
        "measurement_method": "planar_wcs_definition_points_v1",
        "ezdxf_version": ezdxf.__version__,
        "coverage_limitations": ["dimensions_in_block_definitions_not_expanded", "xref_not_resolved"],
        "dimensions": [
            _observation(entity, layout, handles, digest)
            for layout in drawing.layouts
            for entity in layout
            if entity.dxftype() in _DIMENSIONS
        ],
    }
