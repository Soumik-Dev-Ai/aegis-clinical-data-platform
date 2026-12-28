import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Link, useRouter } from "../router";
import { usePreferences } from "../state/preferences";
import { useSession } from "../state/session";
import { AssistantDrawer } from "./AssistantDrawer";

export const APP_NAV = [
  ["Home", "/home"],
  ["Datasets", "/datasets"],
  ["Quality", "/quality"],
  ["Research", "/research"],
  ["Runs", "/runs"],
  ["Reports", "/reports"],
] as const;

export const PUBLIC_NAV = [
  ["Home", "/home"],
  ["How it works", "/how-it-works"],
] as const;

const GUIDE_SECTION: Record<string, string> = { datasets: "import", quality: "validate", research: "research", runs: "verify", reports: "report" };

export function Mark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      {/* Folded ribbon A */}
      <path d="M2 29 13 3h5l-9 26z" fill="var(--glass-b)" />
      <path d="M13 3h6l11 26h-8L13 8z" fill="var(--glass-a)" />
      <path d="M8 22l9-5 3 6z" fill="var(--glass-c)" />
    </svg>
  );
}

function Icon({ d }: { d: string }) {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" aria-hidden="true">
      <path d={d} />
    </svg>
  );
}

function ThemeToggle() {
  const { theme, toggleTheme } = usePreferences();
  return (
    <button type="button" className="icon-btn" onClick={toggleTheme} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}>
      <Icon d={theme === "dark" ? "M12 4V2M12 22v-2M4 12H2M22 12h-2M5.6 5.6 4.2 4.2M19.8 19.8l-1.4-1.4M18.4 5.6l1.4-1.4M4.2 19.8l1.4-1.4M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z" : "M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"} />
    </button>
  );
}

/** Disclosure that closes on Escape, outside press and navigation, returning focus. */
function useDisclosure() {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const { location } = useRouter();
  const close = useCallback((restore = true) => {
    setOpen(false);
    if (restore) trigger.current?.focus();
  }, []);
  useEffect(() => setOpen(false), [location.full]);
  useEffect(() => {
    if (!open) return;
    const key = (e: KeyboardEvent) => e.key === "Escape" && close();
    const press = (e: Event) => {
      if (!root.current?.contains(e.target as Node)) close(!(e.target as HTMLElement).closest?.("a,button,input,select,textarea,[tabindex]"));
    };
    document.addEventListener("keydown", key);
    document.addEventListener("pointerdown", press);
    return () => {
      document.removeEventListener("keydown", key);
      document.removeEventListener("pointerdown", press);
    };
  }, [open, close]);
  return { open, setOpen, close, root, trigger };
}

function initials(name: string) {
  return name.split(/\s+/).map((p) => p[0]).slice(0, 2).join("").toUpperCase() || "?";
}

function AccountMenu() {
  const { session, can, logout, switchWorkspace } = useSession();
  const { open, setOpen, root, trigger } = useDisclosure();
  const { navigate } = useRouter();
  if (!session) return null;
  const others = session.memberships.filter((m) => m.id !== session.workspace.id);
  return (
    <div ref={root} style={{ position: "relative" }}>
      <button ref={trigger} type="button" className="icon-btn" aria-label={`Account menu for ${session.user.name}`} aria-expanded={open} aria-controls="account-popover" onClick={() => setOpen(!open)}>
        <span className="avatar" aria-hidden="true">{initials(session.user.name)}</span>
      </button>
      {open && (
        <div className="popover" id="account-popover" role="group" aria-label="Account">
          <p style={{ fontWeight: 700 }}>{session.user.name}</p>
          <p className="small muted" style={{ overflowWrap: "anywhere" }}>{session.user.email}</p>
          <dl className="small" style={{ display: "grid", gridTemplateColumns: "auto 1fr", gap: ".2rem .75rem", margin: ".75rem 0" }}>
            <dt className="muted">Role</dt><dd style={{ margin: 0 }}>{session.role}</dd>
            <dt className="muted">Workspace</dt><dd style={{ margin: 0 }}>{session.workspace.name}</dd>
            {session.team && (<><dt className="muted">Team</dt><dd style={{ margin: 0 }}>{session.team}</dd></>)}
          </dl>
          {others.length > 0 && (
            <div className="rule-top" style={{ paddingTop: ".5rem" }}>
              <p className="eyebrow" id="switch-label">Switch workspace</p>
              <div aria-labelledby="switch-label" role="group">
                {others.map((m) => (
                  <button key={m.id} type="button" className="menu-item" onClick={() => { void switchWorkspace(m.id); navigate("/home"); }}>
                    {m.name} · {m.role}
                  </button>
                ))}
              </div>
            </div>
          )}
          <div className="rule-top" style={{ paddingTop: ".5rem", marginTop: ".5rem" }}>
            <Link to="/account">Account and security</Link>
            {can("workspace.view_settings") && <Link to="/settings/workspace">Organization settings</Link>}
            <Link to="/how-it-works">Help</Link>
            <button type="button" className="menu-item" onClick={() => { navigate("/"); void logout(); }}>Sign out</button>
          </div>
        </div>
      )}
    </div>
  );
}

export function Header() {
  const { status, session } = useSession();
  const { location } = useRouter();
  const menu = useDisclosure();
  const section = location.pathname.split("/")[1] ?? "";
  const isPublic = location.pathname === "/" || (!session && !APP_NAV.some(([, to]) => to !== "/home" && to === `/${section}`));
  const items: readonly (readonly [string, string])[] = isPublic ? PUBLIC_NAV : APP_NAV;
  const current = (to: string) => (to === `/${section}` ? ("page" as const) : undefined);
  const guide = GUIDE_SECTION[section];

  const links = items.map(([label, to]) => (
    <Link key={to} to={to} aria-current={current(to)}>{label}</Link>
  ));

  let account: ReactNode;
  if (status === "discovering") account = <span className="avatar-placeholder" role="status" aria-label="Checking your session" />;
  else if (session) account = <AccountMenu />;
  else
    account = (
      <>
        <Link className="btn btn-quiet" to="/login">Log in</Link>
        <Link className="btn btn-primary auth-signup" to="/signup">Sign up</Link>
      </>
    );

  return (
    <header className="header">
      <div ref={menu.root}>
        <div className="shell header-bar">
          <Link to="/" className="brand"><Mark />Aegis</Link>
          <nav className="nav" aria-label="Primary">{links}</nav>
          <div className="header-actions">
            <AssistantDrawer />
            <ThemeToggle />
            <div style={{ minWidth: "2.75rem", display: "flex", justifyContent: "flex-end", gap: ".25rem" }}>{account}</div>
            <button ref={menu.trigger} type="button" className="icon-btn menu-button" aria-expanded={menu.open} aria-controls="mobile-nav" aria-label="Menu" onClick={() => menu.setOpen(!menu.open)}>
              <Icon d={menu.open ? "M6 6l12 12M18 6 6 18" : "M4 7h16M4 12h16M4 17h16"} />
            </button>
          </div>
        </div>
        {menu.open && (
          <nav id="mobile-nav" className="shell mobile-panel" aria-label="Primary, compact">
            {links}
            {guide && <Link to={`/how-it-works#${guide}`}>Guide to this page</Link>}
            {!session && status !== "discovering" && <Link to="/signup">Sign up</Link>}
          </nav>
        )}
      </div>
    </header>
  );
}
