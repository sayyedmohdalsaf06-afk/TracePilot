import { useState } from "react";
import {
  Activity,
  ArrowUpRight,
  Check,
  ChevronDown,
  CircleAlert,
  Clock3,
  Database,
  Download,
  FileText,
  ListChecks,
  MessageSquareText,
  Server,
  ShieldCheck,
} from "lucide-react";
import { date, duration, readable, request, type Run, type Step } from "./data";

export function Badge({ status }: { status: string }) {
  return (
    <span className={"badge " + status}>
      <i />
      {readable(status)}
    </span>
  );
}

function Evidence({ step, active }: { step: Step; active: boolean }) {
  const result = step.result;
  const icon = step.tool.includes("database")
    ? Database
    : step.tool.includes("logs")
      ? FileText
      : Server;
  const Icon = icon;
  const value =
    result.error ||
    (result.entries
      ? result.entries.length === 0
        ? "No recent entries"
        : result.entries.map((e) => e.message || [e.timestamp, e.status].filter(Boolean).join(" · ")).join(" · ")
      : [result.status, result.database].filter(Boolean).join(" / "));
  return (
    <details id={"step-" + step.evidence_id} open={active || undefined}>
      <summary>
        <Icon size={17} />
        <span>
          {readable(step.tool.replace(/^get_/, ""))}
          <small className="mono">E{step.evidence_id}</small>
        </span>
        <span className="value">{readable(value)}</span>
        <ChevronDown size={15} />
      </summary>
      <pre>{JSON.stringify(step, null, 2)}</pre>
    </details>
  );
}

function Review({ run, update }: { run: Run; update: (r: Run) => void }) {
  const [verdict, setVerdict] = useState(run.review?.verdict || "");
  const [note, setNote] = useState(run.review?.note || "");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        setSaving(true);
        try {
          update(
            await request<Run>(
              "/investigations/" + run.id + "/review",
              { verdict, note },
              "PUT",
            ),
          );
          setMessage("Review saved");
        } catch (e) {
          setMessage((e as Error).message);
        } finally {
          setSaving(false);
        }
      }}
    >
      <h3>Does the evidence support this report?</h3>
      <div className="choices">
        {["supported", "needs_revision"].map((v) => (
          <button
            type="button"
            key={v}
            aria-pressed={v === verdict}
            onClick={() => {
              setVerdict(v);
              setMessage("");
            }}
          >
            {v === "supported" ? <Check /> : <CircleAlert />}
            {readable(v)}
          </button>
        ))}
      </div>
      <label>
        Review notes
        <textarea
          maxLength={1000}
          value={note}
          onChange={(e) => {
            setNote(e.target.value);
            setMessage("");
          }}
          placeholder="Flag an unsupported claim or describe what the report got right."
        />
      </label>
      <button className="primary" disabled={!verdict || saving}>
        Save review
      </button>{" "}
      <span role="status">{message}</span>
    </form>
  );
}

export function Report({
  run,
  update,
}: {
  run: Run;
  update: (r: Run) => void;
}) {
  const { report, agent_metadata: meta } = run;
  const [tab, setTab] = useState(report ? "Report" : "Evidence");
  const [target, setTarget] = useState(0);
  function inspect(id: number) {
    setTarget(id);
    setTab("Evidence");
    requestAnimationFrame(() =>
      document
        .getElementById("step-" + id)
        ?.scrollIntoView({ block: "nearest" }),
    );
  }
  function download() {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(run, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "tracepilot-" + run.id + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <article className="panel">
      <div className="intro">
        <div className="row">
          <Badge status={run.status} />
          <span className="mono">#{run.id.slice(0, 8)} · {run.service === "slotsync" ? "SlotSync" : run.service === "endpoint" ? "Local endpoint" : "DemoShop"}</span>
          <button
            className="icon push"
            aria-label="Download investigation JSON"
            title="Download investigation JSON"
            onClick={download}
          >
            <Download />
          </button>
        </div>
        <h2>{run.problem}</h2>
        <div className="metadata">
          <span>
            <Clock3 />
            Recorded {date(run.created_at)}
          </span>
          <span>
            <Activity />
            {duration(meta?.duration_ms)}
          </span>
          <span>{meta?.model || "Evidence only"}</span>
        </div>
      </div>
      <div className="tabs">
        {["Report", "Evidence", "Review", "Details"].map((name) => (
          <button
            key={name}
            disabled={!report && name === "Review"}
            aria-pressed={tab === name}
            onClick={() => {
              setTab(name);
              setTarget(0);
            }}
          >
            {name}
            {name === "Evidence" && <b>{run.steps.length}</b>}
            {name === "Review" && run.review && <Check />}
          </button>
        ))}
      </div>
      <div className="content">
        {meta?.error && (
          <p role="alert">Investigation failed · {readable(meta.error)}</p>
        )}
        {tab === "Report" &&
          (report ? (
            <>
              <div className="finding">
                <div className="row">
                  <span className="eyebrow">
                    {report.possible_cause
                      ? "Possible cause"
                      : "Cause undetermined"}
                  </span>
                  <span className="confidence">
                    <ShieldCheck />
                    {report.confidence} confidence
                  </span>
                </div>
                <p>{report.possible_cause || report.summary}</p>
                <div className="refs">
                  Evidence{" "}
                  {report.evidence_ids.map((id) => (
                    <button key={id} onClick={() => inspect(id)}>
                      E{id} <ArrowUpRight />
                    </button>
                  ))}
                </div>
              </div>
              {report.possible_cause && (
                <>
                  <h3>Summary</h3>
                  <p>{report.summary}</p>
                </>
              )}
              <h3>What remains unknown</h3>
              <p>{report.uncertainty}</p>
              <h3>
                <ListChecks />
                Suggested checks
              </h3>
              <ol>
                {report.next_checks.map((check, i) => (
                  <li key={i}>{check}</li>
                ))}
              </ol>
              <div className="footnote">
                {meta?.report_origin === "backend_safeguard"
                  ? "Generated by backend safeguard"
                  : meta?.report_origin === "backend_with_model_suggestions"
                    ? "Evidence summary with Gemini-suggested checks"
                    : meta?.report_origin === "model"
                    ? "Generated by Gemini"
                    : meta?.report_origin === "scripted"
                      ? "Scripted example"
                      : "Report origin unrecorded"}{" "}
                · {meta?.prompt_version}
                <button onClick={() => setTab("Review")}>
                  <MessageSquareText />
                  {run.review ? "View review" : "Review report"}
                </button>
              </div>
            </>
          ) : (
            <p>
              No report was generated. Open Evidence to inspect the collected
              checks.
            </p>
          ))}
        {tab === "Evidence" && (
          <>
            <h3>Tool activity</h3>
            <p>Expand a check to inspect its inputs and result.</p>
            {run.steps.map((step) => (
              <Evidence
                key={step.evidence_id}
                step={step}
                active={target === step.evidence_id}
              />
            ))}
            {!run.steps.length && <p>No checks executed.</p>}
          </>
        )}
        {tab === "Review" && <Review run={run} update={update} />}
        {tab === "Details" && (
          <>
            <h3>Run details</h3>
            <dl>
              {Object.entries({
                id: run.id,
                service: run.service,
                created_at: run.created_at,
                ...meta,
              }).map(([key, val]) => (
                <div key={key}>
                  <dt>{readable(key)}</dt>
                  <dd>{val ?? "—"}</dd>
                </div>
              ))}
            </dl>
          </>
        )}
      </div>
    </article>
  );
}
