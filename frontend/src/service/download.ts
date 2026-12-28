import type { ServiceAdapter, Ticket } from "./types";

/**
 * Deliberate download: request a one-use ticket, redeem it through the authenticated
 * service and hand the bytes to the browser. The ticket only ever lives in this scope.
 */
export async function downloadWithTicket(api: ServiceAdapter, issue: () => Promise<Ticket>, filename: string, stillAllowed: () => boolean) {
  const { ticket, expiresAt } = await issue();
  if (!stillAllowed()) return false;
  if (Date.parse(expiresAt) <= Date.now()) throw new (await import("./errors")).ApiError(410, "ticket_expired");
  const blob = await api.redeemTicket(ticket);
  if (!stillAllowed()) return false;
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename.replace(/[^\w.-]+/g, "-");
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return true;
}
