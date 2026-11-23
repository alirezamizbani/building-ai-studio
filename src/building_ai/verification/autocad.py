"""Independent acceptance of geometry exported from a reopened AutoCAD DWG."""

import math
from pathlib import Path

from .plan_check import TOL
from .plan_dxf import APPID, verify_dxf


def verify_autocad(model, reference: Path, readback: Path, evidence: dict) -> dict:
    import ezdxf

    checked = verify_dxf(model, readback)
    errors = list(checked["errors"])
    if evidence.get("source") != "reopened DWG" or evidence.get("units") != 6:
        errors.append("Reopened DWG evidence or metre units missing")
    reference_space = ezdxf.readfile(reference).modelspace()
    readback_space = ezdxf.readfile(readback).modelspace()
    expected_ids = sorted(
        (e.dxf.layer, e.get_xdata(APPID)[0].value)
        for e in reference_space
        if e.has_xdata(APPID)
    )
    readback_ids = sorted(
        (e.dxf.layer, e.get_xdata(APPID)[0].value)
        for e in readback_space
        if e.has_xdata(APPID)
    )
    com_ids = sorted(
        (e["layer"], e["xdata_values"][1])
        for e in evidence.get("entities", [])
        if len(e.get("xdata_values", [])) == 2
        and e["xdata_values"][0] == APPID
        and e.get("xdata_types") == [1001, 1000]
    )
    if expected_ids != readback_ids or expected_ids != com_ids:
        errors.append("Reopened DWG/DXF stable IDs or XData types differ")
    if len(reference_space) != len(evidence.get("entities", [])):
        errors.append("Reopened DWG entity count differs")
    expected_labels = sorted(reference_space.query("TEXT"), key=lambda e: e.dxf.text)
    actual_labels = sorted(readback_space.query("TEXT"), key=lambda e: e.dxf.text)
    if len(expected_labels) != len(actual_labels):
        errors.append("DWG labels missing or duplicated")
    for expected_label, actual_label in zip(expected_labels, actual_labels):
        if (
            expected_label.dxf.text != actual_label.dxf.text
            or expected_label.dxf.layer != actual_label.dxf.layer
            or expected_label.dxf.insert.distance(actual_label.dxf.insert) > TOL
            or abs(expected_label.dxf.height - actual_label.dxf.height) > TOL
        ):
            errors.append("DWG label content or position differs")
    expected = {}
    for entity in reference_space.query("LWPOLYLINE"):
        if entity.has_xdata(APPID):
            expected[entity.get_xdata(APPID)[0].value] = entity
    actual = {}
    for entity in evidence.get("entities", []):
        if entity["type"] != "AcDbPolyline":
            continue
        values = entity.get("xdata_values", [])
        if len(values) != 2 or values[0] != APPID:
            errors.append("DWG polyline has missing or invalid XData")
            continue
        key = values[1]
        if key in actual:
            errors.append("Duplicate DWG stable ID")
        actual[key] = entity
    if actual.keys() != expected.keys():
        errors.append("DWG identities differ from accepted DXF")
    maximum = 0.0
    for key in expected.keys() & actual.keys():
        a, e = actual[key], expected[key]
        coords = [v for p in e.get_points("xy") for v in p]
        values = a.get("coordinates", [])
        if len(coords) != len(values) or not all(math.isfinite(v) for v in values):
            errors.append(f"DWG vertex mismatch: {key}")
            continue
        delta = max(abs(x - y) for x, y in zip(coords, values, strict=True))
        maximum = max(maximum, delta)
        if (
            delta > TOL
            or a["layer"] != e.dxf.layer
            or not a["closed"]
            or not math.isfinite(a["elevation"])
            or abs(a["elevation"] - e.dxf.elevation) > TOL
        ):
            errors.append(f"DWG coordinate/layer/closure mismatch: {key}")
    return {
        "status": "PASS" if not errors and checked["status"] == "DXF_PASS" else "FAIL",
        "errors": errors,
        "tolerance_m": TOL,
        "area_tolerance_m2": TOL,
        "max_coordinate_delta_m": maximum,
        "xdata_ids": len(com_ids),
        "xdata_polyline_ids": len(actual),
        "entity_count": len(evidence.get("entities", [])),
        "dxf": checked,
    }
