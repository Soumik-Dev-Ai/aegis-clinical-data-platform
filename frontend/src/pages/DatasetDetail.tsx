import { useEffect, useState } from "react";
import { ConfirmDialog } from "../components/Dialog";
import { formatDate, Load, PageHeader, ProblemNotice, Status, TableScroll } from "../components/ui";
import { Link, useRouter } from "../router";
import { describeError, type Problem } from "../service/errors";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

export default function DatasetDetail({ id }: { id: string }) {
  const { api, expire } = useSession();
  const { navigate } = useRouter();
  const dataset = useResource((signal) => api.getDataset(id, signal), [api, id]);
  const publishing=dataset.data?.versions.some(v=>v.notes==="staging");
  useEffect(()=>{
    if(!publishing)return;
    const timer=setTimeout(()=>dataset.reload(true),2000);
    return ()=>clearTimeout(timer);
  },[publishing,dataset.data,dataset.reload]);
  const [confirm, setConfirm] = useState<"archive" | "restore" | "delete" | "withdraw" | null>(null);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [busy, setBusy] = useState(false);

  const act = async (operation: () => Promise<void>, after: () => void) => {
    setBusy(true);
    setProblem(null);
    try {
      await operation();
      after();
    } catch (error) {
      const next = describeError(error);
      if (next.kind === "auth") expire();
      setProblem(next);
      if (next.kind === "denied") dataset.reload();
    } finally {
      setBusy(false);
      setConfirm(null);
    }
  };

  return (
    <div className="shell page">
      <p style={{ marginBottom: "1rem" }}><Link className="link" to="/datasets">← Datasets</Link></p>
      <Load resource={dataset}>
        {(d) => {
          const failed = d.versions.find((v) => v.state === "failed");
          const active = d.versions.find((v) => v.active);
          return (
            <>
              <PageHeader
                eyebrow="Dataset"
                title={d.name}
                actions={
                  <>
                    {d.permittedActions.includes("publish") && <Link className="btn" to={`/datasets/import?dataset=${encodeURIComponent(d.id)}`}>Upload correction</Link>}
                    {d.activeSnapshotId && d.permittedActions.includes("publish") && api.withdrawSnapshot && (
                      <button type="button" className="btn btn-danger" onClick={() => setConfirm("withdraw")}>Withdraw snapshot</button>
                    )}
                    {d.permittedActions.includes("archive") && <button type="button" className="btn" onClick={() => setConfirm("archive")}>Archive</button>}
                    {d.permittedActions.includes("restore") && <button type="button" className="btn" onClick={() => setConfirm("restore")}>Restore</button>}
                    {d.permittedActions.includes("delete") && <button type="button" className="btn btn-danger" onClick={() => setConfirm("delete")}>Delete</button>}
                  </>
                }
              >
                {d.purpose}
              </PageHeader>
              {problem && <div style={{ marginBottom: "1rem" }}><ProblemNotice problem={problem} onRetry={() => { setProblem(null); dataset.reload(); }} /></div>}
              {failed && active && (
                <div className="notice notice-warn" style={{ marginBottom: "1.5rem" }}>
                  Version {failed.version} failed. Version {active.version} remains the active version.
                </div>
              )}
              <dl className="facts" style={{ marginBottom: "2rem" }}>
                <div><dt>State</dt><dd><Status value={d.state} /></dd></div>
                <div><dt>Active version</dt><dd className="num">{d.activeVersion ?? "None"}</dd></div>
                <div><dt>Source declaration</dt><dd>{d.sourceDeclaration}</dd></div>
                <div><dt>Project</dt><dd>{d.project ?? "None"}</dd></div>
              </dl>
              <h2 style={{ marginBottom: ".75rem" }}>Version history</h2>
              <TableScroll label="Version history">
                <table>
                  <thead><tr><th scope="col">Version</th><th scope="col">State</th><th scope="col">Created</th><th scope="col">Notes</th><th scope="col">Evidence</th></tr></thead>
                  <tbody>
                    {d.versions.map((v) => (
                      <tr key={v.id}>
                        <td className="num">{v.version}{v.active && <strong> · Active</strong>}</td>
                        <td><Status value={v.state} /></td>
                        <td>{formatDate(v.createdAt)}</td>
                        <td>{v.notes ?? "None"}</td>
                        <td>
                          <div className="row">
                            {v.runId && <Link className="link" to={`/runs/${encodeURIComponent(v.runId)}?type=import`}>Run</Link>}
                            {v.runId && <Link className="link" to={`/quality?dataset=${encodeURIComponent(d.id)}&run=${encodeURIComponent(v.runId)}`}>Quality</Link>}
                            {v.publishable && d.permittedActions.includes("publish") && (
                              <button type="button" className="btn" disabled={busy} onClick={() => void act(() => api.publishVersion(d.id, v.id, active?.snapshotId), () => dataset.reload())}>Request publication</button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableScroll>
              <ConfirmDialog
                open={confirm !== null}
                title={confirm === "delete" ? "Delete this dataset?" : confirm === "restore" ? "Restore this dataset?" : confirm === "withdraw" ? "Withdraw active snapshot?" : "Archive this dataset?"}
                confirmLabel={confirm === "delete" ? "Delete dataset" : confirm === "restore" ? "Restore dataset" : confirm === "withdraw" ? "Withdraw snapshot" : "Archive dataset"}
                danger={confirm === "delete" || confirm === "withdraw"}
                busy={busy}
                onClose={() => setConfirm(null)}
                onConfirm={() =>
                  void act(
                    () => (confirm === "delete"
                      ? api.deleteDataset(d.id)
                      : confirm === "restore"
                        ? api.restoreDataset(d.id)
                        : confirm === "withdraw" && d.activeSnapshotId && api.withdrawSnapshot
                          ? api.withdrawSnapshot(d.activeSnapshotId)
                          : api.archiveDataset(d.id)),
                    () => (confirm === "delete" ? navigate("/datasets") : dataset.reload()),
                  )
                }
              >
                {(confirm && confirm !== "withdraw" && d.consequences?.[confirm]?.length) ? (
                  <ul style={{ margin: 0, paddingLeft: "1.2rem" }}>{d.consequences[confirm]!.map((c) => <li key={c}>{c}</li>)}</ul>
                ) : (
                  <p className="muted">
                    {confirm === "withdraw" ? "Removes the active published snapshot from new research queries." : "The service applies its retention policy. No further consequences were provided."}
                  </p>
                )}
              </ConfirmDialog>
            </>
          );
        }}
      </Load>
    </div>
  );
}
