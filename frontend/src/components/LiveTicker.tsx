"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, Gauge, Radio } from "lucide-react";
import type { LiveData } from "@/lib/types";
import { formatInt, formatPercent, formatRate, parseUtc, utcStamp } from "@/lib/format";

/**
 * FR-01: a 100 ms client-side ticker driven by the server's UTC anchor and a
 * per-second velocity — no polling, and every visitor converges on the same
 * figure regardless of timezone because anchor + velocity are absolute.
 */
export function LiveTicker({ live }: { live: LiveData }) {
  const [population, setPopulation] = useState(live.current_population);
  const arrivedAt = useRef(live.current_population);
  const [ticking, setTicking] = useState(false);

  useEffect(() => {
    arrivedAt.current = live.current_population;
    const serverNow = parseUtc(live.server_utc);
    const anchorMs = parseUtc(live.anchor_timestamp);
    // Defensive: if a timestamp is unparseable, keep the deterministic server
    // snapshot instead of rendering NaN-tinted text after hydration.
    if (!Number.isFinite(serverNow) || !Number.isFinite(anchorMs) || !Number.isFinite(live.net_per_second)) {
      return;
    }
    const offsetMs = serverNow - Date.now();
    const reduceMotion =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const interval = reduceMotion ? 1000 : 100;

    const tick = () => {
      const serverNow = Date.now() + offsetMs;
      const value =
        live.anchor_population + ((serverNow - anchorMs) / 1000) * live.net_per_second;
      setPopulation(value);
    };

    tick();
    setTicking(true);
    const id = window.setInterval(tick, interval);
    return () => window.clearInterval(id);
  }, [live]);

  const sinceArrival = Math.max(0, Math.round(population - arrivedAt.current));
  const low = population * (1 - live.confidence_margin);
  const high = population * (1 + live.confidence_margin);
  const milestone = live.next_milestone;

  return (
    <div className="relative">
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center gap-2 rounded-full border border-naija-400/30 bg-naija-500/10 px-3 py-1 font-mono text-[10px] uppercase tracking-[0.18em] text-naija-200">
          <Radio className="h-3 w-3" aria-hidden />
          Live ensemble estimate
        </span>
        <span className="chip">
          <span className="h-1.5 w-1.5 rounded-full bg-naija-400 animate-pulse-dot" aria-hidden />
          {ticking ? "streaming · 10 Hz" : "server snapshot"}
        </span>
        <span className="chip">
          {Math.round(live.ci_level * 100)}% interval · ±{formatPercent(live.confidence_margin)}
        </span>
      </div>

      <h1 className="mt-6 text-[13px] font-normal text-white/45">
        Estimated population of the Federal Republic of Nigeria
      </h1>

      <div className="relative">
        <div
          className="pointer-events-none absolute -inset-x-6 -top-10 h-40 bg-[radial-gradient(60%_100%_at_30%_0%,rgba(0,168,107,0.22),transparent_70%)]"
          aria-hidden
        />
        <p
          suppressHydrationWarning
          className="ticker-number relative mt-1 font-mono text-[clamp(2.45rem,7.3vw,5.9rem)] whitespace-nowrap font-semibold leading-[0.92] text-white glow-underline"
        >
          <span className="sr-only">
            Current estimated population {formatInt(population)}. {Math.round(live.ci_level * 100)}%
            interval plus or minus {formatPercent(live.confidence_margin)}, from{" "}
            {live.sources_count} dated sources.
          </span>
          <span aria-hidden="true">{formatInt(population)}</span>
        </p>
      </div>

      <div className="mt-7 flex flex-wrap items-center gap-x-6 gap-y-3">
        <div>
          <p className="label">{Math.round(live.ci_level * 100)}% interval</p>
          <p className="num mt-1 font-mono text-[13px] text-white/70">
            {formatInt(low)} <span className="text-white/45">—</span> {formatInt(high)}
          </p>
        </div>
        <div className="h-9 w-px bg-line" aria-hidden />
        <div>
          <p className="label">Net velocity</p>
          <p className="num mt-1 flex items-center gap-1 font-mono text-[13px] text-naija-300">
            <ArrowUpRight className="h-3.5 w-3.5" aria-hidden />
            +{formatRate(live.net_per_second)} / sec
          </p>
        </div>
        <div className="h-9 w-px bg-line" aria-hidden />
        <div>
          <p className="label">Since you arrived</p>
          <p suppressHydrationWarning className="num mt-1 font-mono text-[13px] text-white/70">
            +{formatInt(sinceArrival)}
          </p>
        </div>
      </div>

      <div className="mt-7 flex flex-wrap items-center gap-2 text-[11px] text-white/40">
        <span className="inline-flex items-center gap-1.5">
          <Gauge className="h-3.5 w-3.5 text-white/40" aria-hidden />
          Anchored {utcStamp(live.anchor_timestamp)}
        </span>
        <span className="text-white/20">·</span>
        <span>
          Next milestone <span className="num font-mono text-white/60">{formatInt(milestone.target)}</span> ·{" "}
          <span className="num font-mono text-white/60">{formatInt(milestone.remaining)}</span> to go
        </span>
        <span className="text-white/20">·</span>
        <span>
          {live.sources_count} dated sources · vintage {live.data_vintage ?? "—"}
        </span>
      </div>
    </div>
  );
}
