import type { Metadata } from "next";
import Link from "next/link";
import { Activity, ArrowRight, CircleAlert, Layers } from "lucide-react";
import { fetchDashboard, fetchMethodology } from "@/lib/api";
import { formatCompact, formatPercent, utcStamp } from "@/lib/format";
import { LiveTicker } from "@/components/LiveTicker";
import { CompositionDial } from "@/components/CompositionDial";
import { VitalStatsGrid } from "@/components/VitalStatsGrid";
import { ZoneStrip } from "@/components/ZoneStrip";
import { SourcesPanel } from "@/components/SourcesPanel";
import { StateExplorer } from "@/components/StateExplorer";
import { SignalsFeed } from "@/components/SignalsFeed";
import { MethodologyPreview } from "@/components/MethodologyPreview";
import { CensusGap } from "@/components/CensusGap";
import { PopulationExplainer, buildHomeFaq } from "@/components/PopulationExplainer";
import { JsonLd } from "@/components/JsonLd";
import { datasetLd, faqLd, itemListLd, type JsonLdObject } from "@/lib/seo";
import { slugify } from "@/lib/states-list";
import { pageMeta } from "@/lib/seo-meta";

export const dynamic = "force-dynamic";
export const revalidate = 0;

export const metadata: Metadata = pageMeta({
  title: "Nigeria Population 2026 — Live Counter, by State",
  description:
    "How many people live in Nigeria? A live, sourced estimate: births, deaths and migration per second, a published 95% interval, and a live population for all 36 states + FCT.",
  keywords: [
    "Nigeria population",
    "Nigeria population 2026",
    "population of Nigeria",
    "Nigeria population live",
    "Nigeria population clock",
    "how many people live in Nigeria",
    "Nigeria population by state",
    "Nigeria birth rate",
    "Nigeria census",
    "how many people live in Nigeria 2026",
  ],
  path: "/",
});

export default async function HomePage() {
  const [dashboard, methodology] = await Promise.all([fetchDashboard(), fetchMethodology()]);
  const { live, states, zones, news, sources } = dashboard;

  const ready = live && states && zones && news && sources && methodology;

  return (
    <>
      {ready && (
        <JsonLd
          data={
            [
              datasetLd(live, states),
              faqLd(buildHomeFaq(live, states.states, states.national_population)),
              itemListLd(
                [...states.states]
                  .sort((a, b) => (b.live_population ?? 0) - (a.live_population ?? 0))
                  .map((state) => ({ name: state.state_name, slug: slugify(state.state_name) })),
              ),
            ] satisfies JsonLdObject[]
          }
        />
      )}

      <div className="h-[2px] w-full bg-gradient-to-r from-naija-600 via-naija-300 to-naija-600" aria-hidden />

      {!ready ? (
        <EngineUnavailable />
      ) : (
        <>
          {/* ---------------- Hero / FR-01 ---------------- */}
          <section id="live" className="relative overflow-hidden border-b border-line">
            <div
              aria-hidden
              className="pointer-events-none absolute inset-0 bg-grid-faint bg-[size:72px_72px] opacity-[0.22] mask-fade-b"
            />
            <div className="shell relative grid items-start gap-10 py-12 lg:grid-cols-[1.62fr_1fr] lg:py-16">
              <LiveTicker live={live} />

              <div className="space-y-3 lg:pt-1">
                <CompositionDial members={methodology.members} />

                <div className="panel p-5">
                  <div className="flex items-center justify-between">
                    <p className="eyebrow">Calibration state</p>
                    <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-white/[0.03] px-2 py-0.5 font-mono text-[9.5px] uppercase tracking-[0.12em] text-white/45">
                      <span className={`h-1.5 w-1.5 rounded-full ${live.data_mode === "live" ? "bg-naija-400" : "bg-sand-300"}`} />
                      {live.data_mode === "live" ? "live sources" : "bundled snapshots"}
                    </span>
                  </div>

                  <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3">
                    <div>
                      <dt className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Ensemble</dt>
                      <dd className="num mt-0.5 font-mono text-[12.5px] text-white/80">
                        {formatCompact(methodology.anchor_population)}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">
                        {Math.round(methodology.ci_level * 100)}% interval
                      </dt>
                      <dd className="num mt-0.5 font-mono text-[12.5px] text-white/80">
                        ±{formatPercent(methodology.confidence_margin)}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Ensemble SD</dt>
                      <dd className="num mt-0.5 font-mono text-[12.5px] text-white/80">
                        {formatCompact(methodology.weighted_sd)}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Vintage</dt>
                      <dd className="num mt-0.5 font-mono text-[12.5px] text-white/80">
                        {live.data_vintage ?? "—"} · {methodology.members.length} sources
                      </dd>
                    </div>
                  </dl>

                  <p className="mt-4 line-clamp-2 border-t border-line pt-3 text-[10.5px] leading-relaxed text-white/45">
                    {live.calibration_notes ?? "Bootstrapped from the bundled ensemble snapshots."}
                  </p>

                  <div className="mt-3 flex items-center justify-between font-mono text-[9.5px] uppercase tracking-[0.12em] text-white/45">
                    <span>anchor {utcStamp(live.anchor_timestamp)}</span>
                    <Link href="/methodology" className="text-naija-300/80 hover:text-naija-200">
                      audit trail ↗
                    </Link>
                  </div>
                </div>
              </div>
            </div>
          </section>

          {/* ---------------- Vitals / FR-02 ---------------- */}
          <div className="shell space-y-14 py-12 lg:space-y-16 lg:py-14">
            <VitalStatsGrid live={live} />

            <CensusGap currentPopulation={live.anchor_population} />

            <div className="grid gap-4 lg:grid-cols-[1.55fr_1fr]">
              <ZoneStrip zones={zones} />
              <div className="space-y-4">
                <SourcesPanel sources={sources} />
                <div className="panel flex items-start gap-3 p-4">
                  <span className="rounded-lg border border-line bg-white/[0.03] p-1.5">
                    <Layers className="h-4 w-4 text-naija-300" aria-hidden />
                  </span>
                  <div>
                    <p className="text-[12px] font-medium text-white/80">Four dated sources, one number</p>
                    <p className="mt-1 text-[10.5px] leading-relaxed text-white/40">
                      UN WPP 2024 and the World Bank series carry the cohort curve; GRID3/WorldPop
                      v3.0 places people from satellite footprints; the official NPC/NBS projection
                      keeps the census baseline visible. Weights come from each source&apos;s
                      published uncertainty, not from a fixed political quota.
                    </p>
                  </div>
                </div>
              </div>
            </div>

            {/* ---------------- States / FR-05 ---------------- */}
            <div id="states" className="scroll-mt-24">
              <StateExplorer
                states={states.states}
                nationalPopulation={states.national_population}
                serverUtc={states.server_utc}
              />
            </div>

            {/* ---------------- Long-form explanation + FAQ ---------------- */}
            <PopulationExplainer
              live={live}
              states={states.states}
              national={states.national_population}
            />

            {/* ---------------- Signals / FR-04 ---------------- */}
            <div id="signals" className="scroll-mt-24">
              <SignalsFeed items={news.items} dataMode={news.data_mode} total={news.total} />
            </div>

            {/* ---------------- Methodology / FR-06 ---------------- */}
            <MethodologyPreview methodology={methodology} />

            {/* ---------------- CTA ---------------- */}
            <section className="panel relative overflow-hidden p-6 lg:p-8">
              <div
                aria-hidden
                className="pointer-events-none absolute inset-0 bg-[radial-gradient(70%_120%_at_80%_0%,rgba(0,168,107,0.16),transparent_65%)]"
              />
              <div className="relative flex flex-col gap-5 md:flex-row md:items-center md:justify-between">
                <div className="max-w-2xl">
                  <p className="eyebrow">For analysts &amp; newsrooms</p>
                  <h2 className="mt-2 text-[23px] font-semibold tracking-tight">
                    Cite the number — and the uncertainty around it.
                  </h2>
                  <p className="mt-2 text-[12.5px] leading-relaxed text-white/50">
                    Every response includes the server UTC, anchor timestamp, source vintage and
                    95% interval, so a figure can be reproduced and audited. The full JSON API is
                    documented and open.
                  </p>
                </div>
                <div className="flex shrink-0 flex-wrap gap-2">
                  <a href="/api-docs" target="_blank" rel="noreferrer" className="btn-primary !px-4 !py-2.5">
                    <Activity className="h-3.5 w-3.5" aria-hidden />
                    API reference
                  </a>
                  <a href="/engine/population/live" className="btn !px-4 !py-2.5">
                    Live JSON
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden />
                  </a>
                </div>
              </div>
            </section>
          </div>
        </>
      )}
    </>
  );
}

function EngineUnavailable() {
  return (
    <div className="shell flex min-h-[60vh] items-center justify-center py-20">
      <div className="panel max-w-lg p-7">
        <span className="inline-flex rounded-xl border border-danger/30 bg-danger/10 p-2">
          <CircleAlert className="h-5 w-5 text-danger" aria-hidden />
        </span>
        <h1 className="mt-4 text-[22px] font-semibold tracking-tight">Engine not reachable</h1>
        <p className="mt-2 text-[12.5px] leading-relaxed text-white/50">
          The Next.js frontend cannot reach the FastAPI service. Start the backend, then reload
          this page.
        </p>
        <pre className="mt-4 overflow-x-auto rounded-xl border border-line bg-ink-950/80 p-4 font-mono text-[11px] leading-relaxed text-naija-200">
{`cd backend
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000`}
        </pre>
        <p className="mt-3 text-[11px] leading-relaxed text-white/45">
          Set <code className="font-mono text-white/60">BACKEND_URL</code> if the API runs elsewhere.
        </p>
      </div>
    </div>
  );
}
