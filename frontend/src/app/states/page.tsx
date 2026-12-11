import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { getStateViews } from "@/lib/state-view";
import { formatCompact, formatInt, formatPercent } from "@/lib/format";
import { ZONES } from "@/lib/states-list";
import { JsonLd } from "@/components/JsonLd";
import { breadcrumbLd, datasetLd, itemListLd, type JsonLdObject } from "@/lib/seo";
import { absolute } from "@/lib/site";
import { pageMeta } from "@/lib/seo-meta";

export const revalidate = 900;

const TITLE = "Nigeria Population by State 2026 — All 36 States + FCT";
const DESCRIPTION =
  "Every Nigerian state ranked by population for 2026, with live counts, share of the national total, annual growth rate and density. Kano, Lagos and Katsina lead; Bayelsa is smallest.";

export const metadata: Metadata = pageMeta({
  title: TITLE,
  description: DESCRIPTION,
  path: "/states",
  keywords: [
    "Nigeria population by state",
    "Nigeria population by state 2026",
    "list of Nigerian states by population",
    "Lagos population 2026",
    "Kano population 2026",
    "Nigerian states ranked by population",
  ],
});

export default async function StatesIndexPage() {
  const { states, national, isLive, vintage } = await getStateViews();

  const zones = ZONES.map((zone) => {
    const members = states.filter((state) => state.zone === zone);
    const population = members.reduce((sum, state) => sum + state.population, 0);
    const growth = members.reduce((sum, state) => sum + state.growthPct * state.population, 0) /
      (population || 1);
    return { zone, members, population, growth };
  }).sort((a, b) => b.population - a.population);

  const top = states.slice(0, 5);
  const bottom = states.slice(-3);

  const graph: JsonLdObject[] = [
    datasetLd(null),
    {
      "@type": "CollectionPage",
      name: TITLE,
      description: DESCRIPTION,
      url: absolute("/states"),
      isPartOf: { "@id": `${absolute("/")}#website` },
      about: { "@id": `${absolute("/")}#dataset` },
      mainEntity: itemListLd(states.map((state) => ({ name: state.name, slug: state.slug }))),
    },
    breadcrumbLd([
      { name: "Home", path: "/" },
      { name: "Population by state", path: "/states" },
    ]),
  ];

  return (
    <>
      <JsonLd data={graph} />

      <div className="h-[2px] w-full bg-gradient-to-r from-naija-600 via-naija-300 to-naija-600" aria-hidden />

      <div className="shell py-10 lg:py-14">
        <nav aria-label="Breadcrumb" className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-white/40">
          <Link href="/" className="hover:text-naija-300">
            Home
          </Link>
          <span aria-hidden> / </span>
          <span className="text-white/60">Population by state</span>
        </nav>

        <header className="mt-5 max-w-3xl">
          <p className="eyebrow">FR-05 · State explorer</p>
          <h1 className="mt-2 text-[32px] font-semibold leading-[1.12] tracking-tight sm:text-[42px]">
            Nigeria population by state, 2026
          </h1>
          <p className="mt-4 text-[14px] leading-relaxed text-white/60">
            All 36 states and the Federal Capital Territory, ranked by estimated population. Together
            they sum to <strong className="font-semibold text-white">{formatInt(national)}</strong>{" "}
            people — Nigeria&apos;s live ensemble estimate, not a census count. Each state&apos;s figure
            is its official NPC/NBS 2022 projection advanced to today at its own compound growth rate,
            then scaled pro-rata so the 37 rows reconcile with the national ticker.
          </p>
          <p className="mt-3 font-mono text-[10.5px] uppercase tracking-[0.14em] text-white/40">
            {isLive ? "live API" : "bundled dataset"} · server {vintage} · ±2.42% national band
          </p>
        </header>

        <section className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {top.map((state) => (
            <Link
              key={state.slug}
              href={`/states/${state.slug}`}
              className="panel group p-4 transition hover:border-line-strong"
            >
              <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-white/40">
                #{state.rank} · {state.zone}
              </p>
              <p className="mt-1 flex items-baseline gap-2 text-[17px] font-semibold text-white">
                {state.name}
                <ArrowUpRight className="h-3.5 w-3.5 text-white/30 transition group-hover:text-naija-300" aria-hidden />
              </p>
              <p className="num mt-1 font-mono text-[13px] text-naija-300">{formatInt(state.population)}</p>
              <p className="mt-1 text-[10.5px] text-white/45">
                {formatPercent(state.share, 2)} of Nigeria · +{formatPercent(state.growthPct / 100, 1)}
                /yr
              </p>
            </Link>
          ))}
        </section>

        <section className="mt-12" aria-labelledby="table-heading">
          <h2 id="table-heading" className="text-[22px] font-semibold tracking-tight">
            The full ranking: 37 states and capitals
          </h2>
          <p className="mt-2 max-w-2xl text-[12.5px] leading-relaxed text-white/50">
            Density uses each state&apos;s land area; growth is the compound annual rate derived from
            the 2006 census and the NPC/NBS 2022 projection. Median age and fertility are zone-level
            NDHS 2023-24 estimates, labelled as modelled rather than official state statistics.
          </p>

          <div className="panel mt-5 overflow-x-auto">
            <table className="w-full min-w-[720px] border-collapse text-left">
              <caption className="sr-only">
                Population of every Nigerian state in 2026, with capital, zone, share of the national
                total, annual growth rate and density.
              </caption>
              <thead>
                <tr className="border-b border-line text-[10px] uppercase tracking-[0.14em] text-white/40">
                  <th scope="col" className="px-4 py-3 font-medium">#</th>
                  <th scope="col" className="px-4 py-3 font-medium">State</th>
                  <th scope="col" className="px-4 py-3 font-medium">Capital</th>
                  <th scope="col" className="px-4 py-3 font-medium">Zone</th>
                  <th scope="col" className="px-4 py-3 text-right font-medium">Population</th>
                  <th scope="col" className="px-4 py-3 text-right font-medium">Share</th>
                  <th scope="col" className="px-4 py-3 text-right font-medium">Growth / yr</th>
                  <th scope="col" className="px-4 py-3 text-right font-medium">/km²</th>
                </tr>
              </thead>
              <tbody className="num text-[12.5px]">
                {states.map((state) => (
                  <tr key={state.slug} className="border-b border-line/60 last:border-0 hover:bg-white/[0.02]">
                    <td className="px-4 py-2.5 font-mono text-[11px] text-white/35">{state.rank}</td>
                    <th scope="row" className="px-4 py-2.5 text-left font-medium text-white/85">
                      <Link href={`/states/${state.slug}`} className="hover:text-naija-300">
                        {state.name}
                      </Link>
                    </th>
                    <td className="px-4 py-2.5 text-white/55">{state.capital}</td>
                    <td className="px-4 py-2.5 text-white/50">{state.zone}</td>
                    <td className="px-4 py-2.5 text-right font-mono text-naija-200/90">
                      {formatInt(state.population)}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-white/60">
                      {formatPercent(state.share, 2)}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-white/60">
                      +{formatPercent(state.growthPct / 100, 1)}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-white/60">
                      {formatInt(state.density)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="mt-12" aria-labelledby="zones-heading">
          <h2 id="zones-heading" className="text-[22px] font-semibold tracking-tight">
            By geopolitical zone
          </h2>
          <div className="mt-4 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {zones.map((zone) => (
              <div key={zone.zone} className="panel p-4">
                <div className="flex items-baseline justify-between">
                  <h3 className="text-[13.5px] font-semibold text-white">{zone.zone}</h3>
                  <span className="num font-mono text-[11px] text-naija-300">
                    {formatCompact(zone.population)}
                  </span>
                </div>
                <p className="mt-1 text-[11px] text-white/45">
                  {zone.members.length} states · {formatPercent(zone.population / national, 1)} of
                  Nigeria · +{formatPercent(zone.growth / 100, 1)}/yr weighted
                </p>
                <ul className="mt-3 flex flex-wrap gap-1.5">
                  {zone.members.map((state) => (
                    <li key={state.slug}>
                      <Link
                        href={`/states/${state.slug}`}
                        className="inline-block rounded-full border border-line px-2 py-0.5 text-[11px] text-white/60 hover:border-line-strong hover:text-naija-300"
                      >
                        {state.name}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>

        <section className="mt-12 grid gap-4 lg:grid-cols-2" aria-labelledby="notes-heading">
          <div className="panel p-6">
            <h2 id="notes-heading" className="text-[18px] font-semibold tracking-tight">
              Reading the numbers honestly
            </h2>
            <ul className="mt-3 space-y-2.5 text-[12.5px] leading-relaxed text-white/55">
              <li>
                <strong className="text-white/80">The largest states:</strong>{" "}
                {top.map((state) => state.name).join(", ")} — together{" "}
                {formatPercent(top.reduce((sum, state) => sum + state.share, 0), 1)} of the national
                total.
              </li>
              <li>
                <strong className="text-white/80">The smallest:</strong>{" "}
                {bottom.reverse().map((state) => `${state.name} (${formatCompact(state.population)})`).join(", ")}.
              </li>
              <li>
                <strong className="text-white/80">No census since 2006.</strong> State shares come
                from a 2022 projection built on a disputed 2006 base; some state governments publish
                materially higher figures (Lagos in particular). Treat every state count as an
                estimate with a wide interval.
              </li>
              <li>
                <strong className="text-white/80">The 37 rows always reconcile.</strong> They are
                rescaled to the national ensemble, so their sum equals the ticker on the homepage.
              </li>
            </ul>
            <p className="mt-4 text-[12px] text-white/45">
              Method, weights and caveats:{" "}
              <Link href="/methodology" className="text-naija-300/90 hover:text-naija-200">
                methodology &amp; sources →
              </Link>
            </p>
          </div>

          <div className="panel p-6">
            <h2 className="text-[18px] font-semibold tracking-tight">Use the data</h2>
            <p className="mt-2 text-[12.5px] leading-relaxed text-white/55">
              The same table is available as JSON, with the server timestamp and anchor attached.
              Cite the confidence band and the anchor, not just the integer.
            </p>
            <ul className="mt-4 space-y-2 font-mono text-[11.5px]">
              <li>
                <a className="text-naija-300/90 hover:text-naija-200" href="/engine/population/states">
                  GET /api/v1/population/states
                </a>
              </li>
              <li>
                <a className="text-naija-300/90 hover:text-naija-200" href="/engine/population/zones">
                  GET /api/v1/population/zones
                </a>
              </li>
              <li>
                <a className="text-naija-300/90 hover:text-naija-200" href="/engine/data/provenance">
                  GET /api/v1/data/provenance
                </a>
              </li>
            </ul>
            <Link href="/" className="btn mt-5 inline-flex">
              Back to the national ticker
            </Link>
          </div>
        </section>
      </div>
    </>
  );
}
