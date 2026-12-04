import json

from app.config import INCIDENT_DIR
from app.models import Incident
from app.log_analyzer import investigate_logs
from app.incident_classifier import classify_incident
from app.knowledge_base import KnowledgeBase


def load_incident(incident_id: str) -> Incident:
    path = INCIDENT_DIR / f"{incident_id}.json"

    if not path.exists():
        raise FileNotFoundError(
            f"Incident {incident_id} not found"
        )

    return Incident.model_validate(
        json.loads(path.read_text(encoding="utf-8"))
    )


def investigate_incident(
    incident_id: str,
    kb: KnowledgeBase,
) -> dict:

    incident = load_incident(incident_id)

    analysis = investigate_logs(incident_id)

    classification = classify_incident(analysis)

    query = " ".join([
        incident.title,
        incident.description,
        *incident.affected_services,
        classification.category,
        *analysis.frequent_errors.keys(),
        *[log.message for log in analysis.evidence],
    ])

    runbooks = kb.search(query, top_k=3)

    return {
        "incident": incident.model_dump(mode="json"),
        "log_analysis": analysis.model_dump(mode="json"),
        "classification": classification.model_dump(),
        "retrieved_runbooks": [
            result.model_dump()
            for result in runbooks
        ],
        "status": "INVESTIGATION_READY",
    }