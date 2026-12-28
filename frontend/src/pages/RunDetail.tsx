import { useEffect, useRef, useState } from "react";
import { ConfirmDialog } from "../components/Dialog";
import { formatDate, Load, PageHeader, ProblemNotice, Status } from "../components/ui";
import { Link } from "../router";
import { describeError, type Problem } from "../service/errors";
import { pollDelayMs } from "../service/polling";
import type { RunDetail as Run, RunType } from "../service/types";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";
import { elapsed } from "./Runs";

export default function RunDetail({ id, type }: { id: string; type: RunType }) {
  const { api, expire } = useSession();
  const run = useResource((signal) => api.getRun(type, id, signal), [api, type, id]);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const attempt = useRef(0);
  const [announcement, setAnnouncement] = useState("");

  const status = run.data?.status;
  useEffect(() => {
    if (status) setAnnouncement(`Run status: ${status}`);
  }, [status]);

  // Poll with backoff only while the run is active.
  useEffect(() => {
    if (status !== "queued" && status !== "running") return;
    const timer = setTimeout(() => run.reload(true), pollDelayMs(attempt.current++));
    return () => clearTimeout(timer);
  }, [run.data, status, run.reload]);

  const act = async (kind: "cancel" | "retry", data: Run) => {
    setBusy(true);
    setProblem(null);
    try {
      await (kind === "cancel" ? api.cancelRun(type, id, data.stateVersion) : api.retryRun(type, id, data.stateVersion));
      attempt.current = 0;
      run.reload();
    } catch (error) {
      const next = describeError(error);
      setProblem(next);
      if (next.kind === "auth") expire();
      else run.reload(); // Stale state or lost access: show what is true now.
    } finally {
      setBusy(false);
      setConfirm(false);
    }
  };

  return (
    <div className="shell page">
      <p style={{ marginBottom: "1rem" }}><Link className="link" to="/runs">← Runs</Link></p>
      <p className="sr-only" role="status">{announcement}</p>
      <Load resource={run} rows={6}>
        {(r) => (
          <>
            <PageHeader
              eyebrow={r.type === "import" ? "Import run" : "Research execution"}
              title={r.datasetName}
              actions={
                <>
                  {r.permittedActions.includes("cancel") && <button type="button" className="btn btn-danger" disabled={busy} onClick={() => setConfirm(true)}>Cancel run</button>}
                  {r.permittedActions.includes("retry") && <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void act("retry", r)}>Retry run</button>}
                </>
              }
            >
              Reference <span className="num">{r.id}</span>
            </PageHeader>
            {problem && <div style={{ marginBottom: "1rem" }}><ProblemNotice problem={problem} /></div>}
            <dl className="facts" style={{ marginBottom: "2rem" }}>
              <div><dt>Status</dt><dd><Status value={r.status} /></dd></div>
              <div><dt>Started</dt><dd>{formatDate(r.startedAt)}</dd></div>
              <div><dt>Elapsed</dt><dd className="num">{elapsed(r.startedAt, r.endedAt)}</dd></div>
            </dl>
            {(r.status === "running" || r.status === "queued") && (
              <div style={{ marginBottom: "1.5rem" }}>
                {r.progress && r.progress.total > 0 ? (
                  <>
                    <progress max={r.progress.total} value={r.progress.done} aria-label="Run progress" />
                    <p className="small muted num">{r.progress.done} of {r.progress.total} steps</p>
                  </>
                ) : (
                  <>
                    <div className="indeterminate" aria-hidden="true"><span /></div>
                    <p className="small muted">In progress. Total work is not known.</p>
                  </>
                )}
              </div>
            )}
            {r.issues.length > 0 && (
              <div className="notice notice-bad" style={{ marginBottom: "1.5rem" }}>
                <h3>Issues</h3>
                <ul style={{ paddingLeft: "1.2rem", margin: 0 }}>{r.issues.map((i) => <li key={i.code}>{i.message} <span className="muted small">({i.code})</span></li>)}</ul>
              </div>
            )}
            <h2 style={{ marginBottom: ".5rem" }}>Stages</h2>
            <ol className="stages">
              {r.stages.map((s) => (
                <li key={s.name} data-status={s.status}>
                  <span>{s.name}{s.note && <span className="hint" style={{ display: "block" }}>{s.note}</span>}</span>
                  <span className={`small status status-${s.status === "done" ? "ok" : s.status === "failed" ? "bad" : "neutral"}`}>{s.status[0].toUpperCase() + s.status.slice(1)}</span>
                </li>
              ))}
            </ol>
            <div className="row" style={{ marginBlock: "1.5rem" }}>
              <Link className="btn" to={`/datasets/${encodeURIComponent(r.datasetId)}`}>View input dataset</Link>
              {r.type === "import" && <Link className="btn" to={`/quality?dataset=${encodeURIComponent(r.datasetId)}&run=${encodeURIComponent(r.id)}`}>View quality</Link>}
              {r.type === "research" && r.researchId && <Link className="btn" to={`/research/${encodeURIComponent(r.researchId)}`}>View question</Link>}
            </div>
            <h2 style={{ marginBottom: ".5rem" }}>Attempts</h2>
            <ol style={{ listStyle: "none", padding: 0, borderTop: "1px solid var(--rule)" }}>
              {r.attempts.map((a) => (
                <li key={a.number} className="row between" style={{ borderBottom: "1px solid var(--rule)", paddingBlock: ".6rem" }}>
                  <span className="num">Attempt {a.number} · {formatDate(a.startedAt)}</span>
                  <Status value={a.status} />
                </li>
              ))}
            </ol>
            <ConfirmDialog open={confirm} title="Cancel this run?" confirmLabel="Cancel run" danger busy={busy} onClose={() => setConfirm(false)} onConfirm={() => void act("cancel", r)}>
              <p className="muted">Work already completed stays in the attempt history. No new result is released.</p>
            </ConfirmDialog>
          </>
        )}
      </Load>
    </div>
  );
}
