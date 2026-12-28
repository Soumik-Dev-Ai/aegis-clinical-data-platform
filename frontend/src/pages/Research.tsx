import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Combobox } from "../components/Combobox";
import type { Option } from "../components/rank";
import { ErrorSummary, Field, GuideLink, Load, PageHeader, ProblemNotice } from "../components/ui";
import { Link, useRouter } from "../router";
import { ApiError, describeError, isAbort, type Problem } from "../service/errors";
import { downloadWithTicket } from "../service/download";
import { Latest } from "../service/freshness";
import { pollDelayMs, wait } from "../service/polling";
import type { Concept, ConceptField, Criteria, ExecutionResponse, LabTiming, Operator, ResearchOptions, ResearchPreview, SavedResearch } from "../service/types";
import { useSession } from "../state/session";
import { useResource } from "../state/useResource";
import { EMPTY, OPERATOR_SYMBOL, OPERATOR_TEXT, signature, summarize, TEMPLATE, TIMING_TEXT, toRequest, validateDraft, type Draft } from "./research/definition";
import { Results, type RunState } from "./research/Results";

function Workbench({ options, saved, savedList }: { options: ResearchOptions; saved?: SavedResearch; savedList?: { id: string; name: string }[] }) {
  const { api, can, drafts, expire } = useSession();
  const { navigate } = useRouter();
  const draftKey = `research:${saved?.id ?? "new"}`;
  const [draft, setDraft] = useState<Draft>(
    () =>
      (drafts.get(draftKey) as Draft | undefined) ??
      (saved
        ? { datasetId: saved.datasetId, snapshotId: saved.snapshotId, criteria: saved.criteria, title: saved.title, researchId: saved.id, revision: saved.revision }
        : { datasetId: "", snapshotId: "", criteria: EMPTY, title: "Untitled question" }),
  );
  const [run, setRun] = useState<RunState>({ phase: "idle" });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [note, setNote] = useState("");
  const [serverPreview, setServerPreview] = useState<{ explanation?: string; preview?: ResearchPreview } | null>(null);
  const [actionProblem, setActionProblem] = useState<Problem | null>(null);
  const [busy, setBusy] = useState(false);
  const latest = useRef(new Latest());
  const results = useRef<HTMLDivElement>(null);
  useEffect(() => {
    drafts.set(draftKey, draft);
  }, [draft, draftKey, drafts]);
  useEffect(() => {
    const requests = latest.current;
    return () => requests.cancel();
  }, []);

  const c = draft.criteria;
  const dataset = options.datasets.find((d) => d.id === draft.datasetId);
  const setCriteria = (patch: Partial<Criteria>) => {
    setDraft((d) => ({ ...d, criteria: { ...d.criteria, ...patch } }));
    setNote("");
    setServerPreview(null);
  };

  const stale = run.phase === "done" && signature(draft.datasetId, draft.snapshotId, c) !== signature(run.datasetId, run.result.snapshotId, run.result.definition);
  const exportable = run.phase === "done" && !stale && run.result.outcome === "approved" && can("report.export") && run.result.permittedActions.includes("export");

  /** Follows one execution to completion, ignoring anything that is no longer current. */
  const follow = useCallback(
    async (first: () => Promise<ExecutionResponse>, datasetId: string, request: ReturnType<Latest["next"]>, knownId?: string) => {
      let executionId = knownId;
      try {
        let response = await first();
        for (let attempt = 0; request.isCurrent(); attempt++) {
          if (executionId && response.executionId !== executionId) throw new ApiError(409, "execution_mismatch");
          executionId = response.executionId;
          if (response.outcome !== "pending") break;
          setRun({ phase: "running", executionId });
          await wait(pollDelayMs(attempt, response.retryAfterSeconds), request.signal);
          response = await api.getExecution(executionId, request.signal);
        }
        if (!request.isCurrent() || response.outcome === "pending") return;
        if (response.outcome === "approved" || response.outcome === "suppressed") setRun({ phase: "done", datasetId, result: response });
        else setRun({ phase: "ended", outcome: response.outcome, executionId: response.executionId });
      } catch (error) {
        if (!request.isCurrent() || isAbort(error)) return;
        const problem = describeError(error);
        if (problem.kind === "invalid" && error instanceof ApiError) setErrors(error.fieldErrors);
        setRun({ phase: "problem", problem, executionId: problem.retryable && problem.kind !== "stale" && problem.kind !== "expired" ? executionId : undefined });
        if (problem.kind === "auth") expire();
      }
    },
    [api, expire],
  );

  const execute = () => {
    const found = validateDraft(draft);
    setErrors(found);
    setActionProblem(null);
    if (Object.keys(found).length) return;
    const request = latest.current.next();
    const body = toRequest(draft);
    setRun({ phase: "running" });
    results.current?.scrollIntoView?.({ block: "nearest" });
    void follow(
      async () => {
        const checked = await api.validateResearch(body, request.signal);
        if (request.isCurrent()) setServerPreview(checked);
        request.signal.throwIfAborted();
        return api.execute(body, request.signal);
      },
      body.datasetId,
      request,
    );
  };

  const checkAgain = (executionId: string) => {
    const request = latest.current.next();
    setRun({ phase: "running", executionId });
    void follow(() => api.getExecution(executionId, request.signal), draft.datasetId, request, executionId);
  };

  const save = async () => {
    const found = validateDraft(draft);
    setErrors(found);
    setActionProblem(null);
    if (Object.keys(found).length) return;
    setBusy(true);
    try {
      const result = await api.saveResearch(toRequest(draft));
      setDraft((d) => ({ ...d, researchId: result.id, revision: result.revision }));
      setNote(`Saved as revision ${result.revision}.`);
    } catch (error) {
      const problem = describeError(error);
      setActionProblem(problem);
      if (problem.kind === "auth") expire();
    } finally {
      setBusy(false);
    }
  };

  const exportResult = async () => {
    if (run.phase !== "done" || !exportable) return;
    const executionId = run.result.executionId;
    const request = latest.current.next();
    setBusy(true);
    setActionProblem(null);
    try {
      await downloadWithTicket(api, () => api.createExportTicket(executionId), `aegis-${executionId}.csv`, request.isCurrent);
    } catch (error) {
      const problem = describeError(error);
      setActionProblem(problem);
      // Revoked or expired: remove the content that may no longer be shown.
      if (problem.kind === "denied" || problem.kind === "auth" || problem.kind === "expired") setRun({ phase: "idle" });
      if (problem.kind === "auth") expire();
    } finally {
      setBusy(false);
    }
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    execute();
  };

  const searchConcepts = (field: ConceptField) => (query: string, signal: AbortSignal) =>
    api.searchConcepts(field, query, signal,draft.snapshotId).catch((error) => {
      if (error instanceof ApiError && error.status === 401) expire();
      throw error;
    });
  const datasetValue: Option | null = dataset ? { code: dataset.id, label: dataset.name } : null;
  const unit = c.lab?.unit ?? "";

  return (
    <>
      <PageHeader
        eyebrow="Research"
        title={saved ? saved.title : <>Define a <em>cohort</em></>}
        actions={
          <>
            <Link className="btn btn-quiet" to="/how-it-works#research">Methods</Link>
            <button type="button" className="btn" disabled={!exportable || busy} onClick={() => void exportResult()}>Export result</button>
          </>
        }
      >
        Ordinary profile for synthetic research. Verify the terminology source before interpreting a result. Choose a snapshot, set the criteria and run explicitly. <GuideLink section="research" />
      </PageHeader>
      {actionProblem && <div style={{ marginBottom: "1rem" }}><ProblemNotice problem={actionProblem} /></div>}
      <div className="research-grid">
        <form className="panel stack" onSubmit={submit} noValidate aria-label="Criteria">
          <ErrorSummary errors={errors} ids={(k) => `q-${k}`} />
        <Field id="q-name" label="Question name">
          {(p)=><input {...p} className="input" maxLength={120} value={draft.title} readOnly={!!draft.researchId}
            onChange={e=>setDraft(d=>({...d,title:e.target.value}))}/>}
        </Field>
          {savedList && savedList.length > 0 && (
            <Field id="q-saved-list" label="Open saved question">
              {(p) => (
                <select {...p} className="input" value={saved?.id ?? ""} onChange={(e) => e.target.value && navigate(`/research/${encodeURIComponent(e.target.value)}`)}>
                  <option value="">Current draft</option>
                  {savedList.map((q) => <option key={q.id} value={q.id}>{q.name}</option>)}
                </select>
              )}
            </Field>
          )}
          <Combobox
            id="q-dataset"
            label="Dataset"
            debounceMs={0}
            value={datasetValue}
            error={errors.dataset}
            load={async () => options.datasets.map((d) => ({ code: d.id, label: d.name }))}
            onChange={(next) => {
              // A different dataset is a change of scope: drop the earlier result.
              latest.current.cancel();
              setRun({ phase: "idle" });
              setDraft((d) => ({ ...d, datasetId: next?.code ?? "", snapshotId: "" }));
            }}
          />
          <Field id="q-snapshot" label="Snapshot" error={errors.snapshot}>
            {(p) => (
              <select {...p} className="input" value={draft.snapshotId} disabled={!dataset} onChange={(e) => setDraft((d) => ({ ...d, snapshotId: e.target.value }))}>
                <option value="">{dataset ? "Select a snapshot" : "Select a dataset first"}</option>
                {dataset?.snapshots.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
              </select>
            )}
          </Field>
          <div className="row between rule-top">
            <h2>Criteria</h2>
            <button type="button" className="btn" onClick={() => { setCriteria(TEMPLATE); setErrors({}); }}>Use question template</button>
          </div>
          <Combobox id="q-diagnosis" label="Diagnosis (at any date)" value={c.diagnosis} error={errors.diagnosis} load={searchConcepts("diagnosis")} onChange={(v: Concept | null) => setCriteria({ diagnosis: v })} />
          <Combobox id="q-medication" label="First recorded medication" value={c.medication} error={errors.medication} load={searchConcepts("medication")} onChange={(v: Concept | null) => setCriteria({ medication: v })} />
          <Field id="q-minAge" label="Minimum age at first exposure (years)" error={errors.minAge}>
            {(p) => <input {...p} className="input num" inputMode="numeric" value={c.minAge} onChange={(e) => setCriteria({ minAge: e.target.value.trim() })} />}
          </Field>
          <Combobox id="q-lab" label="Lab test" value={c.lab} error={errors.lab} load={searchConcepts("lab")} onChange={(v: Concept | null) => setCriteria({ lab: v })} />
          <div style={{ display: "grid", gridTemplateColumns: "minmax(0,1.4fr) minmax(0,1fr)", gap: ".75rem" }}>
            <Field id="q-operator" label="Comparison">
              {(p) => (
                <select {...p} className="input" value={c.operator} onChange={(e) => setCriteria({ operator: e.target.value as Operator })}>
                  {options.operators.map((o) => <option key={o} value={o}>{OPERATOR_SYMBOL[o]} {OPERATOR_TEXT[o]}</option>)}
                </select>
              )}
            </Field>
            <Field id="q-threshold" label={unit ? `Threshold (${unit})` : "Threshold"} error={errors.threshold}>
              {(p) => <input {...p} className="input num" inputMode="decimal" value={c.threshold} onChange={(e) => setCriteria({ threshold: e.target.value.trim() })} />}
            </Field>
          </div>
          <Field id="q-labTiming" label="Lab timing relative to first prescription">
            {(p) => (
              <select {...p} className="input" value={c.labTiming} onChange={(e) => setCriteria({ labTiming: e.target.value as LabTiming })}>
                {options.labTimings.map((t) => <option key={t} value={t}>{TIMING_TEXT[t].replace("on ", "On ")}</option>)}
              </select>
            )}
          </Field>
          <div className="notice">
            <h3>In plain language</h3>
            <p className="small">{serverPreview?.explanation || summarize(c)}</p>
            {serverPreview?.preview && (
              <div className="row" style={{ marginTop: ".5rem", gap: ".4rem" }}>
                {serverPreview.preview.hasDiagnosis && <span className="pill">Diagnosis ✓</span>}
                {serverPreview.preview.hasExposure && <span className="pill">Medication ✓</span>}
                {serverPreview.preview.hasAge && <span className="pill">Age ✓</span>}
                {serverPreview.preview.hasObservation && <span className="pill">Lab ✓</span>}
              </div>
            )}
          </div>
          <div className="row action-bar">
            {can("research.execute") ? <button type="submit" className="btn btn-primary">Run query</button> : <p className="hint">Your role does not include running queries.</p>}
            {can("research.save") && <button type="button" className="btn" disabled={busy} onClick={() => void save()}>Save revision</button>}
            <span className="small" role="status">
              {note} {note && draft.researchId && <Link className="link" to={`/research/${encodeURIComponent(draft.researchId)}`}>Open saved question</Link>}
            </span>
          </div>
        </form>
        <section className="panel" aria-label="Results" ref={results}>
          <Results run={run} stale={stale} onRetry={execute} onCheck={checkAgain} />
        </section>
      </div>
    </>
  );
}

export default function Research({ id }: { id?: string }) {
  const { api, can } = useSession();
  const data = useResource(
    async (signal) => {
      const [options, saved, savedList] = await Promise.all([
        api.getResearchOptions(signal),
        id ? api.getResearch(id, signal) : Promise.resolve(undefined),
        can("research.save") && api.listSavedResearch ? api.listSavedResearch(signal).catch(() => []) : Promise.resolve([]),
      ]);
      return { options, saved, savedList };
    },
    [api, id, can],
  );
  return (
    <div className="shell page">
      <Load resource={data} rows={6}>
        {({ options, saved, savedList }) => <Workbench key={id ?? "new"} options={options} saved={saved} savedList={savedList} />}
      </Load>
    </div>
  );
}
