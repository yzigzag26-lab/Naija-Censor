import Link from "next/link";
import { ExternalLink, Menu } from "lucide-react";
import { Brand } from "./Brand";
import { SyncButton } from "./SyncButton";

const LINKS = [
  { href: "/#live", label: "Live" },
  { href: "/states", label: "By state" },
  { href: "/#signals", label: "Signals" },
  { href: "/methodology", label: "Methodology" },
  { href: "/about", label: "About" },
];

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-ink-950/80 backdrop-blur-xl">
      <div className="shell flex h-[62px] items-center justify-between gap-3">
        <Brand />

        <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
          {LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="rounded-full px-3 py-1.5 text-[12.5px] font-medium text-white/60 hover:bg-white/[0.04] hover:text-white"
            >
              {link.label}
            </Link>
          ))}
          <a
            href="/api-docs"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 rounded-full px-3 py-1.5 text-[12.5px] font-medium text-white/60 hover:bg-white/[0.04] hover:text-white"
          >
            API
            <ExternalLink className="h-2.5 w-2.5" aria-hidden />
          </a>
        </nav>

        <div className="flex items-center gap-2">
          <span className="hidden items-center gap-1.5 rounded-full border border-line bg-white/[0.03] px-2.5 py-1 font-mono text-[10px] uppercase tracking-[0.14em] text-white/50 lg:inline-flex">
            <span className="h-1.5 w-1.5 rounded-full bg-naija-400 animate-pulse-dot" />
            UTC synced
          </span>
          <SyncButton />

          {/* Mobile navigation: <details> needs no JavaScript. */}
          <details className="group relative md:hidden">
            <summary className="flex h-9 w-9 cursor-pointer list-none items-center justify-center rounded-full border border-line bg-white/[0.03] text-white/60 transition hover:text-white [&::-webkit-details-marker]:hidden">
              <Menu className="h-4 w-4" aria-hidden />
              <span className="sr-only">Open navigation</span>
            </summary>
            <nav
              aria-label="Mobile"
              className="absolute right-0 top-11 z-50 w-48 overflow-hidden rounded-xl border border-line bg-ink-850/95 p-1.5 shadow-card backdrop-blur-xl"
            >
              {LINKS.map((link) => (
                <Link
                  key={link.href}
                  href={link.href}
                  className="block rounded-lg px-3 py-2 text-[12.5px] text-white/70 hover:bg-white/[0.05] hover:text-white"
                >
                  {link.label}
                </Link>
              ))}
              <a
                href="/api-docs"
                target="_blank"
                rel="noreferrer"
                className="block rounded-lg px-3 py-2 text-[12.5px] text-white/70 hover:bg-white/[0.05] hover:text-white"
              >
                API reference ↗
              </a>
            </nav>
          </details>
        </div>
      </div>
    </header>
  );
}
