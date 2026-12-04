import json

from app.config import AGENT_REPORT_DIR

from app.database import (
    initialize_database,
    get_incident,
    get_audit_events,
    transition,
)

from app.incident_manager import (
    finalize_investigation,
    review_incident,
    remediate_incident,
)


def main():

    initialize_database()

    incident_id = "INC-001"

    incident = get_incident(incident_id)

    if incident["status"] != "OPEN":

        print(
            "Incident already processed:",
            incident["status"],
        )

        print(json.dumps(
            incident.get("recovery"),
            indent=2,
        ))

        return

    report_path = (
        AGENT_REPORT_DIR
        / f"{incident_id}_agent.json"
    )

    report = json.loads(
        report_path.read_text(
            encoding="utf-8"
        )
    )

    transition(
        incident_id,
        "OPEN",
        "INVESTIGATING",
        "SAVED_REPORT_IMPORTED",
    )

    incident = finalize_investigation(
        incident_id,
        report,
    )

    print("\n=== REMEDIATION PROPOSAL ===")

    print(json.dumps(
        incident["proposal"],
        indent=2,
    ))

    print("\nStatus:", incident["status"])

    print("\n=== UNAUTHORIZED EXECUTION TEST ===")

    try:

        remediate_incident(incident_id)

    except PermissionError as exc:

        print("Blocked successfully:", exc)

    confirmation = input(
        "\nApprove simulated remediation? "
        "Type YES: "
    )

    if confirmation != "YES":

        review_incident(
            incident_id,
            "REJECTED",
            "Demo Operator",
            "Operator rejected remediation",
        )

        print("Remediation rejected")
        return

    incident = review_incident(
        incident_id,
        "APPROVED",
        "Demo Operator",
        "Approved sandbox demonstration",
    )

    print("\nApproval:", incident["status"])

    incident = remediate_incident(
        incident_id
    )

    print("\n=== RECOVERY RESULTS ===")

    print(json.dumps(
        incident["recovery"],
        indent=2,
    ))

    print("\nFinal status:", incident["status"])

    print("\n=== AUDIT HISTORY ===")

    for event in get_audit_events(incident_id):

        print(
            event["created_at"],
            event["event"],
        )


if __name__ == "__main__":
    main()