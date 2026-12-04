from app.models import (
    LogAnalysis,
    IncidentClassification,
)


ERROR_CATEGORIES = {
    "DB_POOL_EXHAUSTED": "DATABASE_FAILURE",
    "TOKEN_INVALID": "AUTHENTICATION_FAILURE",
    "OUT_OF_MEMORY": "RESOURCE_EXHAUSTION",
    "UPSTREAM_TIMEOUT": "DEPENDENCY_FAILURE",
}


def classify_incident(
    analysis: LogAnalysis,
) -> IncidentClassification:

    if analysis.total_logs == 0:
        return IncidentClassification(
            category="INSUFFICIENT_EVIDENCE",
            severity="P3",
            confidence=0.0,
            reason="No logs available for investigation.",
        )

    if analysis.error_count == 0:
        if analysis.warning_count > 0:
            return IncidentClassification(
                category="SERVICE_WARNING",
                severity="P3",
                confidence=0.8,
                reason="Warnings detected without errors.",
            )

        return IncidentClassification(
            category="NO_FAILURE_DETECTED",
            severity="P4",
            confidence=0.9,
            reason="No errors detected in available logs.",
        )

    dominant_error = max(
        analysis.frequent_errors,
        key=analysis.frequent_errors.get,
    )

    category = ERROR_CATEGORIES.get(
        dominant_error,
        "UNKNOWN_FAILURE",
    )

    if (
        analysis.critical_count > 0
        or analysis.error_rate >= 50
    ):
        severity = "P1"

    elif analysis.error_rate >= 20:
        severity = "P2"

    else:
        severity = "P3"

    confidence = (
        0.9 if dominant_error in ERROR_CATEGORIES
        else 0.5
    )

    return IncidentClassification(
        category=category,
        severity=severity,
        confidence=confidence,
        reason=(
            f"Dominant error: {dominant_error}. "
            f"Error rate: {analysis.error_rate}%. "
            f"Critical events: {analysis.critical_count}."
        ),
    )