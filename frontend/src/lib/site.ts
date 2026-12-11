/**
 * Single source of truth for everything search engines and social cards need.
 * Change the canonical origin here (or via NEXT_PUBLIC_SITE_URL) once a custom
 * domain is attached — canonicals, sitemap, robots, JSON-LD and OG tags all
 * follow.
 */
const vercelUrl = process.env.VERCEL_PROJECT_PRODUCTION_URL;
const withProtocol = (value: string | undefined) =>
  value ? (value.startsWith("http") ? value : `https://${value}`) : undefined;

const rawUrl =
  withProtocol(process.env.NEXT_PUBLIC_SITE_URL) ??
  withProtocol(vercelUrl) ??
  "https://naijacensor.vercel.app";

export const SITE = {
  name: "NaijaCensor",
  legalName: "NaijaCensor",
  tagline: "Nigeria live demographic intelligence",
  description:
    "Live population of Nigeria, estimated from four dated sources and published with a 95% confidence band: births, deaths and migration today, all 36 states + FCT, and a transparent methodology.",
  shortDescription:
    "Nigeria's live population estimate with a published 95% interval, per-second births and deaths, and a live count for all 36 states + FCT.",
  url: rawUrl.replace(/\/$/, ""),
  locale: "en_NG",
  lang: "en-NG",
  country: "NG",
  repo: "https://github.com/yzigzag26-lab/Naija-Censor",
  api: "https://naijacensor-api.vercel.app",
  founded: "2026",
  verification: {
    google: process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION ?? undefined,
    bing: process.env.NEXT_PUBLIC_BING_SITE_VERIFICATION ?? undefined,
    yandex: process.env.NEXT_PUBLIC_YANDEX_SITE_VERIFICATION ?? undefined,
  },
} as const;

export const absolute = (path = "/") =>
  `${SITE.url}${path.startsWith("/") ? path : `/${path}`}`;

/** Head terms plus the long-tail queries the state pages are built to answer. */
export const KEYWORDS = [
  "Nigeria population",
  "Nigeria population 2026",
  "population of Nigeria",
  "Nigeria population live",
  "Nigeria population clock",
  "how many people live in Nigeria",
  "Nigeria population by state",
  "Nigeria population by state 2026",
  "Nigeria demographics",
  "Nigeria birth rate 2026",
  "Nigeria death rate 2026",
  "Nigeria net migration",
  "Nigeria census 2006",
  "Nigeria census 2026",
  "NPC population projection",
  "NBS population Nigeria",
  "NIMC national identity",
  "Lagos population",
  "Kano population",
  "Ibadan population",
  "Abuja population",
  "GRID3 Nigeria",
  "WorldPop Nigeria",
  "UN World Population Prospects Nigeria",
  "World Bank Nigeria population",
];
