/**
 * Session and scope. `scope` changes whenever private views must be thrown away
 * (user, workspace, logout, revoked access, history restoration). The shell keys the
 * page tree on it, so stale component state and late replies cannot survive.
 */
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import type { Capability, ServiceAdapter, Session } from "../service/types";
import { Latest } from "../service/freshness";

export type SessionStatus = "discovering" | "signed_in" | "signed_out" | "unavailable";

interface SessionValue {
  api: ServiceAdapter;
  status: SessionStatus;
  session: Session | null;
  scope: string;
  can: (capability: Capability) => boolean;
  refresh: () => Promise<void>;
  expire: () => void;
  logout: () => Promise<boolean>;
  switchWorkspace: (id: string) => Promise<void>;
  /** In-memory drafts, keyed to user and workspace; never persisted. */
  drafts: Map<string, unknown>;
}

const Context = createContext<SessionValue | null>(null);

export function SessionProvider({ api, children }: { api: ServiceAdapter; children: ReactNode }) {
  const [state, setState] = useState<{ status: SessionStatus; session: Session | null }>({ status: "discovering", session: null });
  const [epoch, setEpoch] = useState(0);
  const latest = useRef(new Latest());
  const drafts = useRef(new Map<string, unknown>());
  const owner = useRef("");

  const apply = useCallback((status: SessionStatus, session: Session | null) => {
    const next = session ? `${session.user.id}/${session.workspace.id}` : "";
    if (session && owner.current && owner.current !== next) drafts.current.clear();
    if (session) owner.current = next;
    setState({ status, session });
  }, []);

  const refresh = useCallback(async () => {
    const request = latest.current.next();
    setState((s) => ({ status: "discovering", session: s.session }));
    try {
      const session = await api.getSession(request.signal);
      if (request.isCurrent()) apply(session ? "signed_in" : "signed_out", session);
    } catch {
      if (request.isCurrent()) apply("unavailable", null);
    }
  }, [api, apply]);

  const clear = useCallback(() => {
    latest.current.cancel();
    setEpoch((n) => n + 1);
  }, []);

  const expire = useCallback(() => {
    clear();
    apply("signed_out", null);
  }, [apply, clear]);

  useEffect(() => {
    void refresh();
    const restored = (event: PageTransitionEvent) => {
      if (!event.persisted) return;
      clear();
      setState({ status: "discovering", session: null });
      void refresh();
    };
    window.addEventListener("pageshow", restored);
    return () => window.removeEventListener("pageshow", restored);
  }, [refresh, clear]);

  const value: SessionValue = {
    api,
    status: state.status,
    session: state.session,
    scope: `${state.session?.user.id ?? "anon"}/${state.session?.workspace.id ?? "-"}/${epoch}`,
    can: (capability) => !!state.session?.capabilities.includes(capability),
    refresh,
    expire,
    async logout() {
      clear();
      drafts.current.clear();
      owner.current = "";
      setState({ status: "discovering", session: null });
      try {
        await api.logout();
        apply("signed_out", null);
        return true;
      } catch {
        // Private views are already cleared; re-ask the service what is true.
        await refresh();
        return false;
      }
    },
    async switchWorkspace(id) {
      clear();
      drafts.current.clear();
      setState({ status: "discovering", session: null });
      try {
        await api.selectWorkspace(id);
      } finally {
        await refresh();
      }
    },
    drafts: drafts.current,
  };

  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useSession() {
  const value = useContext(Context);
  if (!value) throw new Error("SessionProvider missing");
  return value;
}
