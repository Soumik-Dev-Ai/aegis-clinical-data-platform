/** Public, non-secret build-time keys. See .env.example. */
export const config = {
  apiBaseUrl: (import.meta.env.VITE_API_BASE_URL as string | undefined) || "/api/v1",
  /** "hash" works from any static file host; "history" needs an SPA fallback. */
  routerMode: (import.meta.env.VITE_ROUTER_MODE as string | undefined) === "history" ? ("history" as const) : ("hash" as const),
  /** Optional link to the separately built interface test harness. Leave unset in real deployments. */
  harnessUrl: (import.meta.env.VITE_HARNESS_URL as string | undefined) || "",
};
