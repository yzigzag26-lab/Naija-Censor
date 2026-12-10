import Link from "next/link";

export function FlagMark({ className = "h-7 w-7" }: { className?: string }) {
  return (
    <svg viewBox="0 0 28 28" aria-hidden="true" className={className}>
      <defs>
        <linearGradient id="flagGreen" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#2CCF8C" />
          <stop offset="100%" stopColor="#008751" />
        </linearGradient>
      </defs>
      <rect x="1" y="1" width="7.4" height="26" rx="2" fill="url(#flagGreen)" />
      <rect x="10.3" y="1" width="7.4" height="26" rx="2" fill="#F4FBF7" fillOpacity="0.92" />
      <rect x="19.6" y="1" width="7.4" height="26" rx="2" fill="url(#flagGreen)" />
      <circle cx="14" cy="14" r="2.1" fill="#040706" fillOpacity="0.55" />
    </svg>
  );
}

export function Brand() {
  return (
    <Link href="/" className="group flex items-center gap-3" aria-label="NaijaCensor home">
      <span className="relative flex h-9 w-9 items-center justify-center rounded-xl border border-line-strong bg-ink-800/80 shadow-glow">
        <FlagMark className="h-[22px] w-[22px]" />
      </span>
      <span className="flex flex-col leading-none">
        <span className="text-[15px] font-semibold tracking-tight text-white">
          Naija<span className="text-naija-300">Censor</span>
        </span>
        <span className="mt-1 font-mono text-[9px] uppercase tracking-[0.18em] text-white/40">
          Demographic intelligence
        </span>
      </span>
    </Link>
  );
}
