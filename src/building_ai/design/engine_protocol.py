"""Internal wire protocol v1, independent of public building contracts."""

import math
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EngineMessage(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    protocol_version: Literal["1.0"] = "1.0"
    request_id: str
    engine_id: str
    operation: Literal[
        "hello",
        "status",
        "capabilities",
        "run_sample",
        "cancel",
        "query",
        "validate",
        "convert",
        "solve",
        "result",
        "error",
    ]
    payload: dict[str, Any] = Field(default_factory=dict)
    status: Literal["REQUEST", "OK", "ERROR"] = "REQUEST"
    result: dict[str, Any] | None = None
    error: dict[str, str] | None = None
    artifact_manifest: list[dict[str, Any]] = Field(default_factory=list)
    execution_metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("request_id")
    @classmethod
    def valid_id(cls, value):
        if str(UUID(value)) != value:
            raise ValueError("Canonical UUID required")
        return value


def rectangle_dimensions(payload):
    """Validate the existing bounded rectangle operation's exact input shape."""
    if not isinstance(payload, dict) or set(payload) != {"width_m", "height_m"}:
        raise ValueError("Only rectangle dimensions accepted")
    values = tuple(payload[k] for k in ("width_m", "height_m"))
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not 0 < value <= 100
        or not math.isfinite(value)
        for value in values
    ):
        raise ValueError("Dimensions must be finite positive metres <=100")
    return values


def _validate_rectangle_result(sent, reply):
    width, height = rectangle_dimensions(sent.payload)
    result = reply.result
    if rectangle_dimensions(reply.payload) != (width, height):
        raise ValueError("Rectangle reply payload does not match request")
    dimensions = rectangle_dimensions(result.get("source_dimensions"))
    if dimensions != (width, height) or result.get("valid") is not True:
        raise ValueError("Rectangle result does not match requested dimensions")
    area = result.get("area_m2")
    expected = width * height
    if (
        isinstance(area, bool)
        or not isinstance(area, (int, float))
        or not 0 < area <= 10000
        or not math.isfinite(area)
        or expected <= 0
        or not math.isclose(area, expected, rel_tol=1e-12, abs_tol=0.0)
    ):
        raise ValueError("Rectangle area does not match requested dimensions")
    geometry = result.get("geometry")
    # The existing worker emits this exact ordered axis-aligned rectangle.
    expected_ring = [[0, 0], [width, 0], [width, height], [0, height], [0, 0]]
    if not isinstance(geometry, dict) or geometry.get("type") != "Polygon":
        raise ValueError("Rectangle result requires Polygon geometry")
    coordinates = geometry.get("coordinates")
    if coordinates != [expected_ring]:
        raise ValueError("Rectangle geometry does not match requested dimensions")
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        for point in coordinates[0]
        for value in point
    ):
        raise ValueError("Rectangle geometry coordinates must be numeric")


def request(engine, operation):
    from uuid import uuid4

    return EngineMessage(request_id=str(uuid4()), engine_id=engine, operation=operation)


def validate_reply(sent: EngineMessage, raw: bytes) -> EngineMessage:
    reply = EngineMessage.model_validate_json(raw)
    if (reply.request_id, reply.engine_id, reply.operation) != (
        sent.request_id,
        sent.engine_id,
        sent.operation,
    ):
        raise ValueError("Response correlation mismatch")
    if reply.status not in {"OK", "ERROR"}:
        raise ValueError("Response is not terminal")
    if reply.status == "OK" and (reply.result is None or reply.error is not None):
        raise ValueError("Success requires a result and no error")
    if reply.status == "ERROR" and (reply.error is None or reply.result is not None):
        raise ValueError("Failure requires error and no result")
    if reply.payload != sent.payload:
        raise ValueError("Response payload mismatch")
    if (
        reply.status == "OK"
        and sent.engine_id == "shapely"
        and sent.operation == "validate"
        and sent.payload
    ):
        _validate_rectangle_result(sent, reply)
    return reply
