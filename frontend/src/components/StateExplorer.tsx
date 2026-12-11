"use client";

import { useDeferredValue, useEffect, useMemo, useState } from "react";
import { ArrowDown, ArrowUp, ChevronDown, Download, Radio, Search } from "lucide-react";
import type { StateRow } from "@/lib/types";
import { formatInt, formatPercent, formatRate, parseUtc } from "@/lib/format";
import { slugify } from "@/lib/states-list";

type SortKey =
  | "state_name"
  | "population_estimate"
  | "annual_growth_rate"
  | "density_per_km2"
  | "median_age"
  | "fertility_rate"
  | "share_of_national";

const ZONES = [
  "All zones",
  "North West",
  "North East",
  "North Central",
  "South West",
  "South East",
  "South South",
];

const COLUMNS: { key: SortKey; label: string; align?: "right"; className?: string }[] = [
  { key: "state_name", label: "State" },
  { key: "population_estimate", label: "Population · live", align: "right" },
  { key: "share_of_national", label: "Share", className: "hidden md:table-cell" },
  { key: "annual_growth_rate", label: "Growth", align: "right" },
  { key: "density_per_km2", label: "/km²", align: "right", className: "hidden lg:table-cell" },
  { key: "median_age", label: "Median age", align: "right", className: "hidden xl:table-cell" },
  { key: "fertility_rate", label: "TFR", align: "right", className: "hidden xl:table-cell" },
];

export function StateExplorer({
  states,
  nationalPopulation,
  serverUtc,
}: {
  states: StateRow[];
  nationalPopulation: number;
  serverUtc?: string | null;
}) {
  const [query, setQuery] = useState("");
  // Seconds elapsed since the server snapshot, applied identically to every row
  // so the live state counts keep summing to the live national ticker.
  const [elapsed, setElapsed] = useState(0);
  const [zone, setZone] = useState("All zones");
  const [sort, setSort] = useState<{ key: SortKey; dir: "asc" | "desc" }>({
    key: "population_estimate",
    dir: "desc",
  });
  const [expanded, setExpanded] = useState<string | null>(null);
  const deferredQuery = useDeferredValue(query);

  useEffect(() => {
    const snapshot = parseUtc(serverUtc ?? states[0]?.anchor_timestamp);
    if (!Number.isFinite(snapshot)) return;
    const offset = snapshot - Date.now();
    const reduceMotion =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const tick = () => setElapsed(Math.max(0, (Date.now() + offset - snapshot) / 1000));
    tick();
    const id = window.setInterval(tick, reduceMotion ? 5000 : 1000);
    return () => window.clearInterval(id);
  }, [serverUtc, states]);

  const liveOf = (state: StateRow) =>
    (state.live_population ?? state.population_estimate) + elapsed * (state.net_per_second ?? 0);

  const maxDensity = useMemo(
    () => Math.max(...states.map((state) => state.density_per_km2 ?? 0), 1),
    [states],
  );
  const maxShare = useMemo(
    () => Math.max(...states.map((state) => state.share_of_national), 0.0001),
    [states],
  );

  const rows = useMemo(() => {
    const needle = deferredQuery.trim().toLowerCase();
    const filtered = states.filter((state) => {
      const matchesZone = zone === "All zones" || state.geopolitical_zone === zone;
      if (!matchesZone) return false;
      if (!needle) return true;
      return (
        state.state_name.toLowerCase().includes(needle) ||
        state.state_code.toLowerCase().includes(needle) ||
        (state.capital ?? "").toLowerCase().includes(needle) ||
        state.geopolitical_zone.toLowerCase().includes(needle)
      );
    });

    return [...filtered].sort((a, b) => {
      const av = a[sort.key];
      const bv = b[sort.key];
      if (typeof av === "string" || typeof bv === "string") {
        const cmp = String(av ?? "").localeCompare(String(bv ?? ""));
        return sort.dir === "asc" ? cmp : -cmp;
      }
      const cmp = (av ?? -Infinity) - (bv ?? -Infinity);
      return sort.dir === "asc" ? cmp : -cmp;
    });
  }, [states, zone, deferredQuery, sort]);

  function toggleSort(key: SortKey) {
    setSort((current) =>
      current.key === key
        ? { key, dir: current.dir === "asc" ? "desc" : "asc" }
        : { key, dir: key === "state_name" ? "asc" : "desc" },
    );
  }

  function exportCsv() {
    const header = [
      "code",
      "state",
      "capital",
      "zone",
      "population_estimate",
      "share_of_national",
      "annual_growth_rate_pct",
      "fertility_rate",
      "median_age",
      "land_area_km2",
      "density_per_km2",
      "census_2006",
      "npc_2022_projection",
      "growth_source",
      "net_per_second",
      "live_population_at_snapshot",
    ].join(",");
    const body = rows
      .map((state) =>
        [
          state.state_code,
          `"${state.state_name}"`,
          `"${state.capital ?? ""}"`,
          `"${state.geopolitical_zone}"`,
          state.population_estimate,
          state.share_of_national,
          state.annual_growth_rate,
          state.fertility_rate ?? "",
          state.median_age ?? "",
          state.land_area_km2 ?? "",
          state.density_per_km2 ?? "",
          state.census_2006_population ?? "",
          state.projection_2022_population ?? "",
          `"${state.growth_source ?? ""}"`,
          state.net_per_second,
          state.live_population ?? state.population_estimate,
        ].join(","),
      )
      .join("\n");
    const blob = new Blob([`${header}\n${body}\n`], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `naijacensor-states-${new Date().toISOString().slice(0, 10)}.csv`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  const filteredPopulation = rows.reduce((acc, state) => acc + liveOf(state), 0);

  return (
    <section aria-labelledby="states-heading" className="panel overflow-hidden">
      <div className="flex flex-col gap-4 border-b border-line p-5 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="eyebrow">FR-05 · State explorer</p>
          <h2 id="states-heading" className="mt-2 text-[21px] font-semibold tracking-tight">
            36 states + FCT
          </h2>
          <p className="mt-1 max-w-xl text-[11.5px] leading-relaxed text-white/40">
            Each state counts live from its share of the national ensemble, at its own growth
            rate. The 37 live figures always sum to the national ticker. Sort, filter or export.
          </p>
        </div>

        <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
          <label className="relative block">
            <span className="sr-only">Search states</span>
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-white/40"
              aria-hidden
            />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search state, capital or code"
              className="w-full rounded-full border border-line bg-ink-900/80 py-2 pl-9 pr-3 text-[12px] text-white placeholder:text-white/45 focus:border-naija-400/40 focus:outline-none sm:w-[248px]"
            />
          </label>
          <button type="button" onClick={exportCsv} className="btn !py-2" title="Export the filtered view as CSV">
            <Download className="h-3.5 w-3.5" aria-hidden />
            CSV
          </button>
        </div>
      </div>

      <div className="scroll-fade flex gap-1.5 overflow-x-auto border-b border-line px-5 py-3">
        {ZONES.map((option) => (
          <button
            key={option}
            type="button"
            onClick={() => setZone(option)}
            aria-pressed={zone === option}
            className={`shrink-0 rounded-full border px-3 py-1.5 text-[11.5px] font-medium transition ${
              zone === option
                ? "border-naija-400/50 bg-naija-500/15 text-naija-100"
                : "border-line bg-white/[0.02] text-white/50 hover:border-line-strong hover:text-white/80"
            }`}
          >
            {option}
          </button>
        ))}
        <span className="ml-auto hidden shrink-0 items-center gap-2 self-center font-mono text-[10px] uppercase tracking-[0.14em] text-white/50 sm:flex">
          <span className="inline-flex items-center gap-1.5 text-naija-200">
            <span className="h-1.5 w-1.5 rounded-full bg-naija-400 animate-pulse-dot" aria-hidden />
            live · 1 Hz
          </span>
          <span className="num text-white/40">
            {rows.length} of {states.length} · {formatInt(filteredPopulation)}
          </span>
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[620px] border-collapse text-left">
          <caption className="sr-only">
            Estimated population, growth, density and fertility for Nigerian states
          </caption>
          <thead>
            <tr className="border-b border-line bg-ink-900/50">
              <th scope="col" className="w-8 px-3 py-2.5 font-mono text-[9.5px] uppercase tracking-[0.14em] text-white/40">
                #
              </th>
              {COLUMNS.map((column) => {
                const active = sort.key === column.key;
                return (
                  <th
                    key={column.key}
                    scope="col"
                    className={`px-3 py-2.5 ${column.className ?? ""} ${
                      column.align === "right" ? "text-right" : "text-left"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => toggleSort(column.key)}
                      aria-label={`Sort by ${column.label}`}
                      className={`inline-flex items-center gap-1 font-mono text-[9.5px] uppercase tracking-[0.14em] transition ${
                        active ? "text-naija-200" : "text-white/45 hover:text-white/70"
                      } ${column.align === "right" ? "flex-row-reverse" : ""}`}
                    >
                      {column.label}
                      {active ? (
                        sort.dir === "asc" ? (
                          <ArrowUp className="h-2.5 w-2.5" aria-hidden />
                        ) : (
                          <ArrowDown className="h-2.5 w-2.5" aria-hidden />
                        )
                      ) : (
                        <span className="h-2.5 w-2.5" aria-hidden />
                      )}
                    </button>
                  </th>
                );
              })}
              <th scope="col" className="w-10 px-2 py-2.5">
                <span className="sr-only">Details</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((state, index) => {
              const isOpen = expanded === state.state_code;
              const densityWidth = Math.max(
                3,
                ((state.density_per_km2 ?? 0) / maxDensity) * 100,
              );
              return (
                <StateRowView
                  key={state.state_code}
                  state={state}
                  index={index}
                  isOpen={isOpen}
                  densityWidth={densityWidth}
                  maxShare={maxShare}
                  livePopulation={liveOf(state)}
                  onToggle={() =>
                    setExpanded((current) => (current === state.state_code ? null : state.state_code))
                  }
                />
              );
            })}
            {rows.length === 0 && (
              <tr>
                <td colSpan={9} className="px-5 py-10 text-center text-[12.5px] text-white/40">
                  No state matches “{deferredQuery}” in {zone}.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <p className="border-t border-line px-5 py-3 font-mono text-[10px] uppercase tracking-[0.12em] text-white/45">
        Live: anchor + state rate × elapsed since the server snapshot · sum of the 37 live counts equals the national ticker · base is the NPC/NBS 2022 projection · TFR and median age are zone-level NDHS models
      </p>
    </section>
  );
}

function StateRowView({
  state,
  index,
  isOpen,
  densityWidth,
  maxShare,
  livePopulation,
  onToggle,
}: {
  state: StateRow;
  index: number;
  isOpen: boolean;
  densityWidth: number;
  maxShare: number;
  livePopulation: number;
  onToggle: () => void;
}) {
  return (
    <>
      <tr
        className={`row-hover cursor-pointer border-b border-line/60 ${isOpen ? "bg-white/[0.03]" : ""}`}
        onClick={onToggle}
      >
        <td className="px-3 py-2.5 font-mono text-[10px] text-white/45">{index + 1}</td>
        <td className="px-3 py-2.5">
          <div className="flex items-center gap-2.5">
            <span className="rounded-md border border-line bg-white/[0.03] px-1.5 py-0.5 font-mono text-[9.5px] tracking-wider text-white/40">
              {state.state_code}
            </span>
            <div className="min-w-0">
              {/* A plain anchor: the table is a data grid, and full-page
                  navigation keeps the route out of this client component's
                  hydration surface. */}
              <a
                href={`/states/${slugify(state.state_name)}`}
                onClick={(event) => event.stopPropagation()}
                className="block truncate text-[12.5px] font-medium text-white/90 hover:text-naija-300"
              >
                {state.state_name}
              </a>
              <p className="truncate text-[10px] text-white/45">
                {state.capital ?? "—"} · {state.geopolitical_zone}
              </p>
            </div>
          </div>
        </td>
        <td className="num px-3 py-2.5 text-right font-mono text-[12.5px] text-white/85">
          {formatInt(livePopulation)}
          <span className="ml-1.5 hidden align-middle font-mono text-[9px] text-naija-300/60 lg:inline">
            +{formatRate(state.net_per_second, 4)}/s
          </span>
        </td>
        <td className="hidden px-3 py-2.5 md:table-cell">
          <div className="flex items-center gap-2">
            <div className="h-1 w-16 overflow-hidden rounded-full bg-white/[0.06]">
              <div
                className="h-full rounded-full bg-gradient-to-r from-naija-400 to-naija-600"
                style={{ width: `${Math.max(3, (state.share_of_national / maxShare) * 100)}%` }}
              />
            </div>
            <span className="num font-mono text-[10.5px] text-white/45">
              {formatPercent(state.share_of_national, 2)}
            </span>
          </div>
        </td>
        <td className="px-3 py-2.5 text-right">
          <span className="num rounded-md bg-naija-500/10 px-1.5 py-0.5 font-mono text-[10.5px] text-naija-200">
            +{state.annual_growth_rate.toFixed(1)}%
          </span>
        </td>
        <td className="hidden px-3 py-2.5 lg:table-cell">
          <div className="flex items-center justify-end gap-2">
            <div className="h-1 w-12 overflow-hidden rounded-full bg-white/[0.06]">
              <div
                className="h-full rounded-full bg-gradient-to-r from-sand-300/70 to-sand-400"
                style={{ width: `${densityWidth}%` }}
              />
            </div>
            <span className="num w-14 text-right font-mono text-[11px] text-white/60">
              {formatInt(state.density_per_km2)}
            </span>
          </div>
        </td>
        <td className="num hidden px-3 py-2.5 text-right font-mono text-[11px] text-white/55 xl:table-cell">
          {state.median_age?.toFixed(1) ?? "—"}
        </td>
        <td className="num hidden px-3 py-2.5 text-right font-mono text-[11px] text-white/55 xl:table-cell">
          {state.fertility_rate?.toFixed(1) ?? "—"}
        </td>
        <td className="px-2 py-2.5 text-right">
          <button
            type="button"
            onClick={(event) => {
              event.stopPropagation();
              onToggle();
            }}
            aria-expanded={isOpen}
            aria-label={`${isOpen ? "Hide" : "Show"} details for ${state.state_name}`}
            className="rounded-md p-1 text-white/40 transition hover:bg-white/[0.05] hover:text-white/70"
          >
            <ChevronDown className={`h-3.5 w-3.5 transition ${isOpen ? "rotate-180" : ""}`} aria-hidden />
          </button>
        </td>
      </tr>

      {isOpen && (
        <tr className="border-b border-line bg-ink-900/60">
          <td colSpan={9} className="px-5 py-4">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              <Fact label="2006 census" value={formatInt(state.census_2006_population)} />
              <Fact
                label="NPC 2022 projection"
                value={formatInt(state.projection_2022_population)}
              />
              <Fact
                label="Land area"
                value={state.land_area_km2 ? `${formatInt(state.land_area_km2)} km²` : "—"}
              />
              <Fact
                label="Live rate"
                value={`+${formatRate(state.net_per_second, 4)} people/s`}
              />
              <Fact label="Density" value={`${formatInt(state.density_per_km2)} / km²`} />
              <Fact
                label="Share of Nigeria"
                value={formatPercent(state.share_of_national, 2)}
              />
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2 text-[10.5px] text-white/45">
              <span className="chip">Zone · {state.geopolitical_zone}</span>
              <span className="chip">TFR {state.fertility_rate?.toFixed(1) ?? "—"}</span>
              <span className="chip">Median age {state.median_age?.toFixed(1) ?? "—"}</span>
              <a
                href={`/engine/population/states/${state.state_code}`}
                target="_blank"
                rel="noreferrer"
                className="ml-auto font-mono text-[10px] uppercase tracking-[0.12em] text-naija-300/80 hover:text-naija-200"
              >
                JSON profile ↗
              </a>
            </div>
            <p className="mt-3 text-[10.5px] leading-relaxed text-white/40">
              {state.source_tag}
              {state.growth_source ? ` · ${state.growth_source}` : ""}
            </p>
          </td>
        </tr>
      )}
    </>
  );
}

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">{label}</p>
      <p className="num mt-1 font-mono text-[12.5px] text-white/75">{value}</p>
    </div>
  );
}
