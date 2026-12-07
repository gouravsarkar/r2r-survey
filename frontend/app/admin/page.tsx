"use client";

import { FormEvent, useEffect, useState } from "react";
import type { AdminSummary } from "@/lib/types";

const TOKEN_KEY = "r2r-admin-token";

export default function AdminPage() {
  const [token, setToken] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [data, setData] = useState<AdminSummary | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // sessionStorage: the token is forgotten when the browser tab closes.
    const saved = sessionStorage.getItem(TOKEN_KEY);
    if (saved) load(saved);
  }, []);

  async function load(t: string) {
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/admin/summary", { headers: { Authorization: `Bearer ${t}` }, cache: "no-store" });
      if (res.status === 401) {
        sessionStorage.removeItem(TOKEN_KEY);
        setToken("");
        setData(null);
        setError("Your session has ended. Please sign in again.");
        return;
      }
      if (!res.ok) throw new Error(String(res.status));
      setData(await res.json());
      setToken(t);
      sessionStorage.setItem(TOKEN_KEY, t);
    } catch {
      setError("Couldn't reach the server. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  async function downloadCsv() {
    const res = await fetch("/api/admin/export.csv", { headers: { Authorization: `Bearer ${token}` } });
    if (!res.ok) {
      setError("CSV download failed.");
      return;
    }
    const blob = await res.blob();
    const match = /filename="([^"]+)"/.exec(res.headers.get("Content-Disposition") ?? "");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = match?.[1] ?? "r2r-survey.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  }

  async function signIn(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/admin/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: username.trim(), password }),
      });
      if (res.status === 401) {
        setError("Incorrect username or password.");
        return;
      }
      if (!res.ok) throw new Error(String(res.status));
      const { token: t } = await res.json();
      setPassword("");
      await load(t);
    } catch {
      setError("Couldn't reach the server. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  function signOut() {
    fetch("/api/admin/logout", { method: "POST", headers: { Authorization: `Bearer ${token}` } }).catch(() => {});
    sessionStorage.removeItem(TOKEN_KEY);
    setToken("");
    setData(null);
  }

  if (!token || !data) {
    return (
      <section className="card narrow">
        <h1>Admin sign-in</h1>
        <form onSubmit={signIn}>
          <label className="field">
            <span>Username</span>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              autoFocus
            />
          </label>
          <label className="field">
            <span>Password</span>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
            />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="primary" disabled={loading || !username.trim() || !password}>
            {loading ? "Signing in…" : "Sign in"}
          </button>
        </form>
      </section>
    );
  }

  const pct = (n: number) => (data.total ? Math.round((n / data.total) * 100) : 0);

  return (
    <section className="admin">
      <div className="admin-head">
        <h1>Survey results</h1>
        <div className="actions">
          <button className="secondary" onClick={() => load(token)} disabled={loading}>
            {loading ? "Refreshing…" : "Refresh"}
          </button>
          <button className="primary" onClick={downloadCsv} disabled={!data.total}>
            Download CSV
          </button>
          <button className="link-btn" onClick={signOut}>Sign out</button>
        </div>
      </div>
      {error && <p className="error">{error}</p>}

      <div className="stats">
        <Stat label="Responses" value={data.total} />
        <Stat label="Anonymous" value={data.anonymous} note={`${pct(data.anonymous)}%`} />
        <Stat label="Named" value={data.named} note={`${pct(data.named)}%`} />
        <Stat label="Heard of sponsors" value={data.sponsors.yes} note={`${pct(data.sponsors.yes)}% said yes`} />
      </div>

      {data.total === 0 ? (
        <p className="card muted">No responses yet.</p>
      ) : (
        <>
          <h2>Average ratings (1–5)</h2>
          <div className="card">
            {data.ratings.map((r) => (
              <div key={r.id} className="rating-row">
                <div className="rating-text">{r.text}</div>
                <div className="rating-bar">
                  <div style={{ width: `${((r.average ?? 0) / 5) * 100}%` }} />
                </div>
                <div className="rating-avg">{r.average?.toFixed(2) ?? "–"}</div>
                <div className="dist muted">
                  {[1, 2, 3, 4, 5].map((n) => (
                    <span key={n} title={`${r.distribution[n] ?? 0} people rated ${n}`}>
                      {n}: {r.distribution[n] ?? 0}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <h2>All responses</h2>
          <div className="table-wrap card">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Date</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Event</th>
                  <th>Talks</th>
                  <th>Return</th>
                  <th>Venue</th>
                  <th>Sponsors</th>
                  <th>Comments</th>
                </tr>
              </thead>
              <tbody>
                {data.responses.map((r) => (
                  // data-label is shown as the field name when the table turns into cards on phones.
                  <tr key={r.id}>
                    <td data-label="#">{r.id}</td>
                    <td data-label="Date" className="nowrap">{r.submitted_at.slice(0, 10)}</td>
                    <td data-label="Name">{r.anonymous ? <em className="muted">Anonymous</em> : r.name}</td>
                    <td data-label="Email" className={r.email ? "" : "empty"}>{r.email ?? ""}</td>
                    <td data-label="Event">{r.q1_experience}</td>
                    <td data-label="Talks">{r.q2_talks}</td>
                    <td data-label="Return">{r.q3_return}</td>
                    <td data-label="Venue">{r.q4_venue}</td>
                    <td data-label="Sponsors">{r.q5_sponsors ? "Yes" : "No"}</td>
                    <td data-label="Comments" className={`comment ${r.q6_comments ? "" : "empty"}`}>
                      {r.q6_comments ?? ""}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}

function Stat({ label, value, note }: { label: string; value: number; note?: string }) {
  return (
    <div className="stat card">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {note && <div className="muted">{note}</div>}
    </div>
  );
}
