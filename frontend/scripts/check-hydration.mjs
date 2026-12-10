#!/usr/bin/env node
/**
 * Hydration regression test.
 *
 * Renders the client components on the "server" (react-dom/server), mounts the
 * result into jsdom and hydrates it with the same props. React reports any text
 * mismatch through console.error — the exact failure mode behind
 * "Text content does not match server-rendered HTML".
 *
 * Run: npm run test:hydration
 */
import { createRequire } from "node:module";
import { mkdirSync, writeFileSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { build } from "esbuild";
import { JSDOM } from "jsdom";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "..");
const require = createRequire(import.meta.url);

const fixturePath = join(root, "tests/fixtures/dashboard.json");
const fixturesRaw = readFileSync(fixturePath, "utf8");
const fixtures = JSON.parse(fixturesRaw);

const problems = [];

// Guard the data contract first: browsers only standardise 3 fractional digits.
const imprecise = fixturesRaw.match(/T\d\d:\d\d:\d\d\.\d{4,}/g);
if (imprecise) {
  problems.push(
    `fixture contains microsecond timestamps (first: ${imprecise[0]}) — API must emit ISO-ms`,
  );
}

const harnessSource = `
import * as React from "react";
import { LiveTicker } from "../src/components/LiveTicker";
import { VitalStatsGrid } from "../src/components/VitalStatsGrid";
import { StateExplorer } from "../src/components/StateExplorer";
import { SignalsFeed } from "../src/components/SignalsFeed";

export function Harness({ data }: { data: any }) {
  return (
    <div>
      <LiveTicker live={data.live} />
      <VitalStatsGrid live={data.live} />
      <StateExplorer states={data.states.states} nationalPopulation={data.states.national_population} />
      <SignalsFeed items={data.news.items} dataMode={data.news.data_mode} total={data.news.total} />
    </div>
  );
}
`;

const cacheDir = join(root, "node_modules/.cache/naijacensor");
mkdirSync(cacheDir, { recursive: true });
const outfile = join(cacheDir, "hydration-harness.cjs");

await build({
  stdin: { contents: harnessSource, loader: "tsx", resolveDir: here, sourcefile: "harness.tsx" },
  bundle: true,
  format: "cjs",
  platform: "node",
  jsx: "automatic",
  outfile,
  logLevel: "warning",
  define: { "process.env.NODE_ENV": '"development"' },
  alias: { "@": join(root, "src") },
  external: ["react", "react-dom", "react-dom/client", "react-dom/server", "jsdom"],
});

const React = require("react");
const { renderToString } = require("react-dom/server");
const { hydrateRoot } = require("react-dom/client");
const { Harness } = require(outfile);

const element = React.createElement(Harness, { data: fixtures });
const ssrHtml = renderToString(element);

const dom = new JSDOM(`<!doctype html><html><body><div id="root">${ssrHtml}</div></body></html>`, {
  pretendToBeVisual: true,
  url: "http://localhost:3000/",
});

globalThis.window = dom.window;
globalThis.document = dom.window.document;
try {
  // Node 22 exposes a read-only `navigator`; redefine rather than assign.
  Object.defineProperty(globalThis, "navigator", {
    value: dom.window.navigator,
    configurable: true,
    writable: true,
  });
} catch {
  /* components do not depend on navigator */
}

const captured = [];
const originalError = console.error;
console.error = (...args) =>
  captured.push(args.map((value) => (value instanceof Error ? value.message : String(value))).join(" "));

const container = document.getElementById("root");
const rootHandle = hydrateRoot(container, element);

await new Promise((resolve) => setTimeout(resolve, 800));

console.error = originalError;

const tickerText = container.querySelector(".ticker-number")?.textContent ?? "";
const renderedText = container.textContent ?? "";
rootHandle.unmount();

const hydrationErrors = captured.filter((message) =>
  /hydrat|did not match|mismatch/i.test(message),
);

if (hydrationErrors.length > 0) {
  problems.push(...hydrationErrors.slice(0, 3).map((message) => message.slice(0, 600)));
}

if (/NaN/.test(renderedText)) problems.push("rendered text contains NaN");
if (!/\d{1,3}(,\d{3})+/.test(tickerText)) {
  problems.push(`ticker did not render a grouped population number (got: ${tickerText.slice(0, 80)})`);
}

if (problems.length > 0) {
  console.error("\n✗ hydration check failed:\n");
  for (const problem of problems) console.error(`  · ${problem}\n`);
  process.exit(1);
}

console.log("✓ hydration clean — SSR and client render agree");
console.log(`  ticker: ${tickerText.slice(0, 70)}`);
console.log(`  components: LiveTicker, VitalStatsGrid, StateExplorer, SignalsFeed`);
