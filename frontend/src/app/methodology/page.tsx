import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, ArrowUpRight, ShieldCheck } from "lucide-react";
import { fetchCalibrationHistory, fetchLive, fetchMethodology } from "@/lib/api";
import { formatCompact, formatInt, formatPercent, utcStamp } from "@/lib/format";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Methodology",
  description:
    "The weighted-ensemble formula, active weights, confidence-interval derivation, verification gate and source datasets behind Nigeria's live population estimate.",
};

const ENDPOINTS = [
  { method: "GET", path: "/api/v1/population/live", note: "Ticker payload: server UTC, population, velocity, flows, CI" },
  { method: "GET", path: "/api/v1/population/states", note: "37 rows · ?zone= and ?sort= supported" },
  { method: "GET", path: "/api/v1/population/zones", note: "Six geopolitical zone rollups" },
  { method: "GET", path: "/api/v1/news/verified", note: "Paginated, verified signals only" },
  { method: "GET", path: "/api/v1/methodology", note: "This page as JSON" },
  { method: "GET", path: "/api/v1/sources/status", note: "Last ETL attempt per source" },
  { method: "POST", path: "/api/v1/internal/sync", note: "Protected cron/webhook trigger" },
];

export default async function MethodologyPage() {
  const [methodology, live, history] = await Promise.all([
    fetchMethodology(),
    fetchLive(),
    fetchCalibrationHistory(),
  ]);

  if (!methodology) {
    return (
      <div className="shell py-24">
        <div className="panel mx-auto max-w-lg p-7">
          <h1 className="text-[22px] font-semibold">Methodology unavailable</h1>
          <p className="mt-2 text-[12.5px] leading-relaxed text-white/50">
            The engine did not respond. Start the FastAPI backend and reload.
          </p>
          <Link href="/" className="btn mt-5 inline-flex">
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
            Back to live view
          </Link>
        </div>
      </div>
    );
  }

  const totalWeight = methodology.members.reduce((acc, member) => acc + member.weight, 0);
  const anchor = methodology.members.reduce((acc, member) => acc + member.value * member.weight, 0);

  return (
    <article className="shell max-w-4xl py-12 lg:py-16">
      <Link href="/" className="inline-flex items-center gap-2 text-[11.5px] text-white/45 hover:text-naija-300">
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
        Back to live estimate
      </Link>

      <p className="eyebrow mt-7">FR-06 · Methodology &amp; source transparency</p>
      <h1 className="mt-3 text-[clamp(1.9rem,4.4vw,2.9rem)] font-semibold leading-[1.06] tracking-tight">
        How Nigeria&apos;s live number is produced
      </h1>
      <p className="mt-4 max-w-2xl text-[13.5px] leading-relaxed text-white/55">
        Nigeria has not held a national census since 2006, when 140,431,790 people were counted. A
        single global projection cannot capture Eti-Osa&apos;s vertical growth, Kano&apos;s fertility
        or Borno&apos;s displacement. This platform fuses four Nigeria-specific models into one
        anchor and advances it with a measured vital velocity.
      </p>

      <div className="mt-6 flex flex-wrap gap-2">
        <span className="chip">Anchor {formatInt(methodology.anchor_population)}</span>
        <span className="chip">Weights sum {formatPercent(totalWeight, 0)}</span>
        <span className="chip">±{formatPercent(methodology.confidence_margin)} CI</span>
        <span className="chip">Calibrated {utcStamp(methodology.anchor_timestamp)}</span>
        {live && <span className="chip">Live: {formatInt(live.current_population)}</span>}
      </div>

      {/* Formula */}
      <section className="mt-10 space-y-3" aria-labelledby="formula">
        <h2 id="formula" className="text-[17px] font-semibold tracking-tight">
          1 · The calibration formula
        </h2>
        <div className="overflow-x-auto rounded-xl border border-line bg-ink-950/70 p-5">
          <pre className="font-mono text-[12px] leading-[1.9] text-naija-200">
            <code>{methodology.formula}</code>
          </pre>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="overflow-x-auto rounded-xl border border-line bg-ink-950/70 p-4">
            <p className="label mb-2">Velocity</p>
            <pre className="font-mono text-[11px] leading-relaxed text-white/70">
              <code>{methodology.velocity_formula}</code>
            </pre>
          </div>
          <div className="overflow-x-auto rounded-xl border border-line bg-ink-950/70 p-4">
            <p className="label mb-2">Live ticker</p>
            <pre className="font-mono text-[11px] leading-relaxed text-white/70">
              <code>{methodology.live_formula}</code>
            </pre>
          </div>
        </div>
        <p className="text-[11.5px] leading-relaxed text-white/40">
          31,536,000 is the number of seconds in a 365-day year. The anchor is recomputed whenever a
          calibration runs; the client never re-anchors, so all visitors converge on the same value
          for a given instant.
        </p>
      </section>

      {/* Weights */}
      <section className="mt-10" aria-labelledby="weights">
        <h2 id="weights" className="text-[17px] font-semibold tracking-tight">
          2 · Active ensemble members
        </h2>
        <p className="mt-1 text-[11.5px] text-white/40">
          Contribution = weight × member value. Anchor = Σ contributions = {formatCompact(anchor)}.
        </p>

        <div className="mt-4 overflow-x-auto rounded-xl border border-line">
          <table className="w-full min-w-[720px] border-collapse text-left">
            <thead>
              <tr className="border-b border-line bg-ink-900/60">
                {["Member", "Weight", "Value", "Contribution", "As of", "Source"].map((head) => (
                  <th
                    key={head}
                    scope="col"
                    className="px-3 py-2.5 font-mono text-[9.5px] uppercase tracking-[0.14em] text-white/45"
                  >
                    {head}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {methodology.members.map((member) => (
                <tr key={member.key} className="border-b border-line/60 align-top">
                  <td className="px-3 py-3">
                    <p className="text-[12px] font-medium text-white/80">{member.label}</p>
                    <p className="mt-0.5 text-[10.5px] leading-relaxed text-white/45">{member.method}</p>
                  </td>
                  <td className="num px-3 py-3 font-mono text-[11.5px] text-naija-200">
                    {formatPercent(member.weight, 0)}
                  </td>
                  <td className="num px-3 py-3 font-mono text-[11.5px] text-white/65">
                    {formatCompact(member.value)}
                  </td>
                  <td className="num px-3 py-3 font-mono text-[11.5px] text-white/45">
                    {formatCompact(member.contribution)}
                  </td>
                  <td className="px-3 py-3 font-mono text-[10.5px] text-white/40">{member.as_of}</td>
                  <td className="px-3 py-3">
                    <a
                      href={member.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-[10.5px] text-naija-300/80 hover:text-naija-200"
                    >
                      dataset
                      <ArrowUpRight className="h-2.5 w-2.5" aria-hidden />
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="bg-ink-900/40">
                <td className="px-3 py-2.5 text-[11px] font-medium text-white/60">Weighted anchor</td>
                <td className="num px-3 py-2.5 font-mono text-[11px] text-naija-200">
                  {formatPercent(totalWeight, 0)}
                </td>
                <td />
                <td className="num px-3 py-2.5 font-mono text-[11px] text-white/80">
                  {formatCompact(anchor)}
                </td>
                <td colSpan={2} />
              </tr>
            </tfoot>
          </table>
        </div>

        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          {methodology.members.map((member) => (
            <p key={member.key} className="rounded-lg border border-line bg-white/[0.015] px-3 py-2 text-[10.5px] leading-relaxed text-white/45">
              <span className="text-white/55">{member.label}:</span> {member.variance_note}
            </p>
          ))}
        </div>
      </section>

      {/* CI */}
      <section className="mt-10" aria-labelledby="ci">
        <h2 id="ci" className="text-[17px] font-semibold tracking-tight">
          3 · Uncertainty band
        </h2>
        <div className="panel mt-3 p-5">
          <p className="text-[12.5px] leading-relaxed text-white/55">{methodology.confidence_method}</p>
          <div className="mt-4 flex flex-wrap items-center gap-6">
            <div>
              <p className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Weighted SD</p>
              <p className="num mt-1 font-mono text-[15px] text-white/80">
                {formatCompact(methodology.weighted_sd)}
              </p>
            </div>
            <div>
              <p className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Published margin</p>
              <p className="num mt-1 font-mono text-[15px] text-naija-200">
                ±{formatPercent(methodology.confidence_margin)}
              </p>
            </div>
            {live && (
              <div>
                <p className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Current band</p>
                <p className="num mt-1 font-mono text-[15px] text-white/80">
                  {formatInt(live.confidence_band.low)} – {formatInt(live.confidence_band.high)}
                </p>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Vital assumptions */}
      <section className="mt-10" aria-labelledby="vitals">
        <h2 id="vitals" className="text-[17px] font-semibold tracking-tight">
          4 · Vital rates feeding the velocity
        </h2>
        <div className="panel mt-3 p-5">
          <dl className="grid gap-4 sm:grid-cols-3">
            <div>
              <dt className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Annual births</dt>
              <dd className="num mt-1 font-mono text-[16px] text-naija-200">
                {formatCompact(methodology.vital_assumptions.births)}
              </dd>
            </div>
            <div>
              <dt className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Annual deaths</dt>
              <dd className="num mt-1 font-mono text-[16px] text-rose-300">
                {formatCompact(methodology.vital_assumptions.deaths)}
              </dd>
            </div>
            <div>
              <dt className="text-[9.5px] uppercase tracking-[0.14em] text-white/40">Net migration</dt>
              <dd className="num mt-1 font-mono text-[16px] text-sky-300">
                {methodology.vital_assumptions.net_migration.toLocaleString()}
              </dd>
            </div>
          </dl>
          <p className="mt-4 border-t border-line pt-3 text-[11.5px] leading-relaxed text-white/45">
            {methodology.vital_assumptions.notes}
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {methodology.vital_assumptions.sources.map((source) => (
              <a
                key={source.url}
                href={source.url}
                target="_blank"
                rel="noreferrer"
                className="chip hover:border-naija-400/40 hover:text-naija-200"
              >
                {source.label}
              </a>
            ))}
          </div>
        </div>
      </section>

      {/* States */}
      <section className="mt-10" aria-labelledby="allocation">
        <h2 id="allocation" className="text-[17px] font-semibold tracking-tight">
          5 · State allocation
        </h2>
        <p className="mt-2 text-[12.5px] leading-relaxed text-white/55">
          {methodology.state_allocation_method}
        </p>
      </section>

      {/* Verification */}
      <section id="verification" className="mt-10 scroll-mt-24" aria-labelledby="verification-heading">
        <h2 id="verification-heading" className="text-[17px] font-semibold tracking-tight">
          6 · AI extraction &amp; verification gate
        </h2>
        <p className="mt-2 text-[12.5px] leading-relaxed text-white/55">
          {methodology.verification_policy}
        </p>
        <div className="mt-4 overflow-x-auto rounded-xl border border-line">
          <table className="w-full min-w-[560px] border-collapse text-left">
            <thead>
              <tr className="border-b border-line bg-ink-900/60">
                <th scope="col" className="px-3 py-2.5 font-mono text-[9.5px] uppercase tracking-[0.14em] text-white/45">
                  Schema field
                </th>
                <th scope="col" className="px-3 py-2.5 font-mono text-[9.5px] uppercase tracking-[0.14em] text-white/45">
                  Type / allowed values
                </th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(methodology.ai_extraction_schema).map(([key, value]) => (
                <tr key={key} className="border-b border-line/60">
                  <td className="px-3 py-2.5 font-mono text-[11px] text-naija-200/90">{key}</td>
                  <td className="px-3 py-2.5 text-[11px] text-white/50">{value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Guardrails */}
      <section className="mt-10" aria-labelledby="guardrails">
        <h2 id="guardrails" className="text-[17px] font-semibold tracking-tight">
          7 · Integrity guardrails
        </h2>
        <ul className="mt-3 space-y-2">
          {methodology.guardrails.map((guardrail) => (
            <li key={guardrail} className="flex items-start gap-2.5 text-[12px] leading-relaxed text-white/55">
              <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-naija-400" aria-hidden />
              {guardrail}
            </li>
          ))}
        </ul>
      </section>

      {/* Sync cadence */}
      <section className="mt-10" aria-labelledby="cadence">
        <h2 id="cadence" className="text-[17px] font-semibold tracking-tight">
          8 · Sync cadence
        </h2>
        <ul className="mt-3 divide-y divide-line rounded-xl border border-line">
          {Object.entries(methodology.sync_cadence).map(([source, cadence]) => (
            <li key={source} className="flex items-center justify-between gap-4 px-4 py-2.5">
              <span className="text-[12px] text-white/60">{source}</span>
              <span className="font-mono text-[10.5px] uppercase tracking-[0.1em] text-white/45">{cadence}</span>
            </li>
          ))}
        </ul>
      </section>

      {/* API */}
      <section className="mt-10" aria-labelledby="api">
        <h2 id="api" className="text-[17px] font-semibold tracking-tight">
          9 · REST API
        </h2>
        <ul className="mt-3 divide-y divide-line rounded-xl border border-line">
          {ENDPOINTS.map((endpoint) => (
            <li key={endpoint.path} className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center sm:gap-3">
              <span
                className={`w-12 shrink-0 rounded-md px-1.5 py-0.5 text-center font-mono text-[9px] uppercase tracking-wider ${
                  endpoint.method === "GET"
                    ? "bg-naija-500/10 text-naija-200"
                    : "bg-sand-300/10 text-sand-200"
                }`}
              >
                {endpoint.method}
              </span>
              <code className="font-mono text-[11px] text-white/70">{endpoint.path}</code>
              <span className="text-[10.5px] text-white/45 sm:ml-auto sm:text-right">{endpoint.note}</span>
            </li>
          ))}
        </ul>
      </section>

      {/* Audit trail */}
      <section className="mt-10" aria-labelledby="audit">
        <h2 id="audit" className="text-[17px] font-semibold tracking-tight">
          10 · Calibration audit trail
        </h2>
        <p className="mt-1 text-[11.5px] leading-relaxed text-white/45">
          Every change to the active ticker parameters is appended with its actor and reason — the
          model cannot be silently moved.
        </p>
        <div className="mt-3 overflow-x-auto rounded-xl border border-line">
          <table className="w-full min-w-[640px] border-collapse text-left">
            <thead>
              <tr className="border-b border-line bg-ink-900/60">
                {["When", "Actor", "Anchor", "Δ", "Reason"].map((head) => (
                  <th
                    key={head}
                    scope="col"
                    className="px-3 py-2.5 font-mono text-[9.5px] uppercase tracking-[0.14em] text-white/40"
                  >
                    {head}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {(history ?? []).map((row) => (
                <tr key={row.id} className="border-b border-line/60 align-top">
                  <td className="whitespace-nowrap px-3 py-2.5 font-mono text-[10.5px] text-white/45">
                    {utcStamp(row.created_at)}
                  </td>
                  <td className="px-3 py-2.5 font-mono text-[10.5px] text-white/60">{row.actor}</td>
                  <td className="num whitespace-nowrap px-3 py-2.5 font-mono text-[10.5px] text-white/65">
                    {row.new_anchor ? formatCompact(row.new_anchor) : "—"}
                  </td>
                  <td className="num px-3 py-2.5 font-mono text-[10.5px] text-naija-300">
                    {row.delta ? `${row.delta > 0 ? "+" : ""}${formatInt(row.delta)}` : "—"}
                  </td>
                  <td className="max-w-[320px] px-3 py-2.5 text-[10.5px] leading-relaxed text-white/40">
                    {row.reason ?? "—"}
                  </td>
                </tr>
              ))}
              {(!history || history.length === 0) && (
                <tr>
                  <td colSpan={5} className="px-3 py-6 text-center text-[11px] text-white/40">
                    No calibrations recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Sources */}
      <section className="mt-10" aria-labelledby="sources">
        <h2 id="sources" className="text-[17px] font-semibold tracking-tight">
          11 · Source datasets
        </h2>
        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          {methodology.source_links.map((source) => (
            <a
              key={source.url}
              href={source.url}
              target="_blank"
              rel="noreferrer"
              className="group flex items-center justify-between gap-3 rounded-xl border border-line bg-white/[0.015] px-3.5 py-2.5 transition hover:border-naija-400/35 hover:bg-naija-500/[0.06]"
            >
              <span className="text-[11.5px] text-white/60 group-hover:text-white/85">{source.label}</span>
              <ArrowUpRight className="h-3 w-3 shrink-0 text-white/45 group-hover:text-naija-300" aria-hidden />
            </a>
          ))}
        </div>
      </section>

      <div className="mt-12 rounded-xl border border-line bg-ink-900/40 p-5">
        <p className="text-[11.5px] leading-relaxed text-white/40">
          <strong className="text-white/65">Cite responsibly.</strong> These are model estimates with
          a published uncertainty band, not enumeration results. When quoting, include the anchor
          timestamp and the ± margin from{" "}
          <a href="/engine/population/live" className="text-naija-300 hover:text-naija-200">
            /api/v1/population/live
          </a>
          . Bundled calibration snapshots are refreshed by the ingestion pipeline; the source
          timestamps above show exactly which snapshot is active.
        </p>
      </div>
    </article>
  );
}
