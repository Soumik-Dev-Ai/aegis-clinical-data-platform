import { Component, lazy, Suspense, useEffect, useRef, type ReactNode } from "react";
import { Header } from "./components/Header";
import { HarnessLink, SignInGate, Skeleton } from "./components/ui";
import { config } from "./config";
import { Link, RouterProvider, useRouter } from "./router";
import { createLiveAdapter } from "./service/live";
import type { RunType, ServiceAdapter } from "./service/types";
import { PreferencesProvider } from "./state/preferences";
import { SessionProvider, useSession } from "./state/session";

const Landing = lazy(() => import("./pages/Landing"));
const HowItWorks = lazy(() => import("./pages/HowItWorks"));
const Home = lazy(() => import("./pages/Home"));
const Datasets = lazy(() => import("./pages/Datasets"));
const DatasetImport = lazy(() => import("./pages/DatasetImport"));
const DatasetDetail = lazy(() => import("./pages/DatasetDetail"));
const Quality = lazy(() => import("./pages/Quality"));
const Research = lazy(() => import("./pages/Research"));
const Runs = lazy(() => import("./pages/Runs"));
const RunDetail = lazy(() => import("./pages/RunDetail"));
const Reports = lazy(() => import("./pages/Reports"));
const ReportDetail = lazy(() => import("./pages/ReportDetail"));
const Account = lazy(() => import("./pages/Account"));
const Workspace = lazy(() => import("./pages/Workspace"));
const Invitation = lazy(() => import("./pages/Invitation"));
const auth = (name: "Login" | "Signup" | "Verify" | "Recover") => lazy(() => import("./pages/Auth").then((m) => ({ default: m[name] })));
const Login = auth("Login");
const Signup = auth("Signup");
const Verify = auth("Verify");
const Recover = auth("Recover");

interface Match {
  title: string;
  element: ReactNode;
  protected?: boolean;
}

export function match(pathname: string, search: URLSearchParams): Match {
  const [, first = "", second, third] = pathname.split("/");
  const id = second ? decodeSegment(second) : undefined;
  const exact: Record<string, Match> = {
    "/": { title: "Clinical research on synthetic records", element: <Landing /> },
    "/how-it-works": { title: "How it works", element: <HowItWorks /> },
    "/home": { title: "Home", element: <Home /> },
    "/login": { title: "Log in", element: <Login /> },
    "/signup": { title: "Sign up", element: <Signup /> },
    "/verify": { title: "Verify your address", element: <Verify /> },
    "/recover": { title: "Recover your account", element: <Recover /> },
    "/invitations/accept": { title: "Invitation", element: <Invitation /> },
    "/datasets": { title: "Datasets", element: <Datasets />, protected: true },
    "/datasets/import": { title: "Import dataset", element: <DatasetImport />, protected: true },
    "/quality": { title: "Quality", element: <Quality />, protected: true },
    "/research": { title: "Research", element: <Research />, protected: true },
    "/runs": { title: "Runs", element: <Runs />, protected: true },
    "/reports": { title: "Reports", element: <Reports />, protected: true },
    "/account": { title: "Account", element: <Account />, protected: true },
    "/settings/workspace": { title: "Workspace settings", element: <Workspace />, protected: true },
  };
  if (exact[pathname]) return exact[pathname];
  // Titles never include a resource name.
  if (id && !third) {
    if (first === "datasets") return { title: "Dataset", element: <DatasetDetail id={id} />, protected: true };
    if (first === "research") return { title: "Research", element: <Research id={id} />, protected: true };
    if (first === "reports") return { title: "Report", element: <ReportDetail id={id} />, protected: true };
    if (first === "runs") {
      const type: RunType = search.get("type") === "research" ? "research" : "import";
      return { title: "Run", element: <RunDetail id={id} type={type} />, protected: true };
    }
  }
  return {
    title: "Page not found",
    element: (
      <div className="shell page stack" style={{ alignItems: "flex-start" }}>
        <h1>Page not <em>found</em></h1>
        <Link className="btn" to="/home">Go to Home</Link>
      </div>
    ),
  };
}

function decodeSegment(value: string) {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

class Boundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="shell page stack" role="alert" style={{ alignItems: "flex-start" }}>
        <h1>Something went <em>wrong</em></h1>
        <p className="muted">This view could not be displayed. Nothing has been assumed about your data.</p>
        <button type="button" className="btn" onClick={() => window.location.reload()}>Reload</button>
      </div>
    );
  }
}

function Shell() {
  const { location } = useRouter();
  const { status, session, scope, refresh } = useSession();
  const route = match(location.pathname, location.search);
  const main = useRef<HTMLElement>(null);
  const previous = useRef(location.pathname);

  useEffect(() => {
    document.title = `${route.title} · Aegis`;
  }, [route.title]);
  useEffect(() => {
    if (previous.current === location.pathname) return;
    previous.current = location.pathname;
    main.current?.focus({ preventScroll: true });
  }, [location.pathname]);

  let content = route.element;
  if (route.protected && !session) {
    content =
      status === "discovering" ? (
        <div className="shell page"><Skeleton rows={5} label="Checking your session" /></div>
      ) : status === "unavailable" ? (
        <div className="shell page auth-wrap stack">
          <h1>Service <em>unavailable</em></h1>
          <p className="muted">Your session could not be checked, so nothing private is shown.</p>
          <div><button type="button" className="btn btn-primary" onClick={() => void refresh()}>Try again</button></div>
          <HarnessLink />
        </div>
      ) : (
        <SignInGate />
      );
  }

  return (
    <>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); main.current?.focus(); }}>Skip to content</a>
      <Header />
      <main id="main" ref={main} tabIndex={-1}>
        <Boundary key={location.pathname}>
          <Suspense fallback={<div className="shell page"><Skeleton rows={5} /></div>}>
            {/* Private views are rebuilt whenever scope changes. */}
            <div key={route.protected ? `${scope}:${location.pathname}` : location.pathname}>{content}</div>
          </Suspense>
        </Boundary>
      </main>
    </>
  );
}

export function AegisApp({ api, routerMode }: { api: ServiceAdapter; routerMode?: "hash" | "history" }) {
  return (
    <PreferencesProvider>
      <RouterProvider mode={routerMode}>
        <SessionProvider api={api}>
          <Shell />
        </SessionProvider>
      </RouterProvider>
    </PreferencesProvider>
  );
}

// Production entry: the live adapter is the only one that can be constructed here.
const liveApi = createLiveAdapter(config.apiBaseUrl);

export default function App() {
  return <AegisApp api={liveApi} />;
}
