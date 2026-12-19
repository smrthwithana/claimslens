"use client";

import { FormEvent, useState } from "react";

type QueueItem = {
  assessmentId: string;
  claimId: string;
  claimNumber: string;
  claimStatus: string;
  uncertainty: number;
  summary: string;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function api(path: string, init: RequestInit = {}) {
  const response = await fetch(`${API_BASE}${path}`, { ...init, credentials: "include", headers: { "Content-Type": "application/json", ...(init.headers ?? {}) } });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail ?? "The request could not be completed.");
  return body;
}

export default function Home() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loggedIn, setLoggedIn] = useState(false);
  const [queue, setQueue] = useState<QueueItem[]>([]);
  const [selected, setSelected] = useState<QueueItem | null>(null);
  const [decision, setDecision] = useState("request_more_evidence");
  const [rationale, setRationale] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function loadQueue() {
    const items = await api("/api/v1/reviewer/queue");
    setQueue(items);
  }

  async function login(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await api("/api/v1/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
      await loadQueue();
      setLoggedIn(true);
      setMessage("Signed in. Select an assessment to review.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Sign-in failed.");
    } finally {
      setBusy(false);
    }
  }

  async function submitReview(event: FormEvent) {
    event.preventDefault();
    if (!selected) return;
    setBusy(true);
    setMessage("");
    try {
      await api(`/api/v1/assessments/${selected.assessmentId}/review`, { method: "POST", headers: { "Idempotency-Key": crypto.randomUUID() }, body: JSON.stringify({ decision, rationale }) });
      setSelected(null);
      setRationale("");
      await loadQueue();
      setMessage("Human review decision recorded.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Review submission failed.");
    } finally {
      setBusy(false);
    }
  }

  async function logout() {
    await api("/api/v1/auth/logout", { method: "POST" }).catch(() => undefined);
    setLoggedIn(false);
    setQueue([]);
    setSelected(null);
  }

  if (!loggedIn) {
    return (
      <main className="shell">
        <section className="card login-card">
          <p className="eyebrow">ClaimLens AI</p>
          <h1>Evidence-backed claim review</h1>
          <p className="muted">AI findings are advisory. Human reviewers make consequential decisions.</p>
          <form onSubmit={login}>
            <label>Email<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
            <label>Password<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
            <button disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
          </form>
          {message && <p className="message">{message}</p>}
        </section>
      </main>
    );
  }

  return (
    <main className="shell">
      <header className="topbar"><div><p className="eyebrow">ClaimLens AI</p><h1>Reviewer dashboard</h1></div><button className="secondary" onClick={logout}>Sign out</button></header>
      <p className="muted">Assessments awaiting human review. AI cannot approve or reject claims.</p>
      {message && <p className="message">{message}</p>}
      <section className="grid">
        <div className="card"><h2>Review queue</h2>{queue.length === 0 ? <p className="muted">No assessments are waiting for review.</p> : <div className="queue">{queue.map((item) => <button className={`queue-item ${selected?.assessmentId === item.assessmentId ? "selected" : ""}`} key={item.assessmentId} onClick={() => setSelected(item)}><strong>{item.claimNumber}</strong><span>{item.summary}</span><small>Uncertainty: {Math.round(item.uncertainty * 100)}%</small></button>)}</div>}</div>
        <div className="card"><h2>Human decision</h2>{selected ? <form onSubmit={submitReview}><p className="muted">Claim {selected.claimNumber}</p><label>Decision<select value={decision} onChange={(event) => setDecision(event.target.value)}><option value="approve_claim">Approve claim</option><option value="reject_claim">Reject claim</option><option value="request_more_evidence">Request more evidence</option></select></label><label>Rationale<textarea value={rationale} onChange={(event) => setRationale(event.target.value)} minLength={10} maxLength={5000} required placeholder="Explain the human decision and evidence considered." /></label><button disabled={busy}>{busy ? "Recording…" : "Record human decision"}</button></form> : <p className="muted">Choose an assessment from the queue.</p>}</div>
      </section>
    </main>
  );
}
