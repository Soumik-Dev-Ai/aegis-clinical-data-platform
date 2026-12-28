/**
 * INTERFACE TEST FIXTURES ONLY. Never imported by the production entry.
 * Every name and number is invented to exercise layout and states. No patient records.
 */
import { ApiError } from "../service/errors";
import type {
  Concept, ConceptField, DatasetDetail, ExecutionRequest, ExecutionResponse, ReportDetail, RunDetail,
  ServiceAdapter, Session, UploadSession,
} from "../service/types";

export const FIXTURE_SENTINEL = "AEGIS_FIXTURE_SENTINEL";

export interface Scenario {
  signedIn: boolean;
  role: "owner" | "viewer";
  data: "populated" | "empty";
  result: "approved" | "suppressed" | "pending" | "unavailable" | "disagreement" | "denied" | "busy";
  latency: number;
  upload: "normal" | "interrupt";
  denyDownload: boolean;
}

export const DEFAULT_SCENARIO: Scenario = { signedIn: true, role: "owner", data: "populated", result: "approved", latency: 250, upload: "normal", denyDownload: false };

const concept = (system: string, code: string, label: string, aliases: string[] = [], unit?: string): Concept => ({ system, code, label, aliases, unit });
const VOCABULARY: Record<ConceptField, Concept[]> = {
  diagnosis: [
    concept("SNOMED CT", "44054006", "Type 2 diabetes mellitus", ["T2DM", "adult onset diabetes"]),
    concept("SNOMED CT", "38341003", "Hypertensive disorder", ["hypertension", "high blood pressure"]),
    concept("SNOMED CT", "195967001", "Asthma"),
    concept("SNOMED CT", "709044004", "Chronic kidney disease", ["CKD"]),
    concept("SNOMED CT", "46635009", "Type 1 diabetes mellitus", ["T1DM"]),
  ],
  medication: [
    concept("RxNorm", "6809", "Metformin-containing prescription", ["glucophage"]),
    concept("RxNorm", "29046", "Lisinopril-containing prescription"),
    concept("RxNorm", "83367", "Atorvastatin-containing prescription", ["lipitor"]),
  ],
  lab: [
    concept("LOINC", "4548-4", "Hemoglobin A1c in blood", ["HbA1c", "A1c", "glycated hemoglobin"], "%"),
    concept("LOINC", "2160-0", "Creatinine in serum or plasma", [], "mg/dL"),
    concept("LOINC", "13457-7", "LDL cholesterol, calculated", ["LDL-C"], "mg/dL"),
  ],
};

const T = "2030-01-15T09:00:00Z";

const DATASETS: DatasetDetail[] = [
  {
    id: "fx-ds-1", name: "Fixture cohort A", state: "active", activeVersion: "2", updatedAt: T, project: "Fixture project",
    purpose: "Interface example: exercising version history and states.", sourceDeclaration: "Synthetic (fixture)",
    permittedActions: ["archive", "delete", "publish"], consequences: { archive: ["Fixture: the dataset leaves active lists."], delete: ["Fixture: versions become unavailable."] },
    versions: [
      { id: "fx-v3", version: "3", state: "failed", createdAt: T, active: false, notes: "Fixture failed candidate", runId: "fx-imp-3" },
      { id: "fx-v2", version: "2", state: "active", createdAt: T, active: true, runId: "fx-imp-2", snapshotId: "fx-snap-2" },
      { id: "fx-v1", version: "1", state: "archived", createdAt: T, active: false, runId: "fx-imp-1" },
    ],
  },
  {
    id: "fx-ds-2", name: "Fixture cohort B", state: "scanning", updatedAt: T,
    purpose: "Interface example: an import waiting on inspection.", sourceDeclaration: "Synthetic (fixture)", permittedActions: [],
    versions: [{ id: "fx-v4", version: "1", state: "scanning", createdAt: T, active: false, runId: "fx-imp-4" }],
  },
];

const RUNS: RunDetail[] = [
  {
    id: "fx-imp-4", type: "import", datasetId: "fx-ds-2", datasetName: "Fixture cohort B", status: "running", startedAt: new Date(Date.now() - 95_000).toISOString(),
    stages: [
      { name: "Transfer", status: "done" }, { name: "Quarantine", status: "done" },
      { name: "Scan", status: "current", note: "Scanner not yet reporting. The import stays pending." },
      { name: "Validation", status: "pending" }, { name: "Processing", status: "pending" }, { name: "Activation", status: "pending" },
    ],
    issues: [], permittedActions: ["cancel"], attempts: [{ number: 1, status: "running", startedAt: T }], stateVersion: "1",
  },
  {
    id: "fx-exec-1", type: "research", datasetId: "fx-ds-1", datasetName: "Fixture cohort A", status: "succeeded", startedAt: T, endedAt: "2030-01-15T09:00:42Z",
    stages: [{ name: "Validate definition", status: "done" }, { name: "Evaluate", status: "done" }, { name: "Release decision", status: "done" }],
    issues: [], permittedActions: [], attempts: [{ number: 1, status: "succeeded", startedAt: T }], stateVersion: "4", researchId: "fx-q-1",
  },
  {
    id: "fx-imp-3", type: "import", datasetId: "fx-ds-1", datasetName: "Fixture cohort A", status: "failed", startedAt: T, endedAt: "2030-01-15T09:03:10Z",
    stages: [{ name: "Transfer", status: "done" }, { name: "Quarantine", status: "done" }, { name: "Scan", status: "done" }, { name: "Validation", status: "failed" }],
    issues: [{ code: "FX_REFERENCE", message: "Fixture: references between files did not resolve." }], permittedActions: ["retry"],
    attempts: [{ number: 1, status: "failed", startedAt: T }], stateVersion: "2",
  },
];

const REPORTS: ReportDetail[] = [
  {
    id: "fx-rep-1", title: "Fixture report: threshold question", revision: "2", createdAt: T, status: "available", snapshot: "fx-snap-2",
    methods: ["Fixture method text: first recorded exposure, calendar-day ordering."],
    limitations: ["Invented values for interface testing.", "Synthetic cohort counts are not clinical evidence."],
    verificationScope: "Fixture: count for this execution only",
    reproducibility: [{ name: "Definition revision", value: "fx-rev-2" }, { name: "Engine", value: "fixture" }],
    results: [{ label: "Distinct people", availability: "available", value: "128" }],
    history: [{ revision: "2", createdAt: T, note: "Fixture revision" }, { revision: "1", createdAt: T, note: "Fixture first release" }],
    formats: ["CSV"],
  },
  {
    id: "fx-rep-2", title: "Fixture report: small group", revision: "1", createdAt: T, status: "withheld", snapshot: "fx-snap-2",
    methods: ["Fixture method text."], limitations: ["Withheld under fixture policy."], results: [], history: [{ revision: "1", createdAt: T, note: "Fixture" }], formats: ["CSV"],
  },
];

export function createFixtureAdapter(scenario: Scenario): ServiceAdapter {
  let signedIn = scenario.signedIn;
  let interrupted = false;
  const uploads = new Map<string, UploadSession>();
  const polls = new Map<string, { count: number; request: ExecutionRequest }>();
  let executions = 0;

  const pause = (signal?: AbortSignal, ms = scenario.latency) =>
    new Promise<void>((resolve, reject) => {
      if (signal?.aborted) return reject(new DOMException("Aborted", "AbortError"));
      const timer = setTimeout(resolve, ms);
      signal?.addEventListener("abort", () => { clearTimeout(timer); reject(new DOMException("Aborted", "AbortError")); }, { once: true });
    });
  const reply = async <T,>(value: T, signal?: AbortSignal) => {
    await pause(signal);
    return structuredClone(value);
  };
  const find = <T extends { id: string }>(items: T[], id: string, signal?: AbortSignal) => {
    const item = scenario.data === "empty" ? undefined : items.find((x) => x.id === id);
    if (!item) return pause(signal).then(() => Promise.reject(new ApiError(404)));
    return reply(item, signal);
  };
  const page = <T,>(items: T[], signal?: AbortSignal) => reply({ items: scenario.data === "empty" ? [] : items, nextCursor: null }, signal);
  const done = () => reply(undefined).then(() => undefined);

  const session = (): Session => ({
    user: { id: "fx-user", name: "Fixture Researcher", email: "researcher@fixture.invalid" },
    workspace: { id: "fx-ws", name: "Fixture workspace" },
    role: scenario.role === "owner" ? "Owner" : "Viewer",
    team: "Fixture team",
    memberships: [{ id: "fx-ws", name: "Fixture workspace", role: "Owner" }, { id: "fx-ws-2", name: "Second fixture workspace", role: "Viewer" }],
    capabilities: scenario.role === "owner" ? ["dataset.import", "dataset.publish", "dataset.delete", "quality.view", "research.execute", "research.save", "report.read", "report.export", "workspace.view_settings", "workspace.manage"] : [],
    csrfToken: FIXTURE_SENTINEL,
  });

  const outcome = (executionId: string, request: ExecutionRequest): ExecutionResponse => {
    const base = { executionId, snapshotId: request.snapshotId, definition: request.criteria };
    if (scenario.result === "suppressed") return { outcome: "suppressed", ...base };
    return {
      outcome: "approved", ...base, computedAt: new Date().toISOString(), count: "128", denominator: "940",
      attrition: [
        { label: "Fixture: with diagnosis", count: "410", share: 1 },
        { label: "Fixture: with first exposure at age", count: "263", share: 0.64 },
        { label: "Fixture: meeting lab rule later", count: "128", share: 0.31 },
      ],
      methods: ["Fixture: invented values for interface testing only."],
      verification: { executionId, scope: "Fixture: count for this execution", status: "attested" },
      permittedActions: ["export"],
    };
  };

  return {
    getSession: (signal) => reply(signedIn ? session() : null, signal),
    signup: done,
    async login() { await done(); signedIn = true; return { status: "signed_in" }; },
    verifyMfa: done,
    verifyEmail: done,
    recover: done,
    async logout() { await done(); signedIn = false; },
    selectWorkspace: done,
    inspectInvitation: (_t, signal) => reply({ email: "researcher@fixture.invalid", organization: "Fixture organization", role: "Analyst", scope: "Fixture workspace", expiresAt: "2030-02-01T00:00:00Z", state: "open", policies: [{ title: "Synthetic data only", summary: "Fixture policy text." }] }, signal),
    acceptInvitation: done,
    getAccount: (signal) => reply({ name: "Fixture Researcher", email: "researcher@fixture.invalid", mfaEnabled: true, sessions: [{ id: "s1", device: "This browser (fixture)", lastSeenAt: T, current: true }, { id: "s2", device: "Fixture laptop", lastSeenAt: T, current: false }] }, signal),
    updateProfile: done,
    changePassword: done,
    revokeSession: done,
    getWorkspaceSettings: (signal) => reply({
      members: [{ id: "m1", name: "Fixture Researcher", email: "researcher@fixture.invalid", role: "Owner" }, { id: "m2", name: "Fixture Colleague", email: "colleague@fixture.invalid", role: "Analyst" }],
      invitations: [{ id: "i1", email: "invitee@fixture.invalid", role: "Viewer", expiresAt: "2030-02-01T00:00:00Z" }],
      projects: [{ id: "p1", name: "Fixture project" }],
      roles: [{ name: "Owner", description: "Fixture: manages the workspace." }, { name: "Analyst", description: "Fixture: runs research." }, { name: "Viewer", description: "Fixture: reads reports." }],
      policies: [{ name: "Small group policy", value: "Set by the service" }],
      limits: [{ name: "Upload limit", value: "50 MB (fixture)" }],
      permittedActions: ["invite", "change_role", "remove_member"],
    }, signal),
    inviteMember: done,
    revokeInvitation: done,
    async changeRole(id, role) { await done(); if (id === "m1" && role !== "Owner") throw new ApiError(409, "last_owner"); },
    async removeMember(id) { await done(); if (id === "m1") throw new ApiError(409, "last_owner"); },

    listDatasets: ({ q, state }, signal) => page(DATASETS.filter((d) => (!q || d.name.toLowerCase().includes(q.toLowerCase())) && (!state || d.state === state)), signal),
    getDataset: (id, signal) => find(DATASETS, id, signal),
    publishVersion: done,
    archiveDataset: done,
    restoreDataset: done,
    deleteDataset: done,

    getUploadCapabilities: (signal) => reply({ maxFileBytes: 50_000_000, maxTotalBytes: 120_000_000, zipEnabled: true }, signal),
    async createUpload(_request, signal) {
      const upload: UploadSession = { id: `fx-up-${uploads.size + 1}`, datasetId: "fx-ds-2", expiresAt: "2030-02-01T00:00:00Z", partBytes: 256 * 1024, receipts: [] };
      uploads.set(upload.id, upload);
      return reply(upload, signal);
    },
    getUpload: (id, signal) => reply(uploads.get(id)!, signal),
    async authorizePart(uploadId, role, part, signal) {
      await pause(signal, 40);
      return { url: "fixture://transfer", method: "PUT", headers: { upload: uploadId, role, part: String(part) } };
    },
    async transferPart(authorization, _body, signal) {
      await pause(signal);
      const { upload, role, part } = authorization.headers;
      if (scenario.upload === "interrupt" && !interrupted && uploads.get(upload)!.receipts.length >= 1) {
        interrupted = true;
        throw new ApiError(503);
      }
      uploads.get(upload)!.receipts.push({ role: role as never, part: Number(part) });
    },
    completeUpload: (_id) => reply({ runId: "fx-imp-4" }),
    cancelUpload: done,

    listRuns: (f, signal) => page(RUNS.filter((r) => (!f.type || r.type === f.type) && (!f.status || r.status === f.status) && (!f.datasetId || r.datasetId === f.datasetId)), signal),
    getRun: (type, id, signal) => find(RUNS.filter((r) => r.type === type), id, signal),
    cancelRun: done,
    retryRun: done,
    getQuality: (runId, signal) => reply({
      runId,
      security: { availability: "available", summary: "Fixture: inspection reported complete for this example." },
      reconciliation: { availability: "available", summary: "Fixture: categories reconcile with received rows." },
      categories: [
        { label: "Accepted", availability: "available", value: "1,840", denominator: "1,900" },
        { label: "Rejected", availability: "available", value: "41", denominator: "1,900" },
        { label: "Duplicate", availability: "withheld" },
        { label: "Unresolved", availability: "pending" },
      ],
      findings: [
        { rule: "Required field present", disposition: "Rejected", measure: { label: "", availability: "available", value: "29" } },
        { rule: "Reference resolves to a patient", disposition: "Rejected", measure: { label: "", availability: "available", value: "12" } },
        { rule: "Unit is recognised", disposition: "Unresolved", measure: { label: "", availability: "unavailable" } },
      ],
      structuralReadiness: { availability: "available", summary: "Fixture: the four files meet structural checks." },
      questionEvidence: { availability: "unavailable", summary: "" },
    }, signal),
    getQualitySummary: (runId, language = "en", signal) => reply({
      id: runId, source: "local_deterministic", audience: "simple", language, verified: true,
      summary: "Fixture summary: 1,840 records accepted, 41 rejected across missing required fields or references.",
    }, signal),
    approveBaseline: done,
    listTerminology: (signal) => reply([], signal),
    approveTerminology: done,
    revokeTerminology: done,
    withdrawSnapshot: done,
    createGrant: done,
    revokeGrant: done,
    createWorkspace: (name) => reply({ id: "fx-ws-new", name }),
    listSavedResearch: (signal) => reply([{ id: "fx-q-1", name: "Fixture question", createdAt: "2026-01-01T00:00:00Z" }], signal),

    getResearchOptions: (signal) => reply({
      operators: ["gt", "gte", "lt", "lte"], labTimings: ["later_calendar_day", "same_or_later_calendar_day"],
      datasets: scenario.data === "empty" ? [] : [{ id: "fx-ds-1", name: "Fixture cohort A", snapshots: [{ id: "fx-snap-2", label: "Version 2 snapshot (fixture)" }, { id: "fx-snap-1", label: "Version 1 snapshot (fixture)" }] }],
    }, signal),
    searchConcepts: (field, _q, signal) => reply(VOCABULARY[field], signal),
    validateResearch: (_r, signal) => reply({
      explanation: "Distinct patients verified for all 4 cohort criteria.",
      preview: { population: "distinct_patients", hasDiagnosis: true, hasExposure: true, hasAge: true, hasObservation: true },
    }, signal),
    getResearch: (id, signal) => reply({ id, revision: "2", title: "Fixture question", datasetId: "fx-ds-1", snapshotId: "fx-snap-2", criteria: { diagnosis: VOCABULARY.diagnosis[0], medication: VOCABULARY.medication[0], lab: VOCABULARY.lab[0], minAge: "18", operator: "gt" as const, threshold: "5.7", labTiming: "later_calendar_day" as const } }, signal),
    saveResearch: (input) => reply({ id: input.researchId ?? "fx-q-1", revision: String(Number(input.revision ?? 0) + 1), title: "Fixture question", datasetId: input.datasetId, snapshotId: input.snapshotId, criteria: input.criteria }),
    async execute(request, signal) {
      await pause(signal);
      const id = `fx-exec-${++executions}`;
      if (scenario.result === "unavailable") throw new ApiError(422, "capability_unavailable");
      if (scenario.result === "disagreement") throw new ApiError(409, "verification_disagreement");
      if (scenario.result === "denied") throw new ApiError(403);
      if (scenario.result === "busy") throw new ApiError(429, "", { retryAfterSeconds: 30 });
      if (scenario.result === "pending") {
        polls.set(id, { count: 0, request: structuredClone(request) });
        return { outcome: "pending", executionId: id, status: "queued", retryAfterSeconds: 2 };
      }
      return structuredClone(outcome(id, request));
    },
    async getExecution(id, signal) {
      await pause(signal);
      const poll = polls.get(id);
      if (!poll) throw new ApiError(404);
      return { outcome: "pending", executionId: id, status: "running" };
    },
    createExportTicket: () => scenario.denyDownload ? Promise.reject(new ApiError(403)) : reply({ ticket: "fixture-one-use", expiresAt: "2099-01-01T00:00:00Z" }),

    listReports: (_q, signal) => page(REPORTS.map(({ id, title, revision, createdAt, status }) => ({ id, title, revision, createdAt, status })), signal),
    getReport: (id, signal) => find(REPORTS, id, signal),
    createReportTicket: () => scenario.denyDownload ? Promise.reject(new ApiError(403)) : reply({ ticket: "fixture-one-use", expiresAt: "2099-01-01T00:00:00Z" }),
    redeemTicket: () => reply(undefined).then(() => new Blob([`label,value\nfixture,${FIXTURE_SENTINEL}\n`], { type: "text/csv" })),
    askAssistant: ({ message, language = "auto" }, signal) => reply({
      answer: `Aggregate answer (fixture) for "${message}": 1,840 accepted records; individual patient rows are withheld (<10 gate active).`,
      source: "local_deterministic", verified: true, language,
    }, signal),
  };
}
