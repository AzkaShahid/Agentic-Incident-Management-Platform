import json

from app.config import INCIDENT_DIR, DATA_DIR
from app.investigator import investigate_incident
from app.knowledge_base import KnowledgeBase


def main():
    kb = KnowledgeBase()

    output_dir = DATA_DIR / "investigations"
    output_dir.mkdir(exist_ok=True)

    try:
        for path in sorted(INCIDENT_DIR.glob("*.json")):
            incident_id = path.stem

            result = investigate_incident(
                incident_id,
                kb,
            )

            incident = result["incident"]
            analysis = result["log_analysis"]
            classification = result["classification"]

            print("\n" + "=" * 55)
            print(f"Incident: {incident_id}")
            print(f"Title: {incident['title']}")
            print(f"Category: {classification['category']}")
            print(f"Severity: {classification['severity']}")
            print(f"Error rate: {analysis['error_rate']}%")
            print(f"Errors: {analysis['frequent_errors']}")

            print("\nRetrieved Runbooks:")

            for item in result["retrieved_runbooks"]:
                runbook = item["runbook"]

                print(
                    f"  {runbook['runbook_id']} | "
                    f"{runbook['title']} | "
                    f"Score: {item['relevance_score']}"
                )

            output_path = output_dir / f"{incident_id}.json"

            output_path.write_text(
                json.dumps(result, indent=2),
                encoding="utf-8",
            )

            print(f"\nSaved: {output_path.name}")

    finally:
        kb.close()


if __name__ == "__main__":
    main()