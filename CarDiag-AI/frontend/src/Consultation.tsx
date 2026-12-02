import {
  Bookmark,
  BrainCircuit,
  CarFront,
  Check,
  ChevronLeft,
  ClipboardList,
  Cpu,
  Download,
  FileText,
  Flag,
  GitBranch,
  LoaderCircle,
  Plus,
  Printer,
  RotateCcw,
  ScanLine,
  SearchCheck,
} from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import type { Consultation, Report, Vehicle } from "./types";
import {
  api,
  dateTime,
  err,
  fuels,
  go,
  pretty,
  systems,
  vehicleName,
} from "./types";
import { Alert, Load, PageTitle, Systems, useData } from "./ui";
export function VehicleForm({ onSave }: { onSave: (v: Vehicle) => void }) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const values = Object.fromEntries(new FormData(e.currentTarget));
    try {
      const v = await api<Vehicle>("/vehicles", "POST", {
        ...values,
        year: Number(values.year),
        km: Number(values.km),
      });
      onSave(v);
    } catch (e) {
      setError(err(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="panel" onSubmit={submit}>
      <h2>
        <CarFront />
        Vehicle information
      </h2>
      <div className="form-grid">
        <label>
          Manufacturer
          <input
            name="manufacturer"
            placeholder="e.g. Maruti Suzuki"
            required
            maxLength={90}
          />
        </label>
        <label>
          Model
          <input
            name="model"
            placeholder="e.g. Swift"
            required
            maxLength={90}
          />
        </label>
        <label>
          Manufacturing year
          <input
            name="year"
            type="number"
            placeholder="2020"
            min="1886"
            max={new Date().getFullYear() + 1}
            required
          />
        </label>
        <label>
          Fuel type
          <select required name="fuel" defaultValue="">
            <option value="" disabled>
              Select fuel type
            </option>
            {fuels.map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <label>
          Transmission
          <select required name="transmission" defaultValue="">
            <option value="" disabled>
              Select transmission
            </option>
            <option>Manual</option>
            <option>Automatic</option>
          </select>
        </label>
        <label>
          Odometer (km)
          <input
            name="km"
            type="number"
            placeholder="45000"
            required
            min="0"
            max="9999999"
          />
        </label>
      </div>
      {error && <Alert>{error}</Alert>}
      <button disabled={busy} className="btn">
        <Check size={18} />
        {busy ? "Saving…" : "Save vehicle"}
      </button>
    </form>
  );
}
export function Vehicles() {
  const { data, error, reload } = useData<Vehicle[]>("/vehicles");
  const [add, setAdd] = useState(false);
  return (
    <>
      <PageTitle
        tag="Garage"
        title="My vehicles"
        sub="Save a vehicle profile for future consultations."
      />
      {!data ? (
        <Load error={error} />
      ) : (
        <>
          {data.length > 0 && (
            <div className="vehicle-grid">
              {data.map((v) => (
                <div className="panel" key={v.id}>
                  <CarFront className="cyan" />
                  <h3>{vehicleName(v)}</h3>
                  <p>
                    {v.fuel} · {v.transmission} · {v.km.toLocaleString()} km
                  </p>
                  <a href={"#/diagnosis?vehicle=" + v.id} className="text-btn">
                    Start consultation
                  </a>
                </div>
              ))}
            </div>
          )}
          {!data.length || add ? (
            <VehicleForm
              onSave={() => {
                setAdd(false);
                reload();
              }}
            />
          ) : (
            <button className="btn" onClick={() => setAdd(true)}>
              <Plus size={17} />
              Add vehicle
            </button>
          )}
        </>
      )}
    </>
  );
}
export function Setup({ query }: { query: URLSearchParams }) {
  const { data, error, set } = useData<Vehicle[]>("/vehicles"),
    [chosen, choose] = useState(query.get("vehicle") || ""),
    [category, select] = useState(
      systems.includes(query.get("system") || "") ? query.get("system")! : "",
    ),
    [adding, setAdding] = useState(false),
    [busy, setBusy] = useState(false),
    [message, setMessage] = useState("");
  useEffect(() => {
    if (data?.length && !data.some((v) => v.id === chosen)) choose(data[0].id);
  }, [data, chosen]);
  async function begin() {
    setBusy(true);
    setMessage("");
    try {
      const c = await api<Consultation>("/diagnosis/start", "POST", {
        vehicle_id: chosen,
        category,
      });
      go("/session/" + c.id);
    } catch (e) {
      setMessage(err(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PageTitle
        tag="Diagnostic workspace"
        title="Start a diagnosis"
        sub="Select a subsystem and the vehicle you want to assess."
      />
      {!data ? (
        <Load error={error} />
      ) : (
        <>
          <div className="panel">
            <h2>
              <ScanLine />
              Vehicle subsystem
            </h2>
            <Systems selected={category} onPick={select} />
          </div>
          {!data.length || adding ? (
            <VehicleForm
              onSave={(v) => {
                set([v, ...data]);
                choose(v.id);
                setAdding(false);
              }}
            />
          ) : (
            <div className="panel">
              <h2>
                <CarFront />
                Vehicle
              </h2>
              <label>
                Saved vehicle
                <select value={chosen} onChange={(e) => choose(e.target.value)}>
                  {data.map((v) => (
                    <option key={v.id} value={v.id}>
                      {vehicleName(v)} · {v.fuel}
                    </option>
                  ))}
                </select>
              </label>
              <button className="text-btn" onClick={() => setAdding(true)}>
                <Plus size={15} />
                Add another vehicle
              </button>
            </div>
          )}
          <p className="note">
            The engine uses general subsystem rules filtered by fuel type.
            Manufacturer, model, year and mileage identify the vehicle in your
            report.
          </p>
          {message && <Alert>{message}</Alert>}
          <button
            className="btn"
            disabled={!chosen || !category || busy || adding}
            onClick={begin}
          >
            <ScanLine size={18} />
            {busy ? "Starting…" : "Begin consultation"}
          </button>
        </>
      )}
    </>
  );
}
export function Session({ id }: { id: string }) {
  const {
    data: c,
    set,
    error,
    reload,
  } = useData<Consultation>("/consultations/" + id);
  const [value, pick] = useState(""),
    [busy, setBusy] = useState(""),
    [issue, setIssue] = useState(""),
    [restart, setRestart] = useState(false);
  useEffect(() => {
    if (c?.final) go("/report/" + id);
  }, [c, id]);
  async function action(mode: string) {
    if (!c) return;
    setBusy(mode);
    setIssue("");
    try {
      if (mode === "restart") {
        const next = await api<Consultation>("/diagnosis/start", "POST", {
          category: c.category,
          vehicle_id: c.vehicle.id,
        });
        go("/session/" + next.id);
        return;
      }
      if (mode === "finish") {
        await api("/diagnosis/final-result", "POST", {
          id,
          revision: c.revision,
        });
        go("/report/" + id);
        return;
      }
      const n = await api<Consultation>(
        "/diagnosis/" + mode,
        "POST",
        mode === "answer"
          ? { id, revision: c.revision, key: c.question?.key, value }
          : { id, revision: c.revision },
      );
      set(n);
      pick(mode === "previous" ? (c.answers.at(-1)?.value ?? "") : "");
    } catch (e) {
      setIssue(err(e));
    } finally {
      setBusy("");
      setRestart(false);
    }
  }
  if (!c) return <Load error={error} />;
  const q = c.question,
    warning = q?.warnings[value];
  return (
    <>
      <PageTitle
        tag="Diagnostic consultation"
        title={c.category + " assessment"}
        sub={vehicleName(c.vehicle) + " · " + c.vehicle.fuel}
      />
      <div className="panel question">
        <div className="panel-head">
          <p className="eyebrow">
            {q
              ? "Observation " + (c.answers.length + 1)
              : "Consultation complete"}
          </p>
          <span className="mono">{c.progress}%</span>
        </div>
        <div
          className="progress"
          role="progressbar"
          aria-label="Consultation progress"
          aria-valuenow={c.progress}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <i style={{ width: c.progress + "%" }} />
        </div>
        {c.warnings.map((w) => (
          <Alert key={w}>{w}</Alert>
        ))}
        {q ? (
          <>
            <p className="smallprint">
              {q.goal
                ? "Verifying a hypothesis · " + q.goal
                : "Gathering observations"}
            </p>
            <h2>{q.question}</h2>
            <p>{q.hint}</p>
            <div className="options">
              {[...q.options, "unknown"].map((v) => (
                <button
                  aria-pressed={v === value}
                  className={v === value ? "chosen" : ""}
                  key={v}
                  onClick={() => pick(v)}
                  disabled={!!busy}
                >
                  <i>{v === value && <Check size={13} />}</i>
                  {v === "none" && q.key === "immediate_hazard"
                    ? "None of these"
                    : pretty(v)}
                </button>
              ))}
            </div>
            {warning && !c.warnings.includes(warning) && (
              <Alert>{warning}</Alert>
            )}
          </>
        ) : (
          <>
            <h2>
              {c.stopped ? "Safety stop" : "Ready to generate your report"}
            </h2>
            <p>
              {c.stopped
                ? "Address the immediate hazard first. You can save a record of the reported hazard."
                : "The engine has exhausted the relevant questions. Review the evidence and the rules it supports."}
            </p>
          </>
        )}
        {issue && (
          <Alert>
            {issue} <button onClick={reload}>Reload consultation</button>
          </Alert>
        )}
        <div className="panel-head spaced">
          <button
            className="btn outline"
            disabled={!c.answers.length || !!busy}
            onClick={() => action("previous")}
          >
            <ChevronLeft size={17} />
            Previous
          </button>
          {q ? (
            <button
              className="btn"
              onClick={() => action("answer")}
              disabled={!value || !!busy}
            >
              {busy ? <LoaderCircle className="spin" /> : <Check size={17} />}
              Next
            </button>
          ) : (
            <button
              className="btn"
              disabled={!!busy}
              onClick={() => action("finish")}
            >
              {busy ? (
                <LoaderCircle className="spin" />
              ) : (
                <FileText size={17} />
              )}
              Generate report
            </button>
          )}
        </div>
      </div>
      {c.answers.length > 0 && (
        <details className="panel">
          <summary>Working memory · {c.answers.length} observations</summary>
          <dl>
            {c.answers.map((a) => (
              <div key={a.key}>
                <dt>{a.label}</dt>
                <dd>{pretty(a.value)}</dd>
              </div>
            ))}
          </dl>
        </details>
      )}
      {restart ? (
        <div className="panel">
          <p>Start a fresh consultation for this vehicle and subsystem?</p>
          <div className="actions">
            <button
              className="btn"
              disabled={!!busy}
              onClick={() => action("restart")}
            >
              Restart
            </button>
            <button className="btn outline" onClick={() => setRestart(false)}>
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <button className="text-btn" onClick={() => setRestart(true)}>
          <RotateCcw size={16} />
          Restart consultation
        </button>
      )}
    </>
  );
}
export function ResultPage({
  id,
  trace = false,
}: {
  id: string;
  trace?: boolean;
}) {
  const { data: r, error, set } = useData<Report>("/diagnosis/" + id);
  const [issue, setIssue] = useState(""),
    [busy, working] = useState(false);
  if (!r) return <Load error={error} />;
  async function save() {
    working(true);
    try {
      await api("/diagnosis/" + id + "/save", "POST");
      set({ ...r!, saved: true });
    } catch (e) {
      setIssue(err(e));
    } finally {
      working(false);
    }
  }
  const f = r.results[0];
  return (
    <>
      <PageTitle
        tag={trace ? "Explainable AI" : "Consultation report"}
        title={trace ? "How AI Reached This Diagnosis" : "Diagnostic report"}
        sub={vehicleName(r.vehicle) + " · " + dateTime(r.created)}
      />
      {trace ? (
        <>
          <a className="text-btn no-print" href={"#/report/" + id}>
            <ChevronLeft size={16} />
            Back to report
          </a>
          <TraceView r={r} />
        </>
      ) : (
        <>
          {r.warnings.map((w) => (
            <Alert key={w}>{w}</Alert>
          ))}
          <div className="panel result">
            <p className="eyebrow">
              {f ? "Primary suspected fault" : "Inference outcome"}
            </p>
            <h2>{r.title}</h2>
            {f ? (
              <>
                <div className="pills">
                  <span>
                    {f.confidence} confidence · {f.cf.toFixed(2)}
                  </span>
                  <span>{f.system}</span>
                  <span className={f.severity === "Urgent" ? "urgent" : ""}>
                    {f.severity}
                  </span>
                </div>
                <p>{f.explanation}</p>
                <h3>Recommended next step</h3>
                <p>{f.advice}</p>
                <p className="smallprint">
                  Expert-assigned certainty factors are heuristic scores. Their
                  values have not been calibrated as probabilities.
                </p>
              </>
            ) : (
              <>
                <p>{r.reason}</p>
                <p>
                  Seek a professional inspection if symptoms persist or affect
                  safe operation.
                </p>
              </>
            )}
          </div>
          {r.results.length > 1 && (
            <div className="panel">
              <h2>Other supported faults</h2>
              {r.results.slice(1).map((x) => (
                <div key={x.key}>
                  <h3>{x.name}</h3>
                  <p>
                    {x.confidence} · {x.cf} · {x.severity}. {x.explanation}{" "}
                    {x.advice}
                  </p>
                </div>
              ))}
            </div>
          )}
          <div className="panel">
            <h2>
              <ClipboardList />
              Reported symptoms
            </h2>
            <dl>
              {r.answers.map((a) => (
                <div key={a.key}>
                  <dt>{a.label}</dt>
                  <dd>{pretty(a.value)}</dd>
                </div>
              ))}
            </dl>
            {!!r.missing.length && (
              <p className="smallprint">
                Unverified observations across remaining hypotheses:{" "}
                {r.missing.join(", ")}.
              </p>
            )}
          </div>
          <div className="panel">
            <h2>
              <GitBranch />
              Rules activated
            </h2>
            <p>{r.trace.fired.join(" · ") || "No rule fired."}</p>
            <a className="text-btn" href={"#/explain/" + id}>
              How AI Reached This Diagnosis
            </a>
          </div>
          {issue && <Alert>{issue}</Alert>}
          <div className="actions no-print">
            <button className="btn" disabled={r.saved || busy} onClick={save}>
              <Bookmark size={17} />
              {r.saved ? "Saved to history" : "Save to history"}
            </button>
            <a
              href={"/api/diagnosis/" + id + "/pdf"}
              className="btn outline"
              download
            >
              <Download size={17} />
              Download PDF
            </a>
            <button className="btn outline" onClick={() => window.print()}>
              <Printer size={17} />
              Print report
            </button>
            <a className="text-btn" href="#/diagnosis">
              Start new diagnosis
            </a>
          </div>
        </>
      )}
    </>
  );
}
function TraceView({ r }: { r: Report }) {
  const steps = [
    [
      "User symptoms",
      ClipboardList,
      r.answers.map((a) => a.label + " = " + pretty(a.value)).join(" · ") ||
        "No observations.",
    ],
    [
      "Working memory",
      Cpu,
      r.answers.map((a) => a.key + " = " + a.value).join(" · ") ||
        "No facts collected.",
    ],
    [
      "Forward chaining",
      GitBranch,
      "Activated rules: " +
        (r.trace.fired.join(", ") || "none") +
        ". Intermediate facts: " +
        (Object.entries(r.trace.derived)
          .map(([k, v]) => k + " = " + v)
          .join(", ") || "none") +
        ".",
    ],
    [
      "Fault hypotheses",
      BrainCircuit,
      r.trace.stages
        ?.map(
          (s) =>
            s.observation +
            " = " +
            pretty(s.value) +
            " → " +
            (s.hypotheses.join(" or ") || "no remaining hypothesis"),
        )
        .join(". ") ||
        r.trace.shortlist.join(" · ") ||
        "No compatible hypothesis had supporting evidence.",
    ],
    [
      "Backward chaining",
      SearchCheck,
      r.answers
        .filter((a) => a.goal)
        .map((a) => a.goal + " → " + a.label + " = " + pretty(a.value))
        .join(" · ") || "No targeted follow-up question was needed.",
    ],
    [
      "Final diagnosis",
      Flag,
      r.title +
        (r.results.length
          ? " · " + r.results[0].confidence + " heuristic confidence."
          : ". " + r.reason),
    ],
  ] as const;
  return (
    <>
      <div className="flow">
        {steps.map(([n, I, v], i) => (
          <details className="flow-step" key={n} open={i === 5}>
            <summary>
              <span className="flow-icon">
                <I size={19} />
              </span>
              {n}
            </summary>
            <p>{v}</p>
          </details>
        ))}
      </div>
      <div className="panel">
        <h2>Rules evaluated</h2>
        {r.trace.probes.length ? (
          r.trace.probes.map((p) => (
            <details className="rule-detail" key={p.code}>
              <summary>
                <code>{p.code}</code> {pretty(p.target)}{" "}
                <span className="muted">{p.status}</span>
              </summary>
              <p>Proof path: {p.path.join(" → ")}.</p>
              <p>Matched: {p.matched_text || "none"}.</p>
              <p>Missing: {p.missing_text || "none"}.</p>
              <p>Contradictions: {p.conflict_text || "none"}.</p>
            </details>
          ))
        ) : (
          <p>No applicable rules.</p>
        )}
      </div>
    </>
  );
}
