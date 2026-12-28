import { ProblemNotice } from "../../components/ui";
import { formatDate } from "../../components/ui";
import { Link } from "../../router";
import type { Problem } from "../../service/errors";
import type { ApprovedExecution, Criteria, SuppressedExecution } from "../../service/types";
import { OPERATOR_SYMBOL, summarize } from "./definition";

export type RunState =
  | { phase: "idle" }
  | { phase: "running"; executionId?: string }
  | { phase: "done"; datasetId: string; result: ApprovedExecution | SuppressedExecution }
  | { phase: "ended"; outcome: "cancelled" | "failed"; executionId: string }
  | { phase: "problem"; problem: Problem; executionId?: string };

function Executed({ definition, snapshotId, executionId }: { definition: Criteria; snapshotId: string; executionId: string }) {
  return (
    <details className="rule-top" open>
      <summary style={{ cursor: "pointer", fontWeight: 700, minHeight: 44 }}>Definition that was executed</summary>
      <p className="small">{summarize(definition)}</p>
      <dl className="facts small" style={{ marginTop: "1rem" }}>
        <div><dt>Lab rule</dt><dd className="num">{definition.lab?.code} {OPERATOR_SYMBOL[definition.operator]} {definition.threshold} {definition.lab?.unit}</dd></div>
        <div><dt>Snapshot</dt><dd>{snapshotId}</dd></div>
        <div><dt>Execution</dt><dd>{executionId}</dd></div>
      </dl>
    </details>
  );
}

export function Results({ run, stale, onRetry, onCheck }: { run: RunState; stale: boolean; onRetry: () => void; onCheck: (executionId: string) => void }) {
  if (run.phase === "idle")
    return (
      <div className="state">
        <h2>No result yet</h2>
        <p className="muted">Complete the criteria, choose a snapshot and select Run query. Nothing is computed while you edit.</p>
      </div>
    );

  if (run.phase === "running")
    return (
      <div className="state" role="status">
        <h2>Query in progress</h2>
        <p className="muted">The service is working. The total amount of work is not known.</p>
        <div className="indeterminate" style={{ width: "100%", maxWidth: "20rem" }} aria-hidden="true"><span /></div>
        {run.executionId && (
          <p className="small">Execution <span className="num">{run.executionId}</span> · <Link className="link" to={`/runs/${encodeURIComponent(run.executionId)}?type=research`}>Follow this run</Link></p>
        )}
      </div>
    );

  if (run.phase === "problem")
    return (
      <div className="state">
        <h2>No result shown</h2>
        <ProblemNotice problem={run.problem} onRetry={run.problem.retryable ? (run.executionId ? () => onCheck(run.executionId!) : onRetry) : undefined} />
      </div>
    );

  if (run.phase === "ended")
    return (
      <div className="state">
        <h2>Execution {run.outcome}</h2>
        <p className="muted">No result was produced. <Link className="link" to={`/runs/${encodeURIComponent(run.executionId)}?type=research`}>See the run</Link></p>
      </div>
    );

  const { result } = run;
  const banner = stale && (
    <div className="notice notice-warn" role="status">
      <strong>Out of date.</strong> The criteria or snapshot changed after this execution. Run the query again; export is disabled.
    </div>
  );

  if (result.outcome === "suppressed")
    return (
      <div className="stack">
        {banner}
        <h2>Result withheld</h2>
        <p role="status">Result withheld under the applicable privacy policy.</p>
        <Executed definition={result.definition} snapshotId={result.snapshotId} executionId={result.executionId} />
      </div>
    );

  const attested = result.verification?.status === "attested" && result.verification.executionId === result.executionId;
  return (
    <div className="stack" style={{ gap: "1.5rem" }}>
      {banner}
      <div>
        <p className="eyebrow">Distinct people</p>
        <p className="count" data-testid="count">{result.count}</p>
        {result.denominator !== undefined && <p className="muted num">Denominator reported by the service: {result.denominator}</p>}
        <p className="hint">Computed {formatDate(result.computedAt)}</p>
      </div>
      <p className="sr-only" role="status">Result ready.</p>
      {attested && (
        <div className="notice notice-ok">
          <strong>Verification attested.</strong> Scope: {result.verification!.scope}
        </div>
      )}
      {result.attrition && result.attrition.length > 0 && (
        <section aria-labelledby="attrition-title">
          <h3 id="attrition-title">Attrition</h3>
          <ol style={{ listStyle: "none", padding: 0 }}>
            {result.attrition.map((step) => (
              <li key={step.label} style={{ paddingBlock: ".45rem" }}>
                <div className="row between small"><span>{step.label}</span><strong className="num">{step.count}</strong></div>
                {/* Bars are drawn only from a proportion the service supplied. */}
                {typeof step.share === "number" && (
                  <div className="bar-track" aria-hidden="true"><div className="bar-fill" style={{ width: `${Math.max(0, Math.min(1, step.share)) * 100}%` }} /></div>
                )}
              </li>
            ))}
          </ol>
        </section>
      )}
      {result.methods && result.methods.length > 0 && (
        <section>
          <h3>Methods</h3>
          <ul className="small" style={{ paddingLeft: "1.2rem" }}>{result.methods.map((m) => <li key={m}>{m}</li>)}</ul>
        </section>
      )}
      <Executed definition={result.definition} snapshotId={result.snapshotId} executionId={result.executionId} />
    </div>
  );
}
