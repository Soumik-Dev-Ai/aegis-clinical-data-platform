/**
 * Proof that production cannot fall back to simulated data. Run after `npm run build`.
 * @vitest-environment node
 */
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const files = (dir: string): string[] => readdirSync(dir).flatMap((name) => (statSync(join(dir, name)).isDirectory() ? files(join(dir, name)) : [join(dir, name)]));

describe("production isolation", () => {
  it("no production source imports the harness", () => {
    for (const file of files("src").filter((f) => !f.startsWith(join("src", "harness"))))
      expect(readFileSync(file, "utf8"), file).not.toMatch(/from ["'][^"']*harness|import\(["'][^"']*harness/);
  });

  it("dist/index.html contains no fixture code or fixture data", () => {
    expect(existsSync("dist/index.html"), "run npm run build first").toBe(true);
    const bundle = readFileSync("dist/index.html", "utf8");
    for (const marker of ["AEGIS_FIXTURE_SENTINEL", "Fixture cohort", "fixture.invalid", "createFixtureAdapter"]) expect(bundle).not.toContain(marker);
  });
});
