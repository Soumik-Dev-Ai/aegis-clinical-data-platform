import { createContext, useContext, useEffect, useMemo, useState, type AnchorHTMLAttributes, type ReactNode } from "react";
import { config } from "./config";

export interface Location {
  pathname: string;
  search: URLSearchParams;
  anchor: string;
  /** pathname + search, without anchor. */
  full: string;
}

interface Router {
  location: Location;
  navigate: (to: string, options?: { replace?: boolean; keepScroll?: boolean }) => void;
  href: (to: string) => string;
}

const RouterContext = createContext<Router | null>(null);

export function parse(path: string): Location {
  const [beforeAnchor, anchor = ""] = path.split("#");
  const [pathname = "/", query = ""] = beforeAnchor.split("?");
  const clean = pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname || "/";
  return { pathname: clean || "/", search: new URLSearchParams(query), anchor, full: clean + (query ? `?${query}` : "") };
}

function read(mode: "hash" | "history"): Location {
  if (mode === "hash") return parse(window.location.hash.slice(1) || "/");
  return parse(window.location.pathname + window.location.search + window.location.hash);
}

export function RouterProvider({ children, mode = config.routerMode }: { children: ReactNode; mode?: "hash" | "history" }) {
  const [location, setLocation] = useState(() => read(mode));

  useEffect(() => {
    const sync = () => setLocation(read(mode));
    window.addEventListener("popstate", sync);
    window.addEventListener("hashchange", sync);
    return () => {
      window.removeEventListener("popstate", sync);
      window.removeEventListener("hashchange", sync);
    };
  }, [mode]);

  const value = useMemo<Router>(() => {
    const href = (to: string) => (mode === "hash" ? `#${to}` : to);
    return {
      location,
      href,
      navigate(to, options = {}) {
        window.history[options.replace ? "replaceState" : "pushState"](null, "", href(to));
        setLocation(parse(to));
        if (!options.keepScroll && !to.includes("#")) window.scrollTo?.(0, 0);
      },
    };
  }, [location, mode]);

  return <RouterContext.Provider value={value}>{children}</RouterContext.Provider>;
}

export function useRouter() {
  const router = useContext(RouterContext);
  if (!router) throw new Error("RouterProvider missing");
  return router;
}

export function Link({ to, onClick, ...props }: AnchorHTMLAttributes<HTMLAnchorElement> & { to: string }) {
  const { href, navigate } = useRouter();
  return (
    <a
      {...props}
      href={href(to)}
      onClick={(event) => {
        onClick?.(event);
        if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        navigate(to);
      }}
    />
  );
}

const RETURNABLE = /^\/(home|datasets(\/[\w.-]+)?|quality|research(\/[\w.-]+)?|runs(\/[\w.-]+)?|reports(\/[\w.-]+)?|account|settings\/workspace|invitations\/accept)$/;
const SAFE_QUERY = new Set(["type", "dataset", "run"]);

/** Only known internal routes with harmless parameters may be used as a return destination. */
export function safeReturn(value: string | null | undefined, fallback = "/home") {
  if (!value || !value.startsWith("/") || value.startsWith("//") || /[\\\u0000-\u001f]|:\/\//.test(value)) return fallback;
  const target = parse(value);
  if (!RETURNABLE.test(target.pathname) || target.pathname.includes("..")) return fallback;
  for (const key of target.search.keys()) if (!SAFE_QUERY.has(key)) return fallback;
  return target.full;
}
