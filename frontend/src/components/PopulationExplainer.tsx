import Link from "next/link";
import { ArrowRight } from "lucide-react";
import type { LiveData, StateRow } from "@/lib/types";
import { formatCompact, formatInt, formatPercent } from "@/lib/format";
import { slugify } from "@/lib/states-list";

/**
 * The long-form, crawlable explanation of the numbers above. Deliberately
 * server-rendered static text: it is what a search engine (and a first-time
 * visitor) needs in order to understand the ticker, and it is the visible
 * counterpart of the FAQPage structured data on this page.
 */
export function buildHomeFaq(live: LiveData, states: StateRow[], national: number) {
  const ranked = [...states].sort(
    (a, b) => (b.live_population ?? b.population_estimate) - (a.live_population ?? a.population_estimate),
  );
  const top = ranked.slice(0, 3);
  const birthsPerDay = Math.round(live.annual_flows.births / 365.25);
  const deathsPerDay = Math.round(live.annual_flows.deaths / 365.25);

  return [
    {
      q: "What is the population of Nigeria in 2026?",
      a: `Nigeria's population is estimated at ${formatInt(
        live.anchor_population,
      )} as of the current anchor, with a 95% confidence interval of ${formatInt(
        live.confidence_band.low,
      )} to ${formatInt(live.confidence_band.high)} (±${formatPercent(
        live.confidence_margin,
        2,
      )}). The figure is an inverse-variance ensemble of four dated sources — UN WPP 2024, World Bank SP.POP.TOTL, GRID3/WorldPop v3.0 and the NPC/NBS 2022 projection — not a census count.`,
    },
    {
      q: "How many people live in Nigeria right now?",
      a: `The live counter starts from the ensemble anchor and adds ${live.net_per_second.toFixed(
        4,
      )} people per second: about ${live.births_per_second.toFixed(
        3,
      )} births minus ${live.deaths_per_second.toFixed(3)} deaths plus net migration. At this moment that puts the estimate at ${formatInt(
        live.current_population,
      )}. Every visitor sees the same value for the same UTC second because the client never re-anchors.`,
    },
    {
      q: "How many babies are born in Nigeria each day?",
      a: `UN WPP 2026 medium-variant flows imply roughly ${formatInt(
        birthsPerDay,
      )} births and ${formatInt(
        deathsPerDay,
      )} deaths per day, or ${live.births_per_second.toFixed(
        3,
      )} births and ${live.deaths_per_second.toFixed(
        3,
      )} deaths per second. Net migration is slightly negative, so net growth is about ${live.net_per_second.toFixed(
        3,
      )} people per second — around ${formatInt(Math.round(live.net_per_second * 86_400))} people a day.`,
    },
    {
      q: "Which Nigerian state has the largest population?",
      a: `${top
        .map(
          (state) =>
            `${state.state_name} (${formatCompact(
              state.live_population ?? state.population_estimate,
            )})`,
        )
        .join(", ")} lead the table. All 36 states and the Federal Capital Territory are listed on the population by state page, ranked from Kano to Bayelsa, and their figures always sum to the national total of ${formatInt(
        national,
      )}.`,
    },
    {
      q: "Has Nigeria held a census recently?",
      a: "No. The last national census was in 2006, when 140,431,790 people were counted. The planned 2023 census was postponed, so every current figure for Nigeria is a projection or a model estimate rather than an enumeration. That 20-year gap is why this platform refuses to publish a band narrower than ±2%.",
    },
    {
      q: "How accurate is this estimate?",
      a: `The published 95% interval is ±${formatPercent(
        live.confidence_margin,
        2,
      )} (${formatInt(live.confidence_band.low)} to ${formatInt(
        live.confidence_band.high,
      )}). It is derived from 20,000 Monte-Carlo draws across the source uncertainties, with a 1.2% shared floor added because the sources are correlated rather than independent. The interval reflects disagreement between published estimates, not sampling error — and it cannot honestly narrow until Nigeria is counted again.`,
    },
    {
      q: "Where does the data come from?",
      a: "Four dated, licensed sources: UN World Population Prospects 2024 (CC BY 3.0 IGO) for the cohort curve and vital flows; the World Bank SP.POP.TOTL series (CC BY 4.0) as a corroborating national total; GRID3/WorldPop v3.0 (CC BY 4.0) for the bottom-up settlement footprint, which carries the largest weight; and the NPC/NBS 2022 projection for the official census lineage and state baselines. Weights are inverse variance, capped at 45% for any single source.",
    },
    {
      q: "Why does this differ from the figure the Nigerian government publishes?",
      a: "The NPC/NBS projection inherits a disputed 2006 base and is a single series. This platform treats it as one voice among four, weights it by its published uncertainty (currently about 5%), and reconciles it with satellite-derived and international series. Where the two disagree, the page shows both — and the uncertainty band widens rather than hiding the disagreement.",
    },
  ];
}

export function PopulationExplainer({
  live,
  states,
  national,
}: {
  live: LiveData;
  states: StateRow[];
  national: number;
}) {
  const faq = buildHomeFaq(live, states, national);
  const ranked = [...states].sort(
    (a, b) => (b.live_population ?? b.population_estimate) - (a.live_population ?? a.population_estimate),
  );
  const top = ranked.slice(0, 6);

  return (
    <section id="faq" className="scroll-mt-24" aria-labelledby="faq-heading">
      <div className="grid gap-4 lg:grid-cols-[1fr_1.25fr]">
        <div className="panel p-6 lg:p-7">
          <p className="eyebrow">Nigeria population · 2026</p>
          <h2 id="faq-heading" className="mt-2 text-[24px] font-semibold tracking-tight lg:text-[28px]">
            How many people live in Nigeria?
          </h2>
          <p className="mt-3 text-[13px] leading-relaxed text-white/60">
            About <strong className="font-semibold text-white">{formatInt(live.current_population)}</strong>{" "}
            people, ±{formatPercent(live.confidence_margin, 2)} — an estimate built from four dated
            sources rather than a single projection. Nigeria counted 140,431,790 people in 2006 and
            has not held a census since, so any number with more certainty than this one is overselling
            itself.
          </p>

          <h3 className="mt-6 text-[13px] font-semibold uppercase tracking-[0.12em] text-white/70">
            The six largest states
          </h3>
          <ul className="mt-3 space-y-1.5">
            {top.map((state) => (
              <li key={state.state_code} className="flex items-baseline justify-between gap-3">
                <Link
                  href={`/states/${slugify(state.state_name)}`}
                  className="text-[12.5px] text-white/60 hover:text-naija-300"
                >
                  {state.state_name}
                </Link>
                <span className="num font-mono text-[11.5px] text-white/45">
                  {formatInt(state.live_population ?? state.population_estimate)}
                </span>
              </li>
            ))}
          </ul>
          <Link
            href="/states"
            className="mt-4 inline-flex items-center gap-1.5 text-[12px] font-medium text-naija-300/90 hover:text-naija-200"
          >
            All 36 states + FCT, ranked
            <ArrowRight className="h-3.5 w-3.5" aria-hidden />
          </Link>

          <p className="mt-6 border-t border-line pt-4 text-[11px] leading-relaxed text-white/40">
            Sources: UN WPP 2024 · World Bank · GRID3/WorldPop v3.0 · NPC/NBS 2022. Read the{" "}
            <Link href="/methodology" className="text-naija-300/80 hover:text-naija-200">
              methodology
            </Link>{" "}
            or{" "}
            <Link href="/about" className="text-naija-300/80 hover:text-naija-200">
              about this project
            </Link>
            .
          </p>
        </div>

        <div className="panel p-6 lg:p-7">
          <h3 className="text-[13px] font-semibold uppercase tracking-[0.12em] text-white/70">
            Frequently asked questions
          </h3>
          <div className="mt-3 divide-y divide-line">
            {faq.map((item) => (
              <details key={item.q} className="group py-3 first:pt-1 last:pb-0">
                <summary className="flex cursor-pointer list-none items-start justify-between gap-3 text-[13px] font-medium text-white/85 hover:text-white [&::-webkit-details-marker]:hidden">
                  <h4 className="text-[13px] font-medium">{item.q}</h4>
                  <span
                    aria-hidden
                    className="mt-0.5 shrink-0 font-mono text-[13px] text-naija-300/80 transition group-open:rotate-45"
                  >
                    +
                  </span>
                </summary>
                <p className="mt-2 text-[12.5px] leading-relaxed text-white/55">{item.a}</p>
              </details>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
