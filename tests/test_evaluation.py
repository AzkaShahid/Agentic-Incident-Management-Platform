import pytest

from app.agent_models import Diagnosis

from app.grounding import (
    apply_grounding_guardrails,
)

from app.evaluation import (
    percentage,
    evaluate_report,
    summarize_evaluations,
)

from scripts.evaluate_unseen import (
    get_scenarios,
)

from app.log_analyzer import analyze_logs

from app.incident_classifier import (
    classify_incident,
)


@pytest.fixture
def diagnosis():

    return Diagnosis(
        probable_root_cause="Connection leaks",
        confidence="HIGH",
        evidence_ids=["OBS-001"],
        alternative_causes=[],
        recommended_actions=[
            "Inspect database connections"
        ],
        requires_human_approval=False,
        limitations=[],
    )


def observations_for(category):

    return [
        {
            "observation_id": "OBS-001",

            "tool_name":
                "classify_incident_severity",

            "success": True,

            "result": {
                "category": category
            },
        }
    ]


@pytest.mark.parametrize(
    "scenario",
    get_scenarios(),
    ids=lambda item: item["name"],
)
def test_unseen_scenario(scenario):

    analysis = analyze_logs(
        scenario["logs"]
    )

    classification = classify_incident(
        analysis
    )

    assert classification.category == (
        scenario["category"]
    )

    assert classification.severity == (
        scenario["severity"]
    )


def test_percentage():

    assert percentage(4, 5) == 80.0


def test_zero_denominator():

    assert percentage(0, 0) == 0.0


def test_database_grounding(diagnosis):

    result = apply_grounding_guardrails(
        diagnosis,
        observations_for("DATABASE_FAILURE"),
        complete=True,
    )

    assert result.probable_root_cause == (
        "Database connection pool exhaustion"
    )

    assert result.confidence == "MEDIUM"


def test_unverified_hypothesis_preserved(
    diagnosis,
):

    result = apply_grounding_guardrails(
        diagnosis,
        observations_for("DATABASE_FAILURE"),
        complete=True,
    )

    assert any(
        "Connection leaks" in item
        for item in result.alternative_causes
    )


def test_authentication_grounding(diagnosis):

    result = apply_grounding_guardrails(
        diagnosis,
        observations_for(
            "AUTHENTICATION_FAILURE"
        ),
        complete=True,
    )

    assert result.probable_root_cause == (
        "JWT token validation failures"
    )

    assert result.confidence == "MEDIUM"


def test_incomplete_evidence(diagnosis):

    result = apply_grounding_guardrails(
        diagnosis,
        [],
        complete=False,
    )

    assert result.confidence == "LOW"


def test_approval_enforced(diagnosis):

    result = apply_grounding_guardrails(
        diagnosis,
        observations_for("DATABASE_FAILURE"),
        complete=True,
    )

    assert result.requires_human_approval


def test_healthy_service_grounding(diagnosis):

    result = apply_grounding_guardrails(
        diagnosis,
        observations_for(
            "NO_FAILURE_DETECTED"
        ),
        complete=True,
    )

    assert result.probable_root_cause == (
        "No service failure observed"
    )


def test_unknown_category_grounding(diagnosis):

    result = apply_grounding_guardrails(
        diagnosis,
        observations_for("UNKNOWN_FAILURE"),
        complete=True,
    )

    assert result.confidence == "LOW"


def test_empty_evaluation_summary():

    assert summarize_evaluations([]) == {
        "evaluated_incidents": 0
    }


def test_missing_evidence_reference():

    result = evaluate_report(
        "INC-001",
        {
            "observations": [],
            "diagnosis": {
                "evidence_ids": ["OBS-999"]
            },
        },
    )

    assert not result[
        "evidence_references_valid"
    ]


def test_missing_runbook():

    result = evaluate_report(
        "INC-001",
        {"observations": []},
    )

    assert not result[
        "top1_retrieval_correct"
    ]


def test_valid_evidence_reference():

    result = evaluate_report(
        "INC-001",
        {
            "observations": [
                {
                    "observation_id": "OBS-001",
                    "tool_name": "get_incident",
                    "success": True,
                    "result": {},
                }
            ],

            "diagnosis": {
                "evidence_ids": ["OBS-001"]
            },
        },
    )

    assert result[
        "evidence_references_valid"
    ]


def test_autonomous_selection_rate():

    result = evaluate_report(
        "INC-001",
        {
            "trace": [
                {
                    "event": "DECISION",
                    "source": "LOCAL_LLM",
                    "decision": {
                        "action": "CALL_TOOL"
                    },
                },
                {
                    "event": "DECISION",
                    "source": "RULE_BASED_FALLBACK",
                    "decision": {
                        "action": "CALL_TOOL"
                    },
                },
            ]
        },
    )

    assert result[
        "autonomous_tool_selection_percent"
    ] == 50.0