import Link from "next/link";
import { ArrowRight, ShieldCheck } from "lucide-react";
import type { Methodology } from "@/lib/types";
import { formatCompact, formatPercent } from "@/lib/format";

export function MethodologyPreview({ methodology }: { methodology: Methodology }) {
  return (
    <section aria-labelledby="method-heading" className="panel relative overflow-hidden p-6">
      <div className="pointer-events-none absolute inset-0 bg-noise opacity-40" />
      <div className="relative grid gap-8 lg:grid-cols-[1.15fr_1fr]">
        <div>
          <p className="eyebrow">FR-06 · Method transparency</p>
          <h2 id="method-heading" className="mt-2 text-[21px] font-semibold tracking-tight">
            No black box. Here is the arithmetic.
          </h2>
          <p className="mt-2 max-w-xl text-[12.5px] leading-relaxed text-white/50">
            Four dated sources — UN WPP 2024, the World Bank series, the GRID3/WorldPop v3.0
            bottom-up model and the official NPC/NBS projection — are advanced to today, combined
            by inverse variance, and moved by UN WPP 2026 births, deaths and migration. Every input
            is dated, cited and re-computable.
          </p>

          <div className="mt-5 overflow-x-auto rounded-xl border border-line bg-ink-950/70 p-4">
            <pre className="font-mono text-[11.5px] leading-relaxed text-naija-200">
              <code>{`P_ref  = Σ wᵢ·Pᵢ(t_ref)          wᵢ ∝ 1/σᵢ²
Pᵢ(t)  = Pᵢ(as_of)·(1 + gᵢ)^years

V_net     = (births − deaths + net_migration) / 31,536,000
P_live(t) = P_ref + (t − T_ref) × V_net`}</code>
            </pre>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3">
            <Link
              href="/methodology"
              className="btn-primary !px-4 !py-2.5"
            >
              Full methodology
              <ArrowRight className="h-3.5 w-3.5" aria-hidden />
            </Link>
            <span className="inline-flex items-center gap-1.5 text-[11px] text-white/40">
              <ShieldCheck className="h-3.5 w-3.5 text-naija-400" aria-hidden />
              Anchor drift capped at 5% without approval
            </span>
            <span className="chip">no census since 2006</span>
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between">
            <p className="label">Active weights</p>
            <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-white/40">
              anchor {formatCompact(methodology.anchor_population)}
            </span>
          </div>
          <ul className="mt-3 space-y-3">
            {methodology.members.map((member) => (
              <li key={member.key}>
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-[12px] text-white/70">{member.label}</span>
                  <span className="num font-mono text-[11px] text-white/50">
                    {formatPercent(member.weight, 0)}
                  </span>
                </div>
                <div className="mt-1.5 h-[5px] overflow-hidden rounded-full bg-white/[0.05]">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-naija-400 to-naija-600"
                    style={{ width: `${member.weight * 100}%` }}
                  />
                </div>
                <div className="mt-1 flex justify-between font-mono text-[9.5px] text-white/45">
                  <span>{member.as_of}</span>
                  <span className="num">{formatCompact(member.value)}</span>
                </div>
              </li>
            ))}
          </ul>
          <p className="mt-4 border-t border-line pt-3 text-[10.5px] leading-relaxed text-white/45">
            {Math.round(methodology.ci_level * 100)}% interval ±
            {formatPercent(methodology.confidence_margin)} around {formatCompact(methodology.anchor_population)}
            {methodology.ci_low && methodology.ci_high
              ? ` (${formatCompact(methodology.ci_low)} – ${formatCompact(methodology.ci_high)})`
              : ""}
            . Wider than sampling error alone: it carries the census gap.
          </p>
        </div>
      </div>
    </section>
  );
}
