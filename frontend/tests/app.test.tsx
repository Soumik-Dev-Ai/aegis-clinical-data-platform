import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import axe from "axe-core";
import { AegisApp } from "../src/App";
import { Combobox } from "../src/components/Combobox";
import { createFixtureAdapter, DEFAULT_SCENARIO, type Scenario } from "../src/harness/fixtureAdapter";
import { ApiError } from "../src/service/errors";
import { createLiveAdapter } from "../src/service/live";
import type { ExecutionRequest, ExecutionResponse, ServiceAdapter } from "../src/service/types";

function start(path: string, scenario: Partial<Scenario> = {}, override: Partial<ServiceAdapter> = {}) {
  window.history.replaceState(null, "", path);
  const api = { ...createFixtureAdapter({ ...DEFAULT_SCENARIO, latency: 0, ...scenario }), ...override };
  render(<AegisApp api={api} routerMode="history" />);
  return { api, user: userEvent.setup() };
}

const approved = (request: ExecutionRequest, executionId: string, count: string): ExecutionResponse => ({
  outcome: "approved", executionId, snapshotId: request.snapshotId, definition: request.criteria, computedAt: "2030-01-01T00:00:00Z", count, permittedActions: ["export"],
});
const heading = (name: RegExp) => screen.findByRole("heading", { level: 1, name });
const primary = () => within(screen.getByRole("navigation", { name: "Primary" }));

describe("navigation and session", () => {
  it("opens Home from Get started and keeps How it works separate", async () => {
    const { user } = start("/", { signedIn: false });
    await screen.findByRole("heading", { level: 1 });
    expect(screen.getByRole("link", { name: /Get started/ }).getAttribute("href")).toBe("/home");
    await user.click(screen.getByRole("link", { name: /Get started/ }));
    await heading(/research workspace/i);
    await user.click(primary().getByRole("link", { name: "How it works" }));
    await heading(/Every count/i);
    expect(window.location.pathname).toBe("/how-it-works");
    for (const id of ["import", "inspect", "validate", "protect", "research", "verify", "report"]) expect(document.getElementById(id)).toBeTruthy();
  });

  it("shows the six application links in order and every one resolves", async () => {
    const { user } = start("/home");
    await screen.findByRole("button", { name: /Account menu/ });
    expect(primary().getAllByRole("link").map((a) => a.textContent)).toEqual(["Home", "Datasets", "Quality", "Research", "Runs", "Reports"]);
    const titles = [["Datasets", /Synthetic sources/], ["Quality", /What was accepted/], ["Research", /Define a cohort/], ["Runs", /Processing history/], ["Reports", /Released findings/], ["Home", /research workspace/]] as const;
    for (const [link, title] of titles) {
      await user.click(primary().getByRole("link", { name: link }));
      await heading(title);
      expect(primary().getByRole("link", { name: link }).getAttribute("aria-current")).toBe("page");
    }
  });

  it("gates protected routes neutrally and returns there after sign in", async () => {
    const { user } = start("/datasets/fx-ds-1", { signedIn: false });
    await heading(/Sign in to continue/);
    expect(document.body.textContent).not.toContain("Fixture cohort");
    await user.click(within(screen.getByRole("main")).getByRole("link", { name: "Log in" }));
    await user.type(await screen.findByLabelText("Email"), "a@b.test");
    await user.type(screen.getByLabelText("Password"), "password");
    await user.click(within(screen.getByRole("main")).getByRole("button", { name: "Log in" }));
    await heading(/Fixture cohort A/);
    expect(window.location.pathname).toBe("/datasets/fx-ds-1");
  });

  it("closes the account popover with Escape or outside press and returns focus", async () => {
    const { user } = start("/home");
    const trigger = await screen.findByRole("button", { name: /Account menu/ });
    await user.click(trigger);
    const menu = screen.getByRole("group", { name: "Account" });
    for (const text of ["researcher@fixture.invalid", "Owner", "Fixture workspace", "Fixture team", "Sign out"]) expect(menu.textContent).toContain(text);
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("group", { name: "Account" })).toBeNull();
    expect(document.activeElement).toBe(trigger);
    await user.click(trigger);
    await user.click(document.body);
    expect(screen.queryByRole("group", { name: "Account" })).toBeNull();
  });

  it("offers a compact menu with the same links", async () => {
    const { user } = start("/research");
    await screen.findByRole("button", { name: /Account menu/ });
    await user.click(screen.getByRole("button", { name: "Menu" }));
    const panel = screen.getByRole("navigation", { name: "Primary, compact" });
    expect(panel.textContent).toContain("Guide to this page");
    await user.keyboard("{Escape}");
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Menu" }));
  });

  it("changes theme without losing route or form values, and persists the choice", async () => {
    const { user } = start("/datasets/import");
    const name = await screen.findByLabelText("Dataset name");
    await user.type(name, "Kept value");
    await user.click(screen.getByRole("button", { name: /Switch to dark theme/ }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(localStorage.getItem("aegis.theme")).toBe("dark");
    expect((screen.getByLabelText("Dataset name") as HTMLInputElement).value).toBe("Kept value");
    expect(window.location.pathname).toBe("/datasets/import");
  });

  it("shows only unavailability when the live service is missing", async () => {
    const live = createLiveAdapter("/api/v1", (async () => new Response("nope", { status: 404 })) as never);
    window.history.replaceState(null, "", "/reports");
    render(<AegisApp api={live} routerMode="history" />);
    await heading(/Service unavailable/);
    expect(document.body.textContent).not.toMatch(/fixture cohort/i);
  });

  it("drops private views on workspace switch and history restoration", async () => {
    let allowed = true;
    const base = createFixtureAdapter({ ...DEFAULT_SCENARIO, latency: 0 });
    const { user } = start("/datasets", {}, { listDatasets: (q, s) => (allowed ? base.listDatasets(q, s) : new Promise(() => {})) });
    await screen.findByRole("link", { name: "Fixture cohort A" });
    allowed = false;
    act(() => { window.dispatchEvent(Object.assign(new Event("pageshow"), { persisted: true })); });
    expect(screen.queryByText("Fixture cohort A")).toBeNull();
    allowed = true;
    await user.click(await screen.findByRole("button", { name: /Account menu/ }));
    allowed = false;
    await user.click(screen.getByRole("button", { name: /Second fixture workspace/ }));
    expect(screen.queryByText("Fixture cohort A")).toBeNull();
  });
});

describe("combobox", () => {
  const items = [{ code: "1", label: "Asthma", system: "S" }, { code: "2", label: "Diabetes", system: "S" }];

  it("filters, navigates by keyboard, keeps the selection on Escape and clears", async () => {
    const onChange = vi.fn();
    render(<Combobox id="c" label="Diagnosis" value={items[0]} load={async () => items} onChange={onChange} debounceMs={0} />);
    const user = userEvent.setup();
    const input = screen.getByRole("combobox") as HTMLInputElement;
    await user.click(screen.getByRole("button", { name: "Browse diagnosis options" }));
    expect((await screen.findAllByRole("option")).length).toBe(2);
    await user.clear(input);
    await user.type(input, "dia");
    await waitFor(() => expect(screen.getAllByRole("option")).toHaveLength(1));
    expect(document.querySelector("mark")?.textContent).toBe("Dia");
    await user.keyboard("{Escape}");
    expect(input.value).toBe("Asthma");
    expect(onChange).not.toHaveBeenCalled();
    await user.keyboard("{ArrowDown}");
    await screen.findAllByRole("option");
    await user.keyboard("{ArrowDown}{Enter}");
    expect(onChange).toHaveBeenLastCalledWith(items[1]);
    await user.click(screen.getByRole("button", { name: "Clear diagnosis" }));
    expect(onChange).toHaveBeenLastCalledWith(null);
  });

  it("ignores late replies, reports no matches and retries after failure", async () => {
    const replies: { resolve: (v: typeof items) => void; reject: (e: unknown) => void }[] = [];
    const load = vi.fn(() => new Promise<typeof items>((resolve, reject) => replies.push({ resolve, reject })));
    render(<Combobox id="c" label="Lab" value={null} load={load} onChange={() => {}} debounceMs={0} />);
    const user = userEvent.setup();
    const input = screen.getByRole("combobox");
    await user.type(input, "a");
    await waitFor(() => expect(replies.length).toBeGreaterThanOrEqual(1));
    const older = replies.at(-1)!;
    const before = replies.length;
    await user.type(input, "s");
    await waitFor(() => expect(replies.length).toBeGreaterThan(before));
    await act(async () => replies.at(-1)!.resolve([items[0]]));
    await act(async () => older.resolve([{ code: "9", label: "as late reply", system: "S" }]));
    expect(screen.getAllByRole("option").map((o) => o.textContent)).toEqual([expect.stringContaining("Asthma")]);
    await user.type(input, "zzz");
    await act(async () => {});
    await waitFor(() => expect(replies.length).toBeGreaterThan(before + 1));
    await act(async () => replies.at(-1)!.reject(new Error("x")));
    const count = replies.length;
    await user.click(screen.getByRole("button", { name: "Retry" }));
    await waitFor(() => expect(replies.length).toBeGreaterThan(count));
    await act(async () => replies.at(-1)!.resolve([]));
    expect(screen.getAllByText("No matching options.").length).toBeGreaterThan(0);
  });
});

async function openQuestion(override: Partial<ServiceAdapter> = {}, scenario: Partial<Scenario> = {}) {
  const context = start("/research/fx-q-1", scenario, override);
  await screen.findByRole("button", { name: "Run query" });
  return context;
}
const run = () => fireEvent.click(screen.getByRole("button", { name: "Run query" }));
const threshold = (value: string) => fireEvent.change(screen.getByLabelText(/Threshold/), { target: { value } });
const exportButton = () => screen.getByRole("button", { name: "Export result" }) as HTMLButtonElement;

describe("research freshness", () => {
  const orders = [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]];
  it.each(orders)("Q → V → Q replies in order %i %i %i show only the latest Q", async (...order) => {
    const pending: { request: ExecutionRequest; resolve: (r: ExecutionResponse) => void }[] = [];
    // This transport deliberately ignores abort, so only sequencing protects the screen.
    await openQuestion({ execute: (request) => new Promise((resolve) => pending.push({ request, resolve })) });
    for (const value of ["5.7", "6.5", "5.7"]) {
      const before = pending.length;
      threshold(value);
      run();
      await waitFor(() => expect(pending.length).toBe(before + 1));
    }
    const counts = ["111", "222", "333"];
    for (const i of order) await act(async () => pending[i].resolve(approved(pending[i].request, `e${i}`, counts[i])));
    expect(screen.getByTestId("count").textContent).toBe("333");
    expect(document.body.textContent).not.toMatch(/111|222/);
  });

  it("marks edited results out of date and disables export", async () => {
    await openQuestion();
    run();
    await screen.findByTestId("count");
    expect(exportButton().disabled).toBe(false);
    expect(screen.getByText(/Verification attested/)).toBeTruthy();
    threshold("6.0");
    expect(screen.getByText(/Out of date/)).toBeTruthy();
    expect(exportButton().disabled).toBe(true);
  });

  it("never runs while editing", async () => {
    const execute = vi.fn();
    await openQuestion({ execute });
    for (const v of ["1", "2", "3"]) threshold(v);
    expect(execute).not.toHaveBeenCalled();
  });

  it("removes every earlier number when the next result is withheld", async () => {
    const scenario = { ...DEFAULT_SCENARIO, latency: 0 };
    const base = createFixtureAdapter(scenario);
    await openQuestion({ execute: base.execute });
    run();
    await screen.findByTestId("count");
    scenario.result = "suppressed";
    run();
    await screen.findByText("Result withheld under the applicable privacy policy.");
    const exposed = [document.body.innerHTML, document.title, window.location.href].join(" ");
    expect(exposed).not.toMatch(/\b(128|940|410|263)\b/);
    expect(screen.queryByTestId("count")).toBeNull();
    expect(document.querySelector(".bar-fill")).toBeNull();
    expect(exportButton().disabled).toBe(true);
  });

  it("shows no verification badge for another execution and derives no missing total", async () => {
    await openQuestion({ execute: async (r) => ({ ...approved(r, "e1", "77"), verification: { executionId: "other", scope: "x", status: "attested" } }) as ExecutionResponse });
    run();
    await screen.findByTestId("count");
    expect(screen.queryByText(/Verification attested/)).toBeNull();
    expect(screen.queryByText(/Denominator/)).toBeNull();
    expect(screen.queryByText("Attrition")).toBeNull();
  });

  it.each([
    ["unavailable", "Evidence unavailable"],
    ["disagreement", "Results blocked"],
    ["denied", "Not available"],
    ["busy", "Too many requests"],
  ] as const)("explains %s without inventing a result", async (result, title) => {
    await openQuestion({}, { result });
    run();
    await screen.findByText(title);
    expect(screen.queryByTestId("count")).toBeNull();
  });

  it("polls a delayed execution and stops when it completes", async () => {
    let request!: ExecutionRequest;
    const getExecution = vi.fn(async () => approved(request, "slow-1", "64"));
    await openQuestion({ execute: async (r) => ((request = r), { outcome: "pending", executionId: "slow-1", status: "queued", retryAfterSeconds: 0.05 }), getExecution });
    run();
    await screen.findByText("slow-1");
    await screen.findByText("64");
    expect(getExecution).toHaveBeenCalledTimes(1);
  });

  it("clears private content when a concept search reports an ended session", async () => {
    const { user } = await openQuestion({ searchConcepts: async () => { throw new ApiError(401); } });
    await user.click(screen.getByRole("button", { name: "Browse lab test options" }));
    await heading(/Sign in to continue/);
    expect(document.body.textContent).not.toContain("Fixture question");
  });

  it("keeps the draft through reauthentication", async () => {
    const { user } = await openQuestion({ execute: async () => { throw new ApiError(401); } });
    threshold("9.9");
    run();
    await heading(/Sign in to continue/);
    await user.click(within(screen.getByRole("main")).getByRole("link", { name: "Log in" }));
    await user.type(await screen.findByLabelText("Email"), "a@b.test");
    await user.type(screen.getByLabelText("Password"), "password");
    await user.click(within(screen.getByRole("main")).getByRole("button", { name: "Log in" }));
    expect(((await screen.findByLabelText(/Threshold/)) as HTMLInputElement).value).toBe("9.9");
  });
});

describe("downloads, graphics and automated accessibility", () => {
  it("clears the report when a download is denied", async () => {
    const { user } = start("/reports/fx-rep-1", { denyDownload: true });
    await user.click(await screen.findByRole("button", { name: "Download CSV" }));
    await screen.findByText("Not available");
    expect(document.body.textContent).not.toContain("128");
    expect(screen.queryByRole("button", { name: /Download/ })).toBeNull();
    expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy();
  });

  it("offers no file for a withheld report", async () => {
    start("/reports/fx-rep-2");
    await screen.findByText(/No file is produced/);
    expect(screen.queryByRole("button", { name: /Download/ })).toBeNull();
  });

  it("falls back to the still image and removes controls without WebGL", async () => {
    start("/", { signedIn: false });
    await screen.findByRole("img", { name: /glass sculpture/ });
    expect(screen.queryByRole("button", { name: /Pause motion|Play motion|Reset/ })).toBeNull();
    expect(screen.queryByText("Drag to rotate")).toBeNull();
  });

  it.each(["/", "/how-it-works", "/home", "/datasets", "/datasets/import", "/datasets/fx-ds-1", "/quality?dataset=fx-ds-1&run=fx-imp-2", "/research/fx-q-1", "/runs", "/runs/fx-imp-4?type=import", "/reports", "/reports/fx-rep-1", "/account", "/settings/workspace", "/login", "/signup", "/verify", "/recover"])(
    "has no axe violations (structure) on %s",
    async (path) => {
      start(path, { signedIn: !/^\/(login|signup|verify|recover)/.test(path) });
      await screen.findAllByRole("heading", { level: 1 });
      await waitFor(() => expect(document.querySelector("[aria-busy=true]")).toBeNull());
      await act(async () => new Promise((r) => setTimeout(r, 30)));
      const result = await axe.run(document.body, { rules: { "color-contrast": { enabled: false }, region: { enabled: false } } });
      expect(result.violations.map((v) => `${v.id}: ${v.nodes[0].html}`)).toEqual([]);
    },
  );
});

describe("stage 1 server-enforced capabilities", () => {
  it("hides research run and report export actions when capabilities omit them", async () => {
    start("/research/fx-q-1", { role: "viewer" });
    expect(await screen.findByText(/Your role does not include running queries/i)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Run query" })).toBeNull();
  });

  it("hides report download actions without report.export capability", async () => {
    start("/reports/fx-rep-1", { role: "viewer" });
    await heading(/Fixture report: threshold question/i);
    expect(screen.queryByRole("button", { name: /Download/i })).toBeNull();
  });

  it("createLiveAdapter adopts server-computed capabilities verbatim without client role escalation", async () => {
    const { createLiveAdapter } = await import("../src/service/live");
    const mockFetch: typeof fetch = async (input) => {
      const url = String(input);
      if (url.endsWith("/session")) {
        return new Response(JSON.stringify({
          user: { id: "u1", email: "org@example.test", mfa: true },
          csrfToken: "csrf-1",
        }), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      if (url.endsWith("/workspaces")) {
        return new Response(JSON.stringify({
          items: [{
            workspace_id: "ws-org",
            workspace__name: "Org Workspace",
            role: "Owner",
            capabilities: ["dataset.import", "workspace.view_settings"],
          }],
        }), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      return new Response("{}", { status: 404 });
    };
    const api = createLiveAdapter("/api/v1", mockFetch);
    const session = await api.getSession();
    expect(session?.role).toBe("Owner");
    expect(session?.capabilities).toEqual(["dataset.import", "workspace.view_settings"]);
    expect(session?.capabilities).not.toContain("research.execute");
    expect(session?.capabilities).not.toContain("report.export");
  });

  it("renders plain-language quality summary and Ask Aegis assistant drawer", async () => {
    const user = userEvent.setup();
    start("/quality?dataset=fx-ds-1&run=fx-imp-2");
    await screen.findByText(/Plain-language quality summary/i);
    await screen.findByText(/1,840 records accepted/i);
    await user.click(screen.getByRole("button", { name: /Ask Aegis/i }));
    await screen.findByRole("dialog");
    await user.click(screen.getByRole("button", { name: /Why is a count censored for privacy/i }));
    await screen.findByText(/individual patient rows are withheld/i);
  });
});
