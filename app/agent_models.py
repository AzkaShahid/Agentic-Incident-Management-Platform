from typing import Literal, TypedDict, Any

from pydantic import BaseModel, Field


class AgentDecision(BaseModel):
    action: Literal["CALL_TOOL", "FINISH"]

    tool_name: str | None = None

    arguments: dict[str, Any] = Field(
        default_factory=dict
    )

    reason: str


class ToolObservation(BaseModel):
    observation_id: str

    tool_name: str

    arguments: dict[str, Any]

    result: dict[str, Any]

    success: bool = True


class Diagnosis(BaseModel):
    probable_root_cause: str

    confidence: Literal["LOW", "MEDIUM", "HIGH"]

    evidence_ids: list[str]

    alternative_causes: list[str]

    recommended_actions: list[str]

    requires_human_approval: bool = True

    limitations: list[str]


class AgentState(TypedDict, total=False):
    incident_id: str

    goal: str

    observations: list[dict]

    available_tools: list[dict]

    decision: dict

    trace: list[dict]

    steps: int

    diagnosis: dict

    status: str