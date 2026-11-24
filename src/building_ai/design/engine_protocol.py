"""Internal wire protocol v1, independent of public building contracts."""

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
    return reply
