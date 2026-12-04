import pytest

from fastapi.testclient import TestClient

from app.api import app

from app import database

from app.database import transition

from app.incident_manager import (
    finalize_investigation,
)


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "api_test.db",
    )

    with TestClient(app) as test_client:

        yield test_client


def prepare_incident():

    transition(
        "INC-001",
        "OPEN",
        "INVESTIGATING",
        "TEST_INVESTIGATION_STARTED",
    )

    finalize_investigation(
        "INC-001",
        {
            "status": "DIAGNOSIS_COMPLETE",

            "observations": [
                {
                    "tool_name":
                        "classify_incident_severity",

                    "success": True,

                    "result": {
                        "category":
                            "DATABASE_FAILURE",

                        "severity": "P1",
                    },
                }
            ],
        },
    )


def test_health_endpoint(client):

    response = client.get("/api/health")

    assert response.status_code == 200

    assert response.json()[
        "execution_mode"
    ] == "SANDBOX"


def test_incident_list(client):

    response = client.get(
        "/api/incidents"
    )

    assert response.status_code == 200

    assert len(response.json()) == 5


def test_dashboard(client):

    response = client.get(
        "/api/dashboard"
    )

    assert response.status_code == 200

    assert response.json()["total"] == 5


def test_incident_details(client):

    response = client.get(
        "/api/incidents/INC-001"
    )

    assert response.status_code == 200


def test_unknown_incident(client):

    response = client.get(
        "/api/incidents/INC-999"
    )

    assert response.status_code == 404


def test_invalid_incident_id(client):

    response = client.get(
        "/api/incidents/invalid"
    )

    assert response.status_code == 400


def test_unapproved_execution(client):

    response = client.post(
        "/api/incidents/INC-001/remediate"
    )

    assert response.status_code == 409


def test_invalid_approval_decision(client):

    response = client.post(
        "/api/incidents/INC-001/review",
        json={
            "decision": "EXECUTE",
            "reviewer": "Test Operator",
        },
    )

    assert response.status_code == 422


def test_approval_without_investigation(client):

    response = client.post(
        "/api/incidents/INC-001/review",
        json={
            "decision": "APPROVED",
            "reviewer": "Test Operator",
        },
    )

    assert response.status_code == 409


def test_complete_api_lifecycle(client):

    prepare_incident()

    response = client.post(
        "/api/incidents/INC-001/review",
        json={
            "decision": "APPROVED",
            "reviewer": "Test Operator",
        },
    )

    assert response.status_code == 200

    response = client.post(
        "/api/incidents/INC-001/remediate"
    )

    assert response.status_code == 200

    assert response.json()["status"] == (
        "RESOLVED"
    )

    assert response.json()["recovery"][
        "verified"
    ]


def test_rejected_execution(client):

    prepare_incident()

    response = client.post(
        "/api/incidents/INC-001/review",
        json={
            "decision": "REJECTED",
            "reviewer": "Test Operator",
        },
    )

    assert response.status_code == 200

    response = client.post(
        "/api/incidents/INC-001/remediate"
    )

    assert response.status_code == 409


def test_audit_endpoint(client):

    response = client.get(
        "/api/incidents/INC-001/audit"
    )

    assert response.status_code == 200

    assert response.json()[0]["event"] == (
        "INCIDENT_CREATED"
    )