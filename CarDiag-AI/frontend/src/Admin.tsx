import {
  Check,
  LockKeyhole,
  LogOut,
  Pencil,
  Plus,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { FormEvent, useState } from "react";
import type { KB, Row, Rule, Stats } from "./types";
import { api, err, fuels, pretty, systems } from "./types";
import { Alert, Load, PageTitle, useData } from "./ui";
import { RowList } from "./Workspace";
type Tab = "Rules" | "Symptoms" | "Faults" | "Sessions";
export function Admin({
  authorized,
  auth,
}: {
  authorized: boolean;
  auth: (v: boolean) => void;
}) {
  const [error, msg] = useState(""),
    [busy, work] = useState(false);
  async function login(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const password = new FormData(e.currentTarget).get("password");
    work(true);
    msg("");
    try {
      await api("/auth/login", "POST", { password });
      auth(true);
    } catch (e) {
      msg(err(e));
    } finally {
      work(false);
    }
  }
  return (
    <>
      <PageTitle
        tag="Access control"
        title="Administration"
        sub="Manage the rules and observations used by the diagnostic engine."
      />
      {error && <Alert>{error}</Alert>}
      {!authorized ? (
        <form className="panel login" onSubmit={login}>
          <h2>
            <LockKeyhole />
            Administrator sign-in
          </h2>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              required
              maxLength={256}
            />
          </label>
          <button className="btn" disabled={busy}>
            <ShieldCheck size={17} />
            Sign in
          </button>
        </form>
      ) : (
        <>
          <button
            className="text-btn"
            onClick={async () => {
              try {
                await api("/auth/logout", "POST");
                auth(false);
              } catch (e) {
                msg(err(e));
              }
            }}
          >
            <LogOut size={16} />
            Sign out of administration
          </button>
          <Manager />
        </>
      )}
    </>
  );
}
function Manager() {
  const k = useData<KB>("/knowledge-base"),
    [tab, select] = useState<Tab>("Rules"),
    [edit, setEdit] = useState<Rule | null | undefined>(undefined),
    [del, setDel] = useState(""),
    [message, msg] = useState(""),
    [error, showError] = useState("");
  function done(text: string) {
    setEdit(undefined);
    setDel("");
    msg(text);
    showError("");
    k.reload();
  }
  async function remove() {
    try {
      await api("/knowledge-base/rules/" + del, "DELETE");
      done("Rule deleted.");
    } catch (e) {
      showError(err(e));
    }
  }
  return (
    <>
      <div className="tabs">
        {(["Rules", "Symptoms", "Faults", "Sessions"] as Tab[]).map((t) => (
          <button
            aria-pressed={t === tab}
            onClick={() => {
              select(t);
              setEdit(undefined);
              setDel("");
              showError("");
              msg("");
            }}
            key={t}
            className={t === tab ? "selected" : ""}
          >
            {t}
          </button>
        ))}
      </div>
      {message && (
        <div className="success" role="status">
          {message}
        </div>
      )}
      {error && <Alert>{error}</Alert>}
      {!k.data ? (
        <Load error={k.error} />
      ) : tab === "Sessions" ? (
        <AdminSessions />
      ) : tab === "Rules" ? (
        <>
          {edit !== undefined ? (
            <RuleForm
              kb={k.data}
              existing={edit}
              onClose={() => setEdit(undefined)}
              done={() =>
                done("Rule saved. New consultations will use this version.")
              }
            />
          ) : (
            <div className="panel">
              <div className="panel-head">
                <h2>Production rules</h2>
                <button className="btn small" onClick={() => setEdit(null)}>
                  <Plus size={16} />
                  Add rule
                </button>
              </div>
              {del && (
                <div className="confirm">
                  <p>
                    Delete rule {del}? Existing consultation snapshots retain
                    their original rules.
                  </p>
                  <button className="btn small danger" onClick={remove}>
                    Delete rule
                  </button>{" "}
                  <button
                    className="btn small outline"
                    onClick={() => setDel("")}
                  >
                    Cancel
                  </button>
                </div>
              )}
              {k.data.rules.map((r) => (
                <div className="row" key={r.code}>
                  <code>{r.code}</code>
                  <div className="row-main">
                    <strong>
                      {k.data!.faults.find((f) => f.key === r.target)?.name ||
                        pretty(r.target)}
                    </strong>
                    <small>
                      CF {r.cf} · {r.categories.join(", ")}
                    </small>
                  </div>
                  <button
                    className="icon-btn"
                    aria-label={"Edit " + r.code}
                    onClick={() => setEdit(r)}
                  >
                    <Pencil size={16} />
                  </button>
                  <button
                    className="icon-btn"
                    aria-label={"Delete " + r.code}
                    onClick={() => setDel(r.code)}
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <CatalogForm
          key={tab}
          tab={tab}
          kb={k.data}
          done={() =>
            done(
              tab === "Symptoms" ? "Symptom added." : "Fault category added.",
            )
          }
        />
      )}
    </>
  );
}
function AdminSessions() {
  const { data, error } = useData<{ sessions: Row[]; stats: Stats }>(
    "/admin/sessions",
  );
  return !data ? (
    <Load error={error} />
  ) : (
    <div className="panel">
      <h2>All diagnostic sessions</h2>
      <p>
        {data.sessions.length} started · {data.stats.total} completed
      </p>
      {data.stats.frequent.length > 0 && (
        <p>
          Frequent faults:{" "}
          {data.stats.frequent.map(([n, v]) => n + " (" + v + ")").join(", ")}.
        </p>
      )}
      <RowList rows={data.sessions} open={false} />
    </div>
  );
}
function CatalogForm({
  tab,
  kb,
  done,
}: {
  tab: "Symptoms" | "Faults";
  kb: KB;
  done: () => void;
}) {
  const [error, msg] = useState(""),
    [busy, set] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const el = e.currentTarget;
    const d = Object.fromEntries(new FormData(el));
    set(true);
    msg("");
    try {
      const body =
        tab === "Symptoms"
          ? {
              ...d,
              options: String(d.options)
                .split(",")
                .map((x) => x.trim())
                .filter(Boolean),
            }
          : d;
      await api("/knowledge-base/" + tab.toLowerCase(), "POST", body);
      el.reset();
      done();
    } catch (e) {
      msg(err(e));
    } finally {
      set(false);
    }
  }
  return (
    <>
      <form className="panel" onSubmit={submit}>
        <h2>Add {tab === "Symptoms" ? "symptom" : "fault category"}</h2>
        <label>
          Internal key
          <input
            name="key"
            required
            pattern="[a-z][a-z0-9_]{0,49}"
            placeholder="e.g. cabin_noise"
          />
        </label>
        {tab === "Symptoms" ? (
          <>
            <label>
              Display label
              <input name="label" required />
            </label>
            <label>
              Question
              <input name="question" required />
            </label>
            <label>
              Answer choices (comma separated)
              <input name="options" required placeholder="yes, no" />
            </label>
            <label>
              Observation guidance
              <input
                name="hint"
                defaultValue="Use an existing observation or choose Unknown."
              />
            </label>
          </>
        ) : (
          <>
            <label>
              Fault name
              <input name="name" required />
            </label>
            <div className="form-grid">
              <label>
                Subsystem
                <select name="system">
                  {systems.map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </label>
              <label>
                Urgency
                <select name="severity">
                  {["Routine", "Prompt inspection", "Urgent"].map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </label>
            </div>
            <label>
              Explanation
              <textarea name="explanation" required />
            </label>
            <label>
              Recommended next step
              <textarea name="advice" required />
            </label>
          </>
        )}
        {error && <Alert>{error}</Alert>}
        <button className="btn" disabled={busy}>
          <Plus size={17} />
          Add {tab === "Symptoms" ? "symptom" : "fault"}
        </button>
      </form>
      <div className="panel">
        <h2>Existing {tab.toLowerCase()}</h2>
        {(tab === "Symptoms"
          ? kb.symptoms.map((s) => [s.key, s.label])
          : kb.faults.map((f) => [f.key, f.name])
        ).map(([k, n]) => (
          <div className="catalog-row" key={k}>
            <b>{n}</b>
            <code>{k}</code>
          </div>
        ))}
      </div>
    </>
  );
}
function Scope({
  name,
  list,
  values,
  toggle,
}: {
  name: string;
  list: string[];
  values: string[];
  toggle: (v: string[]) => void;
}) {
  return (
    <fieldset>
      <legend>{name}</legend>
      <div className="checks">
        {list.map((s) => (
          <label key={s}>
            <input
              type="checkbox"
              checked={values.includes(s)}
              onChange={() =>
                toggle(
                  values.includes(s)
                    ? values.filter((x) => x !== s)
                    : [...values, s],
                )
              }
            />
            {s}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
function RuleForm({
  kb,
  existing: r,
  onClose,
  done,
}: {
  kb: KB;
  existing: Rule | null;
  onClose: () => void;
  done: () => void;
}) {
  const [kind, setKind] = useState<"fault" | "fact">(r?.kind || "fault"),
    [categories, setCategories] = useState(r?.categories || []),
    [fs, setFs] = useState(r?.fuels || []),
    [lines, setLines] = useState<[string, string][]>(
      r ? Object.entries(r.conditions) : [["", ""]],
    ),
    [error, msg] = useState(""),
    [busy, work] = useState(false);
  const keys = kb.symptoms
    .filter((s) => !["immediate_hazard", "issue_area"].includes(s.key))
    .map((s) => ({ key: s.key, label: s.label, options: s.options }));
  for (const item of kb.rules.filter((x) => x.kind === "fact"))
    if (!keys.some((k) => k.key === item.target))
      keys.push({
        key: item.target,
        label: pretty(item.target) + " (derived)",
        options: ["yes"],
      });
  function change(i: number, pair: [string, string]) {
    setLines(lines.map((x, j) => (j === i ? pair : x)));
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    msg("");
    if (!categories.length || !fs.length) {
      msg("Select at least one subsystem and fuel type.");
      return;
    }
    if (new Set(lines.map((l) => l[0])).size !== lines.length) {
      msg("Choose each premise once.");
      return;
    }
    const d = Object.fromEntries(new FormData(e.currentTarget));
    work(true);
    try {
      await api(
        "/knowledge-base/rules" + (r ? "/" + r.code : ""),
        r ? "PUT" : "POST",
        {
          code: d.code,
          cf: Number(d.cf),
          target: d.target,
          kind,
          categories,
          fuels: fs,
          conditions: Object.fromEntries(lines),
        },
      );
      done();
    } catch (e) {
      msg(err(e));
    } finally {
      work(false);
    }
  }
  return (
    <form onSubmit={submit} className="panel">
      <h2>{r ? "Edit rule " + r.code : "Add production rule"}</h2>
      <div className="form-grid">
        <label>
          Rule code
          <input
            name="code"
            required
            readOnly={!!r}
            defaultValue={r?.code}
            pattern="[A-Z][A-Z0-9_]{0,23}"
            placeholder="R12"
          />
        </label>
        <label>
          Certainty factor
          <input
            type="number"
            name="cf"
            required
            min="0"
            max="1"
            step="any"
            defaultValue={r?.cf ?? 0.7}
          />
        </label>
      </div>
      <Scope
        name="Subsystems"
        list={systems.slice(0, -1)}
        values={categories}
        toggle={setCategories}
      />
      <Scope name="Fuel types" list={fuels} values={fs} toggle={setFs} />
      <fieldset>
        <legend>IF all conditions match</legend>
        {lines.map(([k, v], i) => (
          <div className="condition" key={i}>
            <label>
              Fact
              <select
                required
                value={k}
                onChange={(e) => {
                  const key = e.target.value;
                  change(i, [
                    key,
                    keys.find((x) => x.key === key)?.options[0] || "",
                  ]);
                }}
              >
                <option value="">Select fact</option>
                {keys.map((x) => (
                  <option value={x.key} key={x.key}>
                    {x.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Equals
              <select
                required
                value={v}
                onChange={(e) => change(i, [k, e.target.value])}
              >
                <option value="">Select value</option>
                {keys
                  .find((x) => x.key === k)
                  ?.options.map((x) => <option key={x}>{x}</option>)}
              </select>
            </label>
            <button
              type="button"
              disabled={lines.length === 1}
              className="icon-btn"
              aria-label={"Remove condition " + (i + 1)}
              onClick={() => setLines(lines.filter((_, j) => i !== j))}
            >
              <Trash2 size={16} />
            </button>
          </div>
        ))}
        <button
          type="button"
          className="text-btn"
          disabled={lines.length >= 12}
          onClick={() => setLines([...lines, ["", ""]])}
        >
          <Plus size={14} />
          Add condition
        </button>
      </fieldset>
      <div className="form-grid">
        <label>
          THEN establish
          <select
            value={kind}
            onChange={(e) => setKind(e.target.value as typeof kind)}
          >
            <option value="fault">Fault hypothesis</option>
            <option value="fact">Intermediate fact</option>
          </select>
        </label>
        {kind === "fault" ? (
          <label>
            Fault
            <select
              name="target"
              defaultValue={r?.kind === "fault" ? r.target : ""}
              required
            >
              <option value="">Select fault</option>
              {kb.faults.map((f) => (
                <option value={f.key} key={f.key}>
                  {f.name}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <label>
            Derived key (set to yes)
            <input
              required
              name="target"
              pattern="[a-z][a-z0-9_]{0,49}"
              defaultValue={r?.kind === "fact" ? r.target : ""}
            />
          </label>
        )}
      </div>
      {error && <Alert>{error}</Alert>}
      <div className="actions">
        <button className="btn" disabled={busy}>
          <Check size={16} />
          Save rule
        </button>
        <button type="button" onClick={onClose} className="btn outline">
          Cancel
        </button>
      </div>
    </form>
  );
}
