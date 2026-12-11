/**
 * The 37 official first-level divisions, copied from the backend calibration
 * dataset (`backend/app/data/states.json`, vintage 2026-12-10). This file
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

export const DATASET_VINTAGE = "2026-12-10T00:00:00Z";

export const STATES: readonly StateSeed[] = [
  { code: "AB", name: "Abia", capital: "Umuahia", zone: "South East", areaKm2: 6320, census2006: 2845380, projection2022: 4143100, growthPct: 2.376, fertility: 4.4, medianAge: 21.3 },
  { code: "AD", name: "Adamawa", capital: "Yola", zone: "North East", areaKm2: 36917, census2006: 3178950, projection2022: 4902100, growthPct: 2.744, fertility: 5.9, medianAge: 16.6 },
  { code: "AK", name: "Akwa Ibom", capital: "Uyo", zone: "South South", areaKm2: 7081, census2006: 3902051, projection2022: 4979400, growthPct: 1.535, fertility: 4.2, medianAge: 20.4 },
  { code: "AN", name: "Anambra", capital: "Awka", zone: "South East", areaKm2: 4844, census2006: 4177828, projection2022: 5953500, growthPct: 2.238, fertility: 4.4, medianAge: 21.3 },
  { code: "BA", name: "Bauchi", capital: "Bauchi", zone: "North East", areaKm2: 45837, census2006: 4653066, projection2022: 8308800, growthPct: 3.69, fertility: 5.9, medianAge: 16.6 },
  { code: "BY", name: "Bayelsa", capital: "Yenagoa", zone: "South South", areaKm2: 10773, census2006: 1704515, projection2022: 2537400, growthPct: 2.518, fertility: 4.2, medianAge: 20.4 },
  { code: "BE", name: "Benue", capital: "Makurdi", zone: "North Central", areaKm2: 34059, census2006: 4253641, projection2022: 6141300, growthPct: 2.322, fertility: 5.1, medianAge: 18 },
  { code: "BO", name: "Borno", capital: "Maiduguri", zone: "North East", areaKm2: 70898, census2006: 4171104, projection2022: 6111500, growthPct: 2.416, fertility: 5.9, medianAge: 16.6 },
  { code: "CR", name: "Cross River", capital: "Calabar", zone: "South South", areaKm2: 20156, census2006: 2892988, projection2022: 4406200, growthPct: 2.664, fertility: 4.2, medianAge: 20.4 },
  { code: "DE", name: "Delta", capital: "Asaba", zone: "South South", areaKm2: 17698, census2006: 4112445, projection2022: 5636100, growthPct: 1.989, fertility: 4.2, medianAge: 20.4 },
  { code: "EB", name: "Ebonyi", capital: "Abakaliki", zone: "South East", areaKm2: 5670, census2006: 2176947, projection2022: 3242500, growthPct: 2.521, fertility: 4.4, medianAge: 21.3 },
  { code: "ED", name: "Edo", capital: "Benin City", zone: "South South", areaKm2: 17802, census2006: 3233366, projection2022: 4777000, growthPct: 2.469, fertility: 4.2, medianAge: 20.4 },
  { code: "EK", name: "Ekiti", capital: "Ado Ekiti", zone: "South West", areaKm2: 6353, census2006: 2398957, projection2022: 3592200, growthPct: 2.555, fertility: 4.3, medianAge: 20.6 },
  { code: "EN", name: "Enugu", capital: "Enugu", zone: "South East", areaKm2: 7161, census2006: 3267837, projection2022: 4690100, growthPct: 2.284, fertility: 4.4, medianAge: 21.3 },
  { code: "FC", name: "Federal Capital Territory", capital: "Abuja", zone: "North Central", areaKm2: 7315, census2006: 1406239, projection2022: 3067500, growthPct: 4.995, fertility: 5.1, medianAge: 18 },
  { code: "GO", name: "Gombe", capital: "Gombe", zone: "North East", areaKm2: 18768, census2006: 2365040, projection2022: 3960100, growthPct: 3.274, fertility: 5.9, medianAge: 16.6 },
  { code: "IM", name: "Imo", capital: "Owerri", zone: "South East", areaKm2: 5530, census2006: 3927563, projection2022: 5459300, growthPct: 2.079, fertility: 4.4, medianAge: 21.3 },
  { code: "JI", name: "Jigawa", capital: "Dutse", zone: "North West", areaKm2: 23154, census2006: 4361002, projection2022: 7499100, growthPct: 3.446, fertility: 6.3, medianAge: 16.4 },
  { code: "KD", name: "Kaduna", capital: "Kaduna", zone: "North West", areaKm2: 46053, census2006: 6113503, projection2022: 9032200, growthPct: 2.469, fertility: 6.3, medianAge: 16.4 },
  { code: "KN", name: "Kano", capital: "Kano", zone: "North West", areaKm2: 20131, census2006: 9401288, projection2022: 15462200, growthPct: 3.159, fertility: 6.3, medianAge: 16.4 },
  { code: "KT", name: "Katsina", capital: "Katsina", zone: "North West", areaKm2: 24192, census2006: 5801584, projection2022: 10368500, growthPct: 3.696, fertility: 6.3, medianAge: 16.4 },
  { code: "KE", name: "Kebbi", capital: "Birnin Kebbi", zone: "North West", areaKm2: 36800, census2006: 3256541, projection2022: 5563900, growthPct: 3.404, fertility: 6.3, medianAge: 16.4 },
  { code: "KO", name: "Kogi", capital: "Lokoja", zone: "North Central", areaKm2: 29833, census2006: 3314043, projection2022: 4466800, growthPct: 1.883, fertility: 5.1, medianAge: 18 },
  { code: "KW", name: "Kwara", capital: "Ilorin", zone: "North Central", areaKm2: 36825, census2006: 2365353, projection2022: 3551000, growthPct: 2.572, fertility: 5.1, medianAge: 18 },
  { code: "LA", name: "Lagos", capital: "Ikeja", zone: "South West", areaKm2: 3345, census2006: 9113605, projection2022: 13491800, growthPct: 2.482, fertility: 4.3, medianAge: 20.6 },
  { code: "NA", name: "Nasarawa", capital: "Lafia", zone: "North Central", areaKm2: 27117, census2006: 1869377, projection2022: 2886000, growthPct: 2.751, fertility: 5.1, medianAge: 18 },
  { code: "NI", name: "Niger", capital: "Minna", zone: "North Central", areaKm2: 76363, census2006: 3954772, projection2022: 6783300, growthPct: 3.43, fertility: 5.1, medianAge: 18 },
  { code: "OG", name: "Ogun", capital: "Abeokuta", zone: "South West", areaKm2: 16762, census2006: 3751140, projection2022: 6379500, growthPct: 3.375, fertility: 4.3, medianAge: 20.6 },
  { code: "ON", name: "Ondo", capital: "Akure", zone: "South West", areaKm2: 14606, census2006: 3460877, projection2022: 5316600, growthPct: 2.72, fertility: 4.3, medianAge: 20.6 },
  { code: "OS", name: "Osun", capital: "Osogbo", zone: "South West", areaKm2: 9251, census2006: 3416959, projection2022: 4435800, growthPct: 1.644, fertility: 4.3, medianAge: 20.6 },
  { code: "OY", name: "Oyo", capital: "Ibadan", zone: "South West", areaKm2: 28454, census2006: 5580894, projection2022: 7976100, growthPct: 2.257, fertility: 4.3, medianAge: 20.6 },
  { code: "PL", name: "Plateau", capital: "Jos", zone: "North Central", areaKm2: 30913, census2006: 3206531, projection2022: 4717300, growthPct: 2.442, fertility: 5.1, medianAge: 18 },
  { code: "RI", name: "Rivers", capital: "Port Harcourt", zone: "South South", areaKm2: 11077, census2006: 5198716, projection2022: 7476800, growthPct: 2.297, fertility: 4.2, medianAge: 20.4 },
  { code: "SO", name: "Sokoto", capital: "Sokoto", zone: "North West", areaKm2: 25973, census2006: 3702676, projection2022: 6391000, growthPct: 3.47, fertility: 6.3, medianAge: 16.4 },
  { code: "TA", name: "Taraba", capital: "Jalingo", zone: "North East", areaKm2: 54473, census2006: 2294800, projection2022: 3609800, growthPct: 2.872, fertility: 5.9, medianAge: 16.6 },
  { code: "YO", name: "Yobe", capital: "Damaturu", zone: "North East", areaKm2: 45502, census2006: 2321339, projection2022: 3649600, growthPct: 2.868, fertility: 5.9, medianAge: 16.6 },
  { code: "ZA", name: "Zamfara", capital: "Gusau", zone: "North West", areaKm2: 39762, census2006: 3278873, projection2022: 5833500, growthPct: 3.666, fertility: 6.3, medianAge: 16.4 },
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
