import re
from functools import lru_cache

from mcp.server.fastmcp import FastMCP

from app.investigator import load_incident
from app.log_analyzer import investigate_logs
from app.incident_classifier import classify_incident
from app.knowledge_base import KnowledgeBase
from app.service_metrics import get_service_metrics


mcp = FastMCP("Sentinel AI")


def validate_incident_id(incident_id: str):

    if not re.fullmatch(r"INC-\d{3}", incident_id):
        raise ValueError("Invalid incident ID")


@lru_cache(maxsize=1)
def get_knowledge_base():
    return KnowledgeBase()


@mcp.tool()
def get_incident(incident_id: str) -> dict:
    """Retrieve incident details and affected services."""

    validate_incident_id(incident_id)

    incident = load_incident(incident_id)

    return incident.model_dump(mode="json")


@mcp.tool()
def analyze_incident_logs(incident_id: str) -> dict:
    """Analyze logs and retrieve error patterns and evidence."""

    validate_incident_id(incident_id)

    analysis = investigate_logs(incident_id)

    return analysis.model_dump(mode="json")


@mcp.tool()
def classify_incident_severity(
    incident_id: str,
) -> dict:
    """Calculate incident category and severity using business rules."""

    validate_incident_id(incident_id)

    analysis = investigate_logs(incident_id)

    classification = classify_incident(analysis)

    return classification.model_dump()


@mcp.tool()
def search_runbooks(
    query: str,
    top_k: int = 3,
) -> dict:
    """Search technical runbooks using semantic similarity."""

    if not query.strip():
        raise ValueError("Search query cannot be empty")

    if not 1 <= top_k <= 5:
        raise ValueError("top_k must be between 1 and 5")

    kb = get_knowledge_base()

    results = kb.search(
        query=query,
        top_k=top_k,
    )

    return {
        "query": query,
        "results": [
            item.model_dump(mode="json")
            for item in results
        ],
    }


@mcp.tool()
def inspect_service_metrics(service: str) -> dict:
    """Retrieve service health, resource usage and dependency metrics."""

    return get_service_metrics(service)


if __name__ == "__main__":

    try:
        mcp.run(transport="stdio")

    finally:
        if get_knowledge_base.cache_info().currsize:
            get_knowledge_base().close()