import json
import subprocess
import sys
from io import StringIO
from pathlib import Path

import ezdxf
import pytest

from building_ai.contracts.artifacts import ArtifactManifest, artifact_matches_content
from building_ai.drawing import extract_evidence as evidence

_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE = _ROOT / "gateway/fixtures/symbol-evidence-r2000.dxf"


def _bytes(drawing):
    stream = StringIO()
    drawing.write(stream)
    return stream.getvalue().encode("cp1252")


def test_fixture_preserves_text_and_provenance():
    data = _FIXTURE.read_bytes()
    report = evidence.extract_dxf_evidence_bytes(data)
    assert report == evidence.extract_dxf_evidence_bytes(data)
    assert report["dxf_version"] == "AC1015"
    assert report["counts"] == {"TEXT": 3, "MTEXT": 1, "INSERT": 5, "ATTRIB": 2, "ATTDEF": 2}
    rows = report["observations"]
    assert any(x.get("raw_text") == "Plan note" for x in rows)
    mtext = next(x for x in rows if x["entity_type"] == "MTEXT")
    assert r"\P" in mtext["raw_text"]
    assert mtext["readable_text"] == "سلام\nخط دوم"
    inserts = {x["layer"]: x for x in rows if x.get("block_name") == "SHARED"}
    assert set(inserts) == {"MECH", "ELEC"}
    assert inserts["MECH"]["occurrence_id"] != inserts["ELEC"]["occurrence_id"]
    for layer, value in [("MECH", "M-1"), ("ELEC", "E-1")]:
        insert = inserts[layer]
        attribute = next(x for x in rows if x["owner_insert_id"] == insert["occurrence_id"])
        assert attribute["raw_text"] == value and attribute["tag"] == "CODE"
        assert insert["transform"]["scale"] == [2, 3, 1]
        assert insert["transform"]["rotation_degrees"] == 30
    definitions = [x for x in rows if x["entity_type"] == "ATTDEF"]
    assert all(x["constant"] and x["owner_insert_id"] is None for x in definitions)
    nested = [x for x in rows if x.get("raw_text") == "nested"]
    assert len({x["occurrence_id"] for x in nested}) == 2
    assert all([step["block"] for step in x["insert_chain"]] == ["SHARED", "INNER"] for x in nested)
    assert all(x["coordinate_system"] == "BLOCK_OCS" for x in nested)
    external = next(x for x in rows if x["observation_type"] == "XREF")
    assert external["reference_status"] == "UNRESOLVED_EXTERNAL"
    assert "private" not in json.dumps(report)
    assert not report["complete"]


def test_paperspace_is_separate():
    drawing = ezdxf.new("R2000")
    drawing.paperspace().add_text("paper")
    report = evidence.extract_dxf_evidence_bytes(_bytes(drawing))
    assert report["observations"][0]["layout"] == drawing.paperspace().name
    assert report["observations"][0]["layout_type"] == "PAPERSPACE"


@pytest.mark.parametrize("case", ["cycle", "depth", "budget", "array"])
def test_expansion_limits_are_explicit(case, monkeypatch):
    drawing = ezdxf.new("R2000")
    if case == "budget":
        monkeypatch.setattr(evidence, "_MAX_OBSERVATIONS", 2)
        for _ in range(3):
            drawing.modelspace().add_text("bounded")
        reason = "observation_budget"
    else:
        parent = drawing.modelspace()
        count = 9 if case == "depth" else 1
        for index in range(count):
            name = f"Block{index}"
            insert = parent.add_blockref(name, (0, 0))
            parent = drawing.blocks.new(name)
        if case == "cycle":
            parent.add_blockref("Block0", (0, 0))
        if case == "array":
            insert.dxf.row_count = 2
        reason = {"cycle": "block_cycle", "depth": "depth_limit", "array": "array_not_expanded"}[case]
    report = evidence.extract_dxf_evidence_bytes(_bytes(drawing))
    assert not report["complete"]
    assert report["limitations"][reason] == 1
    assert len(report["observations"]) <= (2 if case == "budget" else 8)


@pytest.mark.parametrize("data", [b"broken", _FIXTURE.read_bytes().replace(
    b"10\n1\n20\n2\n", b"10\nnan\n20\n2\n", 1
)])
def test_invalid_input(data):
    with pytest.raises(ValueError):
        evidence.extract_dxf_evidence_bytes(data)


def test_cli_manifests_and_no_overwrite(tmp_path):
    for expected in (0, 1):
        result = subprocess.run(
            [
                sys.executable, "-m", "gateway.dxf_evidence_job", "--input-dir",
                str(_FIXTURE.parent), "--filename", _FIXTURE.name, "--output-dir", str(tmp_path),
            ],
            cwd=_ROOT,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode == expected, result.stderr
    source = ArtifactManifest.model_validate_json((tmp_path / "dxf-input-manifest.json").read_bytes())
    output = ArtifactManifest.model_validate_json(
        (tmp_path / "dxf-evidence-manifest.json").read_bytes()
    )
    report = (tmp_path / "dxf-evidence.json").read_bytes()
    assert output.source_artifact_ids == (source.artifact_id,)
    assert artifact_matches_content(source, _FIXTURE.read_bytes())
    assert artifact_matches_content(output, report)
    assert json.loads(report)["source_artifact"] == source.model_dump(mode="json")
