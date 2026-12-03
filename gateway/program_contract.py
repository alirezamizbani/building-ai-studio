"""Versioned internal request and independent publication gate for general studies."""
from hashlib import sha256
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from building_ai.building_model.spatial_program import SpatialProgram
from building_ai.building_model.zoning import ZoningEnvelope
from building_ai.verification.program_check import verify_allocation
from building_ai.verification.zoning_check import verify_zoning


class StudyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    version: Literal[1] = 1
    program: SpatialProgram


class AllocationRequest(StudyRequest):
    kind: Literal["allocation"]


class ZoningRequest(StudyRequest):
    kind: Literal["zoning"]
    envelope: ZoningEnvelope
    allocation: dict
    alternatives: Annotated[list[dict], Field(max_length=2)]
    allow_reallocation: bool


class ChildRequest(StudyRequest):
    kind: Literal["child"]
    envelope: ZoningEnvelope


REQUEST = TypeAdapter(Annotated[AllocationRequest | ZoningRequest | ChildRequest,
                                Field(discriminator="kind")])


def _check_allocation(program, result):
    if result.get("problem_hash") != program.digest():
        raise ValueError("Allocation problem identity mismatch")
    if result.get("status") == "ALLOCATION_PASS":
        checked = verify_allocation(program, result)
        if checked["status"] != "PASS" or result.get("verification") != checked:
            raise ValueError("Allocation failed independent readback")
    elif result.get("floors"):
        raise ValueError("Unaccepted allocation contains geometry")


def check_publication(request, result):
    """Re-read the original typed request; never trust a child's PASS string."""
    program = request.program
    if isinstance(request, AllocationRequest):
        reports = result["results"]
        if [r["strategy"] for r in reports] != ["BALANCED", "GROUPED"]:
            raise ValueError("Missing allocation strategy")
        for report in reports:
            _check_allocation(program, report)
        return
    if result.get("status") != "ZONING_PASS":
        if result.get("floors") or result.get("alternatives"):
            raise ValueError("Unaccepted zoning contains geometry")
        if isinstance(request, ChildRequest) and result.get("status") == "CHILD_ALLOCATION_NOT_ACCEPTED":
            _check_allocation(program, result["allocation"])
        return
    if isinstance(request, ChildRequest):
        allocations = [result["child_allocation"]]
    else:
        allocations = [request.allocation, *(request.alternatives if request.allow_reallocation else [])]
    alternatives = result.get("alternatives", [])
    if not isinstance(alternatives, list) or len(alternatives) > 3:
        raise ValueError("Invalid zoning alternative matrix")
    if alternatives and any(result.get(key) != alternatives[0].get(key)
                            for key in ("problem_hash", "envelope", "floors", "allocation")):
        raise ValueError("Selected zoning differs from first alternative")
    for candidate in [result, *alternatives]:
        if candidate.get("architectural_plan") is not False:
            raise ValueError("Zoning cannot claim physical architectural design")
        if candidate.get("status") != "ZONING_PASS":
            raise ValueError("Unaccepted alternative")
        allocation = next((a for a in allocations if a["floors"] == candidate["allocation"]), None)
        if allocation is None:
            raise ValueError("Zoning allocation is not authorized")
        checked = verify_zoning(program, allocation, request.envelope, candidate)
        if checked["status"] != "PASS" or candidate.get("verification") != checked:
            raise ValueError("Zoning failed independent readback")


def digest_request(request):
    return sha256(request.model_dump_json().encode()).hexdigest()
