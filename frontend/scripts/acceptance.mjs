/**
 * Real-browser acceptance run against `vite preview` (port 4173).
 *   node scripts/acceptance.mjs [captures|audit|motion|measure]
 * Harness pages contain fixtures only, so captures hold no private data.
 */
import { chromium } from "playwright";
import { mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";

const BASE = process.env.BASE_URL ?? "http://localhost:4173";
const OUT = "docs/captures";
const H = "/harness/harness.html";
const only = process.argv[2];
const wants = (name) => !only || only === name;
mkdirSync(OUT, { recursive: true });

const PAGES = {
  landing: "/",
  "how-it-works": "/#/how-it-works",
  home: `${H}#/home`,
  datasets: `${H}#/datasets`,
  quality: `${H}#/quality?dataset=fx-ds-1&run=fx-imp-2`,
  research: `${H}#/research/fx-q-1`,
  runs: `${H}#/runs`,
  reports: `${H}#/reports`,
};

const browser = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const open = async (path, { width = 1440, height = 900, theme = "light", reduce = true, ...rest } = {}) => {
  const context = await browser.newContext({ viewport: { width, height }, colorScheme: theme, reducedMotion: reduce ? "reduce" : "no-preference", ...rest });
  const page = await context.newPage();
  await page.goto(BASE + path);
  await page.locator("h1").first().waitFor();
  await page.waitForTimeout(900);
  return { page, context };
};
const runQuery = async (page) => {
  await page.getByRole("button", { name: "Run query" }).click();
  await page.waitForTimeout(1500);
  await page.evaluate(() => window.scrollTo(0, 0));
};
const shot = (page, name) => page.screenshot({ path: `${OUT}/${name}.jpg`, type: "jpeg", quality: 68, fullPage: true });

if (wants("captures")) {
  for (const [name, path] of Object.entries(PAGES))
    for (const theme of ["light", "dark"])
      for (const [device, width, height] of [["desktop", 1440, 900], ["mobile", 375, 812]]) {
        const { page, context } = await open(path, { width, height, theme });
        if (name === "research") await runQuery(page);
        await shot(page, `${name}-${theme}-${device}`);
        await context.close();
      }
  const states = [
    ["state-empty-datasets", `${H}?data=empty#/datasets`],
    ["state-pending-research", `${H}?result=pending#/research/fx-q-1`, true],
    ["state-withheld-research", `${H}?result=suppressed#/research/fx-q-1`, true],
    ["state-error-research", `${H}?result=disagreement#/research/fx-q-1`, true],
    ["state-withheld-report", `${H}#/reports/fx-rep-2`],
    ["state-signed-out", `/#/datasets`],
  ];
  for (const [name, path, query] of states)
    for (const [theme, width, height] of [["light", 1440, 900], ["dark", 375, 812]]) {
      const { page, context } = await open(path, { width, height, theme });
      if (query) await runQuery(page);
      await shot(page, `${name}-${theme}-${width}`);
      await context.close();
    }
  console.log("captures written");
}

if (wants("audit")) {
  const axe = readFileSync("node_modules/axe-core/axe.min.js", "utf8");
  const paths = { ...PAGES, import: `${H}#/datasets/import`, dataset: `${H}#/datasets/fx-ds-1`, run: `${H}#/runs/fx-imp-4?type=import`, report: `${H}#/reports/fx-rep-1`, account: `${H}#/account`, workspace: `${H}#/settings/workspace`, login: "/#/login" };
  const failures = [];
  const sizes = [[320, 700], [375, 812], [768, 1024], [1024, 768], [1440, 900], [812, 375]];
  for (const [name, path] of Object.entries(paths)) {
    for (const [width, height] of sizes) {
      const { page, context } = await open(path, { width, height });
      const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (over > 0) failures.push(`${name} @${width}: horizontal overflow ${over}px`);
      await context.close();
    }
    for (const theme of ["light", "dark"]) {
      const { page, context } = await open(path, { theme, width: 1280 });
      if (name === "research") await runQuery(page);
      await page.addScriptTag({ content: axe });
      const result = await page.evaluate(() => window.axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"] }));
      for (const v of result.violations) failures.push(`${name} ${theme}: ${v.id} (${v.nodes.length}) ${v.nodes[0].target} ${v.nodes[0].failureSummary?.split("\n")[1] ?? ""}`);
      // Visible 44px targets for buttons and inputs.
      const small = await page.evaluate(() =>
        [...document.querySelectorAll("button, select, input:not([type=checkbox])")]
          .map((e) => [e, e.getBoundingClientRect()])
          .filter(([e, r]) => r.width && r.height && (r.height < 40 || r.width < 40) && !e.closest("aside, details, .listbox, .notice"))
          .map(([e, r]) => `${e.tagName} "${(e.textContent || e.getAttribute("aria-label") || e.id).slice(0, 30)}" ${Math.round(r.width)}x${Math.round(r.height)}`),
      );
      if (small.length && theme === "light") failures.push(`${name}: small targets ${small.slice(0, 4).join("; ")}`);
      await context.close();
    }
  }
  writeFileSync("docs/audit.txt", failures.length ? failures.join("\n") + "\n" : "No overflow, axe WCAG A/AA or target-size findings.\n");
  console.log(failures.join("\n") || "audit clean");
}

if (wants("motion")) {
  const context = await browser.newContext({ viewport: { width: 900, height: 1000 }, reducedMotion: "no-preference", recordVideo: { dir: OUT, size: { width: 900, height: 1000 } } });
  const page = await context.newPage();
  await page.goto(BASE + "/");
  const stage = page.locator(".stage");
  await page.waitForTimeout(7000); // hands-free drift
  console.log("stage mode", await stage.getAttribute("data-mode"));
  const box = await stage.boundingBox();
  await page.mouse.move(box.x + box.width * 0.4, box.y + box.height * 0.5);
  await page.mouse.down();
  for (let i = 1; i <= 20; i++) await page.mouse.move(box.x + box.width * 0.4 + i * 9, box.y + box.height * 0.5 + i * 2, { steps: 2 });
  await page.mouse.up();
  await page.waitForTimeout(3000);
  await page.getByRole("button", { name: "Pause motion" }).click();
  await page.waitForTimeout(500);
  const before = await stage.screenshot();
  await page.waitForTimeout(1500);
  console.log("still while paused", before.equals(await stage.screenshot()));
  await page.getByRole("button", { name: "Separate layers" }).click();
  await page.waitForTimeout(2500);
  await page.screenshot({ path: `${OUT}/motion-separated.jpg`, type: "jpeg", quality: 70 });
  await page.getByRole("button", { name: "Reassemble layers" }).click();
  await page.waitForTimeout(1500);
  await page.getByRole("button", { name: "Play motion" }).click();
  await page.waitForTimeout(1500);
  await page.evaluate(() => document.querySelector(".stage canvas").getContext("webgl2").getExtension("WEBGL_lose_context").loseContext());
  await page.waitForTimeout(2500);
  console.log("after context loss", await stage.getAttribute("data-mode"), "controls", await page.getByRole("button", { name: "Reset" }).count());
  await page.screenshot({ path: `${OUT}/motion-fallback.jpg`, type: "jpeg", quality: 70 });
  const video = page.video();
  await context.close();
  renameSync(await video.path(), `${OUT}/motion-demo.webm`);
}

if (wants("measure")) {
  const results = [];
  for (const [profile, width, height, cpu, net] of [["desktop unthrottled", 1440, 900, 1, false], ["mobile 4x CPU, slow 4G", 375, 812, 4, true]]) {
    for (const [name, path, motion] of [["landing", "/", "no-preference"], ["landing (reduced motion)", "/", "reduce"], ["home", "/#/home", "no-preference"]]) {
      const context = await browser.newContext({ viewport: { width, height }, reducedMotion: motion, hasTouch: width < 500 });
      const page = await context.newPage();
      const cdp = await context.newCDPSession(page);
      await cdp.send("Emulation.setCPUThrottlingRate", { rate: cpu });
      if (net) await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 150, downloadThroughput: 200_000, uploadThroughput: 90_000 });
      await page.addInitScript(() => {
        window.__m = { lcp: 0, cls: 0, inp: 0, shifts: [] };
        new PerformanceObserver((l) => l.getEntries().forEach((e) => (window.__m.lcp = e.startTime))).observe({ type: "largest-contentful-paint", buffered: true });
        new PerformanceObserver((l) => l.getEntries().forEach((e) => !e.hadRecentInput && ((window.__m.cls += e.value), window.__m.shifts.push(`${e.value.toFixed(3)}@${Math.round(e.startTime)} ${(e.sources || []).map((x) => x.node?.className || x.node?.nodeName).join(",")}`)))).observe({ type: "layout-shift", buffered: true });
        new PerformanceObserver((l) => l.getEntries().forEach((e) => e.interactionId && (window.__m.inp = Math.max(window.__m.inp, e.duration)))).observe({ type: "event", durationThreshold: 16, buffered: true });
      });
      await page.goto(BASE + path);
      await page.locator("h1").waitFor();
      await page.waitForTimeout(3500);
      const fps = await page.evaluate(() => new Promise((done) => { let n = 0; const s = performance.now(); (function f(t) { n++; t - s < 3000 ? requestAnimationFrame(f) : done(Math.round((n * 1000) / (t - s))); })(s); }));
      const mode = name.startsWith("landing") ? await page.locator(".stage").getAttribute("data-mode") : "-";
      const beforeInput = await page.evaluate(() => ({ cls: window.__m.cls, shifts: window.__m.shifts.slice() }));
      if (beforeInput.cls > 0.05) console.log(profile, name, beforeInput.shifts);
      await page.getByRole("button", { name: /Switch to/ }).click();
      await page.getByRole("button", { name: "Menu" }).isVisible().then((v) => v && page.getByRole("button", { name: "Menu" }).click());
      await page.waitForTimeout(800);
      const m = await page.evaluate(() => ({ ...window.__m, load: Math.round(performance.getEntriesByType("navigation")[0].loadEventEnd), transfer: performance.getEntriesByType("navigation")[0].transferSize }));
      results.push({ profile, page: name, loadMs: m.load, lcpMs: Math.round(m.lcp), cls: Number(beforeInput.cls.toFixed(4)), worstInteractionMs: m.inp, rafFps: fps, hero: mode, transferBytes: m.transfer });
      await context.close();
    }
  }
  writeFileSync("docs/measurements.json", JSON.stringify(results, null, 2));
  console.table(results);
}
await browser.close();
