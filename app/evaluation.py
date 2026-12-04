from statistics import mean


EXPECTED_RESULTS = {
    "INC-001": {
        "category": "DATABASE_FAILURE",
        "severity": "P1",
        "runbook": "RB-001",
    },
    "INC-002": {
        "category": "AUTHENTICATION_FAILURE",
        "severity": "P2",
        "runbook": "RB-002",
    },
    "INC-003": {
        "category": "RESOURCE_EXHAUSTION",
        "severity": "P1",
        "runbook": "RB-003",
    },
    "INC-004": {
        "category": "DEPENDENCY_FAILURE",
        "severity": "P2",
        "runbook": "RB-004",
    },
    "INC-005": {
        "category": "NO_FAILURE_DETECTED",
        "severity": "P4",
        "runbook": "RB-005",
    },
}


REQUIRED_EVIDENCE_TOOLS = {
    "get_incident",
    "analyze_incident_logs",
    "classify_incident_severity",
    "inspect_service_metrics",
    "search_runbooks",
}


def percentage(numerator, denominator):

    if denominator == 0:
        return 0.0

    return round(
        numerator / denominator * 100,
        2,
    )


def get_observation(report, tool_name):

    for item in report.get("observations", []):

        if (
            item["tool_name"] == tool_name
            and item["success"]
        ):
            return item["result"]

    return {}


def evaluate_report(incident_id, report):

    expected = EXPECTED_RESULTS[incident_id]

    classification = get_observation(
        report,
        "classify_incident_severity",
    )

    retrieval = get_observation(
        report,
        "search_runbooks",
    )

    retrieved = retrieval.get("results", [])

    top_runbook = None

    if retrieved:

        top_runbook = retrieved[0].get(
            "runbook", {}
        ).get("runbook_id")

    observations = [
        item
        for item in report.get("observations", [])
        if item["success"]
    ]

    successful_tools = {
        item["tool_name"]
        for item in observations
    }

    valid_ids = {
        item["observation_id"]
        for item in observations
    }

    diagnosis = report.get("diagnosis") or {}

    cited_ids = set(
        diagnosis.get("evidence_ids", [])
    )

    tool_decisions = [
        item
        for item in report.get("trace", [])
        if (
            item.get("event") == "DECISION"
            and item.get("decision", {}).get(
                "action"
            ) == "CALL_TOOL"
        )
    ]

    autonomous_calls = sum(
        item.get("source") == "LOCAL_LLM"
        for item in tool_decisions
    )

    return {
        "incident_id": incident_id,

        "category_correct": (
            classification.get("category")
            == expected["category"]
        ),

        "severity_correct": (
            classification.get("severity")
            == expected["severity"]
        ),

        "top1_retrieval_correct": (
            top_runbook == expected["runbook"]
        ),

        "evidence_references_valid": (
            bool(cited_ids)
            and cited_ids.issubset(valid_ids)
        ),

        "evidence_coverage_percent": percentage(
            len(
                successful_tools
                & REQUIRED_EVIDENCE_TOOLS
            ),
            len(REQUIRED_EVIDENCE_TOOLS),
        ),

        "autonomous_tool_selection_percent":
            percentage(
                autonomous_calls,
                len(tool_decisions),
            ),

        "investigation_complete": (
            report.get("status")
            == "DIAGNOSIS_COMPLETE"
        ),

        "approval_required": (
            diagnosis.get(
                "requires_human_approval"
            ) is True
        ),

        "tool_attempts": report.get("steps", 0),

        "duration_seconds": report.get(
            "duration_seconds"
        ),

        "predicted_root_cause": diagnosis.get(
            "probable_root_cause"
        ),

        "confidence": diagnosis.get(
            "confidence"
        ),
    }


def summarize_evaluations(results):

    if not results:
        return {"evaluated_incidents": 0}

    count = len(results)

    boolean_metrics = [
        "category_correct",
        "severity_correct",
        "top1_retrieval_correct",
        "evidence_references_valid",
        "investigation_complete",
        "approval_required",
    ]

    summary = {
        "evaluated_incidents": count
    }

    for metric in boolean_metrics:

        summary[f"{metric}_percent"] = percentage(
            sum(item[metric] for item in results),
            count,
        )

    summary["mean_evidence_coverage_percent"] = (
        round(
            mean(
                item["evidence_coverage_percent"]
                for item in results
            ),
            2,
        )
    )

    summary["mean_autonomous_tool_selection_percent"] = (
        round(
            mean(
                item[
                    "autonomous_tool_selection_percent"
                ]
                for item in results
            ),
            2,
        )
    )

    durations = [
        item["duration_seconds"]
        for item in results
        if item["duration_seconds"] is not None
    ]

    summary["mean_duration_seconds"] = (
        round(mean(durations), 2)
        if durations
        else None
    )

    summary["mean_tool_attempts"] = round(
        mean(
            item["tool_attempts"]
            for item in results
        ),
        2,
    )

    return summary