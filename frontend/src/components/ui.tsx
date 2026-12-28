import { useEffect, useRef, type ReactNode } from "react";
import type { Problem } from "../service/errors";
import type { Availability, DatasetState, Measure, RunStatus } from "../service/types";
import { Link, useRouter } from "../router";
import { config } from "../config";

export function PageHeader({ eyebrow, title, children, actions }: { eyebrow?: ReactNode; title: ReactNode; children?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="row between" style={{ alignItems: "flex-end", gap: "1.5rem", marginBottom: "2rem" }}>
      <div className="stack" style={{ gap: ".6rem" }}>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {children && <div className="lede">{children}</div>}
      </div>
      {actions && <div className="row">{actions}</div>}
    </header>
  );
}

export function GuideLink({ section }: { section: string }) {
  return (
    <Link className="link small" to={`/how-it-works#${section}`}>
      How this step works
    </Link>
  );
}

export function Skeleton({ rows = 4, label = "Loading" }: { rows?: number; label?: string }) {
  return (
    <div className="stack" style={{ minHeight: "14rem" }} aria-busy="true">
      <span className="sr-only" role="status">{label}</span>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="skeleton" aria-hidden="true" />
      ))}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="state">
      <h2>{title}</h2>
      {children}
    </div>
  );
}

export function ProblemNotice({ problem, onRetry }: { problem: Problem; onRetry?: () => void }) {
  const tone = problem.kind === "disagreement" || problem.kind === "unavailable" || problem.kind === "offline" ? "notice-bad" : "notice-warn";
  return (
    <div className={`notice ${tone}`} role="alert">
      <h3>{problem.title}</h3>
      <p>{problem.detail}</p>
      {onRetry && (
        <button type="button" className="btn" style={{ marginTop: ".75rem" }} onClick={onRetry}>
          {problem.kind === "stale" ? "Refresh" : "Try again"}
        </button>
      )}
    </div>
  );
}

/** Standard loading / error wrapper for a resource. */
export function Load<T>({ resource, rows, children }: { resource: { data?: T; problem?: Problem; loading: boolean; reload: () => void }; rows?: number; children: (data: T) => ReactNode }) {
  if (resource.problem) {
    return <ProblemNotice problem={resource.problem} onRetry={resource.problem.kind === "denied" ? undefined : () => resource.reload()} />;
  }
  if (resource.data === undefined) return <Skeleton rows={rows} />;
  return <>{children(resource.data)}</>;
}

type Tone = "ok" | "warn" | "bad" | "neutral";
const STATUS: Record<string, [string, Tone]> = {
  active: ["Active", "ok"],
  succeeded: ["Succeeded", "ok"],
  available: ["Available", "ok"],
  attested: ["Attested", "ok"],
  uploading: ["Uploading", "neutral"],
  quarantined: ["In quarantine", "warn"],
  scanning: ["Scan pending", "warn"],
  validating: ["Validating", "neutral"],
  processing: ["Processing", "neutral"],
  verifying: ["Verifying", "neutral"],
  review: ["In review", "warn"],
  queued: ["Queued", "neutral"],
  running: ["Running", "neutral"],
  pending: ["Pending", "warn"],
  failed: ["Failed", "bad"],
  blocked: ["Blocked", "bad"],
  cancelled: ["Cancelled", "neutral"],
  archived: ["Archived", "neutral"],
  withheld: ["Withheld", "warn"],
  unavailable: ["Unavailable", "neutral"],
};

export function Status({ value }: { value: DatasetState | RunStatus | Availability | string }) {
  const [label, tone] = STATUS[value] ?? [value, "neutral"];
  return <span className={`status status-${tone}`}>{label}</span>;
}

export function MeasureValue({ measure }: { measure: Measure }) {
  // Only an explicitly available measure may ever put a number on screen.
  if (measure.availability !== "available") return <Status value={measure.availability} />;
  if (measure.value === undefined) return <Status value="unavailable" />;
  return (
    <span className="num">
      {measure.value}
      {measure.denominator !== undefined && <span className="muted"> of {measure.denominator}</span>}
    </span>
  );
}

export function TableScroll({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="table-scroll" role="region" aria-label={label} tabIndex={0}>
      {children}
    </div>
  );
}

export function formatDate(value?: string) {
  if (!value) return "Not recorded";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Not recorded" : new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(date);
}

export function ErrorSummary({ errors, title = "There is a problem", ids }: { errors: Record<string, string>; title?: string; ids?: (key: string) => string }) {
  const ref = useRef<HTMLDivElement>(null);
  const entries = Object.entries(errors);
  const signature = entries.map((e) => e.join(":")).join("|");
  useEffect(() => {
    if (signature) ref.current?.focus();
  }, [signature]);
  if (!entries.length) return null;
  return (
    <div className="notice notice-bad" role="alert" tabIndex={-1} ref={ref}>
      <h3>{title}</h3>
      <ul style={{ margin: ".4rem 0 0", paddingLeft: "1.2rem" }}>
        {entries.map(([key, message]) => (
          <li key={key}>
            {key === "form" ? (
              message
            ) : (
              <button
                type="button"
                className="link"
                style={{ background: "none", border: 0, padding: 0, font: "inherit", cursor: "pointer", textAlign: "left" }}
                onClick={() => document.getElementById(ids ? ids(key) : key)?.focus()}
              >
                {message}
              </button>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

export function Field({ id, label, hint, error, children }: { id: string; label: string; hint?: string; error?: string; children: (props: { id: string; "aria-invalid"?: true; "aria-describedby"?: string }) => ReactNode }) {
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ");
  return (
    <div className="field">
      <label className="label" htmlFor={id}>{label}</label>
      {children({ id, "aria-invalid": error ? true : undefined, "aria-describedby": describedBy || undefined })}
      {hint && <p className="hint" id={`${id}-hint`}>{hint}</p>}
      {error && <p className="error-text" id={`${id}-error`}>{error}</p>}
    </div>
  );
}

export function HarnessLink() {
  if (!config.harnessUrl) return null;
  return (
    <p className="hint">
      Reviewing the interface without a backend?{" "}
      <a className="link" href={config.harnessUrl}>
        Open the separate test harness
      </a>{" "}
      (fictional fixtures, clearly labelled).
    </p>
  );
}

/** Neutral gate: says nothing about what may exist behind it. */
export function SignInGate() {
  const { location } = useRouter();
  const target = encodeURIComponent(location.full);
  return (
    <div className="shell page auth-wrap">
      <div className="stack">
        <p className="eyebrow">Sign in required</p>
        <h1>Sign in to <em>continue</em></h1>
        <p className="muted">This part of Aegis is only available to signed-in researchers.</p>
        <div className="row">
          <Link className="btn btn-primary" to={`/login?return=${target}`}>Log in</Link>
          <Link className="btn" to={`/signup?return=${target}`}>Sign up</Link>
        </div>
        <HarnessLink />
      </div>
    </div>
  );
}
