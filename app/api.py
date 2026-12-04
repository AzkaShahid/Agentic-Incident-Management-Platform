import re

from contextlib import asynccontextmanager

from fastapi import (
    FastAPI,
    HTTPException,
    BackgroundTasks,
)

from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field
from typing import Literal

from app.database import (
    initialize_database,
    list_incidents,
    get_incident,
    get_audit_events,
)

from app.incident_manager import (
    investigate_incident,
    review_incident,
    remediate_incident,
)


@asynccontextmanager
async def lifespan(app):

    initialize_database()

    yield


app = FastAPI(
    title="Sentinel AI",
    description=(
        "Agentic incident investigation "
        "and sandbox remediation platform"
    ),
    version="1.0.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ReviewRequest(BaseModel):

    decision: Literal["APPROVED", "REJECTED"]

    reviewer: str = Field(
        min_length=1,
        max_length=100,
    )

    comment: str = Field(
        default="",
        max_length=1000,
    )


def require_incident(incident_id):

    if not re.fullmatch(
        r"INC-\d{3}",
        incident_id,
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid incident ID",
        )

    try:

        return get_incident(incident_id)

    except LookupError:

        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )


@app.get("/api/health")
def health():

    return {
        "status": "healthy",
        "application": "Sentinel AI",
        "execution_mode": "SANDBOX",
    }


@app.get("/api/incidents")
def incidents():

    return list_incidents()


@app.get("/api/dashboard")
def dashboard():

    incidents = list_incidents()

    return {
        "total": len(incidents),

        "critical": sum(
            item["severity"] == "P1"
            for item in incidents
        ),

        "awaiting_approval": sum(
            item["status"] == "AWAITING_APPROVAL"
            for item in incidents
        ),

        "resolved": sum(
            item["status"] == "RESOLVED"
            for item in incidents
        ),

        "investigating": sum(
            item["status"] == "INVESTIGATING"
            for item in incidents
        ),

        "manual_review": sum(
            item["status"] == "MANUAL_REVIEW"
            for item in incidents
        ),
    }


@app.get("/api/incidents/{incident_id}")
def incident_details(incident_id: str):

    return require_incident(incident_id)


@app.get("/api/incidents/{incident_id}/audit")
def audit_history(incident_id: str):

    require_incident(incident_id)

    return get_audit_events(incident_id)


async def background_investigation(incident_id):

    try:

        await investigate_incident(incident_id)

    except ValueError:
        # A duplicate queued request may lose
        # the atomic OPEN -> INVESTIGATING transition.
        return


@app.post(
    "/api/incidents/{incident_id}/investigate",
    status_code=202,
)
def start_investigation(
    incident_id: str,
    background_tasks: BackgroundTasks,
):

    incident = require_incident(incident_id)

    if incident["status"] != "OPEN":

        raise HTTPException(
            status_code=409,
            detail="Incident is not open",
        )

    background_tasks.add_task(
        background_investigation,
        incident_id,
    )

    return {
        "incident_id": incident_id,
        "status": "QUEUED",
    }


@app.post("/api/incidents/{incident_id}/review")
def review(
    incident_id: str,
    request: ReviewRequest,
):

    require_incident(incident_id)

    try:

        return review_incident(
            incident_id,
            request.decision,
            request.reviewer,
            request.comment,
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        )


@app.post("/api/incidents/{incident_id}/remediate")
def remediate(incident_id: str):

    require_incident(incident_id)

    try:

        return remediate_incident(
            incident_id
        )

    except (PermissionError, ValueError) as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        )