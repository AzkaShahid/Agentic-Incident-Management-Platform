from copy import deepcopy

from app.service_metrics import get_service_metrics


ACTION_POLICIES = {

    "DATABASE_FAILURE": {
        "action": "RESTART_PAYMENT_SERVICE",
        "service": "payment-service",
        "description": (
            "Simulate restarting payment service "
            "to release exhausted connections."
        ),
        "risk": "MEDIUM",
        "changes": {
            "status": "HEALTHY",
            "active_db_connections": 20,
            "long_running_queries": 0,
            "average_latency_ms": 150,
        },
    },

    "AUTHENTICATION_FAILURE": {
        "action": "REFRESH_AUTH_CONFIGURATION",
        "service": "auth-service",
        "description": (
            "Simulate refreshing authentication "
            "configuration and signing keys."
        ),
        "risk": "MEDIUM",
        "changes": {
            "status": "HEALTHY",
            "token_validation_failure_percent": 0,
            "average_latency_ms": 100,
        },
    },

    "RESOURCE_EXHAUSTION": {
        "action": "RESTART_INVENTORY_CONTAINER",
        "service": "inventory-service",
        "description": (
            "Simulate restarting the unhealthy "
            "inventory container."
        ),
        "risk": "MEDIUM",
        "changes": {
            "status": "HEALTHY",
            "memory_percent": 35,
            "memory_growth_mb_per_minute": 0,
            "average_latency_ms": 120,
        },
    },

    "DEPENDENCY_FAILURE": {
        "action": "ENABLE_SHIPPING_FALLBACK",
        "service": "shipping-service",
        "description": (
            "Simulate routing requests through "
            "a healthy fallback provider."
        ),
        "risk": "MEDIUM",
        "changes": {
            "status": "HEALTHY",
            "upstream_latency_ms": 250,
            "upstream_timeout_percent": 0,
            "fallback_enabled": True,
        },
    },
}


def create_proposal(category, service):

    policy = ACTION_POLICIES.get(category)

    if policy is None:
        return None

    if policy["service"] != service:
        return None

    return {
        "category": category,
        "action": policy["action"],
        "service": service,
        "description": policy["description"],
        "risk": policy["risk"],
        "requires_approval": True,
        "execution_mode": "SANDBOX",
    }


def execute_sandbox(
    proposal,
    approval,
    force_failure=False,
):

    if not approval:
        raise PermissionError("Approval is required")

    if approval.get("decision") != "APPROVED":
        raise PermissionError("Action is not approved")

    if approval.get("action") != proposal.get("action"):
        raise PermissionError("Approval action mismatch")

    if approval.get("service") != proposal.get("service"):
        raise PermissionError("Approval service mismatch")

    policy = ACTION_POLICIES.get(
        proposal.get("category")
    )

    if policy is None:
        raise ValueError("Unsupported category")

    if (
        policy["action"] != proposal.get("action")
        or policy["service"] != proposal.get("service")
    ):
        raise ValueError("Action is outside policy")

    before = get_service_metrics(
        policy["service"]
    )

    after = deepcopy(before)

    if not force_failure:

        after.update(
            deepcopy(policy["changes"])
        )

    return {
        "action": policy["action"],
        "service": policy["service"],
        "execution_mode": "SANDBOX",
        "before": before,
        "after": after,
        "execution_success": not force_failure,
    }


def verify_recovery(result):

    after = result["after"]
    action = result["action"]

    checks = {
        "execution_success": (
            result["execution_success"] is True
        ),
        "service_healthy": (
            after["status"] == "HEALTHY"
        ),
    }

    if action == "RESTART_PAYMENT_SERVICE":

        checks["connection_pool_recovered"] = (
            after["active_db_connections"]
            / after["max_db_connections"]
            < 0.8
        )

        checks["latency_recovered"] = (
            after["average_latency_ms"] < 500
        )

    elif action == "REFRESH_AUTH_CONFIGURATION":

        checks["authentication_recovered"] = (
            after["token_validation_failure_percent"] < 1
        )

    elif action == "RESTART_INVENTORY_CONTAINER":

        checks["memory_recovered"] = (
            after["memory_percent"] < 80
        )

        checks["memory_growth_stopped"] = (
            after["memory_growth_mb_per_minute"] == 0
        )

    elif action == "ENABLE_SHIPPING_FALLBACK":

        checks["timeouts_recovered"] = (
            after["upstream_timeout_percent"] < 1
        )

        checks["fallback_enabled"] = (
            after.get("fallback_enabled") is True
        )

    else:

        checks["supported_action"] = False

    verified = all(checks.values())

    return {
        **result,
        "checks": checks,
        "verified": verified,
        "status": (
            "RECOVERY_VERIFIED"
            if verified
            else "RECOVERY_FAILED"
        ),
    }