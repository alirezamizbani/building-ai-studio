import json
import subprocess
import sys
from io import StringIO
from pathlib import Path

import ezdxf
import pytest

from building_ai.contracts.artifacts import ArtifactManifest, artifact_matches_content
from building_ai.drawing.extract_evidence import extract_dxf_evidence_bytes

_FIXTURE = Path(__file__).resolve().parents[1] / "gateway/fixtures/transforms-r2000.dxf"


def _report(drawing):
    stream = StringIO()
    drawing.write(stream)
    return extract_dxf_evidence_bytes(stream.getvalue().encode("ascii"))


@pytest.mark.parametrize(("layer", "expected"), [
    ("translation", (12, 21, 0)),
    ("rotation", (9, 22, 0)),
    ("scale", (14, 23, 0)),
    ("reflection", (8, 21, 0)),
    ("nested", (85, 206, 0)),
])
def test_fixture_reference_points(layer, expected):
    data = _FIXTURE.read_bytes()
    report = extract_dxf_evidence_bytes(data)
    assert report["drawing_units"]["status"] == "UNKNOWN"
    rows = report["observations"]
    anchors = [row for row in rows if row.get("raw_text") == "anchor"]
    assert len({row["occurrence_id"] for row in anchors}) == len(anchors)
    root_id = next(row["occurrence_id"] for row in rows if row["layer"] == layer)
    point = next(row for row in anchors if row["insert_chain"][0]["insert_id"] == root_id)
    assert point["layout_type"] == "MODELSPACE"
    assert point["position"] == point["source_position"]["insert"] == [3, 2, 0]
    assert point["position_status"] == "TRANSFORMED"
    assert point["layout_wcs_position"] == pytest.approx(expected)
    assert len(point["transform_chain"]) == (2 if layer == "nested" else 1)
    assert all(len(step["matrix44"]) == 16 for step in point["transform_chain"])
    assert report == extract_dxf_evidence_bytes(data)


def test_attribute_uses_owner_layout_and_definition_uses_block():
    rows = extract_dxf_evidence_bytes(_FIXTURE.read_bytes())["observations"]
    top = next(row for row in rows if row.get("raw_text") == "top attribute")
    nested = next(row for row in rows if row.get("raw_text") == "attribute")
    definition = next(
        row for row in rows if row["entity_type"] == "ATTDEF" and len(row["insert_chain"]) == 2
    )
    assert top["layout_wcs_position"] == [50, 60, 0]
    assert nested["layout_wcs_position"] == pytest.approx([73, 216, 0])
    assert nested["position"] == [8, 9, 0]
    assert nested["owner_insert_id"] == nested["insert_chain"][-1]["insert_id"]
    assert definition["layout_wcs_position"] == pytest.approx([85, 206, 0])


def test_unresolved_array_and_overflow_do_not_publish_points():
    report = extract_dxf_evidence_bytes(_FIXTURE.read_bytes())
    rows = report["observations"]
    for layer, reason in [
        ("external", "external_reference_not_loaded"), ("array", "array_not_expanded"),
    ]:
        row = next(row for row in rows if row["layer"] == layer)
        assert row["layout_wcs_position"] is None
        assert row["transform_limitations"] == [reason]
        assert not any(
            row["occurrence_id"] in [step["insert_id"] for step in child["insert_chain"]]
            for child in rows if child is not row
        )
    root = next(row for row in rows if row["layer"] == "overflow")
    point = next(
        row for row in rows
        if row.get("raw_text") == "anchor" and row["insert_chain"][0]["insert_id"] == root["occurrence_id"]
    )
    assert point["layout_wcs_position"] is None
    assert point["position_status"] == "UNSUPPORTED"
    assert not report["complete"]
    json.dumps(report, allow_nan=False)


def test_text_ocs_and_alignment_in_paperspace():
    drawing = ezdxf.new("R2000")
    drawing.paperspace().add_text("right", dxfattribs={
        "insert": (1, 2, 3), "align_point": (4, 5, 6), "halign": 2,
        "extrusion": (0, 0, -1),
    })
    drawing.paperspace().add_text("fit", dxfattribs={
        "insert": (1, 2, 3), "align_point": (4, 5, 6), "halign": 5,
    })
    right, fit = _report(drawing)["observations"]
    assert right["layout_type"] == "PAPERSPACE"
    assert right["source_position"]["insert"] == [1, 2, 3]
    assert right["source_position"]["alignment_point"] == [4, 5, 6]
    assert right["layout_wcs_position"] == [-4, 5, -6]
    assert fit["position_status"] == "NEEDS_REVIEW"
    assert fit["layout_wcs_position"] is None


def test_nonfinite_source_point_rejected():
    data = _FIXTURE.read_bytes().replace(b"10\n3\n20\n2\n", b"10\nnan\n20\n2\n", 1)
    assert data != _FIXTURE.read_bytes()
    with pytest.raises(ValueError, match="Nonfinite"):
        extract_dxf_evidence_bytes(data)


def test_cli_output_manifests_match_contents(tmp_path):
    subprocess.run(
        [
            sys.executable, "-m", "gateway.dxf_evidence_job", "--input-dir", str(_FIXTURE.parent),
            "--filename", _FIXTURE.name, "--output-dir", str(tmp_path),
        ],
        cwd=_FIXTURE.parents[2],
        check=True,
        timeout=30,
    )
    source = ArtifactManifest.model_validate_json((tmp_path / "dxf-input-manifest.json").read_bytes())
    manifest = ArtifactManifest.model_validate_json((tmp_path / "dxf-evidence-manifest.json").read_bytes())
    report = (tmp_path / "dxf-evidence.json").read_bytes()
    assert artifact_matches_content(source, _FIXTURE.read_bytes())
    assert artifact_matches_content(manifest, report)
    assert manifest.source_artifact_ids == (source.artifact_id,)
    assert json.loads(report)["source_artifact"] == source.model_dump(mode="json")
