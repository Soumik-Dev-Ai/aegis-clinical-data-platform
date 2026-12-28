import { useEffect, useRef, useState } from "react";
import { formatDate, Load, MeasureValue, PageHeader, ProblemNotice, Status } from "../components/ui";
import { Link } from "../router";
import { describeError, type Problem } from "../service/errors";
import { downloadWithTicket } from "../service/download";
import { Latest } from "../service/freshness";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

export default function ReportDetail({ id }: { id: string }) {
  const { api, can, expire } = useSession();
  const report = useResource((signal) => api.getReport(id, signal), [api, id]);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [revoked, setRevoked] = useState(false);
  const [busy, setBusy] = useState("");
  const [done, setDone] = useState("");
  const latest = useRef(new Latest());
  useEffect(() => {
    const requests = latest.current;
    return () => requests.cancel();
  }, []);

  const download = async (format: string) => {
    const request = latest.current.next();
    setBusy(format);
    setProblem(null);
    setDone("");
    try {
      const saved = await downloadWithTicket(api, () => api.createReportTicket(id, format), `aegis-report-${id}.${format.toLowerCase()}`, request.isCurrent);
      if (saved) setDone("Download started.");
    } catch (error) {
      if (!request.isCurrent()) return;
      const next = describeError(error);
      setProblem(next);
      // Lost or expired permission: clear what is on screen.
      if (next.kind === "denied" || next.kind === "expired" || next.kind === "auth") setRevoked(true);
      if (next.kind === "auth") expire();
    } finally {
      if (request.isCurrent()) setBusy("");
    }
  };

  const retry = () => {
    setRevoked(false);
    setProblem(null);
    report.reload();
  };

  return (
    <div className="shell page">
      <p style={{ marginBottom: "1rem" }}><Link className="link" to="/reports">← Reports</Link></p>
      {problem && (
        <div style={{ marginBottom: "1rem" }}>
          <ProblemNotice problem={problem} onRetry={revoked ? retry : undefined} />
        </div>
      )}
      {!revoked && (
        <Load resource={report} rows={6}>
          {(r) => (
            <article>
              <PageHeader
                eyebrow="Report"
                title={r.title}
                actions={
                  can("report.export") &&
                  r.status === "available" &&
                  r.formats.map((format) => (
                    <button key={format} type="button" className="btn btn-primary" disabled={!!busy} onClick={() => void download(format)}>
                      {busy === format ? "Preparing…" : `Download ${format}`}
                    </button>
                  ))
                }
              >
                Revision <span className="num">{r.revision}</span> · {formatDate(r.createdAt)}
              </PageHeader>
              <p className="small muted" role="status">{done}</p>
              <dl className="facts" style={{ marginBottom: "2rem" }}>
                <div><dt>Availability</dt><dd><Status value={r.status} /></dd></div>
                <div><dt>Snapshot</dt><dd>{r.snapshot}</dd></div>
                <div><dt>Verification scope</dt><dd>{r.verificationScope ?? "No verification attested"}</dd></div>
              </dl>
              {r.status === "withheld" ? (
                <p className="notice notice-warn">Result withheld under the applicable privacy policy. No file is produced.</p>
              ) : r.status === "pending" ? (
                <p className="notice">This report is still pending.</p>
              ) : (
                <section aria-labelledby="report-results">
                  <h2 id="report-results">Results</h2>
                  <dl className="facts" style={{ marginTop: ".75rem" }}>
                    {r.results.map((m) => (
                      <div key={m.label} className="rule-top"><dt>{m.label}</dt><dd style={{ fontSize: "2.4rem" }}><MeasureValue measure={m} /></dd></div>
                    ))}
                  </dl>
                </section>
              )}
              <div style={{ display: "grid", gap: "2rem", gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,20rem),1fr))", marginTop: "2.5rem" }}>
                <section className="rule-top">
                  <h3>Methods</h3>
                  <ul className="small" style={{ paddingLeft: "1.2rem" }}>{r.methods.map((m) => <li key={m}>{m}</li>)}</ul>
                </section>
                <section className="rule-top">
                  <h3>Limitations</h3>
                  <ul className="small" style={{ paddingLeft: "1.2rem" }}>{r.limitations.map((m) => <li key={m}>{m}</li>)}</ul>
                </section>
                {r.reproducibility && (
                  <section className="rule-top">
                    <h3>Reproducibility</h3>
                    <dl className="small">{r.reproducibility.map((x) => <div key={x.name} style={{ marginBottom: ".4rem" }}><dt className="muted">{x.name}</dt><dd style={{ margin: 0, overflowWrap: "anywhere" }}>{x.value}</dd></div>)}</dl>
                  </section>
                )}
                <section className="rule-top">
                  <h3>Version history</h3>
                  <ul className="small" style={{ paddingLeft: "1.2rem" }}>{r.history.map((h) => <li key={h.revision}>Revision {h.revision} · {formatDate(h.createdAt)} · {h.note}</li>)}</ul>
                </section>
              </div>
            </article>
          )}
        </Load>
      )}
    </div>
  );
}
