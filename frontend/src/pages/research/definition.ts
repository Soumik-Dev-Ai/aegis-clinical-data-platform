import type { Criteria, ExecutionRequest, LabTiming, Operator } from "../../service/types";

export const TEMPLATE: Criteria = {
  diagnosis: { system: "SNOMED CT", code: "44054006", label: "Type 2 diabetes mellitus" },
  medication: { system: "Ingredient", code: "metformin", label: "Metformin-containing prescription" },
  lab: { system: "LOINC", code: "4548-4", label: "Hemoglobin A1c in blood", unit: "%" },
  minAge: "18",
  operator: "gt",
  threshold: "5.7",
  labTiming: "later_calendar_day",
};

export const EMPTY: Criteria = { diagnosis: null, medication: null, lab: null, minAge: "", operator: "gt", threshold: "", labTiming: "later_calendar_day" };

export const OPERATOR_TEXT: Record<Operator, string> = { gt: "strictly greater than", gte: "greater than or equal to", lt: "strictly less than", lte: "less than or equal to" };
export const OPERATOR_SYMBOL: Record<Operator, string> = { gt: ">", gte: "≥", lt: "<", lte: "≤" };
export const TIMING_TEXT: Record<LabTiming, string> = { later_calendar_day: "on a later calendar day", same_or_later_calendar_day: "on the same or a later calendar day" };

export interface Draft {
  datasetId: string;
  snapshotId: string;
  criteria: Criteria;
  title: string;
  researchId?: string;
  revision?: string;
}

export function summarize(c: Criteria) {
  const name = (x: Criteria["diagnosis"], fallback: string) => (x ? `${x.label} (${x.system} ${x.code})` : fallback);
  const unit = c.lab?.unit ?? "";
  return `Count distinct people with a diagnosis of ${name(c.diagnosis, "[choose a diagnosis]")} at any date, a first recorded prescription of ${name(c.medication, "[choose a medication]")} at age ${c.minAge || "[age]"} or older, and ${name(c.lab, "[choose a lab]")} ${OPERATOR_TEXT[c.operator]} ${c.threshold || "[value]"}${unit === "%" ? "%" : unit ? ` ${unit}` : ""} ${TIMING_TEXT[c.labTiming]} than that first prescription.`.replace("day than that", "day relative to");
}

export function validateDraft(draft: Draft) {
  const errors: Record<string, string> = {};
  const c = draft.criteria;
  if (!draft.datasetId) errors.dataset = "Select a dataset.";
  if (!draft.snapshotId) errors.snapshot = "Select a snapshot.";
  if (!c.diagnosis) errors.diagnosis = "Choose a diagnosis.";
  if (!c.medication) errors.medication = "Choose a medication.";
  if (!c.lab) errors.lab = "Choose a lab.";
  if (!/^\d{1,3}$/.test(c.minAge) || Number(c.minAge)>130) errors.minAge = "Enter a whole number between 0 and 130.";
  if (!/^\d+(\.\d+)?$/.test(c.threshold)) errors.threshold = "Enter a threshold as a number, for example 5.7.";
  return errors;
}

/** Identity of what would be executed, compared by codes and exact decimal strings. */
export function signature(datasetId: string, snapshotId: string, c: Criteria) {
  return JSON.stringify([datasetId, snapshotId, c.diagnosis?.code, c.medication?.code, c.lab?.code, c.minAge, c.operator, c.threshold, c.labTiming]);
}

export const toRequest = (d: Draft): ExecutionRequest => ({
  datasetId: d.datasetId,
  snapshotId: d.snapshotId,
  criteria: d.criteria,
  title:d.title,
  researchId: d.researchId,
  revision: d.revision,
});
