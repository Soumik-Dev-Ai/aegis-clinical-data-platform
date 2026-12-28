/**
 * Client view models. service/live.ts translates the workspace API.
 * Numbers that describe data are decimal strings: the client displays, never computes.
 */

export type Capability =
  | "dataset.import"
  | "dataset.publish"
  | "dataset.delete"
  | "quality.view"
  | "research.execute"
  | "research.save"
  | "report.read"
  | "report.export"
  | "workspace.view_settings"
  | "workspace.manage";

export interface Membership {
  id: string;
  name: string;
  role: string;
}

export interface Session {
  user: { id: string; name: string; email: string };
  workspace: { id: string; name: string };
  role: string;
  team?: string;
  project?: { id: string; name: string };
  memberships: Membership[];
  capabilities: Capability[];
  csrfToken: string;
}

export type LoginOutcome =
  | { status: "signed_in" }
  | { status: "mfa_required"; challengeId: string; secret?:string }
  | { status: "verification_required" };

export interface Invitation {
  email: string;
  organization: string;
  role: string;
  scope: string;
  expiresAt: string;
  policies: { title: string; summary: string }[];
  state: "open" | "expired" | "revoked";
}

export interface AccountInfo {
  name: string;
  email: string;
  mfaEnabled: boolean;
  sessions: { id: string; device: string; lastSeenAt: string; current: boolean }[];
}

export interface ResearchGrant {
  id: string;
  membershipId: string;
  email: string;
  datasetId: string | null;
  canQuality: boolean;
  canResearch: boolean;
  canExport: boolean;
  expiresAt: string | null;
}

export interface TerminologyPackageSummary {
  id: string;
  name: string;
  version: string;
  digest: string;
  status: string;
  createdAt: string;
  approvedAt: string | null;
}

export interface WorkspaceSettings {
  members?: { id: string; name: string; email: string; role: string }[];
  invitations?: { id: string; email: string; role: string; expiresAt: string }[];
  grants?: ResearchGrant[];
  projects?: { id: string; name: string }[];
  roles?: { name: string; description: string }[];
  policies?: { name: string; value: string }[];
  limits?: { name: string; value: string }[];
  reviewControls?: { name: string; value: string }[];
  permittedActions: ("invite" | "change_role" | "remove_member" | "manage_grants")[];
}

export interface Page<T> {
  items: T[];
  nextCursor: string | null;
}

export type DatasetState =
  | "uploading"
  | "quarantined"
  | "scanning"
  | "validating"
  | "processing"
  | "verifying"
  | "review"
  | "active"
  | "failed"
  | "cancelled"
  | "archived";

export interface DatasetSummary {
  id: string;
  name: string;
  state: DatasetState;
  activeVersion?: string;
  updatedAt: string;
  project?: string;
}

export interface DatasetVersion {
  id: string;
  version: string;
  state: DatasetState;
  createdAt: string;
  active: boolean;
  notes?: string;
  runId?: string;
  snapshotId?: string;
  publishable?: boolean;
}

export interface DatasetDetail extends DatasetSummary {
  purpose: string;
  sourceDeclaration: string;
  activeSnapshotId?: string;
  versions: DatasetVersion[];
  permittedActions: ("archive" | "restore" | "delete" | "publish")[];
  consequences?: { archive?: string[]; restore?: string[]; delete?: string[] };
}

export type FileRole = "patients" | "conditions" | "medications" | "observations" | "archive";

export interface UploadCapabilities {
  maxFileBytes: number;
  maxTotalBytes: number;
  zipEnabled: boolean;
}

export interface UploadRequest {
  name: string;
  workspaceId: string;
  purpose: string;
  sourceDeclaration: string;
  project?: string;
  notes?: string;
  profile?:string; requestId?:string; datasetId?:string;
  files: { file?:File; role: FileRole; name: string; size: number }[];
}

export interface UploadSession {
  id: string;
  datasetId: string;
  expiresAt: string;
  partBytes: number;
  receipts: { role: FileRole; part: number; digest?:string }[];
}

export interface PartAuthorization {
  url: string;
  method: "PUT" | "POST";
  headers: Record<string, string>;
}

export type RunType = "import" | "research";
export type RunStatus = "queued" | "running" | "succeeded" | "failed" | "cancelled" | "blocked";

export interface RunSummary {
  id: string;
  type: RunType;
  datasetId: string;
  datasetName: string;
  status: RunStatus;
  startedAt: string;
  endedAt?: string;
}

export interface RunDetail extends RunSummary {
  stages: { name: string; status: "done" | "current" | "pending" | "failed" | "skipped"; note?: string }[];
  progress?: { done: number; total: number };
  issues: { code: string; message: string }[];
  permittedActions: ("cancel" | "retry")[];
  attempts: { number: number; status: RunStatus; startedAt: string }[];
  /** Optimistic concurrency token sent with cancel and retry. */
  stateVersion: string;
  researchId?: string;
}

export interface RunFilters {
  type?: RunType;
  status?: RunStatus;
  datasetId?: string;
  since?: "24h" | "7d" | "30d";
  cursor?: string;
}

export type Availability = "available" | "withheld" | "unavailable" | "pending" | "failed";

export interface Measure {
  label: string;
  availability: Availability;
  value?: string;
  denominator?: string;
}

export interface QualitySummary {
  id: string;
  source: string;
  model?: string;
  audience: string;
  language: string;
  verified: boolean;
  summary: string;
}

export interface ResearchPreview {
  population: string;
  hasDiagnosis: boolean;
  hasExposure: boolean;
  hasAge: boolean;
  hasObservation: boolean;
}

export interface AssistantReply {
  answer: string;
  source: string;
  model?: string | null;
  verified: boolean;
  language: string;
}

export interface QualityReport {
  runId: string;
  security: { availability: Availability; summary: string };
  reconciliation: { availability: Availability; summary: string };
  categories: Measure[];
  findings: { rule: string; disposition: string; measure: Measure }[];
  structuralReadiness: { availability: Availability; summary: string };
  questionEvidence: { availability: Availability; summary: string };
  drift?: { availability: Availability; summary: string };
  mappingCoverage?: { availability: Availability; summary: string };
  dateShift?: { availability: Availability; summary: string };
  independentChecks?: { availability: Availability; summary: string };
  canApproveBaseline?: boolean;
}

export type ConceptField = "diagnosis" | "medication" | "lab";

export interface Concept {
  code: string;
  label: string;
  system: string;
  unit?: string;
  aliases?: string[];
}

export type Operator = "gt" | "gte" | "lt" | "lte";
export type LabTiming = "later_calendar_day" | "same_or_later_calendar_day";

export interface Criteria {
  diagnosis: Concept | null;
  medication: Concept | null;
  lab: Concept | null;
  minAge: string;
  operator: Operator;
  threshold: string;
  labTiming: LabTiming;
}

export interface ResearchOptions {
  operators: Operator[];
  labTimings: LabTiming[];
  datasets: { id: string; name: string; snapshots: { id: string; label: string }[] }[];
}

export interface SavedResearch {
  id: string;
  revision: string;
  title: string;
  datasetId: string;
  snapshotId: string;
  criteria: Criteria;
}

export interface ExecutionRequest {
  title?:string;
  datasetId: string;
  snapshotId: string;
  criteria: Criteria;
  researchId?: string;
  revision?: string;
}

export interface PendingExecution {
  outcome: "pending";
  executionId: string;
  status: "queued" | "running";
  retryAfterSeconds?: number;
}

export interface SuppressedExecution {
  outcome: "suppressed";
  executionId: string;
  snapshotId: string;
  definition: Criteria;
}

export interface ApprovedExecution {
  outcome: "approved";
  executionId: string;
  snapshotId: string;
  definition: Criteria;
  computedAt: string;
  count: string;
  denominator?: string;
  attrition?: { label: string; count: string; share?: number }[];
  methods?: string[];
  verification?: { executionId: string; scope: string; status: "attested" | "not_run" };
  permittedActions: "export"[];
}

export interface CancelledExecution {
  outcome: "cancelled" | "failed";
  executionId: string;
}

export type ExecutionResponse = PendingExecution | SuppressedExecution | ApprovedExecution | CancelledExecution;

export interface ReportSummary {
  id: string;
  title: string;
  revision: string;
  createdAt: string;
  status: "available" | "withheld" | "pending" | "check on open";
}

export interface ReportDetail extends ReportSummary {
  snapshot: string;
  methods: string[];
  limitations: string[];
  verificationScope?: string;
  reproducibility?: { name: string; value: string }[];
  results: Measure[];
  history: { revision: string; createdAt: string; note: string }[];
  formats: string[];
}

export interface Ticket {
  ticket: string;
  expiresAt: string;
}

export interface ServiceAdapter {
  /** Resolves null when there is no authenticated session. */
  getSession(signal?: AbortSignal): Promise<Session | null>;
  signup(input: { name: string; email: string; password: string }): Promise<{ signedIn?: boolean } | void>;
  login(input: { email: string; password: string }): Promise<LoginOutcome>;
  verifyMfa(input: { challengeId: string; code: string }): Promise<void|string[]>;
  resetPassword?(input:{email:string;token:string;password:string}):Promise<void>;
  verifyEmail(input: { code: string; password?:string }): Promise<void>;
  recover(input: { email: string }): Promise<void>;
  logout(): Promise<void>;
  selectWorkspace(workspaceId: string): Promise<void>;
  inspectInvitation(token: string, signal?: AbortSignal): Promise<Invitation>;
  acceptInvitation(token: string): Promise<void>;

  getAccount(signal?: AbortSignal): Promise<AccountInfo>;
  updateProfile(input: { name: string }): Promise<void>;
  changePassword(input: { current: string; next: string }): Promise<void>;
  revokeSession(id: string): Promise<void>;
  getWorkspaceSettings(signal?: AbortSignal): Promise<WorkspaceSettings>;
  createWorkspace?(name: string): Promise<{ id: string; name: string }>;
  inviteMember(input: { email: string; role: string }): Promise<void>;
  revokeInvitation(id: string): Promise<void>;
  changeRole(memberId: string, role: string): Promise<void>;
  removeMember(memberId: string): Promise<void>;
  createGrant?(input: { membershipId: string; datasetId?: string | null; canQuality: boolean; canResearch: boolean; canExport: boolean; expiresHours?: number }): Promise<void>;
  revokeGrant?(grantId: string): Promise<void>;

  listDatasets(query: { q?: string; state?: DatasetState; cursor?: string }, signal?: AbortSignal): Promise<Page<DatasetSummary>>;
  getDataset(id: string, signal?: AbortSignal): Promise<DatasetDetail>;
  publishVersion(datasetId: string, versionId: string, previous?:string): Promise<void>;
  withdrawSnapshot?(snapshotId: string): Promise<void>;
  archiveDataset(id: string): Promise<void>;
  restoreDataset(id: string): Promise<void>;
  deleteDataset(id: string): Promise<void>;

  getUploadCapabilities(signal?: AbortSignal): Promise<UploadCapabilities>;
  createUpload(request: UploadRequest, signal?: AbortSignal): Promise<UploadSession>;
  getUpload(id: string, signal?: AbortSignal): Promise<UploadSession>;
  authorizePart(uploadId: string, role: FileRole, part: number, signal?: AbortSignal, digest?:string): Promise<PartAuthorization>;
  transferPart(authorization: PartAuthorization, body: Blob, signal?: AbortSignal): Promise<void>;
  completeUpload(id: string): Promise<{ runId: string }>;
  cancelUpload(id: string): Promise<void>;

  listRuns(filters: RunFilters, signal?: AbortSignal): Promise<Page<RunSummary>>;
  getRun(type: RunType, id: string, signal?: AbortSignal): Promise<RunDetail>;
  cancelRun(type: RunType, id: string, stateVersion: string): Promise<void>;
  retryRun(type: RunType, id: string, stateVersion: string): Promise<void>;
  getQuality(runId: string, signal?: AbortSignal): Promise<QualityReport>;
  getQualitySummary?(runId: string, language?: string, signal?: AbortSignal): Promise<QualitySummary>;
  approveBaseline?(runId: string): Promise<void>;
  listTerminology?(signal?: AbortSignal): Promise<TerminologyPackageSummary[]>;
  approveTerminology?(packageId: string): Promise<void>;
  revokeTerminology?(packageId: string): Promise<void>;

  getResearchOptions(signal?: AbortSignal): Promise<ResearchOptions>;
  listSavedResearch?(signal?: AbortSignal): Promise<{ id: string; name: string; createdAt: string }[]>;
  searchConcepts(field: ConceptField, query: string, signal?: AbortSignal,snapshot?:string): Promise<Concept[]>;
  validateResearch(request: ExecutionRequest, signal?: AbortSignal): Promise<{ explanation?: string; preview?: ResearchPreview }>;
  getResearch(id: string, signal?: AbortSignal): Promise<SavedResearch>;
  saveResearch(input: ExecutionRequest): Promise<SavedResearch>;
  execute(request: ExecutionRequest, signal?: AbortSignal): Promise<ExecutionResponse>;
  getExecution(executionId: string, signal?: AbortSignal): Promise<ExecutionResponse>;
  createExportTicket(executionId: string): Promise<Ticket>;

  listReports(query: { cursor?: string }, signal?: AbortSignal): Promise<Page<ReportSummary>>;
  getReport(id: string, signal?: AbortSignal): Promise<ReportDetail>;
  createReportTicket(reportId: string, format: string): Promise<Ticket>;
  redeemTicket(ticket: string): Promise<Blob>;
  askAssistant?(input: { message: string; language?: string }, signal?: AbortSignal): Promise<AssistantReply>;
}
