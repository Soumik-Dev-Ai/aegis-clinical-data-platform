/** Test harness entry: a separate, clearly labelled build. */
import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import "../index.css";
import { AegisApp } from "../App";
import { createFixtureAdapter, DEFAULT_SCENARIO, type Scenario } from "./fixtureAdapter";

const KEY = "aegis.harness";

function load(): Scenario {
  const params = new URLSearchParams(window.location.search);
  let stored: Partial<Scenario> = {};
  try {
    stored = JSON.parse(sessionStorage.getItem(KEY) ?? "{}");
  } catch {
    /* ignore */
  }
  const scenario = { ...DEFAULT_SCENARIO, ...stored };
  if (params.has("signedout")) scenario.signedIn = false;
  if (params.get("data") === "empty") scenario.data = "empty";
  if (params.get("result")) scenario.result = params.get("result") as Scenario["result"];
  if (params.get("upload") === "interrupt") scenario.upload = "interrupt";
  return scenario;
}

const scenario = load();
const api = createFixtureAdapter(scenario);

function Panel() {
  const [, force] = useState(0);
  const set = <K extends keyof Scenario>(key: K, value: Scenario[K], reload: boolean) => {
    scenario[key] = value;
    try {
      sessionStorage.setItem(KEY, JSON.stringify(scenario));
    } catch {
      /* ignore */
    }
    if (reload) window.location.replace(window.location.pathname + window.location.hash), window.location.reload();
    else force((n) => n + 1);
  };
  const select = <K extends "result" | "role" | "data" | "upload">(key: K, label: string, values: Scenario[K][], reload: boolean) => (
    <label className="row" style={{ gap: ".35rem" }}>
      {label}
      <select className="input" style={{ width: "auto", minHeight: 36, padding: ".2rem .4rem", fontSize: ".85rem" }} value={scenario[key]} onChange={(e) => set(key, e.target.value as Scenario[K], reload)}>
        {values.map((v) => <option key={v}>{v}</option>)}
      </select>
    </label>
  );
  return (
    <aside aria-label="Test harness controls" style={{ borderTop: "3px dashed var(--field-line)", background: "var(--sunken)", fontSize: ".85rem" }}>
      <details className="shell" style={{ paddingBlock: ".5rem" }}>
        <summary style={{ cursor: "pointer", minHeight: 36, fontWeight: 700 }}>Scenario controls</summary>
        <div className="row" style={{ gap: "1rem", paddingBlock: ".5rem" }}>
          {select("result", "Query result", ["approved", "suppressed", "pending", "unavailable", "disagreement", "denied", "busy"], false)}
          {select("role", "Role", ["owner", "viewer"], true)}
          {select("data", "Data", ["populated", "empty"], true)}
          {select("upload", "Upload", ["normal", "interrupt"], true)}
          <label className="row" style={{ gap: ".35rem" }}>
            <input type="checkbox" checked={scenario.denyDownload} onChange={(e) => set("denyDownload", e.target.checked, false)} /> Deny downloads
          </label>
        </div>
      </details>
    </aside>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <div style={{ background: "var(--sunken)", borderBottom: "2px dashed var(--field-line)", textAlign: "center", fontSize: ".82rem", padding: ".3rem .75rem" }}>
      <strong>Interface test harness.</strong> Every name and number is an invented fixture. No live service.
    </div>
    <AegisApp api={api} routerMode="hash" />
    <Panel />
  </StrictMode>,
);
