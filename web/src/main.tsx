import { useState, useRef, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowRight,
  ChartNoAxesCombined,
  ChevronDown,
  Database,
  FlaskConical,
  Inbox,
  Layers,
  Plus,
  RefreshCw,
  Search,
  Server,
  X,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "./style.css";
import {
  date,
  duration,
  readable,
  request,
  scenarios,
  sample,
  startRun,
  summarize,
  runLabel,
  reviewCount,
  type Health,
  type Run,
} from "./data";
import { Badge, Report } from "./Report";
import { Improvement } from "./Improvement";
import { Connections } from "./Connections";

function NewRun({
  close,
  created,
}: {
  close: () => void;
  created: (r: Run) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [source, setSource] = useState("");
  const [scenario, setScenario] = useState("database_failure");
  const [problem, setProblem] = useState("");
  const [mode, setMode] = useState("agent");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  return (
    <dialog
      ref={dialog}
      onCancel={(e) => (busy ? e.preventDefault() : close())}
      aria-labelledby="title"
    >
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          setError("");
          setBusy(true);
          try {
            created(source === "slotsync"
              ? await request<Run>("/connections/slotsync/collect", { problem: problem.trim(), mode })
              : await startRun(scenario, problem.trim(), mode));
          } catch (e) {
            setError((e as Error).message);
            setBusy(false);
          }
        }}
      >
        <div className="row">
          <h2 id="title">New investigation</h2>
          <button
            disabled={busy}
            className="icon push"
            type="button"
            aria-label="Close"
            onClick={close}
          >
            <X />
          </button>
        </div>
        <fieldset disabled={busy}>
          <label>
            Evidence source
            <select required value={source} onChange={(e) => {
                const selected = e.target.value;
                setSource(selected);
                setProblem((previous) => {
                  const defaults = ["", "Check whether the SlotSync workshop catalog is responding.",
                    "Customers are unable to complete their orders."];
                  return defaults.includes(previous)
                    ? selected === "slotsync"
                      ? "Check whether the SlotSync workshop catalog is responding."
                      : "Customers are unable to complete their orders."
                    : previous;
                });
              }}>
              <option value="" disabled>Select a source</option>
              <option value="demo">DemoShop simulation</option>
              <option value="slotsync">SlotSync local connection</option>
            </select>
          </label>
          {source === "slotsync" && <small>Collects the workshop endpoint status, probe events and filtered application access logs.</small>}
          {source === "demo" && <><label>
            DemoShop scenario
            <select
              value={scenario}
              onChange={(e) => setScenario(e.target.value)}
            >
              {Object.entries(scenarios).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
              <option value="">Use current evidence</option>
            </select>
          </label>
          <small>
            {scenario
              ? "Resets demo logs and runs one simulated checkout. Saved investigations stay intact."
              : "Uses the current demo state without triggering checkout."}
          </small>
          </>}
          <label>
            Issue description
            <textarea
              required
              maxLength={2000}
              value={problem}
              onChange={(e) => setProblem(e.target.value)}
            />
          </label>
          <label>
            Mode
            <select value={mode} onChange={(e) => setMode(e.target.value)}>
              <option value="agent">Gemini investigation</option>
              <option value="collect">Evidence only</option>
            </select>
          </label>
          <small>
            {mode === "agent"
              ? source === "slotsync"
                ? "Gemini receives your issue and filtered SlotSync evidence. Use fictional data only."
                : "Gemini receives the issue and simulated evidence. Use fictional data only."
              : "Runs local checks without a model request."}
          </small>
        </fieldset>
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy || !source || !problem.trim()}>
          {busy ? "Investigating…" : "Run investigation"}
          <ArrowRight />
        </button>
      </form>
    </dialog>
  );
}

function Evaluation({ runs, open }: { runs: Run[]; open: (r: Run) => void }) {
  const agents = runs.filter((r) => r.agent_metadata);
  const [group, setGroup] = useState("");
  const label = (r: Run) =>
    r.agent_metadata!.model + " / " + r.agent_metadata!.prompt_version +
    (r.agent_metadata!.guidance_id ? " / guidance " + r.agent_metadata!.guidance_id.slice(0, 8) : "");
  const rows = agents.filter((r) => !group || label(r) === group);
  const stats = summarize(rows);
  return (
    <section className="evaluation">
      <select
        aria-label="Model and prompt"
        value={group}
        onChange={(e) => setGroup(e.target.value)}
      >
        <option value="">All models and prompts</option>
        {[...new Set(agents.map(label))].map((name) => (
          <option key={name}>{name}</option>
        ))}
      </select>
      <div className="metrics">
        {Object.entries({
          [sample ? "Sample cases" : "Agent runs"]: rows.length,
          "Failed runs": stats.failed,
          "Median duration": duration(stats.median),
          "Reports reviewed": reviewCount(stats.reviewed, stats.reports),
          "Supported by reviewer": reviewCount(stats.supported, stats.reviewed),
        }).map(([key, value]) => (
          <div key={key}>
            {key}
            <strong>{value}</strong>
          </div>
        ))}
      </div>
      <div className="panel scroll">
        <table>
          <thead>
            <tr>
              {[
                "Investigation",
                "Outcome",
                "Origin",
                "Duration",
                "Input / output tokens",
                "Review",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>
                  <button onClick={() => open(r)}>
                    {r.problem}
                    <small>
                      {runLabel(r)} · {date(r.created_at)} · #{r.id.slice(0, 8)}
                    </small>
                  </button>
                </td>
                <td>
                  <Badge status={r.status} />
                </td>
                <td>{readable(r.agent_metadata?.report_origin || "—")}</td>
                <td>{duration(r.agent_metadata?.duration_ms)}</td>
                <td>
                  {r.agent_metadata?.input_tokens ?? "—"} /{" "}
                  {r.agent_metadata?.output_tokens ?? "—"}
                </td>
                <td>
                  {readable(r.report ? r.review?.verdict || "Unreviewed" : "—")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length && (
          <p className="empty">
            Run a Gemini investigation to start reviewing results.
          </p>
        )}
      </div>
      <p>
        Times include failed runs. Review counts include safeguard reports.
        Select a run to inspect its evidence and record a verdict.
      </p>
      <Improvement />
    </section>
  );
}

function App() {
  const [runs, setRuns] = useState<Run[]>([]);
  const [health, setHealth] = useState<Health>();
  const [selected, select] = useState("");
  const [query, search] = useState("");
  const [status, filter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [creating, create] = useState(false);
  const [evaluation, evaluate] = useState(false);
  const [connectionsView, showConnections] = useState(false);
  async function refresh() {
    setLoading(true);
    setError("");
    try {
      const [items, info] = await Promise.all([
        request<Run[]>("/investigations"),
        sample ? undefined : request<Health>("/demo/health"),
      ]);
      setRuns(items);
      setHealth(info);
    } catch (e) {
      setError((e as Error).message);
      setHealth(undefined);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    void refresh();
  }, []);
  function open(r: Run) {
    select(r.id);
    filter("");
    search("");
    evaluate(false);
    showConnections(false);
  }
  const visible = runs.filter(
    (r) =>
      (!status || r.status === status) &&
      [r.problem, r.id, r.service, runLabel(r), r.report?.summary]
        .join(" ")
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  );
  const current = visible.find((r) => r.id === selected) || visible[0];
  return (
    <>
      <header>
        <div className="wrap row">
          <div className="brand">
            <span className="mark">
              <Activity />
            </span>
            TracePilot
          </div>
          <nav>
            <button aria-pressed={!evaluation && !connectionsView} onClick={() => { evaluate(false); showConnections(false); }}>
              <Layers />
              Investigations
            </button>
            <button aria-pressed={evaluation && !connectionsView} onClick={() => { evaluate(true); showConnections(false); }}>
              <ChartNoAxesCombined />
              Evaluation
            </button>
            {!sample && <button aria-pressed={connectionsView} onClick={() => { showConnections(true); evaluate(false); }}><Server />Connections</button>}
          </nav>
          <span className="demo push">
            <FlaskConical />
            DemoShop
          </span>
        </div>
      </header>
      <main className="wrap">
        <div className="row heading">
          <h1>{connectionsView ? "Connections" : evaluation ? "Evaluation" : "Investigations"}</h1>
          {sample ? (
            <a
              className="push"
              href="https://github.com/sayyedmohdalsaf06-afk/TracePilot"
            >
              View source ↗
            </a>
          ) : (
            <button
              className="primary push"
              disabled={loading}
              onClick={() => create(true)}
            >
              <Plus />
              New investigation
            </button>
          )}
        </div>
        {sample ? (
          <p className="sample-note">
            Interactive demo · Five scripted cases. Select a case to inspect
            evidence or save a review in this tab. No live model calls.
          </p>
        ) : (
          <div className="health row">
            <span>DemoShop simulator now</span>
            {[
              ["Checkout", health?.status],
              ["Database", health?.database],
            ].map(([label, value], i) => (
              <div key={label}>
                {i ? <Database /> : <Server />}
                {label}
                <span className={"signal " + value}>
                  <i />
                  {value ?? (loading ? "Loading" : "Offline")}
                </span>
              </div>
            ))}
            <button
              className="icon push"
              title="Refresh history and health"
              aria-label="Refresh history and health"
              onClick={refresh}
              disabled={loading}
            >
              <RefreshCw />
            </button>
          </div>
        )}
        {error && <p role="alert">{error}</p>}
        {connectionsView ? (
          <Connections created={(r) => { setRuns((old) => [r, ...old]); open(r); }} />
        ) : evaluation ? (
          <Evaluation runs={runs} open={open} />
        ) : (
          <div className="workspace">
            <aside className="panel">
              <div className="filters">
                <div className="row">
                  <strong>History</strong>
                  <span className="count">{visible.length}</span>
                  <div className="select push">
                    <select
                      aria-label="Filter history"
                      value={status}
                      onChange={(e) => filter(e.target.value)}
                    >
                      <option value="">All statuses</option>
                      {[...new Set(runs.map((r) => r.status))].map((s) => (
                        <option key={s}>{s}</option>
                      ))}
                    </select>
                    <ChevronDown />
                  </div>
                </div>
                <div className="search">
                  <Search />
                  <input
                    type="search"
                    placeholder="Search investigations"
                    value={query}
                    aria-label="Search investigations"
                    onChange={(e) => search(e.target.value)}
                  />
                </div>
              </div>
              <div className="list">
                {visible.map((r) => (
                  <button
                    key={r.id}
                    aria-pressed={r.id === current?.id}
                    onClick={() => select(r.id)}
                  >
                    <div className="row">
                      <Badge status={r.status} />
                      <time>{date(r.created_at)}</time>
                    </div>
                    <strong>{r.problem}</strong>
                    <small className="mono">
                      #{r.id.slice(0, 8)} · {r.service === "slotsync" ? "SlotSync" : r.service === "endpoint" ? "Local endpoint" : "DemoShop"} · {runLabel(r)}
                    </small>
                  </button>
                ))}
                {!visible.length && (
                  <p className="empty">
                    {loading
                      ? "Loading…"
                      : runs.length
                        ? "No matches"
                        : "No saved runs"}
                  </p>
                )}
              </div>
            </aside>
            {current ? (
              <Report
                key={current.id}
                run={current}
                update={(r) =>
                  setRuns((old) => old.map((x) => (x.id === r.id ? r : x)))
                }
              />
            ) : (
              <section className="panel start">
                <Inbox size={38} />
                <h2>
                  {loading
                    ? "Loading history"
                    : runs.length
                      ? "No matching investigations"
                      : "Investigate a checkout issue"}
                </h2>
                {!loading &&
                  (runs.length ? (
                    <button
                      onClick={() => {
                        search("");
                        filter("");
                      }}
                    >
                      Clear filters
                    </button>
                  ) : (
                    <>
                      <p>
                        Choose a DemoShop scenario to collect evidence or
                        request a Gemini report.
                      </p>
                      <button className="primary" onClick={() => create(true)}>
                        Start investigation
                        <ArrowRight />
                      </button>
                    </>
                  ))}
              </section>
            )}
          </div>
        )}
      </main>
      {creating && (
        <NewRun
          close={() => {
            create(false);
            void refresh();
          }}
          created={(r) => {
            create(false);
            open(r);
            setRuns((old) => [r, ...old]);
            void refresh();
          }}
        />
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
