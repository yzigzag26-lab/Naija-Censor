#!/usr/bin/env node
/**
 * Copies the backend calibration dataset (`backend/app/data/states.json`) into
 * `src/lib/states-list.ts`, the build-safe list of 37 divisions used for slugs,
 * navigation, sitemap entries and structured data.
 *
 *   node scripts/sync-states.mjs
 *
 * Run it whenever the backend dataset gains a state or a new vintage.
 */
import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const source = path.resolve(here, "..", "..", "backend", "app", "data", "states.json");
const target = path.resolve(here, "..", "src", "lib", "states-list.ts");

const dataset = JSON.parse(await readFile(source, "utf8"));
const vintage = String(dataset.generated_at ?? "").slice(0, 10);
const rows = dataset.states.map((state) => ({
  code: state.state_code,
  name: state.state_name,
  capital: state.capital,
  zone: state.geopolitical_zone,
  areaKm2: state.land_area_km2,
  census2006: state.census_2006_population,
  projection2022: state.projection_2022_population,
  growthPct: state.annual_growth_rate_pct,
  fertility: state.fertility_rate,
  medianAge: state.median_age,
}));

const body = rows
  .map(
    (row) =>
      `  { code: ${JSON.stringify(row.code)}, name: ${JSON.stringify(row.name)}, capital: ${JSON.stringify(
        row.capital,
      )}, zone: ${JSON.stringify(row.zone)}, areaKm2: ${row.areaKm2}, census2006: ${row.census2006}, projection2022: ${
        row.projection2022
      }, growthPct: ${row.growthPct}, fertility: ${row.fertility}, medianAge: ${row.medianAge} },`,
  )
  .join("\n");

const file = `/**
 * The 37 official first-level divisions, copied from the backend calibration
 * dataset (\`backend/app/data/states.json\`, vintage ${vintage}). This file
 * is the build-safe source for slugs, navigation and structured data — it lets
 * every state page exist even if the API is unreachable during a build. Live
 * figures still come from the API at render time.
 *
 * Regenerate with: node scripts/sync-states.mjs
 */
export interface StateSeed {
  code: string;
  name: string;
  capital: string;
  zone: string;
  areaKm2: number;
  census2006: number;
  projection2022: number;
  growthPct: number;
  fertility: number;
  medianAge: number;
}

export const DATASET_VINTAGE = "${dataset.generated_at ?? ""}";

export const STATES: readonly StateSeed[] = [
${body}
] as const;

export const ZONES = [
  "North West",
  "North East",
  "North Central",
  "South West",
  "South East",
  "South South",
] as const;

export function slugify(name: string): string {
  return name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

export function findState(slug: string): StateSeed | undefined {
  return STATES.find((state) => slugify(state.name) === slug);
}
`;

await writeFile(target, file);
console.log(`Wrote ${rows.length} states (vintage ${vintage}) → src/lib/states-list.ts`);
