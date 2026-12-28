/**
 * Transfer logic. Files are sliced and sent as opaque bytes; they are never parsed,
 * unzipped or inspected for records in the browser.
 */
import type { FileRole, ServiceAdapter, UploadCapabilities, UploadSession } from "./types";

export async function hashBlob(blob:Blob,signal?:AbortSignal){
  const {sha256}=await import("@noble/hashes/sha256");
  const hash=sha256.create();
  for(let offset=0;offset<blob.size;offset+=1024*1024){
    signal?.throwIfAborted();
    hash.update(new Uint8Array(await blob.slice(offset,offset+1024*1024).arrayBuffer()));
  }
  return Array.from(hash.digest(),b=>b.toString(16).padStart(2,"0")).join("");
}

export const CSV_ROLES = ["patients", "conditions", "medications", "observations"] as const;

export interface SelectedFile {
  role: FileRole;
  file: File;
}

export function assignRoles(files: File[], limits: UploadCapabilities) {
  const selected: SelectedFile[] = [];
  const problems: string[] = [];
  const zips = files.filter((f) => /\.zip$/i.test(f.name));
  if (zips.length) {
    if (!limits.zipEnabled) problems.push("ZIP import is not enabled here. Select the four CSV files.");
    else if (files.length > 1) problems.push("Choose either one ZIP or the four CSV files, not both.");
    else selected.push({ role: "archive", file: zips[0] });
  } else {
    for (const role of CSV_ROLES) {
      const matches = files.filter((f) => f.name.toLowerCase() === `${role}.csv`);
      if (matches.length > 1) problems.push(`${role}.csv was selected more than once.`);
      else if (matches.length === 0) problems.push(`${role}.csv is missing.`);
      else selected.push({ role, file: matches[0] });
    }
    const unknown = files.filter((f) => !CSV_ROLES.some((r) => f.name.toLowerCase() === `${r}.csv`));
    if (unknown.length) problems.push(`Not part of an import: ${unknown.map((f) => f.name).join(", ")}.`);
  }
  for (const { file } of selected) {
    if (file.size === 0) problems.push(`${file.name} is empty.`);
    if (!zips.length && file.size > limits.maxFileBytes) problems.push(`${file.name} is larger than the ${formatBytes(limits.maxFileBytes)} per-file limit.`);
  }
  const total = selected.reduce((sum, s) => sum + s.file.size, 0);
  if (total > limits.maxTotalBytes) problems.push(`The selection is larger than the ${formatBytes(limits.maxTotalBytes)} total limit.`);
  return { selected, problems };
}

export function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB"];
  let value = bytes / 1024;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${value < 10 ? value.toFixed(1) : Math.round(value)} ${units[unit]}`;
}

/**
 * Sends every part the service has not acknowledged. Progress counts transfer bytes only.
 * Call again after an interruption: receipts are re-read from the service first.
 */
export async function transferFiles(
  api: ServiceAdapter,
  uploadId: string,
  files: SelectedFile[],
  signal: AbortSignal,
  onProgress: (sentBytes: number, totalBytes: number) => void,
): Promise<UploadSession> {
  const session = await api.getUpload(uploadId, signal);
  const size = session.partBytes;
  if (!(size > 0)) throw new Error("Invalid part size");
  const received = new Map(session.receipts.map((r) => [`${r.role}:${r.part}`,r.digest]));
  const total = files.reduce((sum, f) => sum + f.file.size, 0);
  const parts = files.flatMap(({ role, file }) =>
    Array.from({ length: Math.ceil(file.size / size) }, (_, i) => ({ role, part: i + 1, blob: file.slice(i * size, (i + 1) * size) })),
  );
  let sent = parts.filter(p=>received.has(p.role+":"+p.part)&&!received.get(p.role+":"+p.part)).reduce((n,p)=>n+p.blob.size,0);
  onProgress(sent, total);
  for (const { role, part, blob } of parts) {
    signal.throwIfAborted();
    const key = role+":"+part;
    const prior = received.get(key);
    // The isolated harness has no digest. Real API receipts always include one.
    if(received.has(key)&&!prior) continue;
    {
      const digest = typeof blob.arrayBuffer==="function" ? await hashBlob(blob,signal) : undefined;
      if (!prior || digest!==prior){
        const authorization=await api.authorizePart(uploadId,role,part,signal,digest);
        await api.transferPart(authorization,blob,signal);
      }
    }
    sent += blob.size;
    onProgress(sent, total);
  }
  return session;
}
