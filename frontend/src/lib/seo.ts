import { SITE, absolute } from "./site";
import { formatInt, formatPercent } from "./format";
import type { LiveData, StatesPayload } from "./types";
import type { StateView } from "./state-view";

/**
 * schema.org builders. Everything here is derived from data the API actually
 * returned, so a crawler never sees a claim the page cannot back up.
 */
export type JsonLdObject = Record<string, unknown>;

const ORGANIZATION_ID = `${SITE.url}/#organization`;
const WEBSITE_ID = `${SITE.url}/#website`;
const DATASET_ID = `${SITE.url}/#dataset`;

export function organizationLd(): JsonLdObject {
  return {
    "@type": "Organization",
    "@id": ORGANIZATION_ID,
    name: SITE.legalName,
    url: SITE.url,
    logo: {
      "@type": "ImageObject",
      url: absolute("/brand/logo-1200.png"),
      width: 1200,
      height: 300,
      caption: "NaijaCensor",
    },
    image: absolute("/brand/icon-512.png"),
    description:
      "Independent, methodology-first demographic intelligence for the Federal Republic of Nigeria.",
    foundingDate: SITE.founded,
    sameAs: [SITE.repo],
  };
}

export function websiteLd(): JsonLdObject {
  return {
    "@type": "WebSite",
    "@id": WEBSITE_ID,
    url: SITE.url,
    name: SITE.name,
    alternateName: ["NaijaCensor Nigeria population", "Nigeria live population estimate"],
    description: SITE.description,
    inLanguage: SITE.lang,
    publisher: { "@id": ORGANIZATION_ID },
    about: { "@id": DATASET_ID },
  };
}

export function datasetLd(live: LiveData | null, states?: StatesPayload | null): JsonLdObject {
  const measured = [
    "Total population",
    "Population growth rate",
    "Births per second",
    "Deaths per second",
    "Net migration",
    "State population",
    "Population density",
    "Median age",
    "Total fertility rate",
  ];

  return {
    "@type": "Dataset",
    "@id": DATASET_ID,
    name: "Nigeria live population estimate (inverse-variance ensemble)",
    alternateName: "Nigeria population 2026 — live estimate",
    description:
      "A weighted ensemble of four dated sources — UN World Population Prospects 2024, World Bank SP.POP.TOTL, GRID3/WorldPop v3.0 and the NPC/NBS 2022 projection — advanced to the current instant with UN WPP 2026 births, deaths and net migration. Published with a 95% interval and per-state counts.",
    url: absolute("/"),
    identifier: `${SITE.url}/#dataset-v1`,
    keywords: ["Nigeria", "population", "demography", "census", "states", "live estimate"],
    creator: { "@id": ORGANIZATION_ID },
    publisher: { "@id": ORGANIZATION_ID },
    license: "https://creativecommons.org/licenses/by/4.0/",
    isAccessibleForFree: true,
    spatialCoverage: {
      "@type": "Country",
      name: "Nigeria",
      alternateName: "Federal Republic of Nigeria",
      identifier: { "@type": "PropertyValue", propertyID: "ISO 3166-1 alpha-2", value: "NG" },
    },
    temporalCoverage: "2006/2026",
    variableMeasured: measured.map((name) => ({ "@type": "PropertyValue", name })),
    measurementTechnique:
      "Inverse-variance ensemble with a shared 1.2% uncertainty floor; 95% interval from 20,000 Monte-Carlo draws; vital flows from UN WPP 2024 medium variant.",
    citation: [
      "United Nations, World Population Prospects 2024",
      "World Bank, World Development Indicators SP.POP.TOTL",
      "GRID3 / WorldPop Nigeria population v3.0",
      "National Population Commission / National Bureau of Statistics 2022 projection",
    ],
    isBasedOn: [
      { "@type": "Dataset", name: "UN WPP 2024", url: "https://population.un.org/wpp/" },
      {
        "@type": "Dataset",
        name: "World Bank SP.POP.TOTL",
        url: "https://data.worldbank.org/indicator/SP.POP.TOTL?locations=NG",
      },
      {
        "@type": "Dataset",
        name: "GRID3 / WorldPop Nigeria v3.0",
        url: "https://data.worldpop.org/repo/wopr/NGA/population/v3.0/",
      },
      {
        "@type": "Dataset",
        name: "NPC / NBS 2022 projection",
        url: "https://nationalpopulation.gov.ng/",
      },
    ],
    distribution: [
      {
        "@type": "DataDownload",
        name: "Live national ticker payload",
        contentUrl: absolute("/engine/population/live"),
        encodingFormat: "application/json",
      },
      {
        "@type": "DataDownload",
        name: "All 36 states + FCT, live",
        contentUrl: absolute("/engine/population/states"),
        encodingFormat: "application/json",
      },
    ],
    ...(live
      ? {
          dateModified: live.server_utc,
          datePublished: live.dataset_generated_at ?? live.server_utc,
          version: "1.1.0",
          additionalProperty: [
            {
              "@type": "PropertyValue",
              name: "Estimated population (live)",
              value: live.current_population,
              unitText: "people",
            },
            {
              "@type": "PropertyValue",
              name: "95% confidence interval",
              value: `${live.confidence_band.low}–${live.confidence_band.high}`,
              unitText: "people",
            },
            {
              "@type": "PropertyValue",
              name: "Margin of error",
              value: live.confidence_margin,
              unitCode: "P1",
            },
            ...(states
              ? [
                  {
                    "@type": "PropertyValue",
                    name: "States covered",
                    value: states.count,
                  },
                ]
              : []),
          ],
        }
      : {}),
  };
}

export function faqLd(items: { q: string; a: string }[]): JsonLdObject {
  return {
    "@type": "FAQPage",
    mainEntity: items.map(({ q, a }) => ({
      "@type": "Question",
      name: q,
      acceptedAnswer: { "@type": "Answer", text: a },
    })),
  };
}

export function breadcrumbLd(items: { name: string; path: string }[]): JsonLdObject {
  return {
    "@type": "BreadcrumbList",
    itemListElement: items.map((item, index) => ({
      "@type": "ListItem",
      position: index + 1,
      name: item.name,
      item: absolute(item.path),
    })),
  };
}

export function itemListLd(items: { name: string; slug: string }[]): JsonLdObject {
  return {
    "@type": "ItemList",
    name: "Nigeria population by state, 2026",
    numberOfItems: items.length,
    itemListOrder: "https://schema.org/ItemListOrderDescending",
    itemListElement: items.map((item, index) => ({
      "@type": "ListItem",
      position: index + 1,
      name: `${item.name} State`,
      url: absolute(`/states/${item.slug}`),
    })),
  };
}

export function stateDatasetLd(view: StateView, national: number): JsonLdObject {
  const label =
    view.name === "Federal Capital Territory" ? view.name : `${view.name} State`;
  const additional = [
    { "@type": "PropertyValue", name: "Rank by population", value: `${view.rank} of 37` },
    {
      "@type": "PropertyValue",
      name: "2006 census count",
      value: view.census2006,
      unitText: "people",
    },
    {
      "@type": "PropertyValue",
      name: "NPC/NBS 2022 projection",
      value: view.projection2022,
      unitText: "people",
    },
    ...(view.medianAge
      ? [{ "@type": "PropertyValue", name: "Median age", value: view.medianAge, unitText: "years" }]
      : []),
    ...(view.fertility
      ? [
          {
            "@type": "PropertyValue",
            name: "Total fertility rate",
            value: view.fertility,
            unitText: "births per woman",
          },
        ]
      : []),
  ];

  return {
    "@type": "Dataset",
    name: `${label} population, live estimate`,
    alternateName: `${label} population 2026`,
    description: `${label} is home to an estimated ${formatInt(view.population)} people (${formatPercent(
      view.share,
      2,
    )} of Nigeria's ${formatInt(national)}): the NPC/NBS 2022 projection advanced to today at the state's own ${formatPercent(
      view.growthPct / 100,
      1,
    )} annual growth rate, then scaled so all 37 divisions sum to the national ensemble.`,
    url: absolute(`/states/${view.slug}`),
    creator: { "@id": ORGANIZATION_ID },
    publisher: { "@id": ORGANIZATION_ID },
    license: "https://creativecommons.org/licenses/by/4.0/",
    isAccessibleForFree: true,
    keywords: [`${view.name} population`, `${view.name} population 2026`, "Nigeria", "demography"],
    spatialCoverage: {
      "@type": "AdministrativeArea",
      name: label,
      containedInPlace: { "@type": "Country", name: "Nigeria" },
    },
    temporalCoverage: "2006/2026",
    measurementTechnique:
      "State share of the national inverse-variance ensemble; growth derived from the 2006 census and the NPC/NBS 2022 projection.",
    variableMeasured: [
      { "@type": "PropertyValue", name: "Population", value: Math.round(view.population), unitText: "people" },
      { "@type": "PropertyValue", name: "Share of national population", value: view.share, unitCode: "P1" },
      { "@type": "PropertyValue", name: "Annual growth rate", value: view.growthPct / 100, unitCode: "P1" },
      ...(view.density
        ? [
            {
              "@type": "PropertyValue",
              name: "Population density",
              value: Math.round(view.density),
              unitCode: "people/km2",
            },
          ]
        : []),
    ],
    additionalProperty: additional,
    isBasedOn: { "@id": DATASET_ID },
    distribution: {
      "@type": "DataDownload",
      name: "Live state payload (all 37 rows)",
      contentUrl: absolute("/engine/population/states"),
      encodingFormat: "application/json",
    },
  };
}
