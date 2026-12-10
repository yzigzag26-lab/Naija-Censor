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
            A weighted ensemble of four independent Nigeria-specific models, advanced by a
            second-by-second velocity derived from NDHS fertility and mortality. Every input is
            dated, cited and re-computable.
          </p>

          <div className="mt-5 overflow-x-auto rounded-xl border border-line bg-ink-950/70 p-4">
            <pre className="font-mono text-[11.5px] leading-relaxed text-naija-200">
              <code>{`P_anchor = 0.40·P_grid3 + 0.30·P_un
          + 0.20·P_admin + 0.10·P_migration

V_net    = (births − deaths + net_migration) / 31,536,000

P_live(t) = P_anchor + (t_now − T_anchor) × V_net`}</code>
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
            Confidence ±{formatPercent(methodology.confidence_margin)} from the weighted spread
            (SD {formatCompact(methodology.weighted_sd)}).
          </p>
        </div>
      </div>
    </section>
  );
}
