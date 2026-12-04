import json

from datetime import datetime, timezone

from app.models import LogEntry

from app.log_analyzer import analyze_logs

from app.incident_classifier import (
    classify_incident,
)

from app.config import EVALUATION_DIR


def make_logs(
    error_count=0,
    critical_count=0,
    warning_count=0,
    total=30,
    error_code=None,
):

    logs = []

    for index in range(total):

        if index < critical_count:

            level = "CRITICAL"

        elif index < (
            critical_count + error_count
        ):

            level = "ERROR"

        elif index < (
            critical_count
            + error_count
            + warning_count
        ):

            level = "WARNING"

        else:

            level = "INFO"

        logs.append(
            LogEntry(
                timestamp=datetime.now(
                    timezone.utc
                ),

                service="test-service",

                level=level,

                message=(
                    "Request processed successfully"
                    if level == "INFO"
                    else "Operational test event"
                ),

                error_code=(
                    error_code
                    if level in {
                        "ERROR",
                        "CRITICAL",
                    }
                    else None
                ),
            )
        )

    return logs


def get_scenarios():

    return [

        {
            "name": "Missing telemetry",
            "logs": [],
            "category": "INSUFFICIENT_EVIDENCE",
            "severity": "P3",
        },

        {
            "name": "Healthy service",
            "logs": make_logs(),
            "category": "NO_FAILURE_DETECTED",
            "severity": "P4",
        },

        {
            "name": "Warning-only degradation",
            "logs": make_logs(
                warning_count=8
            ),
            "category": "SERVICE_WARNING",
            "severity": "P3",
        },

        {
            "name": "Unknown infrastructure failure",
            "logs": make_logs(
                error_count=12,
                error_code="DISK_IO_FAILURE",
            ),
            "category": "UNKNOWN_FAILURE",
            "severity": "P2",
        },

        {
            "name": "Low-volume critical failure",
            "logs": make_logs(
                critical_count=1,
                error_code="DB_POOL_EXHAUSTED",
            ),
            "category": "DATABASE_FAILURE",
            "severity": "P1",
        },

        {
            "name": "Intermittent authentication errors",
            "logs": make_logs(
                error_count=3,
                error_code="TOKEN_INVALID",
            ),
            "category": "AUTHENTICATION_FAILURE",
            "severity": "P3",
        },

        {
            "name": "Severe upstream degradation",
            "logs": make_logs(
                error_count=20,
                error_code="UPSTREAM_TIMEOUT",
            ),
            "category": "DEPENDENCY_FAILURE",
            "severity": "P1",
        },
    ]


def evaluate_unseen():

    results = []

    for scenario in get_scenarios():

        analysis = analyze_logs(
            scenario["logs"]
        )

        classification = classify_incident(
            analysis
        )

        passed = (
            classification.category
            == scenario["category"]

            and classification.severity
            == scenario["severity"]
        )

        result = {
            "scenario": scenario["name"],

            "expected_category":
                scenario["category"],

            "actual_category":
                classification.category,

            "expected_severity":
                scenario["severity"],

            "actual_severity":
                classification.severity,

            "error_rate":
                analysis.error_rate,

            "passed": passed,
        }

        results.append(result)

        print(
            "PASS" if passed else "FAIL",
            "|",
            scenario["name"],
            "|",
            classification.category,
            "|",
            classification.severity,
        )

    return results


def main():

    results = evaluate_unseen()

    passed = sum(
        item["passed"]
        for item in results
    )

    report = {
        "total_scenarios": len(results),

        "passed": passed,

        "accuracy_percent": round(
            passed / len(results) * 100,
            2,
        ),

        "results": results,
    }

    print("\n=== UNSEEN SCENARIO RESULTS ===")

    print(json.dumps(
        report,
        indent=2,
    ))

    path = (
        EVALUATION_DIR
        / "unseen_scenarios.json"
    )

    path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()