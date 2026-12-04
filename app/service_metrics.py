from copy import deepcopy


SERVICE_METRICS = {
    "payment-service": {
        "status": "DEGRADED",
        "cpu_percent": 48,
        "memory_percent": 62,
        "active_db_connections": 100,
        "max_db_connections": 100,
        "long_running_queries": 14,
        "average_latency_ms": 4800,
        "recent_deployment": False,
    },

    "auth-service": {
        "status": "DEGRADED",
        "cpu_percent": 35,
        "memory_percent": 42,
        "token_validation_failure_percent": 40,
        "signing_key_rotated_recently": True,
        "clock_drift_seconds": 2,
        "average_latency_ms": 180,
        "recent_deployment": True,
    },

    "inventory-service": {
        "status": "UNHEALTHY",
        "cpu_percent": 78,
        "memory_percent": 98,
        "container_restarts": 7,
        "memory_growth_mb_per_minute": 120,
        "average_latency_ms": 3200,
        "recent_deployment": True,
    },

    "shipping-service": {
        "status": "DEGRADED",
        "cpu_percent": 25,
        "memory_percent": 38,
        "upstream_latency_ms": 15000,
        "upstream_timeout_percent": 33.33,
        "upstream_provider_status": "DEGRADED",
        "recent_deployment": False,
    },

    "notification-service": {
        "status": "HEALTHY",
        "cpu_percent": 18,
        "memory_percent": 32,
        "average_latency_ms": 95,
        "delivery_success_percent": 100,
        "recent_deployment": False,
    },
}


def get_service_metrics(service: str) -> dict:

    if service not in SERVICE_METRICS:
        raise ValueError(
            f"Unknown service: {service}"
        )

    return {
        "service": service,
        "source": "SIMULATED_TELEMETRY",
        **deepcopy(SERVICE_METRICS[service]),
    }