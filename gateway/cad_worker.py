"""Fixed-purpose subprocess: validate, export, COM rebuild, reopen, verify."""

import argparse
import hashlib
import json
from pathlib import Path

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import BuildingPlan
from building_ai.design.autocad import AutoCADAdapter, CadAdapter
from building_ai.exporters.plan_files import write_dxf
from building_ai.verification.autocad import verify_autocad
from building_ai.verification.plan_check import verify_plan
from building_ai.verification.plan_dxf import verify_dxf


def execute(folder: Path, adapter: CadAdapter | None = None):
    model_path, brief_path = folder / "model.json", folder / "brief.json"
    protected = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (model_path, brief_path)
    }
    model = BuildingPlan.model_validate_json(model_path.read_bytes())
    brief = PlanBrief.model_validate_json(brief_path.read_bytes())
    geometry = verify_plan(model, brief)
    if geometry["status"] != "GEOMETRY_PASS":
        raise ValueError("Only independently accepted geometry may enter AutoCAD")
    source, dwg, readback = (
        folder / n for n in ("plan.dxf", "plan.dwg", "readback.dxf")
    )
    write_dxf(model, source)
    if verify_dxf(model, source)["status"] != "DXF_PASS":
        raise ValueError("DXF failed independent preflight")
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    evidence = (adapter or AutoCADAdapter()).build(source, dwg, readback)
    (folder / "readback.json").write_text(
        json.dumps(evidence, indent=2), encoding="utf-8"
    )
    checked = verify_autocad(model, source, readback, evidence)
    if before != hashlib.sha256(source.read_bytes()).hexdigest():
        checked["errors"].append("Source DXF changed")
        checked["status"] = "FAIL"
    for name, digest in protected.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            checked["errors"].append(f"Protected input changed: {name}")
            checked["status"] = "FAIL"
    if not dwg.is_file() or dwg.read_bytes()[:6] != b"AC1032":
        checked["status"] = "FAIL"
        checked["errors"].append("Expected real AutoCAD 2018+ DWG header")
    checked.update(
        geometry=geometry,
        version=evidence.get("version"),
        dwg=str(dwg.resolve()),
        mode="full rebuild in new DWG",
        input_sha256=protected,
        source_dxf_sha256=before,
        dwg_sha256=hashlib.sha256(dwg.read_bytes()).hexdigest(),
    )
    (folder / "verification.json").write_text(
        json.dumps(checked, indent=2), encoding="utf-8"
    )
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = execute(args.folder)
        if result["status"] != "PASS":
            raise ValueError("DWG verification failed; see verification.json")
    except Exception as error:  # noqa: BLE001 - COM has platform-specific error types
        # Only local CAD diagnostics; no environment, credentials or traceback dump.
        (args.folder / "error.json").write_text(
            json.dumps({"type": type(error).__name__, "message": str(error)[:2000]}),
            encoding="utf-8",
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
