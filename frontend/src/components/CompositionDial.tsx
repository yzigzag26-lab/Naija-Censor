import { formatCompact, formatPercent } from "@/lib/format";
import type { EnsembleMember } from "@/lib/types";

const COLORS = ["#2CCF8C", "#DDB86A", "#7DD3FC", "#A78BFA"];

const SHORT: Record<string, string> = {
  grid3_worldpop: "GRID3 / WorldPop",
  un_wpp_2024: "UN WPP 2024",
  world_bank_pop: "World Bank",
  npc_2022: "NPC / NBS",
};

export function CompositionDial({ members }: { members: EnsembleMember[] }) {
  const radius = 46;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;

  return (
    <div className="panel relative overflow-hidden p-5">
      <div className="pointer-events-none absolute inset-0 bg-noise opacity-60" />
      <div className="relative flex items-center justify-between">
        <div>
          <p className="eyebrow">Ensemble composition</p>
          <p className="mt-1 text-[12px] text-white/45">Inverse-variance weights</p>
        </div>
        <span className="chip">FR-03</span>
      </div>

      <div className="relative mt-5 flex items-center gap-5">
        <div className="relative h-[124px] w-[124px] shrink-0">
          <svg viewBox="0 0 120 120" className="h-full w-full -rotate-90" role="img" aria-label="Ensemble weight distribution">
            <circle cx="60" cy="60" r={radius} fill="none" stroke="rgba(148,187,168,0.12)" strokeWidth="11" />
            {members.map((member, index) => {
              const length = member.weight * circumference;
              const dash = `${Math.max(length - 2.5, 0)} ${circumference - Math.max(length - 2.5, 0)}`;
              const dashOffset = -offset;
              offset += length;
              return (
                <circle
                  key={member.key}
                  cx="60"
                  cy="60"
                  r={radius}
                  fill="none"
                  stroke={COLORS[index % COLORS.length]}
                  strokeWidth="11"
                  strokeDasharray={dash}
                  strokeDashoffset={dashOffset}
                  strokeLinecap="butt"
                />
              );
            })}
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="font-mono text-[9px] uppercase tracking-[0.16em] text-white/40">ensemble</span>
            <span className="num text-[15px] font-semibold text-white">
              {members[0] ? formatCompact(members.reduce((acc, m) => acc + m.value * m.weight, 0)) : "—"}
            </span>
          </div>
        </div>

        <ul className="min-w-0 flex-1 space-y-2.5">
          {members.map((member, index) => (
            <li key={member.key} className="flex items-start gap-2">
              <span
                className="mt-[5px] h-2 w-2 shrink-0 rounded-[2px]"
                style={{ backgroundColor: COLORS[index % COLORS.length] }}
                aria-hidden
              />
              <div className="min-w-0 flex-1">
                <div className="flex items-baseline justify-between gap-2">
                  <span className="truncate text-[11.5px] font-medium text-white/75">
                    {SHORT[member.key] ?? member.label}
                  </span>
                  <span className="num shrink-0 font-mono text-[11px] text-white/55">
                    {formatPercent(member.weight, 1)}
                  </span>
                </div>
                <div className="num font-mono text-[10px] text-white/45">
                  {formatCompact(member.value)}
                  {member.sd ? ` · σ ${formatCompact(member.sd)}` : ""}
                </div>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
