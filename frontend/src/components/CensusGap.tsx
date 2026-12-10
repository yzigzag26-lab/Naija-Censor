import { ArrowUpRight } from "lucide-react";
import { formatCompact, formatInt, formatPercent } from "@/lib/format";

const CENSUS_2006 = 140_431_790;
const CENSUS_YEAR = 2006;

export function CensusGap({ currentPopulation }: { currentPopulation: number }) {
  const delta = currentPopulation - CENSUS_2006;
  const growth = delta / CENSUS_2006;
  const censusWidth = Math.max(18, (CENSUS_2006 / currentPopulation) * 100);
  const years = new Date().getUTCFullYear() - CENSUS_YEAR;

  return (
    <section aria-labelledby="gap-heading" className="panel relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0 bg-noise opacity-40" aria-hidden />
      <div className="relative grid gap-6 p-5 lg:grid-cols-[1.05fr_1.35fr_auto] lg:items-center lg:gap-8">
        <div>
          <p className="eyebrow">The {years}-year census gap</p>
          <h2 id="gap-heading" className="mt-2 text-[19px] font-semibold tracking-tight">
            Counting a country that hasn&apos;t been counted
          </h2>
          <p className="mt-1.5 max-w-sm text-[11.5px] leading-relaxed text-white/50">
            Global population clocks extrapolate a 2006 headcount. This engine re-anchors with
            satellite rooftops, identity registries and displacement flows.
          </p>
        </div>

        <div className="space-y-3.5">
          <div>
            <div className="flex items-baseline justify-between gap-3">
              <span className="text-[11px] text-white/50">NPC census · {CENSUS_YEAR}</span>
              <span className="num font-mono text-[11.5px] text-white/65">{formatInt(CENSUS_2006)}</span>
            </div>
            <div className="mt-1.5 h-[9px] overflow-hidden rounded-full bg-white/[0.05]">
              <div
                className="h-full rounded-full bg-gradient-to-r from-white/25 to-white/40"
                style={{ width: `${censusWidth}%` }}
              />
            </div>
          </div>

          <div>
            <div className="flex items-baseline justify-between gap-3">
              <span className="text-[11px] text-white/50">Ensemble anchor · today</span>
              <span className="num font-mono text-[11.5px] text-naija-200">{formatInt(currentPopulation)}</span>
            </div>
            <div className="mt-1.5 h-[9px] overflow-hidden rounded-full bg-white/[0.05]">
              <div className="h-full w-full rounded-full bg-gradient-to-r from-naija-600 via-naija-500 to-naija-300" />
            </div>
          </div>
        </div>

        <div className="flex items-center justify-between gap-6 border-t border-line pt-4 lg:block lg:border-l lg:border-t-0 lg:pl-7 lg:pt-0">
          <div>
            <p className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Uncounted growth</p>
            <p className="num mt-1 flex items-center justify-end gap-1 font-mono text-[22px] font-semibold text-naija-200 lg:justify-start">
              <ArrowUpRight className="h-4 w-4" aria-hidden />
              {formatCompact(delta)}
            </p>
          </div>
          <p className="num font-mono text-[12px] text-white/55 lg:mt-1">
            +{formatPercent(growth, 1)} since {CENSUS_YEAR}
          </p>
        </div>
      </div>
    </section>
  );
}
