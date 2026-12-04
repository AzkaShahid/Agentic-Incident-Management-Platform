# 🛡️ Sentinel AI — Agentic Incident Management Platform

Sentinel AI is a local-first, full-stack Agentic AI platform designed to automate infrastructure incident investigation, identify probable failure mechanisms, recommend controlled remediation, and verify service recovery with human oversight.

Built to demonstrate practical **Agentic AI, MCP, RAG, AI Automation, and AI Safety** in an enterprise-inspired environment.

## 🚀 Key Features

- **Autonomous Investigation:** LangGraph-powered agent with dynamic tool selection.
- **MCP Integration:** Five specialized tools for incident investigation.
- **Intelligent Diagnosis:** Evidence-linked analysis using local LLMs.
- **RAG Pipeline:** Semantic runbook retrieval using Qdrant.
- **AI Guardrails:** Deterministic validation and confidence grounding.
- **Human-in-the-Loop:** Approval and rejection workflows before remediation.
- **Controlled Automation:** Policy-based sandbox remediation.
- **Recovery Verification:** Before-and-after service metrics.
- **AI Observability:** Agent execution traces and persistent audit history.
- **Operations Dashboard:** Interactive incident management interface.

## 🛠️ Tech Stack

| Layer | Technologies |
|---|---|
| Agentic AI | LangGraph, MCP |
| LLM | Ollama, Qwen3 4B |
| RAG | Qdrant, Sentence Transformers |
| Backend | Python, FastAPI, Pydantic |
| Frontend | React, Vite, Lucide |
| Database | SQLite |
| Testing | Pytest, FastAPI TestClient |

## ⚙️ System Workflow

Incident Detection → AI Investigation → MCP Tool Execution → Runbook Retrieval → Grounded Diagnosis → Human Approval → Sandbox Remediation → Recovery Verification

## 📊 Evaluation Results

| Metric | Result |
|---|---:|
| Autonomous tool selection (INC-002) | 100% |
| Evidence coverage (INC-002) | 100% |
| Top-1 runbook retrieval (INC-002) | Correct |
| Additional synthetic classification scenarios | 7/7 passed |
| Verified automated tests | 89+ |
| Frontend production build | Successful |

Live agent evaluation results represent a single benchmark incident, while the additional scenarios evaluate deterministic classification.

## 💻 Local Installation

**Backend**

```bash
pip install -r requirements.txt
ollama pull qwen3:4b

python -m scripts.generate_sample_data
python -m scripts.index_runbooks
python -m uvicorn app.api:app --port 8000
```

**Frontend**

```bash
cd frontend
npm install
npm run dev
```

**Testing & Evaluation**

```bash
python -m pytest -q
python -m scripts.evaluate_unseen
python -m scripts.evaluate_agent --live
```

## 📸 Application Preview

![Operations Dashboard](dashboard.png)

![AI Investigation](issue_q.png)

![Recovery Verification](investigate.png)

![Recovery Verification](report.png)

![Recovery Verification](human_review.png)

![Recovery Verification](recovery.png)



## 🔒 Safety & Limitations

Sentinel AI separates probabilistic AI reasoning from deterministic execution. Remediation requires explicit human approval and operates exclusively within a simulated environment.

This project is an enterprise-inspired AI engineering prototype, not a production infrastructure management system.

---

Independently designed and developed as an end-to-end AI engineering project using local and open-source technologies.
