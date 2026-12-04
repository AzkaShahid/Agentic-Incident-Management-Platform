from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
LOG_DIR = DATA_DIR / "logs"
RUNBOOK_DIR = DATA_DIR / "runbooks"
INCIDENT_DIR = DATA_DIR / "incidents"
VECTOR_DIR = DATA_DIR / "vector_store"

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
COLLECTION_NAME = "sentinel_runbooks"

LLM_MODEL = "qwen3:4b"

for directory in [
    LOG_DIR,
    RUNBOOK_DIR,
    INCIDENT_DIR,
    VECTOR_DIR,
]:
    directory.mkdir(parents=True, exist_ok=True)
    
OLLAMA_URL = "http://localhost:11434"

LLM_TIMEOUT = 300

MAX_AGENT_STEPS = 6

AGENT_REPORT_DIR = DATA_DIR / "agent_reports"

AGENT_REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)
DATABASE_PATH = DATA_DIR / "sentinel.db"
EVALUATION_DIR = DATA_DIR / "evaluations"

EVALUATION_DIR.mkdir(
    parents=True,
    exist_ok=True,
)