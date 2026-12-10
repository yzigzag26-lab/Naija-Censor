"use client";

import { useEffect, useState } from "react";
import { Baby, HeartPulse, PlaneTakeoff, TrendingUp } from "lucide-react";
import type { LiveData } from "@/lib/types";
import { formatInt, formatRate, formatSigned, parseUtc } from "@/lib/format";

type Vitals = { today: number; year: number };

const CARDS = [
  {
    key: "births",
    label: "Births",
    hint: "NDHS fertility → live flow",
    icon: Baby,
    tone: "text-naija-300",
    ring: "border-naija-400/25",
    signed: false,
  },
  {
    key: "deaths",
    label: "Deaths",
    hint: "NDHS / UN WPP mortality",
    icon: HeartPulse,
    tone: "text-rose-300",
    ring: "border-rose-300/20",
    signed: false,
  },
  {
    key: "net_migration",
    label: "Net migration",
    hint: "IOM DTM & border flows",
    icon: PlaneTakeoff,
    tone: "text-sky-300",
    ring: "border-sky-300/20",
    signed: true,
  },
  {
    key: "net_growth",
    label: "Net growth",
    hint: "births − deaths + migration",
    icon: TrendingUp,
    tone: "text-sand-300",
    ring: "border-sand-300/20",
    signed: true,
  },
] as const;

/**
 * FR-02. The server renders its own `today` / `year_to_date` counters, and the
 * client keeps those exact numbers for the hydration pass. Only after mount does
 * it start recomputing from the UTC clock, so SSR and the first client render can
 * never disagree (no `Invalid Date`, no timezone drift, no ICU formatting drift).
 */
export function VitalStatsGrid({ live }: { live: LiveData }) {
  const [elapsed, setElapsed] = useState<{ midnight: number; year: number } | null>(null);

  useEffect(() => {
    const serverNow = parseUtc(live.server_utc);
    if (!Number.isFinite(serverNow)) return;

    const offsetMs = serverNow - Date.now();
    const tick = () => {
      const now = Date.now() + offsetMs;
      const midnight = new Date(now);
      midnight.setUTCHours(0, 0, 0, 0);
      const yearStart = Date.UTC(midnight.getUTCFullYear(), 0, 1);
      setElapsed({
        midnight: Math.max(0, (now - midnight.getTime()) / 1000),
        year: Math.max(0, (now - yearStart) / 1000),
      });
    };

    tick();
    const id = window.setInterval(tick, 1000);
    return () => window.clearInterval(id);
  }, [live.server_utc]);

  const rates: Record<string, number> = {
    births: live.births_per_second,
    deaths: live.deaths_per_second,
    net_migration: live.net_migration_per_second,
    net_growth: live.net_per_second,
  };

  const serverValues: Record<string, Vitals> = {
    births: { today: live.today.births, year: live.year_to_date.births },
    deaths: { today: live.today.deaths, year: live.year_to_date.deaths },
    net_migration: { today: live.today.net_migration, year: live.year_to_date.net_migration },
    net_growth: { today: live.today.net_growth, year: live.year_to_date.net_growth },
  };

  const values: Record<string, Vitals> = elapsed
    ? {
        births: { today: elapsed.midnight * rates.births, year: elapsed.year * rates.births },
        deaths: { today: elapsed.midnight * rates.deaths, year: elapsed.year * rates.deaths },
        net_migration: {
          today: elapsed.midnight * rates.net_migration,
          year: elapsed.year * rates.net_migration,
        },
        net_growth: {
          today: elapsed.midnight * rates.net_growth,
          year: elapsed.year * rates.net_growth,
        },
      }
    : serverValues;

  return (
    <section aria-labelledby="vitals-heading">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">FR-02 · Vital dynamics</p>
          <h2 id="vitals-heading" className="mt-2 text-[21px] font-semibold tracking-tight">
            Today in Nigeria, second by second
          </h2>
        </div>
        <p className="max-w-sm text-right text-[11.5px] leading-relaxed text-white/45">
          Flows accrue from 00:00 UTC. Year-to-date figures reset on 1 January UTC.
        </p>
      </div>

      <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {CARDS.map((card) => {
          const Icon = card.icon;
          const value = values[card.key];
          return (
            <article
              key={card.key}
              className={`panel group relative overflow-hidden p-4 transition-colors hover:border-line-strong ${card.ring}`}
            >
              <div className="pointer-events-none absolute inset-0 bg-noise opacity-40" />
              <div className="relative flex items-start justify-between">
                <div>
                  <p className="label">{card.label}</p>
                  <p className="mt-1 text-[11px] text-white/45">{card.hint}</p>
                </div>
                <span className="rounded-lg border border-line bg-white/[0.03] p-1.5">
                  <Icon className={`h-4 w-4 ${card.tone}`} aria-hidden />
                </span>
              </div>

              <p
                suppressHydrationWarning
                className={`num mt-4 font-mono text-[27px] font-semibold leading-none ${card.tone}`}
              >
                {card.signed ? formatSigned(value.today) : formatInt(value.today)}
              </p>
              <p className="mt-1.5 font-mono text-[10px] uppercase tracking-[0.14em] text-white/40">
                today · UTC
              </p>

              <div className="mt-4 flex items-end justify-between border-t border-line pt-3">
                <div>
                  <p className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">This year</p>
                  <p
                    suppressHydrationWarning
                    className="num mt-0.5 font-mono text-[12.5px] text-white/65"
                  >
                    {card.signed ? formatSigned(value.year) : formatInt(value.year)}
                  </p>
                </div>
                <p className="num font-mono text-[10.5px] text-white/45">
                  {formatRate(rates[card.key], 3)}/s
                </p>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
