import pytest

from scripts.generate_sample_data import generate
from app.log_analyzer import (
    load_logs,
    analyze_logs,
    investigate_logs,
)
from app.incident_classifier import classify_incident
from app.knowledge_base import KnowledgeBase
from app.investigator import investigate_incident


@pytest.fixture(scope="session", autouse=True)
def sample_data():
    generate()


@pytest.fixture(scope="session")
def kb(sample_data):
    knowledge_base = KnowledgeBase()
    knowledge_base.index_runbooks()

    yield knowledge_base

    knowledge_base.close()


@pytest.mark.parametrize(
    "incident_id, expected_errors",
    [
        ("INC-001", 18),
        ("INC-002", 12),
        ("INC-003", 15),
        ("INC-004", 10),
        ("INC-005", 0),
    ],
)
def test_error_count(incident_id, expected_errors):
    analysis = investigate_logs(incident_id)

    assert analysis.total_logs == 30
    assert analysis.error_count == expected_errors


@pytest.mark.parametrize(
    "incident_id, expected_severity",
    [
        ("INC-001", "P1"),
        ("INC-002", "P2"),
        ("INC-003", "P1"),
        ("INC-004", "P2"),
        ("INC-005", "P4"),
    ],
)
def test_severity(incident_id, expected_severity):
    analysis = investigate_logs(incident_id)

    result = classify_incident(analysis)

    assert result.severity == expected_severity


@pytest.mark.parametrize(
    "incident_id, expected_category",
    [
        ("INC-001", "DATABASE_FAILURE"),
        ("INC-002", "AUTHENTICATION_FAILURE"),
        ("INC-003", "RESOURCE_EXHAUSTION"),
        ("INC-004", "DEPENDENCY_FAILURE"),
        ("INC-005", "NO_FAILURE_DETECTED"),
    ],
)
def test_category(incident_id, expected_category):
    result = classify_incident(
        investigate_logs(incident_id)
    )

    assert result.category == expected_category


def test_empty_logs():
    analysis = analyze_logs([])

    assert analysis.total_logs == 0
    assert analysis.error_rate == 0

    result = classify_incident(analysis)

    assert result.category == "INSUFFICIENT_EVIDENCE"


def test_missing_incident():
    with pytest.raises(FileNotFoundError):
        load_logs("INC-999")


def test_payment_error_rate():
    analysis = investigate_logs("INC-001")

    assert analysis.error_rate == 60.0


def test_evidence_limit():
    analysis = investigate_logs("INC-001")

    assert len(analysis.evidence) == 5


def test_dominant_error():
    analysis = investigate_logs("INC-001")

    assert analysis.frequent_errors == {
        "DB_POOL_EXHAUSTED": 18
    }


@pytest.mark.parametrize(
    "query, expected_runbook",
    [
        (
            "Database connection pool exhausted",
            "RB-001",
        ),
        (
            "JWT token validation failed",
            "RB-002",
        ),
        (
            "Container memory limit exceeded",
            "RB-003",
        ),
        (
            "External shipping API timeout",
            "RB-004",
        ),
    ],
)
def test_runbook_retrieval(
    kb,
    query,
    expected_runbook,
):
    results = kb.search(query, top_k=1)

    assert results
    assert results[0].runbook.runbook_id == expected_runbook


def test_idempotent_indexing(kb):
    kb.index_runbooks()
    kb.index_runbooks()

    from app.config import COLLECTION_NAME

    count = kb.client.count(
        collection_name=COLLECTION_NAME,
        exact=True,
    ).count

    assert count == 5


@pytest.mark.parametrize(
    "incident_id",
    [
        "INC-001",
        "INC-002",
        "INC-003",
        "INC-004",
        "INC-005",
    ],
)
def test_investigation_pipeline(kb, incident_id):
    result = investigate_incident(
        incident_id,
        kb,
    )

    assert result["status"] == "INVESTIGATION_READY"
    assert result["incident"]["incident_id"] == incident_id
    assert len(result["retrieved_runbooks"]) == 3