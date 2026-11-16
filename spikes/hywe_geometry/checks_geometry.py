"""Independent geometry acceptance and adversarial rejection checks.

Explicitly selected by the isolated spike workflow; no production dependency is added.
"""

import copy
import json
import os
from pathlib import Path
from xml.etree import ElementTree

import pytest
from shapely.affinity import translate
from shapely.geometry import Polygon, box, mapping, shape

from spikes.hywe.bridge import scenarios
from spikes.hywe_geometry.audit import audit, reference_cell, shoelace_area
from spikes.hywe_geometry.geometry import cell_polygon, reconstruct

EVIDENCE = Path(os.environ.get("HYWE_GEOMETRY_EVIDENCE", Path(__file__).parent / "evidence"))


@pytest.fixture(params=scenarios(), ids=lambda case: case["name"])
def sample(request):
    case = request.param
    raw = json.loads((EVIDENCE / f"{case['name']}.raw.json").read_text())
    result = json.loads((EVIDENCE / f"{case['name']}.geometry.json").read_text())
    return case, raw, result


def test_whole_geometry_containment_and_courtyard(sample):
    case, raw, result = sample
    checked = audit(result, case, raw)
    assert checked["topology_and_accounting_pass"], checked["errors"]
    for feature in result["features"]:
        p = shape(feature["geometry"])
        assert p.is_valid and p.geom_type == "Polygon"
        assert box(0, 0, 10, 8).covers(p)
        if case["courtyard_m"]:
            assert p.intersection(box(4, 3, 6, 5)).area == 0


def test_no_overlap_and_independent_shoelace(sample):
    _, _, result = sample
    features = result["features"]
    for i, feature in enumerate(features):
        p = shape(feature["geometry"])
        assert shoelace_area(feature["geometry"]) == pytest.approx(p.area, abs=1e-10)
        for other in features[i+1:]:
            if feature["properties"]["level_index"] == other["properties"]["level_index"]:
                assert p.intersection(shape(other["geometry"])).area == 0


def test_reconstruction_is_subset_of_owned_support_and_conserves_accounting(sample):
    case, raw, result = sample
    assert audit(result, case, raw)["topology_and_accounting_pass"]
    for feature in result["features"]:
        props = feature["properties"]
        assert props["unclipped_owned_support_m2"] == len(props["owned_cells_grid"])
        assert props["measured_area_m2"] + props["removed_by_boundary_m2"] == props["unclipped_owned_support_m2"]
        assert props["measured_area_m2"] == props["sum_individually_clipped_cell_area_m2"]
        assert all(shape(g).area == 0 for g in props["discarded_zero_area_boundary_parts"])


def test_actual_core_contacts_survive_as_positive_length_edges(sample):
    case, raw, result = sample
    expected = set()
    for group in raw["adjacency"]:
        for i, row in enumerate(group["matrix"]):
            for j, adjacent in enumerate(row):
                if adjacent:
                    expected.add(tuple(sorted((group["ids"][i], group["ids"][j]))))
    checked = audit(result, case, raw)
    assert expected == {tuple(e) for e in checked["verified_shared_boundary_contacts"]}
    assert result["candidate_gate"] == "MODEL_CHECKS_PASS"
    assert not result["lost_owned_contacts"] and not result["added_owned_contacts"]


def test_allocations_are_measured_and_not_claimed_solved(sample):
    case, raw, result = sample
    checked = audit(result, case, raw)
    assert not checked["all_allocations_within_5_percent"]
    assert not checked["architectural_plan_accepted"]
    if case["courtyard_m"]:
        rooms = {r["id"]: r for r in checked["rooms"]}
        assert rooms["L0.1.3"]["measured_area_m2"] == 2.5
        assert rooms["L0.1.3"]["target_m2"] == 16
        assert rooms["L1.1"]["measured_area_m2"] == 12
        assert rooms["L1.1"]["target_m2"] == 32


def test_repeatability_without_mutating_input(sample):
    case, raw, result = sample
    original = copy.deepcopy(raw)
    assert reconstruct(raw, case) == reconstruct(raw, case)
    assert json.dumps(reconstruct(raw, case), sort_keys=True) == json.dumps(result, sort_keys=True)
    assert raw == original


def test_outside_area_is_rejected(sample):
    case, raw, result = sample
    bad = copy.deepcopy(result)
    f = bad["features"][0]
    f["geometry"] = mapping(translate(shape(f["geometry"]), xoff=20))
    assert any("domain violation" in e for e in audit(bad, case, raw)["errors"])


def test_overlap_is_rejected(sample):
    case, raw, result = sample
    bad = copy.deepcopy(result)
    bad["features"][1]["geometry"] = bad["features"][0]["geometry"]
    assert any("area overlap" in e for e in audit(bad, case, raw)["errors"])


def test_fabricated_allocation_target_is_rejected(sample):
    case, raw, result = sample
    bad = copy.deepcopy(result)
    p = bad["features"][1]["properties"]
    p["requested_share_target_m2"] = p["measured_area_m2"]
    assert any("allocation target mismatch" in e for e in audit(bad, case, raw)["errors"])


def test_source_provenance_cannot_add_base_as_room_area(sample):
    case, raw, result = sample
    bad = copy.deepcopy(result)
    bad["features"][1]["properties"]["owned_cells_grid"].append(raw["rooms"][1]["baseGrid"])
    assert any("provenance mismatch" in e for e in audit(bad, case, raw)["errors"])
    child = raw["rooms"][1]
    assert child["baseGrid"] in raw["rooms"][0]["cellsGrid"]
    assert child["baseGrid"] not in child["cellsGrid"]


def test_independent_support_oracle_catches_equal_area_rearrangement(sample):
    case, raw, result = sample
    bad = copy.deepcopy(result)
    f = bad["features"][0]
    f["geometry"] = mapping(translate(shape(f["geometry"]), xoff=0.125))
    assert any("independent owned-cell support" in e for e in audit(bad, case, raw)["errors"])


def test_boundary_z_probe_and_count_convention(sample):
    _, raw, _ = sample
    probe = raw["boundaryProbe"]
    assert probe["atParentLevel"]
    assert probe["atUpperLevel"] == []
    assert probe["afterRebase"] == probe["atParentLevel"]
    for count in raw["countProbes"]:
        n = count["suppliedCount"]
        assert len(count["hxls"]) == count["reportedCount"] == n
        assert count["rootReportedCount"] == n - 1
        assert count["rootOwnedHxlsCount"] == n


def test_native_web_differs_from_integer_trace_and_has_half_coordinates(sample):
    _, raw, _ = sample
    assert any(any(v % 1 for p in r["webMidpointsGrid"] for v in p) for r in raw["rooms"])
    assert any(r["webPerimeterGrid"] != r["perimeterGrid"] for r in raw["rooms"])
    assert any(not Polygon(r["webPerimeterGrid"]).is_valid for r in raw["rooms"])


def test_svg_is_well_formed_and_has_four_comparison_columns(sample):
    case, _, _ = sample
    root = ElementTree.parse(EVIDENCE / f"{case['name']}.comparison.svg").getroot()
    assert root.tag.endswith("svg")
    content = " ".join(root.itertext())
    assert "Actual HYWE Web outline" in content
    assert "UNSUITABLE" in content


@pytest.mark.parametrize("sequence", ["VRCCNE", "HRCCNW"])
def test_cell_metric_is_verified_by_independent_halfplanes(sequence):
    actual = cell_polygon(4, 8, sequence)
    expected = reference_cell([4, 8, 0], sequence)
    assert actual.symmetric_difference(expected).area < 1e-12
    assert actual.area == 1


def test_courtyard_cannot_be_hidden_by_testing_only_outer_vertices():
    case = scenarios()[1]
    raw = json.loads((EVIDENCE / "courtyard_multilevel.raw.json").read_text())
    result = json.loads((EVIDENCE / "courtyard_multilevel.geometry.json").read_text())
    result["features"][0]["geometry"] = mapping(box(0, 0, 10, 8))
    assert any("domain violation" in e for e in audit(result, case, raw)["errors"])


def test_reject_repair_that_severs_contact():
    # Synthetic adversarial control, never presented as HYWE output or evidence geometry.
    raw = {"upstream": "synthetic-test-control", "elevations": [0, 3], "requestedNodes": [
        {"id": "a", "weight": 1, "label": "a"}, {"id": "b", "weight": 1, "label": "b"}],
        "rooms": [{"id": rid, "sequence": "VRCCNE", "baseGrid": [x, 2, 0],
                   "cellsGrid": [[x, 2, 0]], "reportedCellCount": 1} for rid, x in (("a", 0), ("b", 2))]}
    case = {"name": "synthetic-cut", "site_m": ["10", "8"], "courtyard_m": ["0.4", "0", "0.6", "8"]}
    result = reconstruct(raw, case)
    assert result["candidate_gate"] == "REJECTED"
    assert result["lost_owned_contacts"] == [("a", "b")]
    assert not audit(result, case, raw)["topology_and_accounting_pass"]


def test_upper_implicit_boundary_failure_is_reproduced_not_repaired_silently():
    raw = json.loads((EVIDENCE / "implicit-upper-boundary.raw.json").read_text())
    assert len(raw["boundariesGrid"][1]) == 1  # Only the island survives.
    upper_cells = [p for room in raw["rooms"] if room["baseGrid"][2] == 1 for p in room["cellsGrid"]]
    assert any(not (0 <= x < 20 and 0 <= y < 16) for x, y, _ in upper_cells)
    assert any(8 <= x < 12 and 6 <= y < 10 for x, y, _ in upper_cells)


def test_self_intersecting_candidate_is_rejected(sample):
    case, raw, result = sample
    bad = copy.deepcopy(result)
    bad["features"][0]["geometry"] = mapping(Polygon([(0, 0), (2, 2), (0, 2), (2, 0)]))
    assert any("invalid/empty" in e for e in audit(bad, case, raw)["errors"])


def test_strict_native_repair_never_adds_area_but_is_rejected_for_contact_loss(sample):
    case, raw, _ = sample
    from spikes.hywe_geometry.native import strict_native_repair
    result = strict_native_repair(raw, case)
    assert result == strict_native_repair(raw, case)
    assert result["candidate_gate"] == "REJECTED"
    assert not result["native_plan_accepted"]
    assert result["lost_contacts"]
    assert any(abs(f["properties"]["target_relative_error"]) > 0.05 for f in result["features"])
    for i, f in enumerate(result["features"]):
        p = shape(f["geometry"])
        assert p.is_valid and p.geom_type == "Polygon" and box(0, 0, 10, 8).covers(p)
        for other in result["features"][i+1:]:
            if f["properties"]["level_index"] == other["properties"]["level_index"]:
                assert p.intersection(shape(other["geometry"])).area < 1e-9
    for f in result["features"]:
        p = f["properties"]
        source, candidate = shape(p["source_svg_fill_geometry"]), shape(f["geometry"])
        assert source.covers(candidate) or candidate.difference(source).area < 1e-9
        assert candidate.area <= source.area + 1e-9
        assert p["source_svg_fill_m2"] - p["removed_by_domain_m2"] - p["removed_overlap_m2"] == pytest.approx(candidate.area)
        assert candidate.intersection(box(4, 3, 6, 5)).area == 0 if case["courtyard_m"] else True
    for witness in result["monotone_repair_impossibility_witnesses"]:
        contact = shape(witness["intersection_geometry"])
        assert contact.geom_type in ("Point", "MultiPoint", "GeometryCollection", "Polygon")
        assert contact.area == contact.length == 0
    assert raw["upstream"] == "e7f394c50c3e924cd7d879ab2f0121c45bc03dd0"


def test_native_nonzero_fill_rule_on_self_crossing_control():
    from spikes.hywe_geometry.native import svg_fill
    # Synthetic bowtie control, grid scaling yields two triangles of area 1 m² each.
    room = {"webPerimeterGrid": [[0, 0], [4, 4], [0, 4], [4, 0], [0, 0]]}
    result = svg_fill(room)
    assert result.is_valid and result.area == 2


def test_diagnostic_cell_metric_is_not_mislabeled_as_native_repair(sample):
    _, _, result = sample
    assert not result["native_repair_accepted"]
    assert "Diagnostic alternative" in result["use"]
