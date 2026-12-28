import { useEffect, useState } from "react";
import { EmptyState, formatDate, GuideLink, Load, PageHeader, ProblemNotice, Status, TableScroll } from "../components/ui";
import { Pagination, useCursor } from "../components/Pagination";
import { Link } from "../router";
import { describeError, type Problem } from "../service/errors";
import type { DatasetState } from "../service/types";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

const STATES: DatasetState[] = ["active", "uploading", "quarantined", "scanning", "validating", "processing", "verifying", "review", "failed", "archived"];

export default function Datasets() {
  const { api, can, expire } = useSession();
  const [text, setText] = useState("");
  const [q, setQ] = useState("");
  const [state, setState] = useState<DatasetState | "">("");
  const [termProblem, setTermProblem] = useState<Problem | null>(null);
  const [termBusy, setTermBusy] = useState(false);
  const paging = useCursor(`${q}|${state}`);
  useEffect(() => {
    const timer = setTimeout(() => setQ(text.trim()), 200);
    return () => clearTimeout(timer);
  }, [text]);
  const list = useResource((signal) => api.listDatasets({ q: q || undefined, state: state || undefined, cursor: paging.cursor }, signal), [api, q, state, paging.cursor]);
  const terms = useResource((signal) => (api.listTerminology ? api.listTerminology(signal) : Promise.resolve([])), [api]);

  const termAction = async (op: () => Promise<void>) => {
    setTermBusy(true);
    setTermProblem(null);
    try {
      await op();
      terms.reload();
    } catch (error) {
      const p = describeError(error);
      setTermProblem(p);
      if (p.kind === "auth") expire();
    } finally {
      setTermBusy(false);
    }
  };

  return (
    <div className="shell page">
      <PageHeader eyebrow="Datasets" title={<>Synthetic <em>sources</em></>} actions={can("dataset.import") && <Link className="btn btn-primary" to="/datasets/import">Import dataset</Link>}>
        Versions, processing state and the active snapshot. <GuideLink section="import" />
      </PageHeader>
      <div className="row" style={{ marginBottom: "1rem", alignItems: "flex-end" }} role="search">
        <div className="field" style={{ flex: "1 1 16rem" }}>
          <label className="label" htmlFor="dataset-search">Search datasets</label>
          <input id="dataset-search" className="input" type="search" value={text} onChange={(e) => setText(e.target.value)} />
        </div>
        <div className="field" style={{ flex: "0 1 14rem" }}>
          <label className="label" htmlFor="dataset-state">State</label>
          <select id="dataset-state" className="input" value={state} onChange={(e) => setState(e.target.value as DatasetState | "")}>
            <option value="">All states</option>
            {STATES.map((s) => <option key={s} value={s}>{s[0].toUpperCase() + s.slice(1)}</option>)}
          </select>
        </div>
      </div>
      <Load resource={list}>
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState title={q || state ? "No matching datasets" : "No datasets yet"}>
              <p className="muted">{q || state ? "Change the search or state filter." : "Import four related synthetic CSV files to create the first one."}</p>
              {!q && !state && can("dataset.import") && <Link className="btn" to="/datasets/import">Start an import</Link>}
            </EmptyState>
          ) : (
            <>
              <TableScroll label="Datasets table">
                <table>
                  <thead><tr><th scope="col">Name</th><th scope="col">State</th><th scope="col">Active version</th><th scope="col">Project</th><th scope="col">Updated</th></tr></thead>
                  <tbody>
                    {page.items.map((d) => (
                      <tr key={d.id}>
                        <td><Link className="link" to={`/datasets/${encodeURIComponent(d.id)}`}>{d.name}</Link></td>
                        <td><Status value={d.state} /></td>
                        <td className="num">{d.activeVersion ?? "None"}</td>
                        <td>{d.project ?? "None"}</td>
                        <td>{formatDate(d.updatedAt)}</td>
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
      {terms.data && terms.data.length > 0 && (
        <section className="rule-top stack" style={{ marginTop: "2.5rem" }}>
          <h2>Terminology packages</h2>
          {termProblem && <ProblemNotice problem={termProblem} />}
          <TableScroll label="Terminology packages">
            <table>
              <thead><tr><th scope="col">Name</th><th scope="col">Version</th><th scope="col">Status</th><th scope="col">Actions</th></tr></thead>
              <tbody>
                {terms.data.map((t) => (
                  <tr key={t.id}>
                    <td>{t.name}</td>
                    <td className="num">{t.version}</td>
                    <td><Status value={t.status === "approved" ? "active" : t.status} /></td>
                    <td className="row">
                      {t.status === "proposed" && api.approveTerminology && (
                        <button type="button" className="btn" disabled={termBusy} onClick={() => void termAction(() => api.approveTerminology!(t.id))}>Approve</button>
                      )}
                      {t.status !== "revoked" && api.revokeTerminology && (
                        <button type="button" className="btn btn-danger" disabled={termBusy} onClick={() => void termAction(() => api.revokeTerminology!(t.id))}>Revoke</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableScroll>
        </section>
      )}
    </div>
  );
}
