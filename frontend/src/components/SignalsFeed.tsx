"use client";

import { useMemo, useState } from "react";
import { ArrowUpRight, BadgeCheck, ShieldQuestion } from "lucide-react";
import type { NewsItem } from "@/lib/types";
import { CATEGORY_LABELS, formatCompact, formatPercent, utcStamp } from "@/lib/format";

const FILTERS = ["All", "NIN_TOTAL", "BIRTH_REGISTRY", "CENSUS", "MIGRATION", "STATE_ESTIMATE", "OTHER"];

function hostOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "source";
  }
}

export function SignalsFeed({
  items,
  dataMode,
  total,
}: {
  items: NewsItem[];
  dataMode: "live" | "bundled";
  total: number;
}) {
  const [filter, setFilter] = useState("All");

  const visible = useMemo(
    () => (filter === "All" ? items : items.filter((item) => item.metric_category === filter)),
    [items, filter],
  );

  return (
    <section aria-labelledby="signals-heading" className="panel overflow-hidden">
      <div className="flex flex-col gap-4 border-b border-line p-5 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="eyebrow">FR-04 · Verified signals</p>
          <h2 id="signals-heading" className="mt-2 text-[21px] font-semibold tracking-tight">
            Institutional &amp; news intelligence
          </h2>
          <p className="mt-1 max-w-xl text-[11.5px] leading-relaxed text-white/40">
            Gemini extracts quantitative claims from NPC, NIMC and NBS releases plus curated news.
            Only high-trust domains clear the verification gate — nothing here moves the ticker
            automatically.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`chip ${
              dataMode === "bundled"
                ? "!border-sand-300/25 !bg-sand-300/[0.06] !text-sand-200"
                : "!border-naija-400/30 !bg-naija-500/10 !text-naija-200"
            }`}
          >
            {dataMode === "bundled" ? "Bundled sample signals" : "Live ingestion active"}
          </span>
          <span className="chip">{total} verified</span>
        </div>
      </div>

      <div className="scroll-fade flex gap-1.5 overflow-x-auto border-b border-line px-5 py-3">
        {FILTERS.map((option) => (
          <button
            key={option}
            type="button"
            onClick={() => setFilter(option)}
            aria-pressed={filter === option}
            className={`shrink-0 rounded-full border px-3 py-1.5 text-[11.5px] font-medium transition ${
              filter === option
                ? "border-naija-400/50 bg-naija-500/15 text-naija-100"
                : "border-line bg-white/[0.02] text-white/50 hover:border-line-strong hover:text-white/80"
            }`}
          >
            {option === "All" ? "All signals" : CATEGORY_LABELS[option] ?? option}
          </button>
        ))}
      </div>

      <ul className="divide-y divide-line">
        {visible.map((item) => {
          const credibility = item.credibility_score ?? 0;
          return (
            <li key={item.id} className="row-hover p-5">
              <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-md border border-line bg-white/[0.03] px-1.5 py-0.5 font-mono text-[9.5px] uppercase tracking-[0.1em] text-white/50">
                      {item.agency ?? "Other"}
                    </span>
                    <span className="chip !py-0.5 !text-[10px]">
                      {CATEGORY_LABELS[item.metric_category ?? "OTHER"] ?? item.metric_category}
                    </span>
                    {item.is_verified ? (
                      <span className="inline-flex items-center gap-1 rounded-full border border-naija-400/30 bg-naija-500/10 px-2 py-0.5 text-[10px] font-medium text-naija-200">
                        <BadgeCheck className="h-3 w-3" aria-hidden />
                        Verified
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-white/[0.03] px-2 py-0.5 text-[10px] text-white/40">
                        <ShieldQuestion className="h-3 w-3" aria-hidden />
                        Unverified
                      </span>
                    )}
                    <span className="font-mono text-[9.5px] uppercase tracking-[0.1em] text-white/45">
                      {item.trust_tier ?? "unknown"} · {item.extraction_engine ?? "—"}
                    </span>
                  </div>

                  <h3 className="mt-2.5 text-[14px] font-medium leading-snug text-white/90">
                    {item.headline}
                  </h3>
                  <p className="mt-1.5 max-w-3xl text-[12.5px] leading-relaxed text-white/50">
                    {item.ai_summary}
                  </p>

                  <div className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] text-white/40">
                    <a
                      href={item.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-white/45 hover:text-naija-300"
                    >
                      {hostOf(item.source_url)}
                      <ArrowUpRight className="h-2.5 w-2.5" aria-hidden />
                    </a>
                    <span>·</span>
                    <time dateTime={item.published_at ?? undefined}>{utcStamp(item.published_at)}</time>
                  </div>
                </div>

                <div className="flex shrink-0 items-end gap-5 md:flex-col md:items-end md:gap-2">
                  {item.extracted_value ? (
                    <div className="text-right">
                      <p className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">
                        Extracted value
                      </p>
                      <p className="num font-mono text-[17px] font-semibold text-white/85">
                        {formatCompact(item.extracted_value)}
                      </p>
                    </div>
                  ) : (
                    <div className="text-right">
                      <p className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Signal</p>
                      <p className="font-mono text-[12px] text-white/50">no headline figure</p>
                    </div>
                  )}
                  <div className="w-[104px] text-right">
                    <div className="flex items-center justify-between text-[9px] text-white/40">
                      <span>credibility</span>
                      <span className="num font-mono">{formatPercent(credibility, 0)}</span>
                    </div>
                    <div className="mt-1 h-1 overflow-hidden rounded-full bg-white/[0.07]">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-naija-500 to-naija-300"
                        style={{ width: `${Math.min(100, credibility * 100)}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            </li>
          );
        })}

        {visible.length === 0 && (
          <li className="px-5 py-10 text-center text-[12.5px] text-white/40">
            No verified signals in this category yet.
          </li>
        )}
      </ul>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line px-5 py-3">
        <p className="font-mono text-[10px] uppercase tracking-[0.12em] text-white/45">
          Gate: credibility ≥ 55% · official domain or admin approval
        </p>
        <a
          href="/methodology#verification"
          className="font-mono text-[10px] uppercase tracking-[0.12em] text-naija-300/80 hover:text-naija-200"
        >
          Verification policy ↗
        </a>
      </div>
    </section>
  );
}
