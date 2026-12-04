import asyncio

from app.agent import SentinelAgent
from app.mcp_client import SentinelMCPClient

from app.database import (
    get_incident,
    transition,
    utc_now,
)

from app.remediation import (
    create_proposal,
    execute_sandbox,
    verify_recovery,
)


# Local Qdrant storage cannot safely be opened
# by multiple MCP processes simultaneously.
investigation_lock = asyncio.Lock()


def find_observation(report, tool_name):

    for observation in report.get(
        "observations", []
    ):

        if (
            observation["tool_name"] == tool_name
            and observation["success"]
        ):
            return observation["result"]

    return {}


def finalize_investigation(
    incident_id,
    report,
):

    incident = get_incident(incident_id)

    classification = find_observation(
        report,
        "classify_incident_severity",
    )

    metrics = find_observation(
        report,
        "inspect_service_metrics",
    )

    logs = find_observation(
        report,
        "analyze_incident_logs",
    )

    category = classification.get(
        "category",
        "UNKNOWN",
    )

    severity = classification.get(
        "severity",
        "UNKNOWN",
    )

    fields = {
        "investigation": report,
        "severity": severity,
    }

    if report.get("status") != "DIAGNOSIS_COMPLETE":

        return transition(
            incident_id,
            "INVESTIGATING",
            "MANUAL_REVIEW",
            "INVESTIGATION_INCOMPLETE",
            **fields,
        )

    if category == "NO_FAILURE_DETECTED":

        healthy = (
            metrics.get("status") == "HEALTHY"
            and logs.get("total_logs", 0) > 0
            and logs.get("error_count") == 0
            and logs.get("warning_count") == 0
        )

        return transition(
            incident_id,
            "INVESTIGATING",
            (
                "CLOSED_NO_FAILURE"
                if healthy
                else "MANUAL_REVIEW"
            ),
            (
                "NO_FAILURE_OBSERVED"
                if healthy
                else "HEALTH_EVIDENCE_INCONSISTENT"
            ),
            **fields,
        )

    proposal = create_proposal(
        category,
        incident["service"],
    )

    if proposal is None:

        return transition(
            incident_id,
            "INVESTIGATING",
            "MANUAL_REVIEW",
            "NO_SUPPORTED_REMEDIATION",
            **fields,
        )

    return transition(
        incident_id,
        "INVESTIGATING",
        "AWAITING_APPROVAL",
        "REMEDIATION_PROPOSED",
        details={
            "action": proposal["action"]
        },
        proposal=proposal,
        **fields,
    )


async def investigate_incident(incident_id):

    transition(
        incident_id,
        "OPEN",
        "INVESTIGATING",
        "INVESTIGATION_STARTED",
    )

    try:

        async with investigation_lock:

            async with SentinelMCPClient() as client:

                agent = SentinelAgent(client)

                report = await agent.investigate(
                    incident_id
                )

        return finalize_investigation(
            incident_id,
            report,
        )

    except Exception as exc:

        return transition(
            incident_id,
            "INVESTIGATING",
            "MANUAL_REVIEW",
            "INVESTIGATION_FAILED",
            details={"error": str(exc)},
        )


def review_incident(
    incident_id,
    decision,
    reviewer,
    comment="",
):

    incident = get_incident(incident_id)

    if incident["status"] != "AWAITING_APPROVAL":
        raise ValueError(
            "Incident is not awaiting approval"
        )

    if decision not in {"APPROVED", "REJECTED"}:
        raise ValueError("Invalid decision")

    if not reviewer.strip():
        raise ValueError("Reviewer is required")

    proposal = incident["proposal"]

    approval = {
        "decision": decision,
        "reviewer": reviewer.strip(),
        "comment": comment,
        "action": proposal["action"],
        "service": proposal["service"],
        "reviewed_at": utc_now(),
    }

    return transition(
        incident_id,
        "AWAITING_APPROVAL",
        decision,
        f"REMEDIATION_{decision}",
        details=approval,
        approval=approval,
    )


def remediate_incident(
    incident_id,
    force_failure=False,
):

    incident = get_incident(incident_id)

    if incident["status"] != "APPROVED":
        raise PermissionError(
            "Approved incident required"
        )

    transition(
        incident_id,
        "APPROVED",
        "REMEDIATING",
        "REMEDIATION_STARTED",
    )

    current_status = "REMEDIATING"

    try:

        result = execute_sandbox(
            incident["proposal"],
            incident["approval"],
            force_failure=force_failure,
        )

        transition(
            incident_id,
            "REMEDIATING",
            "VERIFYING",
            "SANDBOX_EXECUTION_COMPLETED",
            recovery=result,
        )

        current_status = "VERIFYING"

        recovery = verify_recovery(result)

        return transition(
            incident_id,
            "VERIFYING",
            (
                "RESOLVED"
                if recovery["verified"]
                else "FAILED"
            ),
            recovery["status"],
            details={
                "checks": recovery["checks"]
            },
            recovery=recovery,
        )

    except Exception as exc:

        return transition(
            incident_id,
            current_status,
            "FAILED",
            "REMEDIATION_ERROR",
            details={"error": str(exc)},
        )