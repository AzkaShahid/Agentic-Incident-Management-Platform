from app.agent_models import Diagnosis


FAILURE_MECHANISMS = {

    "DATABASE_FAILURE":
        "Database connection pool exhaustion",

    "AUTHENTICATION_FAILURE":
        "JWT token validation failures",

    "RESOURCE_EXHAUSTION":
        "Container memory exhaustion",

    "DEPENDENCY_FAILURE":
        "Upstream dependency timeout",

    "NO_FAILURE_DETECTED":
        "No service failure observed",

    "INSUFFICIENT_EVIDENCE":
        "Insufficient operational evidence",
}


def apply_grounding_guardrails(
    diagnosis: Diagnosis,
    observations: list[dict],
    complete: bool,
) -> Diagnosis:

    successful = [
        item
        for item in observations
        if item.get("success")
    ]

    classification = next(
        (
            item["result"]
            for item in successful
            if item["tool_name"]
            == "classify_incident_severity"
        ),
        {},
    )

    category = classification.get(
        "category",
        "UNKNOWN_FAILURE",
    )

    mechanism = FAILURE_MECHANISMS.get(
        category,
        "Failure mechanism not established",
    )

    limitations = list(
        diagnosis.limitations
    )

    alternatives = list(
        diagnosis.alternative_causes
    )

    original_cause = (
        diagnosis.probable_root_cause
    )

    if not complete:

        confidence = "LOW"

        limitations.append(
            "Investigation evidence is incomplete."
        )

        root_cause = (
            "Root cause could not be established"
        )

    elif category == "NO_FAILURE_DETECTED":

        confidence = "MEDIUM"

        root_cause = mechanism

        limitations.append(
            "Healthy observed telemetry does not "
            "guarantee the absence of all failures."
        )

    elif category in FAILURE_MECHANISMS:

        confidence = (
            "LOW"
            if diagnosis.confidence == "LOW"
            else "MEDIUM"
        )

        root_cause = mechanism

        if (
            original_cause
            and original_cause.lower()
            != mechanism.lower()
        ):

            alternatives.insert(
                0,
                f"Unverified AI hypothesis: "
                f"{original_cause}",
            )

        limitations.append(
            "The underlying causal mechanism "
            "requires further engineering verification."
        )

    else:

        confidence = "LOW"

        root_cause = mechanism

        limitations.append(
            "No supported failure category established."
        )

    return diagnosis.model_copy(
        update={
            "probable_root_cause": root_cause,

            "confidence": confidence,

            "alternative_causes": list(
                dict.fromkeys(alternatives)
            ),

            "limitations": list(
                dict.fromkeys(limitations)
            ),

            "requires_human_approval": True,
        }
    )