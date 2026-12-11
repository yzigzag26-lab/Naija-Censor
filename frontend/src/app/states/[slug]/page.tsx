import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ArrowRight, ArrowUpRight } from "lucide-react";
import { getStateView, getStateViews } from "@/lib/state-view";
import { STATES, slugify } from "@/lib/states-list";
import { formatCompact, formatInt, formatPercent } from "@/lib/format";
import { JsonLd } from "@/components/JsonLd";
import { breadcrumbLd, stateDatasetLd, type JsonLdObject } from "@/lib/seo";
import { SITE, absolute } from "@/lib/site";
import { pageMeta } from "@/lib/seo-meta";

export const revalidate = 900;
export const dynamicParams = false;

export function generateStaticParams() {
  return STATES.map((state) => ({ slug: slugify(state.name) }));
}

const label = (name: string) =>
  name === "Federal Capital Territory" ? name : `${name} State`;

/** FCT is 27 characters before the word "population" — abbreviate it in titles. */
const shortName = (name: string) =>
  name === "Federal Capital Territory" ? "Abuja (FCT)" : name;

export async function generateMetadata({
  params,
}: {
  params: { slug: string };
}): Promise<Metadata> {
  const found = await getStateView(params.slug);
  if (!found) return { title: "State not found", robots: { index: false, follow: false } };

  const { view, all } = found;
  const title = `${shortName(view.name)} population 2026 — ${formatCompact(
    view.population,
  )} live · ${SITE.name}`;
  const description = `${label(view.name)} population 2026: ${formatInt(
    view.population,
  )} people (${formatPercent(view.share, 2)} of Nigeria), +${formatPercent(
    view.growthPct / 100,
    1,
  )}/yr, ${formatInt(view.density)}/km². Capital ${view.capital}. Method and caveats included.`;

  return pageMeta({
    title,
    description,
    absoluteTitle: true,
    path: `/states/${view.slug}`,
    type: "article",
    keywords: [
      `${view.name} population`,
      `${view.name} population 2026`,
      `population of ${view.name}`,
      `${view.capital} population`,
      `${view.name} state population`,
      `${view.name} demographics`,
      "Nigeria population by state",
    ],
  });
}

export default async function StatePage({ params }: { params: { slug: string } }) {
  const all = await getStateViews();
  const view = all.states.find((state) => state.slug === params.slug);
  if (!view) notFound();

  const neighbours = all.states.filter((state) => state.zone === view.zone && state.slug !== view.slug);
  const index = all.states.findIndex((state) => state.slug === view.slug);
  const prev = all.states[index - 1];
  const next = all.states[index + 1];
  const zoneTotal = all.states
    .filter((state) => state.zone === view.zone)
    .reduce((sum, state) => sum + state.population, 0);
  const zoneGrowth =
    all.states
      .filter((state) => state.zone === view.zone)
      .reduce((sum, state) => sum + state.growthPct * state.population, 0) / (zoneTotal || 1);

  const graph: JsonLdObject[] = [
    stateDatasetLd(view, all.national),
    breadcrumbLd([
      { name: "Home", path: "/" },
      { name: "Population by state", path: "/states" },
      { name: label(view.name), path: `/states/${view.slug}` },
    ]),
    {
      "@type": "WebPage",
      name: `${view.name} population 2026`,
      url: absolute(`/states/${view.slug}`),
      inLanguage: "en-NG",
      isPartOf: { "@id": `${absolute("/")}#website` },
      about: { "@id": `${absolute("/states/" + view.slug)}#dataset` },
      primaryImageOfPage: absolute("/brand/og-1200x630.png"),
    },
  ];

  const stats = [
    { label: "Estimated population", value: formatInt(view.population), note: "live estimate" },
    { label: "Share of Nigeria", value: formatPercent(view.share, 2), note: `${formatCompact(all.national)} total` },
    { label: "Growth per year", value: `+${formatPercent(view.growthPct / 100, 1)}`, note: "compound, 2006→2022" },
    { label: "Density", value: `${formatInt(view.density)}/km²`, note: `${formatInt(view.areaKm2)} km² land` },
    { label: "Rank", value: `#${view.rank}`, note: "of 37 divisions" },
    {
      label: "Median age",
      value: view.medianAge ? `${view.medianAge}` : "—",
      note: "zone-level model",
    },
  ];

  return (
    <>
      <JsonLd data={graph} />

      <div className="h-[2px] w-full bg-gradient-to-r from-naija-600 via-naija-300 to-naija-600" aria-hidden />

      <div className="shell py-10 lg:py-14">
        <nav
          aria-label="Breadcrumb"
          className="flex flex-wrap items-center gap-1 font-mono text-[10.5px] uppercase tracking-[0.14em] text-white/40"
        >
          <Link href="/" className="hover:text-naija-300">
            Home
          </Link>
          <span aria-hidden>/</span>
          <Link href="/states" className="hover:text-naija-300">
            Population by state
          </Link>
          <span aria-hidden>/</span>
          <span className="text-white/60">{view.name}</span>
        </nav>

        <header className="mt-5 max-w-3xl">
          <p className="eyebrow">
            {view.zone} · capital {view.capital}
          </p>
          <h1 className="mt-2 text-[32px] font-semibold leading-[1.1] tracking-tight sm:text-[44px]">
            {label(view.name)} population {new Date().getUTCFullYear()}
          </h1>
          <p className="num mt-4 font-mono text-[15px] leading-relaxed text-naija-200">
            {formatInt(view.population)} people · {formatPercent(view.share, 2)} of Nigeria · rank #
            {view.rank} of 37
          </p>
          <p className="mt-4 text-[14px] leading-relaxed text-white/60">
            {label(view.name)} is home to an estimated{" "}
            <strong className="font-semibold text-white">{formatInt(view.population)}</strong> people
            — about {formatPercent(view.share, 2)} of Nigeria&apos;s{" "}
            {formatInt(all.national)} people. The figure is the state&apos;s official NPC/NBS 2022
            projection, advanced to today at its own {formatPercent(view.growthPct / 100, 1)} compound
            annual rate and rescaled so that all 37 divisions sum exactly to the national ensemble.
            It is an estimate, not a count: Nigeria has held no census since 2006.
          </p>
        </header>

        <section aria-label="Key figures" className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {stats.map((stat) => (
            <div key={stat.label} className="panel p-4">
              <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-white/40">
                {stat.label}
              </p>
              <p className="num mt-1 font-mono text-[20px] font-medium text-white">{stat.value}</p>
              <p className="mt-0.5 text-[10.5px] text-white/40">{stat.note}</p>
            </div>
          ))}
        </section>

        <div className="mt-12 grid gap-4 lg:grid-cols-[1.5fr_1fr]">
          <article className="panel p-6">
            <h2 className="text-[20px] font-semibold tracking-tight">
              How {view.name}&apos;s 2026 population is derived
            </h2>
            <div className="mt-3 space-y-3 text-[13px] leading-relaxed text-white/60">
              <p>
                The 2006 census counted{" "}
                <strong className="text-white/85">{formatInt(view.census2006)}</strong> people in{" "}
                {label(view.name)}. The National Population Commission&apos;s 2022 projection put the
                state at <strong className="text-white/85">{formatInt(view.projection2022)}</strong>{" "}
                — an increase of {formatPercent(view.projection2022 / view.census2006 - 1, 1)} over
                sixteen years, or {formatPercent(view.growthPct / 100, 1)} a year compounded.
              </p>
              <p>
                That compound rate is applied forward to today, giving a raw state estimate. All 37
                raw estimates are then scaled by a single common factor so their sum matches the
                national ensemble of <strong className="text-white/85">{formatInt(all.national)}</strong>.
                The scaling preserves each state&apos;s relative position while guaranteeing that the
                national page and this page can never disagree.
              </p>
              <p>
                On this basis, {view.name} accounts for{" "}
                <strong className="text-white/85">{formatPercent(view.share, 2)}</strong> of the
                national total and grows at{" "}
                <strong className="text-white/85">
                  {formatPercent(view.growthPct / 100, 1)}
                </strong>{" "}
                a year — {view.growthPct > zoneGrowth ? "faster" : "slower"} than the{" "}
                {view.zone} zone&apos;s weighted average of {formatPercent(zoneGrowth / 100, 1)}.
                {view.areaKm2
                  ? ` With ${formatInt(view.areaKm2)} km² of land, density works out to ${formatInt(
                      view.density,
                    )} people per square kilometre.`
                  : ""}
              </p>
              {view.medianAge ? (
                <p>
                  Median age in the zone is {view.medianAge} and the total fertility rate is modelled
                  at {view.fertility} births per woman (NDHS 2023-24). These are zone-level estimates
                  from the Demographic and Health Survey, not official state statistics, and should
                  be read as such.
                </p>
              ) : null}
            </div>

            <p className="mt-5 rounded-xl border border-line bg-white/[0.02] p-3.5 text-[11.5px] leading-relaxed text-white/45">
              <strong className="text-white/65">Uncertainty:</strong> the national figure carries a
              ±{formatPercent(0.0242, 2)} 95% interval (±2.0–4.0% floored by the census gap). State
              shares inherit that band and add projection error on top, so treat the last two digits
              as indicative.{" "}
              <Link href="/methodology" className="text-naija-300/90 hover:text-naija-200">
                Full methodology →
              </Link>
            </p>
          </article>

          <aside className="space-y-4">
            <div className="panel p-5">
              <h2 className="text-[14px] font-semibold text-white">
                Other states in the {view.zone}
              </h2>
              <ul className="mt-3 space-y-1.5">
                {neighbours.map((state) => (
                  <li key={state.slug} className="flex items-center justify-between gap-2">
                    <Link
                      href={`/states/${state.slug}`}
                      className="text-[12.5px] text-white/60 hover:text-naija-300"
                    >
                      {state.name}
                    </Link>
                    <span className="num font-mono text-[11px] text-white/40">
                      {formatCompact(state.population)}
                    </span>
                  </li>
                ))}
              </ul>
              <Link
                href="/states"
                className="mt-4 inline-flex items-center gap-1 text-[11.5px] text-naija-300/90 hover:text-naija-200"
              >
                All 37 states &amp; FCT
                <ArrowUpRight className="h-3 w-3" aria-hidden />
              </Link>
            </div>

            <div className="panel p-5">
              <h2 className="text-[14px] font-semibold text-white">Ranked neighbours</h2>
              <div className="mt-3 space-y-2">
                {prev && (
                  <Link
                    href={`/states/${prev.slug}`}
                    className="flex items-center gap-2 text-[12px] text-white/55 hover:text-naija-300"
                  >
                    <ArrowLeft className="h-3 w-3" aria-hidden />
                    #{prev.rank} {prev.name}
                  </Link>
                )}
                {next && (
                  <Link
                    href={`/states/${next.slug}`}
                    className="flex items-center gap-2 text-[12px] text-white/55 hover:text-naija-300"
                  >
                    <ArrowRight className="h-3 w-3" aria-hidden />
                    #{next.rank} {next.name}
                  </Link>
                )}
              </div>
              <p className="mt-4 border-t border-line pt-3 text-[10.5px] leading-relaxed text-white/40">
                Data vintage {all.vintage} · {all.isLive ? "live API" : "bundled dataset"} ·{" "}
                {formatPercent(view.share, 2)} of the national ensemble.
              </p>
            </div>
          </aside>
        </div>

        <nav className="mt-10 flex flex-wrap gap-2" aria-label="Continue">
          <Link href="/" className="btn">
            National live ticker
          </Link>
          <Link href="/states" className="btn">
            All states by population
          </Link>
          <Link href="/methodology" className="btn">
            Methodology &amp; sources
          </Link>
        </nav>
      </div>
    </>
  );
}
