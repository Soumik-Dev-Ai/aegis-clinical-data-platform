import { useEffect, useRef, useState, type FormEvent } from "react";
import { ErrorSummary, Field, GuideLink, Load, PageHeader } from "../components/ui";
import { Link, useRouter } from "../router";
import { ApiError, describeError, isAbort } from "../service/errors";
import { assignRoles, formatBytes, transferFiles, type SelectedFile } from "../service/upload";
import type { UploadCapabilities } from "../service/types";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";

type Phase =
  | { name: "form" }
  | { name: "transferring"; sent: number; total: number }
  | { name: "interrupted"; message: string; sent: number; total: number }
  | { name: "completing" }
  | { name: "handed_off"; runId: string }
  | { name: "cancelled" }
  | { name: "expired"; message: string };

const PIPELINE = ["Transfer", "Quarantine", "Scan", "Validation", "Processing", "Verification", "Review", "Activation"];

function Wizard({ limits, datasetId }: { limits: UploadCapabilities; datasetId?: string }) {
  const { api, session, expire } = useSession();
  const [form, setForm] = useState({ name: "", purpose: "", declaration: false, project: session?.project?.name ?? "", notes: "" });
  const [profile,setProfile]=useState("explicit_systems");
  const reservation = useRef({key:"",identity:""});
  const [files, setFiles] = useState<File[]>([]);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [phase, setPhase] = useState<Phase>({ name: "form" });
  const [over, setOver] = useState(false);
  const upload = useRef<{ id: string; selected: SelectedFile[] } | null>(null);
  const controller = useRef<AbortController | null>(null);
  const folder = useRef<HTMLInputElement>(null);
  useEffect(() => () => controller.current?.abort(), []);
  useEffect(() => folder.current?.setAttribute("webkitdirectory", ""), [phase.name]);

  const { selected, problems } = assignRoles(files, limits);
  const choose = (list: FileList | null) => {
    reservation.current={key:"",identity:""};
    setFiles(Array.from(list ?? []).filter((f) => !f.name.startsWith(".")));
    setErrors({});
  };
  const sizes = useRef({ sent: 0, total: 0 });

  const run = async () => {
    const current = upload.current!;
    controller.current?.abort();
    const request = new AbortController();
    controller.current = request;
    setPhase({ name: "transferring", ...sizes.current });
    try {
      await transferFiles(api, current.id, current.selected, request.signal, (sent, total) => {
        sizes.current = { sent, total };
        if (!request.signal.aborted) setPhase({ name: "transferring", sent, total });
      });
      setPhase({ name: "completing" });
      const { runId } = await api.completeUpload(current.id);
      if (!request.signal.aborted) setPhase({ name: "handed_off", runId });
    } catch (error) {
      if (request.signal.aborted || isAbort(error)) return;
      const problem = describeError(error);
      if (problem.kind === "auth") return expire();
      if (error instanceof ApiError && (error.status === 410 || error.status === 403 || error.status === 404)) {
        upload.current = null;
        setPhase({ name: "expired", message: error.status === 410 ? "The upload session expired." : problem.detail });
        return;
      }
      setPhase({ name: "interrupted", message: error instanceof ApiError && error.status === 409 ? "The upload changed on the service. Resume to re-read receipts." : problem.detail, ...sizes.current });
    }
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const next: Record<string, string> = {};
    if (!datasetId && !form.name.trim()) next.name = "Enter a dataset name.";
    if (!form.purpose.trim()) next.purpose = "Describe the research purpose.";
    if (!form.declaration) next.declaration = "Confirm that these records are synthetic.";
    if (!files.length) next.files = "Select the files to import.";
    else if (problems.length) next.files = problems.join(" ");
    setErrors(next);
    if (Object.keys(next).length || !session) return;
    setPhase({ name: "transferring", sent: 0, total: 0 });
    try {
    const identity=JSON.stringify([session.workspace.id,datasetId??"",form.name,form.purpose,profile]);
    if(reservation.current.identity!==identity) reservation.current={identity,key:crypto.randomUUID()};
    const request=new AbortController();
    controller.current=request;
    const created = await api.createUpload({
      requestId:reservation.current.key,
      datasetId,
      name: datasetId ? "" : form.name.trim(),
      workspaceId: session.workspace.id,
      purpose: form.purpose.trim(),
      sourceDeclaration: profile==="coherent_csv"?"Coherent synthetic CSV":"Synthetic CSV with explicit systems",profile,
      project: form.project.trim() || undefined,
      notes: form.notes.trim() || undefined,
      files: selected.map(({ role, file }) => ({ role, file, name: file.name, size: file.size })),
    },request.signal);
    try {
      sessionStorage.setItem(`aegis.upload:${session.workspace.id}`, JSON.stringify({
        uploadId: created.id, datasetId: datasetId ?? created.datasetId, requestId: reservation.current.key,
      }));
    } catch { /* storage unavailable */ }
      request.signal.throwIfAborted();
      upload.current = { id: created.id, selected };
      sizes.current = { sent: 0, total: selected.reduce((s, f) => s + f.file.size, 0) };
      await run();
    } catch (error) {
      const problem = describeError(error);
      if (problem.kind === "auth") return expire();
      setErrors({ form: `${problem.title}. ${problem.detail}`, ...(error instanceof ApiError ? error.fieldErrors : {}) });
      setPhase({ name: "form" });
    }
  };

  const cancel = async () => {
    controller.current?.abort();
    try {
      if (upload.current) await api.cancelUpload(upload.current.id);
      upload.current = null;
      setPhase({ name: "cancelled" });
    } catch (error) {
      setPhase({ name: "interrupted", message: `Cancellation was not confirmed. ${describeError(error).detail}`, ...sizes.current });
    }
  };

  const restart = () => {
    upload.current = null;
    setErrors({});
    setPhase({ name: "form" });
  };

  if (phase.name !== "form") {
    const transfer = "sent" in phase ? phase : null;
    const handed = phase.name === "handed_off";
    return (
      <div className="panel stack" style={{ maxWidth: "48rem" }}>
        <h2>{handed ? "Transfer complete" : phase.name === "cancelled" ? "Import cancelled" : phase.name === "expired" ? "Start a new upload" : phase.name === "interrupted" ? "Transfer interrupted" : "Transferring files"}</h2>
        <p role="status" className="muted">
          {handed ? "The files are now with the service for inspection. They are not yet cleared, validated or active." : phase.name === "cancelled" ? "No new version was activated. Any previous active version is unchanged." : phase.name === "expired" ? `${phase.message} Your previous active version is unchanged.` : phase.name === "interrupted" ? phase.message : phase.name === "completing" ? "Confirming receipts…" : "Keep this page open until the transfer finishes."}
        </p>
        {transfer && transfer.total > 0 && (
          <div>
            <progress max={transfer.total} value={transfer.sent} aria-label="Transfer progress" />
            <p className="small muted num">{formatBytes(transfer.sent)} of {formatBytes(transfer.total)} transferred</p>
          </div>
        )}
        <ol className="stages" aria-label="Import stages">
          {PIPELINE.map((stage, i) => (
            <li key={stage} data-status={i === (handed ? 1 : 0) ? "current" : "pending"}>
              <span>{stage}</span>
              <span className="small muted">{i === 0 ? (handed ? "Done" : "Current") : handed && i === 1 ? "Reported by the run" : "Not started"}</span>
            </li>
          ))}
        </ol>
        <div className="row">
          {phase.name === "interrupted" && <button type="button" className="btn btn-primary" onClick={() => void run()}>Resume transfer</button>}
          {(phase.name === "interrupted" || phase.name === "transferring") && upload.current && <button type="button" className="btn btn-danger" onClick={() => void cancel()}>Cancel import</button>}
          {handed && <Link className="btn btn-primary" to={`/runs/${encodeURIComponent(phase.runId)}?type=import`}>Follow inspection</Link>}
          {(phase.name === "expired" || phase.name === "cancelled" || handed) && <button type="button" className="btn" onClick={restart}>New import</button>}
        </div>
      </div>
    );
  }

  return (
    <form className="stack" style={{ maxWidth: "48rem", gap: "1.25rem" }} onSubmit={submit} noValidate>
      <ErrorSummary errors={errors} ids={(k) => `import-${k}`} />
      <Field id="import-name" label="Dataset name" error={errors.name}>
        {(p) => <input {...p} className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />}
      </Field>
      <Field id="import-workspace" label="Workspace">
        {(p) => <input {...p} className="input" readOnly value={session?.workspace.name ?? ""} />}
      </Field>
      <Field id="import-purpose" label="Purpose" error={errors.purpose}>
        {(p) => <textarea {...p} className="input" value={form.purpose} onChange={(e) => setForm({ ...form, purpose: e.target.value })} />}
      </Field>
      <Field id="import-profile" label="Source profile">
        {(p)=><select {...p} className="input" value={profile} onChange={e=>setProfile(e.target.value)}>
          <option value="explicit_systems">Synthetic CSV with coding systems</option>
          <option value="coherent_csv">Coherent synthetic CSV</option>
        </select>}
      </Field>
      <div
        className="dropzone stack"
        data-over={over}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); choose(e.dataTransfer.files); }}
      >
        <h2 className="subhead" id="files-title">Source files</h2>
        <p className="small muted">patients.csv, conditions.csv, medications.csv and observations.csv{limits.zipEnabled ? ", or one ZIP" : ""}. Drop them here or use the picker. Limit {formatBytes(limits.maxFileBytes)} per file, {formatBytes(limits.maxTotalBytes)} in total.</p>
        <Field id="import-files" label="Choose files" error={errors.files}>
          {(p) => <input {...p} className="input" type="file" multiple accept={limits.zipEnabled ? ".csv,.zip" : ".csv"} onChange={(e) => choose(e.target.files)} />}
        </Field>
        <Field id="import-folder" label="Or choose a folder">
          {(p) => <input {...p} ref={folder} className="input" type="file" onChange={(e) => choose(e.target.files)} />}
        </Field>
        {files.length > 0 && (
          <div aria-live="polite">
            <ul className="small" style={{ paddingLeft: "1.2rem", margin: 0 }}>
              {selected.map((s) => <li key={s.role}>{s.file.name} · {formatBytes(s.file.size)}</li>)}
            </ul>
            {problems.map((p) => <p key={p} className="error-text">{p}</p>)}
          </div>
        )}
      </div>
      <div>
        <label className="check">
          <input id="import-declaration" type="checkbox" checked={form.declaration} aria-invalid={errors.declaration ? true : undefined} onChange={(e) => setForm({ ...form, declaration: e.target.checked })} />
          <span>I declare that these files contain synthetic records only.</span>
        </label>
        {errors.declaration && <p className="error-text">{errors.declaration}</p>}
      </div>
      <div className="row">
        <button type="submit" className="btn btn-primary">Start import</button>
        <Link className="btn btn-quiet" to="/datasets">Back to datasets</Link>
      </div>
    </form>
  );
}

export default function DatasetImport() {
  const { api, can } = useSession();
  const { location } = useRouter();
  const datasetId = new URLSearchParams(location.search).get("dataset") || undefined;
  const limits = useResource((signal) => api.getUploadCapabilities(signal), [api]);
  return (
    <div className="shell page">
      <PageHeader eyebrow="Datasets" title={datasetId ? <>Upload <em>correction</em></> : <>Import four <em>files</em></>}>
        Files are transferred, quarantined and inspected before use. <GuideLink section="import" />
      </PageHeader>
      {!can("dataset.import") ? (
        <div className="notice notice-warn">Your role does not include importing datasets.</div>
      ) : (
        <Load resource={limits}>{(value) => <Wizard limits={value} datasetId={datasetId} />}</Load>
      )}
    </div>
  );
}
