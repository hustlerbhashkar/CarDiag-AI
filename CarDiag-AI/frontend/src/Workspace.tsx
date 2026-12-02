import {
  Activity,
  Bookmark,
  CarFront,
  CheckCheck,
  History as Clock,
  ScanLine,
  Trash2,
} from "lucide-react";
import { useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { KB, Row, Stats, Vehicle } from "./types";
import { api, dateTime, err, pretty, systems, vehicleName } from "./types";
import { Alert, Empty, Load, PageTitle, useData } from "./ui";
export function RowList({
  rows,
  onDelete,
  open = true,
}: {
  rows: Row[];
  onDelete?: (id: string) => void;
  open?: boolean;
}) {
  return (
    <div className="rows">
      {rows.map((r) => (
        <div className="row" key={r.id}>
          <span className="row-icon">
            <ScanLine size={19} />
          </span>
          <div className="row-main">
            {open ? (
              <a href={"#/report/" + r.id}>{r.title}</a>
            ) : (
              <strong>{r.title}</strong>
            )}
            <small>
              {vehicleName(r.vehicle)} · {r.category} · {dateTime(r.created)}
            </small>
          </div>
          <span className="tag">{r.confidence || "—"}</span>
          {onDelete && (
            <button
              className="icon-btn"
              aria-label={"Delete " + r.title}
              onClick={() => onDelete(r.id)}
            >
              <Trash2 size={16} />
            </button>
          )}
        </div>
      ))}
    </div>
  );
}
export function Dashboard() {
  const { data: s, error } = useData<Stats>("/dashboard/stats"),
    v = useData<Vehicle[]>("/vehicles");
  return (
    <>
      <PageTitle
        tag="Workspace overview"
        title="Diagnostic dashboard"
        sub="Review your activity, vehicle profiles and recent findings."
      />
      <div className="actions">
        <a href="#/diagnosis" className="btn">
          <ScanLine size={17} />
          Start Diagnosis
        </a>
        <a href="#/history" className="btn outline">
          <Clock size={17} />
          Saved history
        </a>
      </div>
      {!s ? (
        <Load error={error} />
      ) : (
        <>
          <div className="stats">
            {[
              [Activity, "Completed sessions", s.total],
              [CheckCheck, "Supported findings", s.conclusive],
              [Bookmark, "Saved reports", s.saved],
            ].map(([I, n, v]) => {
              const Icon = I as typeof Activity;
              return (
                <div className="panel stat" key={String(n)}>
                  <Icon />
                  <span>{String(n)}</span>
                  <b>{String(v)}</b>
                </div>
              );
            })}
          </div>
          <div className="split">
            <div className="panel">
              <h2>Session activity</h2>
              <p className="smallprint">
                Completed consultations · last 7 days (UTC)
              </p>
              <div className="chart">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={s.trend}
                    margin={{ left: -23, right: 10, top: 10, bottom: 0 }}
                  >
                    <defs>
                      <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
                        <stop
                          offset="0%"
                          stopColor="#10d4e4"
                          stopOpacity={0.4}
                        />
                        <stop
                          offset="100%"
                          stopColor="#10d4e4"
                          stopOpacity={0}
                        />
                      </linearGradient>
                    </defs>
                    <CartesianGrid
                      vertical={false}
                      stroke="#24354a"
                      strokeDasharray="3 5"
                    />
                    <XAxis
                      dataKey="date"
                      tickFormatter={(d) => d.slice(-2)}
                      tick={{ fill: "#a5b3c4", fontSize: 12 }}
                    />
                    <YAxis
                      allowDecimals={false}
                      domain={[0, "auto"]}
                      tick={{ fill: "#a5b3c4", fontSize: 12 }}
                    />
                    <Tooltip
                      contentStyle={{
                        background: "#102131",
                        borderColor: "#365161",
                      }}
                    />
                    <Area
                      dataKey="sessions"
                      type="linear"
                      stroke="#19d6e6"
                      fill="url(#area)"
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="panel">
              <h2>Frequent faults</h2>
              {s.frequent.length ? (
                <ol className="rank">
                  {s.frequent.map(([n, v]) => (
                    <li key={n}>
                      <span>{n}</span>
                      <b>{v}</b>
                    </li>
                  ))}
                </ol>
              ) : (
                <p>Supported faults will appear here after a consultation.</p>
              )}
            </div>
          </div>
          <div className="panel">
            <div className="panel-head">
              <h2>Recent activity</h2>
              <a className="text-btn" href="#/history">
                Saved history
              </a>
            </div>
            {s.recent.length ? (
              <RowList rows={s.recent} />
            ) : (
              <Empty title="No completed diagnoses yet">
                Start a consultation to generate your first diagnostic report.
              </Empty>
            )}
          </div>
          <div className="panel">
            <div className="panel-head">
              <h2>
                <CarFront />
                My vehicles
              </h2>
              <a href="#/vehicles" className="text-btn">
                Manage vehicles
              </a>
            </div>
            {!v.data ? (
              <Load error={v.error} />
            ) : v.data.length ? (
              <ul className="plain-list">
                {v.data.map((x) => (
                  <li key={x.id}>
                    {vehicleName(x)}{" "}
                    <span className="muted">
                      {" "}
                      · {x.fuel} · {x.km.toLocaleString()} km
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p>No vehicles saved yet.</p>
            )}
          </div>
        </>
      )}
    </>
  );
}
export function HistoryPage() {
  const { data, error, reload } = useData<Row[]>("/diagnosis/history");
  const [remove, setRemove] = useState(""),
    [message, show] = useState(""),
    [busy, work] = useState(false);
  async function confirm() {
    work(true);
    try {
      await api("/diagnosis/" + remove, "DELETE");
      setRemove("");
      reload();
    } catch (e) {
      show(err(e));
    } finally {
      work(false);
    }
  }
  return (
    <>
      <PageTitle
        tag="Diagnostic archive"
        title="Saved history"
        sub="Reopen a saved report and inspect its original reasoning trace."
      />
      {message && <Alert>{message}</Alert>}
      {remove && (
        <div className="panel">
          <h3>Permanently delete this report?</h3>
          <p>
            The session, its report and reasoning trace will be removed from
            this workspace.
          </p>
          <div className="actions">
            <button className="btn danger" onClick={confirm} disabled={busy}>
              Delete report
            </button>
            <button className="btn outline" onClick={() => setRemove("")}>
              Cancel
            </button>
          </div>
        </div>
      )}
      <div className="panel">
        {!data ? (
          <Load error={error} />
        ) : data.length ? (
          <RowList rows={data} onDelete={setRemove} />
        ) : (
          <Empty title="Your history is empty" icon={Clock}>
            Select Save to history on a diagnostic report to keep it here.
          </Empty>
        )}
      </div>
    </>
  );
}
export function Knowledge() {
  const { data, error } = useData<KB>("/knowledge-base");
  const [filter, setFilter] = useState(""),
    [system, setSystem] = useState("");
  const rules = data?.rules
    .filter(
      (r) =>
        (!system || r.categories.includes(system)) &&
        [
          r.code,
          r.target,
          data.faults.find((f) => f.key === r.target)?.name,
          ...Object.keys(r.conditions),
        ]
          .join(" ")
          .toLowerCase()
          .includes(filter.toLowerCase()),
    )
    .sort((a, b) => a.code.localeCompare(b.code, undefined, { numeric: true }));
  return (
    <>
      <PageTitle
        tag="Expert system"
        title="Knowledge base"
        sub="Explore the production rules that power each consultation."
      />
      <div className="panel">
        <div className="filters">
          <label>
            Search rules
            <input
              placeholder="Rule ID, fault or symptom"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
          </label>
          <label>
            Subsystem
            <select value={system} onChange={(e) => setSystem(e.target.value)}>
              <option value="">All subsystems</option>
              {systems.slice(0, -1).map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
        </div>
        {!data ? (
          <Load error={error} />
        ) : (
          <>
            <p className="smallprint">{rules?.length} matching rules</p>
            {rules?.map((r) => (
              <details key={r.code} className="rule-detail">
                <summary>
                  <code>{r.code}</code>
                  <b>
                    {data.faults.find((f) => f.key === r.target)?.name ||
                      pretty(r.target)}
                  </b>
                  <span className="tag">CF {r.cf.toFixed(2)}</span>
                </summary>
                <p>
                  <b>IF </b>
                  {Object.entries(r.conditions)
                    .map(([k, v]) => pretty(k) + " = " + pretty(v))
                    .join(" AND ")}
                </p>
                <p>
                  <b>THEN </b>
                  {r.kind === "fact"
                    ? pretty(r.target) + " = Yes"
                    : data.faults.find((f) => f.key === r.target)?.name}
                </p>
                <p className="smallprint">
                  {r.categories.join(" · ")} | {r.fuels.join(", ")}
                </p>
              </details>
            ))}
          </>
        )}
      </div>
    </>
  );
}
const sections = [
  [
    "Project introduction and problem statement",
    "Drivers often describe symptoms in everyday language. The same symptom may occur in several faults. This project captures consistent observations and explains which hypotheses those observations support.",
  ],
  [
    "Objectives and applications",
    "Collect vehicle profiles, ask relevant follow-ups, identify probable faults and preserve an auditable explanation. The application supports classroom demonstrations, service intake and preparation for a conversation with a mechanic.",
  ],
  [
    "Existing and proposed systems",
    "A static troubleshooting list leaves the driver to select and connect clues. CarDiag-AI translates answers into explicit facts, rules out contradictory paths and records the evidence for each supported result.",
  ],
  [
    "Expert system architecture",
    "The React interface sends observations to FastAPI. Pydantic validates requests. SQLAlchemy stores users, vehicles, consultations, rules, reports and reasoning traces in SQLite. The Python engine runs on a snapshot of the knowledge base taken at the start of each consultation.",
  ],
  [
    "Knowledge representation and production rules",
    "Each rule has a code, supported fuel types and subsystems, a set of required facts, a conclusion and a certainty factor. All premises must hold. A conclusion can be a fault or an intermediate fact used by another rule. The Knowledge base page displays every live rule.",
  ],
  [
    "Forward and backward chaining",
    "Forward chaining starts with the answers in working memory. It fires rules whose conditions are satisfied, adds newly established facts and repeats until no further rule fires. Compatible partial matches provide hypotheses. Backward chaining explores each goal’s premises and recursively inspects alternative rules that could establish an intermediate fact. An unresolved observable premise becomes a targeted question.",
  ],
  [
    "Methodology and conflict resolution",
    "A safety screen precedes all questions. The engine filters by subsystem and supported fuel type, prefers follow-ups with the strongest partial support, and revisits alternatives after contradictions. Unknown answers stay unknown. A completed report stores the observed facts, rule status, missing evidence and verification path.",
  ],
  [
    "Certainty factors",
    "For an AND rule, take the weakest premise certainty and multiply by the rule weight. Direct observations count as 1 for matching. Across paths for the same fault, order by strength and combine disjoint sets of observed evidence as a + (1 − a) × b. Overlapping paths contribute only once. Rank by combined certainty, then specificity. High starts at 0.80 and Medium at 0.60. These values are illustrative and uncalibrated.",
  ],
  [
    "Advantages and limitations",
    "Rules can be inspected and changed without retraining a model. The engine runs locally and handles missing evidence. Its coverage is limited to the configured rules. A generic rule may fit several physical causes. Model-specific components, live sensor readings, OBD-II and workshop measurements are outside the current knowledge base.",
  ],
  [
    "Future scope",
    "Validate the rule set and its weighting against mechanic-reviewed cases, add explicitly supported vehicle configurations and integrate consent-based diagnostic trouble codes. A future language interface could translate descriptions into facts for user confirmation.",
  ],
];
export function Docs() {
  return (
    <>
      <PageTitle
        tag="Project documentation"
        title="About CarDiag-AI"
        sub="Architecture, reasoning methods and the scope of this academic project."
      />
      <div className="panel">
        {sections.map(([h, p], i) => (
          <details key={h} open={i === 0} className="rule-detail">
            <summary>
              <b>{h}</b>
            </summary>
            <p>{p}</p>
          </details>
        ))}
      </div>
      <div className="panel">
        <h2>References</h2>
        <ul className="plain-list links">
          {[
            [
              "Artificial Intelligence: Foundations of Computational Agents — definite clauses",
              "https://www.cs.ubc.ca/~poole/aibook/3e/html/ArtInt3e.Ch5.S3.html",
            ],
            [
              "U.S. Fire Administration — vehicle fire safety",
              "https://www.usfa.fema.gov/prevention/vehicle-fires/",
            ],
            [
              "AAA — overheating signs and response",
              "https://ww2.aaa.com/autorepair/articles/car-overheating-8-causes-and-solutions",
            ],
            [
              "Michelin — braking emergencies",
              "https://www.michelin.ca/en/auto/learn/car-emergencies/brake-problems",
            ],
            ["FastAPI documentation", "https://fastapi.tiangolo.com/"],
            ["SQLAlchemy documentation", "https://docs.sqlalchemy.org/en/20/"],
            ["Interactive API documentation", "/docs"],
          ].map(([n, l]) => (
            <li key={l}>
              <a target="_blank" rel="noreferrer" href={l}>
                {n}
              </a>
            </li>
          ))}
        </ul>
        <p className="smallprint">
          Rules R1–R10 follow the supplied academic project brief. Their weights
          and the I1/R11 teaching example are project design choices.
        </p>
      </div>
    </>
  );
}
