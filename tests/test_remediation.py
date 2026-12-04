import pytest

from app import database

from app.database import (
    initialize_database,
    get_incident,
    get_audit_events,
    transition,
)

from app.remediation import (
    create_proposal,
    execute_sandbox,
    verify_recovery,
)

from app.incident_manager import (
    finalize_investigation,
    review_incident,
    remediate_incident,
)


SCENARIOS = [
    ("DATABASE_FAILURE", "payment-service"),
    ("AUTHENTICATION_FAILURE", "auth-service"),
    ("RESOURCE_EXHAUSTION", "inventory-service"),
    ("DEPENDENCY_FAILURE", "shipping-service"),
]


@pytest.fixture
def test_db(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "test.db",
    )

    initialize_database()

    return "INC-001"


def approval_for(proposal):

    return {
        "decision": "APPROVED",
        "reviewer": "Test Operator",
        "action": proposal["action"],
        "service": proposal["service"],
    }


def sample_report():

    return {
        "status": "DIAGNOSIS_COMPLETE",
        "observations": [
            {
                "tool_name": (
                    "classify_incident_severity"
                ),
                "success": True,
                "result": {
                    "category": "DATABASE_FAILURE",
                    "severity": "P1",
                },
            }
        ],
    }


def prepare_incident(incident_id):

    transition(
        incident_id,
        "OPEN",
        "INVESTIGATING",
        "TEST_STARTED",
    )

    return finalize_investigation(
        incident_id,
        sample_report(),
    )


@pytest.mark.parametrize(
    "category,service",
    SCENARIOS,
)
def test_supported_proposals(
    category,
    service,
):

    proposal = create_proposal(
        category,
        service,
    )

    assert proposal is not None

    assert proposal["requires_approval"]

    assert proposal["execution_mode"] == "SANDBOX"


def test_unsupported_category():

    assert create_proposal(
        "UNKNOWN_FAILURE",
        "payment-service",
    ) is None


def test_healthy_service_no_proposal():

    assert create_proposal(
        "NO_FAILURE_DETECTED",
        "notification-service",
    ) is None


def test_wrong_service_no_proposal():

    assert create_proposal(
        "DATABASE_FAILURE",
        "auth-service",
    ) is None


def test_missing_approval_blocked():

    proposal = create_proposal(
        "DATABASE_FAILURE",
        "payment-service",
    )

    with pytest.raises(PermissionError):

        execute_sandbox(
            proposal,
            None,
        )


def test_rejected_approval_blocked():

    proposal = create_proposal(
        "DATABASE_FAILURE",
        "payment-service",
    )

    approval = approval_for(proposal)

    approval["decision"] = "REJECTED"

    with pytest.raises(PermissionError):

        execute_sandbox(
            proposal,
            approval,
        )


def test_action_mismatch_blocked():

    proposal = create_proposal(
        "DATABASE_FAILURE",
        "payment-service",
    )

    approval = approval_for(proposal)

    approval["action"] = "DELETE_DATABASE"

    with pytest.raises(PermissionError):

        execute_sandbox(
            proposal,
            approval,
        )


def test_service_mismatch_blocked():

    proposal = create_proposal(
        "DATABASE_FAILURE",
        "payment-service",
    )

    approval = approval_for(proposal)

    approval["service"] = "auth-service"

    with pytest.raises(PermissionError):

        execute_sandbox(
            proposal,
            approval,
        )


def test_tampered_proposal_blocked():

    proposal = create_proposal(
        "DATABASE_FAILURE",
        "payment-service",
    )

    proposal["action"] = "DELETE_DATABASE"

    with pytest.raises(ValueError):

        execute_sandbox(
            proposal,
            approval_for(proposal),
        )


@pytest.mark.parametrize(
    "category,service",
    SCENARIOS,
)
def test_successful_recovery(
    category,
    service,
):

    proposal = create_proposal(
        category,
        service,
    )

    result = execute_sandbox(
        proposal,
        approval_for(proposal),
    )

    recovery = verify_recovery(result)

    assert recovery["verified"]

    assert recovery["after"]["status"] == "HEALTHY"


@pytest.mark.parametrize(
    "category,service",
    SCENARIOS,
)
def test_failed_recovery(
    category,
    service,
):

    proposal = create_proposal(
        category,
        service,
    )

    result = execute_sandbox(
        proposal,
        approval_for(proposal),
        force_failure=True,
    )

    recovery = verify_recovery(result)

    assert not recovery["verified"]

    assert recovery["status"] == "RECOVERY_FAILED"


def test_database_initialization(test_db):

    assert get_incident(
        test_db
    )["status"] == "OPEN"


def test_database_initialization_idempotent(test_db):

    initialize_database()

    events = get_audit_events(test_db)

    assert len(events) == 1


def test_invalid_transition(test_db):

    with pytest.raises(ValueError):

        transition(
            test_db,
            "APPROVED",
            "RESOLVED",
            "INVALID",
        )


def test_proposal_lifecycle(test_db):

    incident = prepare_incident(test_db)

    assert incident["status"] == (
        "AWAITING_APPROVAL"
    )

    assert incident["severity"] == "P1"


def test_execution_before_approval(test_db):

    prepare_incident(test_db)

    with pytest.raises(PermissionError):

        remediate_incident(test_db)


def test_approval_lifecycle(test_db):

    prepare_incident(test_db)

    incident = review_incident(
        test_db,
        "APPROVED",
        "Test Operator",
    )

    assert incident["status"] == "APPROVED"


def test_rejection_lifecycle(test_db):

    prepare_incident(test_db)

    incident = review_incident(
        test_db,
        "REJECTED",
        "Test Operator",
    )

    assert incident["status"] == "REJECTED"

    with pytest.raises(PermissionError):

        remediate_incident(test_db)


def test_duplicate_approval_blocked(test_db):

    prepare_incident(test_db)

    review_incident(
        test_db,
        "APPROVED",
        "Test Operator",
    )

    with pytest.raises(ValueError):

        review_incident(
            test_db,
            "APPROVED",
            "Another Operator",
        )


def test_complete_lifecycle(test_db):

    prepare_incident(test_db)

    review_incident(
        test_db,
        "APPROVED",
        "Test Operator",
    )

    incident = remediate_incident(test_db)

    assert incident["status"] == "RESOLVED"

    assert incident["recovery"]["verified"]


def test_duplicate_execution_blocked(test_db):

    prepare_incident(test_db)

    review_incident(
        test_db,
        "APPROVED",
        "Test Operator",
    )

    remediate_incident(test_db)

    with pytest.raises(PermissionError):

        remediate_incident(test_db)


def test_failed_lifecycle(test_db):

    prepare_incident(test_db)

    review_incident(
        test_db,
        "APPROVED",
        "Test Operator",
    )

    incident = remediate_incident(
        test_db,
        force_failure=True,
    )

    assert incident["status"] == "FAILED"

    assert not incident["recovery"]["verified"]


def test_audit_history(test_db):

    prepare_incident(test_db)

    review_incident(
        test_db,
        "APPROVED",
        "Test Operator",
    )

    remediate_incident(test_db)

    events = [
        event["event"]
        for event in get_audit_events(test_db)
    ]

    assert "REMEDIATION_APPROVED" in events

    assert "REMEDIATION_STARTED" in events

    assert "RECOVERY_VERIFIED" in events


def test_incomplete_investigation(test_db):

    transition(
        test_db,
        "OPEN",
        "INVESTIGATING",
        "TEST_STARTED",
    )

    incident = finalize_investigation(
        test_db,
        {
            "status": "HUMAN_REVIEW_REQUIRED",
            "observations": [],
        },
    )

    assert incident["status"] == "MANUAL_REVIEW"

    assert incident["proposal"] is None


def test_healthy_incident_closes(test_db):

    incident_id = "INC-005"

    transition(
        incident_id,
        "OPEN",
        "INVESTIGATING",
        "TEST_STARTED",
    )

    report = {
        "status": "DIAGNOSIS_COMPLETE",
        "observations": [
            {
                "tool_name": (
                    "classify_incident_severity"
                ),
                "success": True,
                "result": {
                    "category": "NO_FAILURE_DETECTED",
                    "severity": "P4",
                },
            },
            {
                "tool_name": "inspect_service_metrics",
                "success": True,
                "result": {
                    "status": "HEALTHY"
                },
            },
            {
                "tool_name": "analyze_incident_logs",
                "success": True,
                "result": {
                    "total_logs": 30,
                    "error_count": 0,
                    "warning_count": 0,
                },
            },
        ],
    }

    incident = finalize_investigation(
        incident_id,
        report,
    )

    assert incident["status"] == "CLOSED_NO_FAILURE"

    assert incident["proposal"] is None