import { describe, expect, it, vi } from "vitest";
import { Vector3, Euler, PerspectiveCamera } from "three";
import { safeReturn } from "../src/router";
import { rank } from "../src/components/rank";
import { pollDelayMs } from "../src/service/polling";
import { createLiveAdapter, sanitizeExecution } from "../src/service/live";
import { ApiError, describeError } from "../src/service/errors";
import { assignRoles, transferFiles } from "../src/service/upload";
import { asteriskOutline, BEVEL, GAP_SEPARATED, LAYERS, PLATE_DEPTH } from "../src/components/hero/geometry";
import { BASE_POSE, DRIFT, fitDistance, FOV, initialState, nudge, reset, seeded, step, TILT } from "../src/components/hero/motion";
import { createFixtureAdapter, DEFAULT_SCENARIO } from "../src/harness/fixtureAdapter";

describe("return destinations", () => {
  it("allows known internal routes only", () => {
    expect(safeReturn("/research/abc-1")).toBe("/research/abc-1");
    expect(safeReturn("/runs/r1?type=research")).toBe("/runs/r1?type=research");
    for (const bad of ["//evil.test", "https://evil.test", "/\\evil.test", "javascript:alert(1)", "/unknown", "/home?next=https://x", "/datasets/..", null])
      expect(safeReturn(bad)).toBe("/home");
  });
});

describe("vocabulary ranking", () => {
  const items = [
    { code: "1", label: "Diabetes insipidus" },
    { code: "2", label: "Type 2 diabetes", aliases: ["T2DM"] },
    { code: "diabetes", label: "Zeta" },
    { code: "4", label: "Asthma" },
  ];
  it("orders exact, prefix, alias, similar", () => {
    expect(rank(items, "diabetes").map((i) => i.code)).toEqual(["diabetes", "1", "2"]);
    expect(rank(items, "t2d").map((i) => i.code)).toEqual(["2"]);
    expect(rank(items, "astma").map((i) => i.code)).toEqual(["4"]);
    expect(rank(items, "zzzz")).toEqual([]);
  });
});

describe("polling", () => {
  it("honours Retry-After, else backs off from 2 s to 15 s", () => {
    expect(pollDelayMs(0, 7)).toBe(7000);
    expect(pollDelayMs(0)).toBe(2000);
    expect(pollDelayMs(1)).toBeGreaterThan(2000);
    expect(pollDelayMs(20)).toBe(15000);
  });
});

const json = (body: unknown, status = 200, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", ...headers } });

describe("live adapter", () => {
  it("strips every number from suppressed and pending replies", () => {
    const leaked = { executionId: "e", outcome: "suppressed", definition: {}, snapshotId: "s", count: "3", denominator: "9", attrition: [1] };
    expect(Object.keys(sanitizeExecution(200, leaked)).sort()).toEqual(["definition", "executionId", "outcome", "snapshotId"]);
    expect(sanitizeExecution(202, leaked)).not.toHaveProperty("count");
    expect(() => sanitizeExecution(200, { executionId: "e", outcome: "mystery", count: "4" })).toThrow(ApiError);
  });

  const workspace={items:[{workspace_id:"w1",workspace__name:"Study",role:"owner"}]};
  const session={csrf_token:"csrf-1",user:{id:"u1",mfa:true}};
  it("sends CSRF on writes, keeps tickets out of URLs and persists nothing", async () => {
    const calls: [string, RequestInit][] = [];
    const fetcher = vi.fn(async (url: string, init: RequestInit) => {
      calls.push([url, init]);
      return url.endsWith("/session") ? json(session) : url.endsWith("/workspaces")?json(workspace):json({});
    });
    const api = createLiveAdapter("/api/v1", fetcher as never);
    await api.getSession();
    await api.redeemTicket("secret-ticket").catch(() => {});
    const [url, init] = calls[2];
    expect(url).toBe("/api/v1/workspaces/w1/downloads");
    expect((init.headers as Record<string, string>)["X-CSRFToken"]).toBe("csrf-1");
    expect(init.body).toContain("secret-ticket");
    expect(localStorage.length + sessionStorage.length).toBe(0);
  });

  it("treats a static host answering HTML as unavailable, never as data", async () => {
    const api = createLiveAdapter("/api/v1", (async () => new Response("<html>", { headers: { "Content-Type": "text/html" } })) as never);
    await expect(api.getSession()).rejects.toMatchObject({ status: 503 });
    await expect(api.listReports({})).rejects.toMatchObject({ status: 401 });
  });

  it("maps 401 to signed out, reads Retry-After and describes failures without server text", async () => {
    const api = createLiveAdapter("/x", (async () => json({ message: "stack trace" }, 401)) as never);
    await expect(api.getSession()).resolves.toBeNull();
    const busy = createLiveAdapter("/x", (async () => json({}, 429, { "Retry-After": "9" })) as never);
    const error = await busy.getSession().catch((e) => e);
    expect(describeError(error).detail).toContain("9 seconds");
  });

  it("fetches the result separately once status succeeds", async () => {
    const urls: string[] = [];
    const api = createLiveAdapter("/x", (async (url: string) => {
      if(url.endsWith("/session"))return json(session);
      if(url.endsWith("/workspaces"))return json(workspace);
      urls.push(url);
      return url.endsWith("/result")
        ? json({ execution_id:"e1", status:"approved", count:15, snapshot_id:"s" })
        : json({id:"e1",status:"completed",snapshot_id:"s",definition:{diagnosis:{code:"44054006"},exposure:{ingredient:"metformin"},age:{min_years:18},observation:{code:"4548-4",operator:">",unit:"%",value:"5.7",min_days:1,max_days:null}}});
    }) as never);
    await api.getSession();
    await expect(api.getExecution("e1")).resolves.toMatchObject({ outcome: "approved", count: "15" });
    expect(urls).toEqual(["/x/workspaces/w1/executions/e1", "/x/workspaces/w1/executions/e1/result"]);
  });
});

describe("uploads", () => {
  const limits = { maxFileBytes: 100, maxTotalBytes: 300, zipEnabled: false };
  const file = (name: string, size = 10) => new File(["x".repeat(size)], name);

  it("detects missing, duplicate, oversized and unsupported files", () => {
    const { problems } = assignRoles([file("patients.csv", 200), file("patients.csv"), file("notes.txt")], limits);
    const text = problems.join(" ");
    for (const part of ["more than once", "conditions.csv is missing", "notes.txt"]) expect(text).toContain(part);
    expect(assignRoles([file("data.zip")], limits).problems[0]).toContain("not enabled");
    const four = ["patients", "conditions", "medications", "observations"].map((n) => file(`${n}.csv`, 90));
    expect(assignRoles(four, limits).problems[0]).toContain("total limit");
  });

  it("resumes an interrupted transfer from service receipts only", async () => {
    const api = createFixtureAdapter({ ...DEFAULT_SCENARIO, latency: 0, upload: "interrupt" });
    const sent: string[] = [];
    const transfer = api.transferPart;
    api.transferPart = async (auth, body, signal) => {
      await transfer(auth, body, signal);
      sent.push(`${auth.headers.role}:${auth.headers.part}`);
    };
    const big = [{ role: "patients" as const, file: file("patients.csv", 600 * 1024) }];
    const { id } = await api.createUpload({} as never);
    const signal = new AbortController().signal;
    await expect(transferFiles(api, id, big, signal, () => {})).rejects.toMatchObject({ status: 503 });
    expect(sent).toEqual(["patients:1"]);
    const progress: number[] = [];
    await transferFiles(api, id, big, signal, (n) => progress.push(n));
    expect(sent).toEqual(["patients:1", "patients:2", "patients:3"]);
    expect(progress[0]).toBe(256 * 1024); // acknowledged bytes are not re-sent
    expect(progress.at(-1)).toBe(600 * 1024);
  });
});

describe("sculpture motion", () => {
  it("stays in frame for any pose, separated, at several aspect ratios", () => {
    const corners = asteriskOutline().flatMap(([x, y]) =>
      LAYERS.flatMap((_, i) => [-1, 1].map((side) => new Vector3(x, y, (i - 1.5) * GAP_SEPARATED + side * (PLATE_DEPTH / 2 + BEVEL)))),
    );
    const random = seeded(3);
    for (const aspect of [0.6, 1, 1.7]) {
      const camera = new PerspectiveCamera(FOV, aspect, 0.1, 100);
      camera.position.z = fitDistance(aspect);
      camera.updateMatrixWorld();
      for (let pose = 0; pose < 150; pose++) {
        const rotation = new Euler(random() * 6, random() * 6, random() * 6);
        const drift = new Vector3((random() < 0.5 ? -1 : 1) * DRIFT, (random() < 0.5 ? -1 : 1) * DRIFT, 0);
        for (const corner of corners) {
          const p = corner.clone().applyEuler(rotation).add(drift).project(camera);
          expect(Math.max(Math.abs(p.x), Math.abs(p.y))).toBeLessThan(1);
        }
      }
    }
  });

  it("drifts continuously within bounds, changes target every 3–7 s and survives frame gaps", () => {
    const random = seeded(11);
    const state = initialState();
    const spins = new Set<number>();
    let previous = { ...state };
    let since = 0;
    const intervals: number[] = [];
    for (let frame = 0; frame < 60 * 180; frame++) {
      const target = state.target;
      step(state, frame % 600 === 599 ? 30 : 1 / 60, random);
      since += 1 / 60;
      if (state.target !== target) {
        if (frame) intervals.push(since);
        since = 0;
        spins.add(Math.sign(state.target.spin));
      }
      expect(Math.abs(state.vx - previous.vx)).toBeLessThan(0.05);
      expect(Math.abs(state.ry - previous.ry)).toBeLessThan(0.03);
      expect(Math.abs(state.rx - BASE_POSE.x)).toBeLessThanOrEqual(TILT * 1.1);
      expect(Math.abs(state.dx)).toBeLessThanOrEqual(DRIFT);
      previous = { ...state };
    }
    expect(Math.min(...intervals)).toBeGreaterThanOrEqual(2.9);
    expect(Math.max(...intervals)).toBeLessThanOrEqual(7.1);
    expect(spins.size).toBe(2);
  });

  it("takes the short way home after several turns of dragging", () => {
    const state = initialState();
    state.ry += Math.PI * 6 + 0.3;
    const from = state.ry;
    const random = seeded(2);
    for (let i = 0; i < 300; i++) step(state, 1 / 60, random);
    expect(Math.abs(state.ry - from)).toBeLessThan(1);
  });

  it("blends from the released pose and resets to the composed pose", () => {
    const state = initialState();
    nudge(state, 0.8, 0.2, 1 / 60);
    const released = state.ry;
    step(state, 1 / 60, seeded(1));
    expect(Math.abs(state.ry - released)).toBeLessThan(0.05);
    reset(state);
    expect(state.ry).toBe(BASE_POSE.y);
  });
});
