"""F01: bind scoped independent geometry/CAD checks to actual evidence.

The existing public VerificationResult is reused. This is a two-check
profile, not the complete MFEB requirement matrix or regulatory approval.
"""

import hashlib
import json
from pathlib import Path

from building_ai.contracts.evidence import EvidenceReference
from building_ai.contracts.verification import VerificationResult, VerificationStatus
from building_ai.foundation.identifiers import derive_uuid
from building_ai.foundation.time_utils import utc_now

PROFILE = "rectangular_concept_geometry_and_dxf_v1"
CHECKS = (
    ("plan.geometry", "validation.json", "GEOMETRY_PASS"),
    ("plan.dxf", "dxf-validation.json", "DXF_PASS"),
)


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_verdict_bundle(model, brief, directory: Path, geometry, cad):
    """Construct the typed aggregate from independently produced reports."""
    problem_hash = hashlib.sha256(brief.model_dump_json().encode()).hexdigest()
    if model.brief_sha256 != problem_hash and geometry["status"] == "GEOMETRY_PASS":
        raise ValueError("Passing verdict cannot bind to a different original problem")
    digest, subject = model.digest(), model.design_version.version_id
    records = []
    for (check, filename, success), report in zip(CHECKS, (geometry, cad), strict=True):
        evidence = ()
        reason = None
        if report is None:
            status = VerificationStatus.BLOCKED
            reason = "Check not executed; no evidence"
        else:
            path = directory / filename
            if not path.is_file():
                raise ValueError("Missing verification evidence")
            if json.loads(path.read_text(encoding="utf-8")) != report:
                raise ValueError("Verification evidence differs from the supplied report")
            status = VerificationStatus.PASS if report["status"] == success else VerificationStatus.FAIL
            sha = _hash(path)
            evidence = (EvidenceReference(
                artifact_id=derive_uuid(subject, "evidence", check + ":" + sha),
                sha256_hex=sha, evidence_kind="plan.check_report", description=filename,
            ),)
        records.append(VerificationResult(
            verification_id=derive_uuid(subject, "check", check + ":" + digest),
            subject_id=subject, subject_kind="plan.design_version", check_id=check,
            check_version="1.0.0", status=status, summary=f"{check}: {status.value}",
            reason=reason, evidence_refs=evidence, evaluated_at=utc_now(),
        ).model_dump(mode="json"))
    aggregate = "FAIL" if any(r["status"] == "FAIL" for r in records) else (
        "PASS" if all(r["status"] == "PASS" for r in records) else "BLOCKED")
    return {"profile": PROFILE, "problem_hash": problem_hash, "model_digest": digest,
            "version_id": subject, "status": aggregate, "checks": records,
            "full_architectural_approval": False}


def validate_verdict_bundle(bundle, model, brief, directory, geometry, cad):
    """Recompute bindings/checks; timestamps are records, not identity."""
    expected = build_verdict_bundle(model, brief, directory, geometry, cad)
    actual = dict(bundle)
    actual["checks"] = [
        VerificationResult.model_validate(r).model_dump(mode="json")
        for r in bundle["checks"]
    ]
    for record in actual["checks"]:
        record.pop("evaluated_at")
    for record in expected["checks"]:
        record.pop("evaluated_at")
    if actual != expected:
        raise ValueError("Independent verification bundle differs from recomputed evidence")
    return actual["status"]
