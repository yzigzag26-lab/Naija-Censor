import { fetchStatesCached } from "./api";
import { DATASET_VINTAGE, STATES, slugify } from "./states-list";

/**
 * View model for the SEO surface (`/states`, `/states/[slug]`).
 *
 * Preference order:
 *   1. the live API payload — same numbers as the ticker;
 *   2. the bundled calibration seed advanced to today at each state's own
 *      compound rate and scaled to the national anchor.
 *
 * The fallback exists so a state page can never be empty (a build with the API
 * unreachable still produces 37 valid documents). `isLive` tells the page which
 * one it got, and the page says so in the copy.
 */
const MS_PER_YEAR = 365.2425 * 24 * 60 * 60 * 1000;
/** NPC/NBS 2022 projection reference date (see backend/app/data/states.json). */
const PROJECTION_REFERENCE_UTC = Date.UTC(2022, 2, 21);
/** Last published anchor; only used when the API cannot be reached at render. */
const NATIONAL_ANCHOR_FALLBACK = 244_537_680;
/** UN WPP 2026 net velocity, used only for the fallback per-state rate. */
const NATIONAL_NET_PER_SECOND_FALLBACK = 0.15627089675291728;

export interface StateView {
  code: string;
  name: string;
  slug: string;
  capital: string;
  zone: string;
  areaKm2: number;
  census2006: number;
  projection2022: number;
  growthPct: number;
  fertility: number;
  medianAge: number;
  population: number;
  share: number;
  density: number;
  netPerSecond: number;
  rank: number;
  isLive: boolean;
  growthSinceCensusPct: number;
}

export interface StateViews {
  states: StateView[];
  national: number;
  isLive: boolean;
  vintage: string;
  serverUtc: string;
}

function computeFallback(): StateViews {
  const today = new Date();
  const anchorIso = today.toISOString();
  const years = Math.max(0, (today.getTime() - PROJECTION_REFERENCE_UTC) / MS_PER_YEAR);
  const projected = STATES.map((seed) => ({
    seed,
    raw: seed.projection2022 * Math.pow(1 + seed.growthPct / 100, years),
  }));
  const total = projected.reduce((sum, row) => sum + row.raw, 0);
  const scale = NATIONAL_ANCHOR_FALLBACK / total;
  const rates = projected.map((row) => row.raw * scale * (row.seed.growthPct / 100));
  const rateSum = rates.reduce((sum, rate) => sum + rate, 0);

  const states = projected.map((row, index) => {
    const population = row.raw * scale;
    const seed = row.seed;
    return {
      code: seed.code,
      name: seed.name,
      slug: slugify(seed.name),
      capital: seed.capital,
      zone: seed.zone,
      areaKm2: seed.areaKm2,
      census2006: seed.census2006,
      projection2022: seed.projection2022,
      growthPct: seed.growthPct,
      fertility: seed.fertility,
      medianAge: seed.medianAge,
      population,
      share: population / NATIONAL_ANCHOR_FALLBACK,
      density: seed.areaKm2 ? population / seed.areaKm2 : 0,
      netPerSecond:
        rateSum > 0
          ? (NATIONAL_NET_PER_SECOND_FALLBACK * rates[index]) / rateSum
          : NATIONAL_NET_PER_SECOND_FALLBACK / STATES.length,
      rank: 0,
      isLive: false,
      growthSinceCensusPct:
        seed.census2006 > 0 ? ((population - seed.census2006) / seed.census2006) * 100 : 0,
    } satisfies StateView;
  });

  return finalise(states, NATIONAL_ANCHOR_FALLBACK, false, DATASET_VINTAGE.slice(0, 10), anchorIso);
}

function finalise(
  states: StateView[],
  national: number,
  isLive: boolean,
  vintage: string,
  serverUtc: string,
): StateViews {
  const ranked = [...states]
    .sort((a, b) => b.population - a.population)
    .map((state, index) => ({ ...state, rank: index + 1 }));
  return { states: ranked, national, isLive, vintage, serverUtc };
}

export async function getStateViews(): Promise<StateViews> {
  const payload = await fetchStatesCached(900);

  if (payload && payload.states?.length === STATES.length) {
    const national = payload.national_live_population ?? payload.national_population;
    const states = payload.states.map((row) => {
      const seed = STATES.find((entry) => entry.code === row.state_code);
      const population = row.live_population ?? row.population_estimate;
      const area = row.land_area_km2 ?? seed?.areaKm2 ?? 0;
      const census2006 = row.census_2006_population ?? seed?.census2006 ?? 0;
      return {
        code: row.state_code,
        name: row.state_name,
        slug: slugify(row.state_name),
        capital: row.capital ?? seed?.capital ?? "",
        zone: row.geopolitical_zone,
        areaKm2: area,
        census2006,
        projection2022: row.projection_2022_population ?? seed?.projection2022 ?? 0,
        // The API reports the rate already in percent (3.159 == 3.159%),
        // unlike share_of_national, which is a fraction.
        growthPct: row.annual_growth_rate ?? 0,
        fertility: row.fertility_rate ?? seed?.fertility ?? 0,
        medianAge: row.median_age ?? seed?.medianAge ?? 0,
        population,
        share: row.share_of_national || population / national,
        density: row.density_per_km2 || (area ? population / area : 0),
        netPerSecond: row.net_per_second,
        rank: 0,
        isLive: true,
        growthSinceCensusPct:
          census2006 > 0 ? ((population - census2006) / census2006) * 100 : 0,
      } satisfies StateView;
    });

    return finalise(
      states,
      national,
      true,
      payload.server_utc.slice(0, 10),
      payload.server_utc,
    );
  }

  return computeFallback();
}

export async function getStateView(slug: string): Promise<{ view: StateView; all: StateViews } | null> {
  const all = await getStateViews();
  const view = all.states.find((state) => state.slug === slug);
  return view ? { view, all } : null;
}
