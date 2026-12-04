import json
from collections import Counter

from app.config import LOG_DIR
from app.models import LogEntry, LogAnalysis


def load_logs(incident_id: str) -> list[LogEntry]:
    path = LOG_DIR / f"{incident_id}.json"

    if not path.exists():
        raise FileNotFoundError(
            f"No logs found for {incident_id}"
        )

    data = json.loads(path.read_text(encoding="utf-8"))

    return [LogEntry.model_validate(item) for item in data]


def analyze_logs(logs: list[LogEntry]) -> LogAnalysis:
    errors = [
        log for log in logs
        if log.level in ("ERROR", "CRITICAL")
    ]

    warnings = [
        log for log in logs
        if log.level == "WARNING"
    ]

    critical = [
        log for log in logs
        if log.level == "CRITICAL"
    ]

    error_patterns = Counter(
        log.error_code or log.message
        for log in errors
    )

    affected_services = sorted({
        log.service for log in errors
    })

    error_rate = (
        len(errors) / len(logs) * 100
        if logs else 0.0
    )

    evidence = sorted(
        errors,
        key=lambda log: log.timestamp,
        reverse=True,
    )[:5]

    return LogAnalysis(
        total_logs=len(logs),
        error_count=len(errors),
        warning_count=len(warnings),
        critical_count=len(critical),
        error_rate=round(error_rate, 2),
        affected_services=affected_services,
        frequent_errors=dict(error_patterns),
        evidence=evidence,
    )


def investigate_logs(incident_id: str) -> LogAnalysis:
    logs = load_logs(incident_id)
    return analyze_logs(logs)