import type { Zone } from "@/lib/types";
import { ZONE_TONE, formatInt, formatPercent } from "@/lib/format";

export function ZoneStrip({ zones }: { zones: Zone[] }) {
  const max = Math.max(...zones.map((zone) => zone.population), 1);

  return (
    <section aria-labelledby="zones-heading" className="panel p-5">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <p className="eyebrow">Regional distribution</p>
          <h2 id="zones-heading" className="mt-2 text-[17px] font-semibold tracking-tight">
            Six geopolitical zones
          </h2>
        </div>
        <p className="text-[11px] text-white/45">Share of national anchor</p>
      </div>

      <ul className="mt-5 space-y-4">
        {zones.map((zone) => (
          <li key={zone.zone}>
            <div className="flex items-baseline justify-between gap-3">
              <span className="text-[12.5px] font-medium text-white/75">{zone.zone}</span>
              <span className="num font-mono text-[11px] text-white/50">
                {formatInt(zone.population)} · {formatPercent(zone.share_of_national, 1)}
              </span>
            </div>
            <div className="mt-1.5 h-[7px] w-full overflow-hidden rounded-full bg-white/[0.045]">
              <div
                className={`h-full rounded-full bg-gradient-to-r ${ZONE_TONE[zone.zone] ?? "from-naija-300 to-naija-600"}`}
                style={{ width: `${Math.max(4, (zone.population / max) * 100)}%` }}
                title={`${zone.zone}: ${formatInt(zone.population)}`}
              />
            </div>
            <div className="mt-1 flex gap-3 text-[10px] text-white/40">
              <span>{zone.states} states</span>
              <span>·</span>
              <span className="text-naija-300/70">+{zone.growth_rate_weighted.toFixed(2)}% / yr</span>
              {zone.avg_median_age !== null && (
                <>
                  <span>·</span>
                  <span>median age {zone.avg_median_age}</span>
                </>
              )}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
