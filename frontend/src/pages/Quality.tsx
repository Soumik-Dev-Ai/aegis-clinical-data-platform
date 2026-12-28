import { useState } from "react";
import { Combobox } from "../components/Combobox";
import { ConfirmDialog } from "../components/Dialog";
import { EmptyState, GuideLink, Load, MeasureValue, PageHeader, ProblemNotice, Status, TableScroll } from "../components/ui";
import { Link, useRouter } from "../router";
import { describeError, type Problem } from "../service/errors";
import type { Availability, DatasetSummary, QualityReport, QualitySummary } from "../service/types";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

function Evidence({ title, data }: { title: string; data: { availability: Availability; summary: string } }) {
  return (
    <section className="rule-top stack" style={{ gap: ".35rem" }}>
      <div className="row between"><h2 className="subhead">{title}</h2><Status value={data.availability} /></div>
      {data.availability === "available" && <p className="small muted">{data.summary}</p>}
    </section>
  );
}

function Report({ report, summary, language, onLanguage, onApproveBaseline, baselineBusy }: {
  report: QualityReport;
  summary?: QualitySummary | null;
  language: string;
  onLanguage: (lang: string) => void;
  onApproveBaseline?: () => void;
  baselineBusy?: boolean;
}) {
  const optional = [
    ["Drift", report.drift],
    ["Mapping coverage", report.mappingCoverage],
    ["Date-shift equivalence", report.dateShift],
    ["Independent checks", report.independentChecks],
  ] as const;
  return (
    <div className="stack" style={{ gap: "2rem" }}>
      {report.canApproveBaseline && onApproveBaseline && (
        <div className="notice row between">
          <p className="small">Clean candidate run awaiting independent baseline review.</p>
          <button type="button" className="btn btn-primary" disabled={baselineBusy} onClick={onApproveBaseline}>Approve baseline</button>
        </div>
      )}
      {summary && (
        <section className="panel stack" style={{ gap: ".6rem" }} aria-labelledby="plain-summary">
          <div className="row between">
            <div className="row">
              <h2 id="plain-summary">Plain-language quality summary</h2>
              {summary.verified && <span className="pill">Verified · {summary.source}{summary.model ? ` (${summary.model})` : ""}</span>}
            </div>
            <label className="row small muted" style={{ gap: ".45rem" }}>
              Language
              <select className="input" style={{ width: "auto", minHeight: "38px" }} aria-label="Summary language" value={language} onChange={(e) => onLanguage(e.target.value)}>
                <option value="en">English</option>
                <option value="Hindi">Hindi</option>
                <option value="Spanish">Spanish</option>
                <option value="French">French</option>
              </select>
            </label>
          </div>
          <p>{summary.summary}</p>
        </section>
      )}
      <div style={{ display: "grid", gap: "1.5rem", gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,18rem),1fr))" }}>
        <Evidence title="Security state" data={report.security} />
        <Evidence title="Reconciliation" data={report.reconciliation} />
      </div>
      <section aria-labelledby="dispositions">
        <h2 id="dispositions" style={{ marginBottom: ".75rem" }}>Record dispositions</h2>
        <dl className="facts">
          {report.categories.map((m) => (
            <div key={m.label} className="rule-top">
              <dt>{m.label}</dt>
              <dd style={{ fontSize: "1.8rem" }}><MeasureValue measure={m} /></dd>
            </div>
          ))}
        </dl>
      </section>
      <section aria-labelledby="findings">
        <h2 id="findings" style={{ marginBottom: ".75rem" }}>Findings</h2>
        {report.findings.length === 0 ? (
          <p className="muted">No findings were returned for this run.</p>
        ) : (
          <TableScroll label="Quality findings">
            <table>
              <thead><tr><th scope="col">Rule</th><th scope="col">Disposition</th><th scope="col">Records</th><th scope="col">Run</th></tr></thead>
              <tbody>
                {report.findings.map((f) => (
                  <tr key={`${f.rule}-${f.disposition}`}>
                    <td>{f.rule}</td>
                    <td>{f.disposition}</td>
                    <td><MeasureValue measure={f.measure} /></td>
                    <td><Link className="link" to={`/runs/${encodeURIComponent(report.runId)}?type=import`}>Import run</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableScroll>
        )}
      </section>
      <div style={{ display: "grid", gap: "1.5rem", gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,18rem),1fr))" }}>
        <Evidence title="Structural readiness" data={report.structuralReadiness} />
        <Evidence title="Evidence for your question" data={report.questionEvidence} />
        {optional.map(([title, data]) => data && <Evidence key={title} title={title} data={data} />)}
      </div>
    </div>
  );
}

function Selected({ datasetId, runId, datasets }: { datasetId: string; runId: string; datasets: DatasetSummary[] }) {
  const { api, expire } = useSession();
  const { navigate } = useRouter();
  const [language, setLanguage] = useState("en");
  const [confirmBaseline, setConfirmBaseline] = useState(false);
  const [baselineBusy, setBaselineBusy] = useState(false);
  const [baselineProblem, setBaselineProblem] = useState<Problem | null>(null);
  const detail = useResource((signal) => (datasetId ? api.getDataset(datasetId, signal) : Promise.resolve(null)), [api, datasetId]);
  const report = useResource((signal) => (runId ? api.getQuality(runId, signal) : Promise.resolve(null)), [api, runId]);
  const summary = useResource(
    (signal) => (runId && api.getQualitySummary ? api.getQualitySummary(runId, language, signal) : Promise.resolve(null)),
    [api, runId, language],
  );
  const approveBaseline = async () => {
    if (!api.approveBaseline || !runId) return;
    setBaselineBusy(true);
    setBaselineProblem(null);
    try {
      await api.approveBaseline(runId);
      setConfirmBaseline(false);
      report.reload();
    } catch (error) {
      const next = describeError(error);
      setBaselineProblem(next);
      if (next.kind === "auth") expire();
    } finally {
      setBaselineBusy(false);
    }
  };
  const chosen = datasets.find((d) => d.id === datasetId) ?? detail.data ?? undefined;
  const runs = detail.data?.versions.filter((v) => v.runId) ?? [];
  const go = (dataset: string, run = "") => {
    const query = new URLSearchParams();
    if (dataset) query.set("dataset", dataset);
    if (run) query.set("run", run);
    navigate(`/quality${query.size ? `?${query}` : ""}`, { replace: true, keepScroll: true });
  };

  return (
    <>
      <div className="row" style={{ alignItems: "flex-start", marginBottom: "2rem" }}>
        <div style={{ flex: "1 1 18rem", maxWidth: "26rem", minWidth: 0 }}>
          <Combobox
            id="quality-dataset"
            label="Dataset"
                        value={chosen ? { code: chosen.id, label: chosen.name } : null}
            load={async (q, signal) => (await api.listDatasets({ q: q || undefined }, signal)).items.map((d) => ({ code: d.id, label: d.name }))}
            onChange={(v) => go(v?.code ?? "")}
          />
        </div>
        <div className="field" style={{ flex: "1 1 18rem", maxWidth: "26rem", minWidth: 0 }}>
          <label className="label" htmlFor="quality-run">Version and processing run</label>
          <select id="quality-run" className="input" value={runId} disabled={!runs.length} onChange={(e) => go(datasetId, e.target.value)}>
            <option value="">{datasetId ? (detail.loading ? "Loading runs" : runs.length ? "Select a run" : "No processing runs") : "Select a dataset first"}</option>
            {runs.map((v) => <option key={v.id} value={v.runId}>Version {v.version} · run {v.runId}</option>)}
          </select>
        </div>
      </div>
      {baselineProblem && <div style={{ marginBottom: "1rem" }}><ProblemNotice problem={baselineProblem} /></div>}
      {!runId ? (
        <EmptyState title="Choose a run">
          <p className="muted">Quality is reported per dataset version and processing run.</p>
        </EmptyState>
      ) : (
        <Load resource={report} rows={6}>
          {(data) => (data ? (
            <Report
              report={data}
              summary={summary.data}
              language={language}
              onLanguage={setLanguage}
              onApproveBaseline={api.approveBaseline ? () => setConfirmBaseline(true) : undefined}
              baselineBusy={baselineBusy}
            />
          ) : null)}
        </Load>
      )}
      <ConfirmDialog open={confirmBaseline} title="Approve quality baseline?" confirmLabel="Approve baseline" busy={baselineBusy} onClose={() => setConfirmBaseline(false)} onConfirm={() => void approveBaseline()}>
        <p className="muted">Marks this verified run as the comparison baseline for future dataset imports.</p>
      </ConfirmDialog>
    </>
  );
}

export default function Quality() {
  const { api } = useSession();
  const { location } = useRouter();
  const datasets = useResource((signal) => api.listDatasets({}, signal), [api]);
  return (
    <div className="shell page">
      <PageHeader eyebrow="Quality" title={<>What was <em>accepted</em></>}>
        Dispositions and readiness for one processing run. <GuideLink section="validate" />
      </PageHeader>
      <Load resource={datasets}>
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState title="No datasets to inspect">
              <Link className="btn" to="/datasets/import">Import a dataset</Link>
            </EmptyState>
          ) : (
            <Selected datasetId={location.search.get("dataset") ?? ""} runId={location.search.get("run") ?? ""} datasets={page.items} />
          )
        }
      </Load>
    </div>
  );
}
