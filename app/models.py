from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LogEntry(BaseModel):
    timestamp: datetime
    service: str
    level: Literal["INFO", "WARNING", "ERROR", "CRITICAL"]
    message: str
    error_code: str | None = None


class Incident(BaseModel):
    incident_id: str
    title: str
    description: str
    affected_services: list[str]
    reported_at: datetime


class Runbook(BaseModel):
    runbook_id: str
    title: str
    service: str
    symptoms: list[str]
    possible_causes: list[str]
    remediation_steps: list[str]
    requires_approval: bool = True


class LogAnalysis(BaseModel):
    total_logs: int
    error_count: int
    warning_count: int
    critical_count: int
    error_rate: float
    affected_services: list[str]
    frequent_errors: dict[str, int]
    evidence: list[LogEntry]


class IncidentClassification(BaseModel):
    category: str
    severity: Literal["P1", "P2", "P3", "P4"]
    confidence: float = Field(ge=0, le=1)
    reason: str


class RetrievedRunbook(BaseModel):
    runbook: Runbook
    relevance_score: float