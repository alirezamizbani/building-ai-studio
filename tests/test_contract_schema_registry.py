import json

import pytest

from building_ai.contracts.schema_export import build_catalog, main
from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

_EXPECTED_MODELS = {
    "SiteSpec",
    "ProjectSpec",
    "DesignCodeReference",
    "Point2D",
    "Point3D",
    "LineSegment2D",
    "Polyline2D",
    "Polygon2D",
    "BoundingBox2D",
    "ElementRecord",
    "RelationRecord",
    "JobRecord",
    "AgentTask",
    "AgentResult",
    "ArtifactManifest",
    "EvidenceReference",
    "VerificationResult",
}


def _references(value):
    if isinstance(value, dict):
        if "$ref" in value:
            yield value["$ref"]
        for child in value.values():
            yield from _references(child)
    elif isinstance(value, list):
        for child in value:
            yield from _references(child)


@pytest.mark.parametrize("mode", ["validation", "serialization"])
def test_catalog_names_and_references_resolve(mode):
    catalog = build_catalog(mode)
    assert catalog["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert set(catalog["models"]) == _EXPECTED_MODELS
    assert "$ref" not in catalog

    for name, reference in catalog["models"].items():
        assert reference == {"$ref": f"#/$defs/{name}"}
        assert catalog["$defs"][name]["type"] == "object"

    for reference in _references(catalog):
        assert reference.startswith("#/$defs/")
        pointer = reference.removeprefix("#/").split("/")
        target = catalog
        for token in pointer:
            target = target[token.replace("~1", "/").replace("~0", "~")]
        assert isinstance(target, dict)


def test_catalog_modes_describe_different_decimal_representations():
    validation = build_catalog("validation")["$defs"]["Point2D"]["properties"]["x"]
    serialization = build_catalog("serialization")["$defs"]["Point2D"]["properties"]["x"]
    assert {option["type"] for option in validation["anyOf"]} == {"number", "string"}
    assert serialization["type"] == "string"


def test_repeated_writes_are_byte_identical_and_check_passes(tmp_path):
    directory = tmp_path / "schemas" / "foundation" / CONTRACT_SCHEMA_VERSION
    assert main(["--write"], root=tmp_path) == 0
    first = {path.name: path.read_bytes() for path in directory.iterdir()}
    assert set(first) == {"validation.schema.json", "serialization.schema.json"}
    assert main(["--write"], root=tmp_path) == 0
    assert {path.name: path.read_bytes() for path in directory.iterdir()} == first
    for content in first.values():
        assert content.endswith(b"\n")
        parsed = json.loads(content.decode("utf-8"))
        assert list(parsed) == sorted(parsed)
    assert main(["--check"], root=tmp_path) == 0


def test_check_detects_missing_and_stale_catalogs_without_writing(tmp_path, capsys):
    directory = tmp_path / "schemas" / "foundation" / CONTRACT_SCHEMA_VERSION
    assert main(["--check"], root=tmp_path) == 1
    assert not directory.exists()
    assert "Missing schema" in capsys.readouterr().out

    assert main(["--write"], root=tmp_path) == 0
    changed = directory / "serialization.schema.json"
    unchanged = directory / "validation.schema.json"
    unchanged_before = unchanged.read_bytes()
    changed.write_bytes(b"{}\n")

    assert main(["--check"], root=tmp_path) == 1
    assert changed.read_bytes() == b"{}\n"
    assert unchanged.read_bytes() == unchanged_before
    assert "Outdated schema" in capsys.readouterr().out
