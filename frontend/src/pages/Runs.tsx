import { useState } from "react";
import { EmptyState, formatDate, GuideLink, Load, PageHeader, Status, TableScroll } from "../components/ui";
import { Pagination, useCursor } from "../components/Pagination";
import { Link } from "../router";
import type { RunFilters, RunStatus, RunType } from "../service/types";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

export function elapsed(start: string, end?: string) {
  const seconds = Math.max(0, Math.round(((end ? Date.parse(end) : Date.now()) - Date.parse(start)) / 1000));
  if (!Number.isFinite(seconds)) return "Unknown";
  if (seconds < 60) return `${seconds} s`;
  const minutes = Math.floor(seconds / 60);
  return minutes < 60 ? `${minutes} min ${seconds % 60} s` : `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
}

export default function Runs() {
  const { api } = useSession();
  const [filters, setFilters] = useState<RunFilters>({});
  const paging = useCursor(JSON.stringify(filters));
  const datasets = useResource((signal) => api.listDatasets({}, signal), [api]);
  const runs = useResource((signal) => api.listRuns({ ...filters, cursor: paging.cursor }, signal), [api, filters, paging.cursor]);
  const set = (key: keyof RunFilters, value: string) => setFilters((f) => ({ ...f, [key]: value || undefined }));

  const select = (id: string, label: string, key: keyof RunFilters, options: [string, string][]) => (
    <div className="field" style={{ flex: "1 1 11rem" }}>
      <label className="label" htmlFor={id}>{label}</label>
      <select id={id} className="input" value={(filters[key] as string) ?? ""} onChange={(e) => set(key, e.target.value)}>
        <option value="">All</option>
        {options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
      </select>
    </div>
  );

  return (
    <div className="shell page">
      <PageHeader eyebrow="Runs" title={<>Processing <em>history</em></>} actions={<button type="button" className="btn" onClick={() => runs.reload()}>Refresh</button>}>
        Import processing and research executions, kept distinct. <GuideLink section="verify" />
      </PageHeader>
      <div className="row" style={{ marginBottom: "1rem", alignItems: "flex-end" }}>
        {select("run-type", "Type", "type", [["import", "Import"], ["research", "Research"]] satisfies [RunType, string][])}
        {select("run-status", "Status", "status", (["queued", "running", "succeeded", "failed", "blocked", "cancelled"] as RunStatus[]).map((s) => [s, s[0].toUpperCase() + s.slice(1)]))}
        {select("run-dataset", "Dataset", "datasetId", datasets.data?.items.map((d) => [d.id, d.name]) ?? [])}
        {select("run-since", "Started", "since", [["24h", "Last 24 hours"], ["7d", "Last 7 days"], ["30d", "Last 30 days"]])}
      </div>
      <Load resource={runs}>
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState title="No runs to show">
              <p className="muted">Runs appear after an import or a research query. Adjust the filters if you expected one.</p>
            </EmptyState>
          ) : (
            <>
              <TableScroll label="Runs table">
                <table>
                  <thead><tr><th scope="col">Run</th><th scope="col">Type</th><th scope="col">Dataset</th><th scope="col">Status</th><th scope="col">Started</th><th scope="col">Elapsed</th></tr></thead>
                  <tbody>
                    {page.items.map((r) => (
                      <tr key={`${r.type}:${r.id}`}>
                        <td><Link className="link" to={`/runs/${encodeURIComponent(r.id)}?type=${r.type}`}>{r.id}</Link></td>
                        <td>{r.type === "import" ? "Import" : "Research"}</td>
                        <td>{r.datasetName}</td>
                        <td><Status value={r.status} /></td>
                        <td>{formatDate(r.startedAt)}</td>
                        <td className="num">{elapsed(r.startedAt, r.endedAt)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableScroll>
              <Pagination paging={paging} next={page.nextCursor} />
            </>
          )
        }
      </Load>
    </div>
  );
}
