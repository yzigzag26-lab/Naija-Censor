const numberFormatter = new Intl.NumberFormat("en-NG");

export function formatInt(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return numberFormatter.format(Math.round(value));
}

export function formatSigned(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  const rounded = Math.round(value);
  return `${rounded >= 0 ? "+" : "−"}${numberFormatter.format(Math.abs(rounded))}`;
}

export function formatCompact(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  const abs = Math.abs(value);
  if (abs >= 1_000_000_000) return `${(value / 1_000_000_000).toFixed(2)}B`;
  if (abs >= 1_000_000) return `${(value / 1_000_000).toFixed(2)}M`;
  if (abs >= 1_000) return `${(value / 1_000).toFixed(1)}K`;
  return numberFormatter.format(Math.round(value));
}

export function formatPercent(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined) return "—";
  return `${(value * 100).toFixed(digits)}%`;
}

export function formatRate(value: number | null | undefined, digits = 3): string {
  if (value === null || value === undefined) return "—";
  return value.toFixed(digits);
}

export function timeAgo(iso: string | null | undefined): string {
  if (!iso) return "not synced";
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return "not synced";
  const seconds = Math.max(0, Math.round((Date.now() - then) / 1000));
  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.round(seconds / 60)}m ago`;
  if (seconds < 86_400) return `${Math.round(seconds / 3600)}h ago`;
  return `${Math.round(seconds / 86_400)}d ago`;
}

export function utcStamp(iso: string | null | undefined): string {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return `${date.toISOString().replace("T", " ").slice(0, 16)} UTC`;
}

export const CATEGORY_LABELS: Record<string, string> = {
  NIN_TOTAL: "NIN enrolment",
  BIRTH_REGISTRY: "Birth registry",
  CENSUS: "Census",
  MIGRATION: "Migration",
  STATE_ESTIMATE: "State estimate",
  OTHER: "Context",
};

export const ZONE_TONE: Record<string, string> = {
  "North West": "from-emerald-400/80 to-emerald-600/40",
  "North East": "from-amber-300/80 to-amber-500/40",
  "North Central": "from-sky-300/80 to-sky-500/40",
  "South West": "from-teal-300/80 to-teal-500/40",
  "South East": "from-lime-300/80 to-lime-500/40",
  "South South": "from-cyan-300/80 to-cyan-500/40",
};
