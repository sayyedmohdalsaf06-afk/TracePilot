import { useEffect, useState } from "react";
import { request, type Run } from "./data";

type Connection = { id: string; name: string; endpoint: string };
type Probe = { status: string; http_status: number | null; duration_ms: number };

export function Connections({ created }: { created: (run: Run) => void }) {
  const [items, setItems] = useState<Connection[]>([]);
  const [name, setName] = useState("");
  const [endpoint, setEndpoint] = useState("http://127.0.0.1:3000/api/v1/workshops");
  const [problem, setProblem] = useState("Check whether this endpoint is responding.");
  const [result, setResult] = useState<Probe | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function refresh() {
    setItems(await request<Connection[]>("/connections"));
  }
  useEffect(() => { void refresh().catch((e) => setError(e.message)); }, []);

  async function execute(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try { await action(); } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  return <section className="evaluation">
    <p>Configure a local HTTP endpoint. TracePilot records its response status and timing; it does not inspect the response body or diagnose a cause.</p>
    <div className="panel" style={{ padding: 24 }}>
      <h2>New connection</h2>
      <label>Application name<input value={name} maxLength={80} onChange={(e) => { setName(e.target.value); setResult(null); }} /></label>
      <label>Local endpoint<input value={endpoint} maxLength={500} onChange={(e) => { setEndpoint(e.target.value); setResult(null); }} /></label>
      <small>Local HTTP only. Do not include credentials or query parameters.</small>
      {error && <p role="alert">{error}</p>}
      {result && <p role="status">Test: {result.status.replaceAll("_", " ")}{result.http_status ? ` · HTTP ${result.http_status}` : ""} · {result.duration_ms} ms</p>}
      <div className="row">
        <button disabled={busy || !name.trim() || !endpoint.trim()} onClick={() => void execute(async () => {
          setResult(await request<Probe>("/connections/test", { name, endpoint }));
        })}>Test connection</button>
        <button className="primary" disabled={busy || !name.trim() || !endpoint.trim()} onClick={() => void execute(async () => {
          await request("/connections", { name, endpoint });
          setName(""); setResult(null); await refresh();
        })}>Save connection</button>
      </div>
    </div>
    <div className="panel" style={{ padding: 24, marginTop: 20 }}>
      <h2>Saved connections</h2>
      <label>Issue description<input maxLength={2000} value={problem} onChange={(e) => setProblem(e.target.value)} /></label>
      {items.length === 0 && <p>No connections saved yet.</p>}
      {items.map((item) => <div key={item.id} style={{ borderTop: "1px solid #e1e5ec", padding: "16px 0" }}>
        <strong>{item.name}</strong><p>{item.endpoint}</p>
        <button disabled={busy || !problem.trim()} onClick={() => void execute(async () => {
          created(await request<Run>(`/local-connections/${item.id}/collect`, { problem }));
        })}>Collect evidence</button>
      </div>)}
    </div>
  </section>;
}
