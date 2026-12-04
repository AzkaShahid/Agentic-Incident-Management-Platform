import json
from datetime import datetime, timedelta, timezone

from app.config import LOG_DIR, RUNBOOK_DIR, INCIDENT_DIR


SCENARIOS = [
    {
        "id": "INC-001",
        "service": "payment-service",
        "title": "Payment processing outage",
        "description": "Customers cannot complete payments.",
        "code": "DB_POOL_EXHAUSTED",
        "message": "Database connection pool exhausted",
        "level": "CRITICAL",
        "count": 18,
    },
    {
        "id": "INC-002",
        "service": "auth-service",
        "title": "Authentication failures",
        "description": "Users receive unauthorized responses.",
        "code": "TOKEN_INVALID",
        "message": "JWT token validation failed",
        "level": "ERROR",
        "count": 12,
    },
    {
        "id": "INC-003",
        "service": "inventory-service",
        "title": "Inventory service unavailable",
        "description": "Inventory requests are failing.",
        "code": "OUT_OF_MEMORY",
        "message": "Container memory limit exceeded",
        "level": "CRITICAL",
        "count": 15,
    },
    {
        "id": "INC-004",
        "service": "shipping-service",
        "title": "Shipping integration degradation",
        "description": "Shipment requests are timing out.",
        "code": "UPSTREAM_TIMEOUT",
        "message": "External shipping API request timed out",
        "level": "ERROR",
        "count": 10,
    },
    {
        "id": "INC-005",
        "service": "notification-service",
        "title": "Possible notification outage",
        "description": "Monitoring alert requires investigation.",
        "code": None,
        "message": "Notification delivered successfully",
        "level": "INFO",
        "count": 0,
    },
]


RUNBOOKS = [
    {
        "runbook_id": "RB-001",
        "title": "Database connection pool exhaustion",
        "service": "payment-service",
        "symptoms": [
            "DB_POOL_EXHAUSTED",
            "Payment processing failures",
            "Database connection timeouts",
        ],
        "possible_causes": [
            "Connection leaks",
            "Long-running database queries",
            "Insufficient connection pool capacity",
        ],
        "remediation_steps": [
            "Inspect active database connections",
            "Identify long-running transactions",
            "Request approval to restart affected service",
            "Verify database connectivity and payment recovery",
        ],
        "requires_approval": True,
    },
    {
        "runbook_id": "RB-002",
        "title": "Authentication token validation failure",
        "service": "auth-service",
        "symptoms": [
            "TOKEN_INVALID",
            "JWT validation failure",
            "Unauthorized responses",
        ],
        "possible_causes": [
            "Expired signing keys",
            "Incorrect token configuration",
            "Clock synchronization problems",
        ],
        "remediation_steps": [
            "Inspect authentication configuration",
            "Verify token expiration and signing keys",
            "Request approval to refresh authentication configuration",
            "Verify successful login requests",
        ],
        "requires_approval": True,
    },
    {
        "runbook_id": "RB-003",
        "title": "Container memory exhaustion",
        "service": "inventory-service",
        "symptoms": [
            "OUT_OF_MEMORY",
            "Container memory limit exceeded",
            "Service unavailable",
        ],
        "possible_causes": [
            "Application memory leak",
            "Unexpected traffic increase",
            "Insufficient container memory",
        ],
        "remediation_steps": [
            "Inspect container memory utilization",
            "Identify abnormal memory growth",
            "Request approval to restart affected container",
            "Verify service health and memory usage",
        ],
        "requires_approval": True,
    },
    {
        "runbook_id": "RB-004",
        "title": "External API timeout",
        "service": "shipping-service",
        "symptoms": [
            "UPSTREAM_TIMEOUT",
            "External API latency",
            "Shipment request failures",
        ],
        "possible_causes": [
            "Third-party provider outage",
            "Network connectivity issue",
            "Upstream service overload",
        ],
        "remediation_steps": [
            "Check upstream provider availability",
            "Inspect network connectivity",
            "Request approval to activate fallback integration",
            "Verify shipment request success",
        ],
        "requires_approval": True,
    },
    {
        "runbook_id": "RB-005",
        "title": "Healthy service and false alarm verification",
        "service": "notification-service",
        "symptoms": [
            "Successful requests",
            "No errors detected",
            "Unconfirmed monitoring alert",
        ],
        "possible_causes": [
            "Temporary monitoring anomaly",
            "Incorrect alert threshold",
        ],
        "remediation_steps": [
            "Review recent application logs",
            "Verify service health",
            "Close alert if no failure is detected",
        ],
        "requires_approval": False,
    },
]


def generate():
    base_time = datetime.now(timezone.utc)

    for scenario in SCENARIOS:
        incident_id = scenario["id"]

        incident = {
            "incident_id": incident_id,
            "title": scenario["title"],
            "description": scenario["description"],
            "affected_services": [scenario["service"]],
            "reported_at": base_time.isoformat(),
        }

        logs = []

        for i in range(30):
            is_error = i >= 30 - scenario["count"]

            logs.append({
                "timestamp": (
                    base_time - timedelta(seconds=(30 - i) * 10)
                ).isoformat(),
                "service": scenario["service"],
                "level": scenario["level"] if is_error else "INFO",
                "message": (
                    scenario["message"]
                    if is_error
                    else "Request processed successfully"
                ),
                "error_code": scenario["code"] if is_error else None,
            })

        (INCIDENT_DIR / f"{incident_id}.json").write_text(
            json.dumps(incident, indent=2),
            encoding="utf-8",
        )

        (LOG_DIR / f"{incident_id}.json").write_text(
            json.dumps(logs, indent=2),
            encoding="utf-8",
        )

    (RUNBOOK_DIR / "runbooks.json").write_text(
        json.dumps(RUNBOOKS, indent=2),
        encoding="utf-8",
    )

    print(f"Generated {len(SCENARIOS)} incidents")
    print(f"Generated {len(SCENARIOS) * 30} log entries")
    print(f"Generated {len(RUNBOOKS)} runbooks")


if __name__ == "__main__":
    generate()