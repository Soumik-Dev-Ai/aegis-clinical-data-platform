export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly fieldErrors: Record<string, string>;
  readonly retryAfterSeconds?: number;

  constructor(status: number, code = "", extra: { fieldErrors?: Record<string, string>; retryAfterSeconds?: number } = {}) {
    super(`Service error ${status}${code ? ` (${code})` : ""}`);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.fieldErrors = extra.fieldErrors ?? {};
    this.retryAfterSeconds = extra.retryAfterSeconds;
  }
}

export const isAbort = (error: unknown) => error instanceof DOMException && error.name === "AbortError";

export type ProblemKind =
  | "auth"
  | "denied"
  | "invalid"
  | "capability"
  | "stale"
  | "disagreement"
  | "expired"
  | "size"
  | "format"
  | "busy"
  | "unavailable"
  | "offline";

export interface Problem {
  kind: ProblemKind;
  title: string;
  detail: string;
  retryable: boolean;
}

/** Copy is owned by the client so that server internals are never echoed to the screen. */
export function describeError(error: unknown): Problem {
  if (!(error instanceof ApiError)) {
    return { kind: "offline", title: "Connection problem", detail: "The service could not be reached. Check your connection and try again.", retryable: true };
  }
  const wait = error.retryAfterSeconds ? ` Try again in about ${error.retryAfterSeconds} seconds.` : "";
  if (error.code === "capability_unavailable" || /evidence_unavailable|coverage_incomplete|vocabulary_unavailable/.test(error.code))
    return { kind: "capability", title: "Evidence unavailable", detail: "This dataset cannot currently provide the evidence the question needs.", retryable: false };
  if (error.code==="storage_capacity") return {kind:"offline",title:"Storage unavailable",detail:"The service needs more storage before this upload can continue.",retryable:true};
  if (error.code === "verification_disagreement" || error.code==="verification_failed")
    return { kind: "disagreement", title: "Results blocked", detail: "Verification checks did not agree. No result is released.", retryable: false };
  if (error.code === "last_owner")
    return { kind: "stale", title: "Last owner protected", detail: "A workspace must keep at least one owner. Assign another owner first.", retryable: false };
  if (error.code === "reauthentication_required" || error.code==="recent_mfa_required")
    return { kind: "auth", title: "Confirm it is you", detail: "This action needs a recent sign in. Sign in again, then retry.", retryable: false };
  switch (error.status) {
    case 400:
    case 422:
      return { kind: "invalid", title: "Check your entries", detail: "Some values were not accepted. Correct the marked fields.", retryable: false };
    case 401:
      return { kind: "auth", title: "Sign in again", detail: "Your session has ended.", retryable: false };
    case 403:
    case 404:
      return { kind: "denied", title: "Not available", detail: "This page is not available to you, or it does not exist.", retryable: false };
    case 409:
      return { kind: "stale", title: "Something changed", detail: "This was updated since you loaded it. Refresh to see the current state.", retryable: true };
    case 410:
      return { kind: "expired", title: "Expired", detail: "This request or link has expired. Start it again.", retryable: true };
    case 413:
      return { kind: "size", title: "Transfer too large", detail: "The files exceed the transfer limit. Choose smaller supported files.", retryable: false };
    case 415:
      return { kind: "format", title: "Unsupported format", detail: "Choose the four CSV files, or a ZIP where the service allows it.", retryable: false };
    case 429:
      return { kind: "busy", title: "Too many requests", detail: `The service asked us to slow down.${wait}`, retryable: true };
    default:
      return { kind: "unavailable", title: "Service unavailable", detail: `This operation is not available right now. Nothing has been assumed about your data.${wait}`, retryable: true };
  }
}
