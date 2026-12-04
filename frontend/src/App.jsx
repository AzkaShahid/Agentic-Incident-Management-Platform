import { useEffect, useState } from "react";

import {
  ShieldCheck,
  Activity,
  AlertTriangle,
  Clock,
  CheckCircle2,
  Layers,
  RefreshCw,
  Play,
  Terminal,
  ArrowRight,
  XCircle,
} from "lucide-react";

import "./App.css";

const API = "http://localhost:8000/api";

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || "Request failed")
    );
  }

  return data;
}

function Status({ value }) {
  return (
    <span className={`status ${value?.toLowerCase()}`}>
      {value?.replaceAll("_", " ")}
    </span>
  );
}

function StatCard({ label, value, Icon, color }) {
  return (
    <div className="stat-card">
      <div className="stat-header">
        <span>{label}</span>
        <Icon size={19} style={{ color }} />
      </div>
      <strong style={{ color }}>{value ?? 0}</strong>
    </div>
  );
}

function Recovery({ recovery }) {
  if (!recovery?.before || !recovery?.after) return null;

  const metrics = Object.keys(recovery.after).filter(
    (key) =>
      typeof recovery.after[key] === "number" &&
      typeof recovery.before[key] === "number" &&
      recovery.before[key] !== recovery.after[key]
  );

  return (
    <section className="panel">
      <h3>Recovery verification</h3>

      <div className="recovery-grid">
        {metrics.map((key) => (
          <div className="metric" key={key}>
            <span>{key.replaceAll("_", " ")}</span>

            <div className="metric-values">
              <strong className="red">
                {recovery.before[key]}
              </strong>

              <ArrowRight size={16} />

              <strong className="green">
                {recovery.after[key]}
              </strong>
            </div>
          </div>
        ))}
      </div>

      {Object.entries(recovery.checks || {}).map(
        ([key, passed]) => (
          <div className="check-row" key={key}>
            {passed ? (
              <CheckCircle2 size={17} className="green" />
            ) : (
              <XCircle size={17} className="red" />
            )}

            <span>{key.replaceAll("_", " ")}</span>
          </div>
        )
      )}

      <p className="muted">
        Sandbox simulation — not live production metrics.
      </p>
    </section>
  );
}

export default function App() {
  const [incidents, setIncidents] = useState([]);
  const [summary, setSummary] = useState({});
  const [selectedId, setSelectedId] = useState("INC-001");
  const [detail, setDetail] = useState(null);
  const [audit, setAudit] = useState([]);
  const [reviewer, setReviewer] = useState("");
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [online, setOnline] = useState(false);

  async function refresh() {
    const [items, stats] = await Promise.all([
      request("/incidents"),
      request("/dashboard"),
    ]);

    setIncidents(items);
    setSummary(stats);
    setOnline(true);
  }

  useEffect(() => {
    let active = true;
    let running = false;

    async function poll() {
      if (running) return;
      running = true;

      try {
        const [items, stats, selected, events] =
          await Promise.all([
            request("/incidents"),
            request("/dashboard"),
            request(`/incidents/${selectedId}`),
            request(`/incidents/${selectedId}/audit`),
          ]);

        if (active) {
          setIncidents(items);
          setSummary(stats);
          setDetail(selected);
          setAudit(events);
          setOnline(true);
        }
      } catch (err) {
        if (active) {
          setOnline(false);
          setError(err.message);
        }
      } finally {
        running = false;
      }
    }

    poll();

    const timer = setInterval(poll, 3000);

    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [selectedId]);

  async function perform(action, body) {
    const incidentId = selectedId;

    setBusy(true);
    setError("");

    try {
      await request(
        `/incidents/${incidentId}/${action}`,
        {
          method: "POST",
          ...(body ? { body: JSON.stringify(body) } : {}),
        }
      );

      await refresh();

      const [updated, events] = await Promise.all([
        request(`/incidents/${incidentId}`),
        request(`/incidents/${incidentId}/audit`),
      ]);

      setDetail(updated);
      setAudit(events);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const report = detail?.investigation;
  const diagnosis = report?.diagnosis;
  const proposal = detail?.proposal;

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="logo">
            <ShieldCheck size={28} />
          </div>
          <div>
            <h2>SENTINEL</h2>
            <small>AI OPERATIONS</small>
          </div>
        </div>

        <div className="nav-item active">
          <Activity size={18} />
          Operations
        </div>

        <div className="sidebar-bottom">
          <span className="green">● SANDBOX MODE</span>
          <p>Local AI infrastructure</p>
          <small>LangGraph · MCP · Qwen3</small>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <p className="eyebrow">INCIDENT COMMAND CENTER</p>
            <h1>Operations overview</h1>
            <p className="muted">
              Investigate, authorize and verify recovery.
            </p>
          </div>

          <div className="header-actions">
            <span className={online ? "green" : "red"}>
              ● {online ? "ONLINE" : "OFFLINE"}
            </span>

            <button
              className="secondary"
              onClick={() =>
                refresh().catch((err) => setError(err.message))
              }
            >
              <RefreshCw size={16} />
              Refresh
            </button>
          </div>
        </header>

        {error && (
          <div className="error-banner">
            {error}
            <button onClick={() => setError("")}>
              Dismiss
            </button>
          </div>
        )}

        <div className="stats">
          <StatCard
            label="Total incidents"
            value={summary.total}
            Icon={Layers}
            color="#e2e8f0"
          />

          <StatCard
            label="Critical incidents"
            value={summary.critical}
            Icon={AlertTriangle}
            color="#fb7185"
          />

          <StatCard
            label="Pending approval"
            value={summary.awaiting_approval}
            Icon={Clock}
            color="#fbbf24"
          />

          <StatCard
            label="Resolved"
            value={summary.resolved}
            Icon={CheckCircle2}
            color="#34d399"
          />
        </div>

        <section className="panel">
          <div className="section-heading">
            <h3>Incident queue</h3>
            <span className="muted">
              {incidents.length} incidents
            </span>
          </div>

          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Incident</th>
                  <th>Service</th>
                  <th>Severity</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {incidents.map((item) => (
                  <tr
                    key={item.incident_id}
                    className={
                      selectedId === item.incident_id
                        ? "selected"
                        : ""
                    }
                    onClick={() => {
                      if (!busy) {
                        setSelectedId(item.incident_id);
                        setDetail(null);
                        setAudit([]);
                        setComment("");
                      }
                    }}
                  >
                    <td>
                      <small>{item.incident_id}</small>
                      <div>{item.title}</div>
                    </td>

                    <td>{item.service}</td>

                    <td>
                      <span
                        className={`severity ${item.severity}`}
                      >
                        {item.severity}
                      </span>
                    </td>

                    <td>
                      <Status value={item.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {detail && detail.incident_id === selectedId && (
          <>
            <section className="panel incident-heading">
              <div>
                <p className="eyebrow">{detail.incident_id}</p>
                <h2>{detail.title}</h2>
                <p className="muted">{detail.service}</p>
              </div>

              <Status value={detail.status} />

              {detail.status === "OPEN" && (
                <button
                  disabled={busy}
                  onClick={() => perform("investigate")}
                >
                  <Play size={16} />
                  Start investigation
                </button>
              )}
            </section>

            {detail.status === "INVESTIGATING" && (
              <div className="info-banner">
                <Activity size={20} />
                Agent investigation in progress.
                Local inference may take several minutes.
              </div>
            )}

            {diagnosis && (
              <div className="detail-grid">
                <section className="panel">
                  <h3>AI investigation report</h3>

                  <p className="eyebrow">
                    PROBABLE ROOT CAUSE
                  </p>

                  <h2>{diagnosis.probable_root_cause}</h2>

                  <p>
                    Confidence:{" "}
                    <strong className="amber">
                      {diagnosis.confidence}
                    </strong>
                  </p>

                  <h4>Evidence references</h4>

                  <div className="tags">
                    {diagnosis.evidence_ids?.map((id) => (
                      <span key={id}>{id}</span>
                    ))}
                  </div>

                  <h4>Recommended actions</h4>

                  <ul>
                    {diagnosis.recommended_actions?.map(
                      (action, i) => (
                        <li key={i}>{action}</li>
                      )
                    )}
                  </ul>

                  <h4>Alternative causes</h4>

                  <ul>
                    {diagnosis.alternative_causes?.map(
                      (cause, i) => (
                        <li key={i}>{cause}</li>
                      )
                    )}
                  </ul>

                  <h4>Limitations</h4>

                  <ul className="muted">
                    {diagnosis.limitations?.map(
                      (item, i) => (
                        <li key={i}>{item}</li>
                      )
                    )}
                  </ul>
                </section>

                <section className="panel">
                  <h3>
                    <Terminal size={18} />
                    Agent execution trace
                  </h3>

                  {report.trace?.map((event, i) => (
                    <div className="trace" key={i}>
                      <span className="trace-dot" />

                      <div>
                        <small>
                          {event.source || event.event}
                        </small>

                        <p>
                          {event.decision?.tool_name ||
                            event.tool ||
                            event.decision?.action ||
                            event.event}
                        </p>

                        <span className="muted">
                          {event.decision?.reason ||
                            event.observation_id ||
                            event.status ||
                            event.error}
                        </span>
                      </div>
                    </div>
                  ))}
                </section>
              </div>
            )}

            {report?.observations && (
              <section className="panel">
                <h3>Collected evidence</h3>

                {report.observations.map((item) => (
                  <details key={item.observation_id}>
                    <summary>
                      {item.observation_id} —{" "}
                      {item.tool_name}
                    </summary>

                    <pre>
                      {JSON.stringify(item.result, null, 2)}
                    </pre>
                  </details>
                ))}
              </section>
            )}

            {proposal && (
              <section className="panel approval-panel">
                <h3>
                  <ShieldCheck size={20} />
                  Controlled remediation
                </h3>

                <h2>{proposal.action}</h2>
                <p>{proposal.description}</p>

                <p className="amber">
                  Risk: {proposal.risk} · Sandbox only
                </p>

                {detail.status === "AWAITING_APPROVAL" && (
                  <>
                    <input
                      placeholder="Reviewer name"
                      value={reviewer}
                      onChange={(e) =>
                        setReviewer(e.target.value)
                      }
                    />

                    <textarea
                      placeholder="Approval or rejection comment"
                      value={comment}
                      onChange={(e) =>
                        setComment(e.target.value)
                      }
                    />

                    <div className="button-row">
                      <button
                        disabled={busy || !reviewer.trim()}
                        onClick={() =>
                          perform("review", {
                            decision: "APPROVED",
                            reviewer,
                            comment,
                          })
                        }
                      >
                        <CheckCircle2 size={17} />
                        Approve action
                      </button>

                      <button
                        className="danger-button"
                        disabled={busy || !reviewer.trim()}
                        onClick={() =>
                          perform("review", {
                            decision: "REJECTED",
                            reviewer,
                            comment,
                          })
                        }
                      >
                        Reject
                      </button>
                    </div>
                  </>
                )}

                {detail.approval && (
                  <p className="muted">
                    {detail.approval.decision} by{" "}
                    {detail.approval.reviewer}
                  </p>
                )}

                {detail.status === "APPROVED" && (
                  <button
                    disabled={busy}
                    onClick={() => perform("remediate")}
                  >
                    <Play size={17} />
                    Execute approved remediation
                  </button>
                )}
              </section>
            )}

            <Recovery recovery={detail.recovery} />

            <section className="panel">
              <h3>Audit history</h3>

              {audit.map((event) => (
                <div className="audit-row" key={event.id}>
                  <CheckCircle2 size={16} className="green" />

                  <div>
                    <strong>
                      {event.event.replaceAll("_", " ")}
                    </strong>

                    <small>
                      {new Date(
                        event.created_at
                      ).toLocaleString()}
                    </small>
                  </div>
                </div>
              ))}
            </section>
          </>
        )}

        <footer>
          Sentinel AI · Agentic incident intelligence ·
          Simulated infrastructure
        </footer>
      </main>
    </div>
  );
}