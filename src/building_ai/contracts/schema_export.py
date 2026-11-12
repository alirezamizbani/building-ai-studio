"""Generate and check the versioned Foundation JSON Schema catalogs."""

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from pydantic.json_schema import JsonSchemaMode, JsonSchemaValue, models_json_schema

from building_ai.foundation.versioning import CONTRACT_SCHEMA_VERSION

from .agents import AgentResult, AgentTask
from .artifacts import ArtifactManifest
from .elements import ElementRecord, RelationRecord
from .evidence import EvidenceReference
from .geometry import (
    BoundingBox2D,
    LineSegment2D,
    Point2D,
    Point3D,
    Polygon2D,
    Polyline2D,
)
from .jobs import JobRecord
from .project import DesignCodeReference, ProjectSpec
from .site import SiteSpec
from .verification import VerificationResult

_SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"
_MODES: tuple[JsonSchemaMode, ...] = ("validation", "serialization")
_REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
_MODELS = (
    AgentResult,
    AgentTask,
    ArtifactManifest,
    BoundingBox2D,
    DesignCodeReference,
    ElementRecord,
    EvidenceReference,
    JobRecord,
    LineSegment2D,
    Point2D,
    Point3D,
    Polygon2D,
    Polyline2D,
    ProjectSpec,
    RelationRecord,
    SiteSpec,
    VerificationResult,
)


def build_catalog(mode: JsonSchemaMode) -> JsonSchemaValue:
    """Generate model references and definitions in a single Schema resource."""
    references, catalog = models_json_schema(
        [(model, mode) for model in _MODELS],
        title=f"Building AI Studio Foundation {CONTRACT_SCHEMA_VERSION} ({mode})",
    )
    return {
        "$schema": _SCHEMA_DIALECT,
        **catalog,
        "models": {model.__name__: references[(model, mode)] for model in _MODELS},
    }


def main(argv: Sequence[str] | None = None, *, root: Path = _REPOSITORY_ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true", help="Regenerate both catalogs.")
    action.add_argument("--check", action="store_true", help="Check both catalogs without writing.")
    args = parser.parse_args(argv)

    directory = root / "schemas" / "foundation" / CONTRACT_SCHEMA_VERSION
    if args.write:
        directory.mkdir(parents=True, exist_ok=True)

    failed = False
    for mode in _MODES:
        path = directory / f"{mode}.schema.json"
        content = (json.dumps(build_catalog(mode), ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        expected = content.encode("utf-8")
        if args.write:
            path.write_bytes(expected)
            print(f"Wrote {path.relative_to(root)}")
            continue
        try:
            actual = path.read_bytes()
        except FileNotFoundError:
            print(f"Missing schema: {path.relative_to(root)}")
            failed = True
            continue
        if actual != expected:
            print(f"Outdated schema: {path.relative_to(root)}")
            failed = True

    if failed:
        print("Regenerate with python -m building_ai.contracts.schema_export --write")
        return 1
    if args.check:
        print(f"Verified {len(_MODES)} schema catalogs for {len(_MODELS)} models")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
