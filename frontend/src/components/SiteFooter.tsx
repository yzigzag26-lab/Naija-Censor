import Link from "next/link";
import { Brand } from "./Brand";

const SOURCES = [
  { label: "UN Data Portal", href: "https://population.un.org/dataportal/" },
  { label: "World Bank Open Data", href: "https://data.worldbank.org/country/nigeria" },
  { label: "GRID3 Nigeria (HDX)", href: "https://data.humdata.org/organization/grid3" },
  { label: "WorldPop", href: "https://www.worldpop.org/" },
  { label: "NPC", href: "https://nationalpopulation.gov.ng/" },
  { label: "NBS", href: "https://nigerianstat.gov.ng/" },
  { label: "NIMC", href: "https://nimc.gov.ng/" },
  { label: "DHS / NDHS", href: "https://dhsprogram.com/" },
  { label: "IOM DTM", href: "https://dtm.iom.int/nigeria" },
];

export function SiteFooter() {
  return (
    <footer className="mt-24 border-t border-line bg-ink-950/60">
      <div className="shell grid gap-10 py-12 md:grid-cols-[1.3fr_1fr_1fr]">
        <div>
          <Brand />
          <p className="mt-4 max-w-sm text-[12.5px] leading-relaxed text-white/50">
            An independent, methodology-first estimate for the Federal Republic of Nigeria. Every
            figure is a model output with a published uncertainty band — not a census count.
          </p>
          <p className="mt-4 font-mono text-[10.5px] uppercase tracking-[0.16em] text-white/40">
            Ensemble v2.0 · dated sources · UTC-anchored
          </p>
        </div>

        <div>
          <p className="label">Source datasets</p>
          <p className="mt-1 text-[11px] text-white/40">
            Vintage 2026-12-10 ·{" "}
            <Link href="/methodology#reference" className="text-naija-300/80 hover:text-naija-200">
              full provenance ↗
            </Link>
          </p>
          <ul className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1.5">
            {SOURCES.map((source) => (
              <li key={source.href}>
                <a
                  href={source.href}
                  target="_blank"
                  rel="noreferrer"
                  className="text-[12px] text-white/55 hover:text-naija-300"
                >
                  {source.label}
                </a>
              </li>
            ))}
          </ul>
        </div>

        <div>
          <p className="label">Platform</p>
          <ul className="mt-3 space-y-1.5">
            <li>
              <Link href="/states" className="text-[12px] text-white/55 hover:text-naija-300">
                Population by state (37)
              </Link>
            </li>
            <li>
              <Link href="/methodology" className="text-[12px] text-white/55 hover:text-naija-300">
                Methodology &amp; formula
              </Link>
            </li>
            <li>
              <Link href="/about" className="text-[12px] text-white/55 hover:text-naija-300">
                About &amp; how to cite
              </Link>
            </li>
            <li>
              <a href="/api-docs" target="_blank" rel="noreferrer" className="text-[12px] text-white/55 hover:text-naija-300">
                REST API documentation
              </a>
            </li>
            <li>
              <a href="/engine/sources/status" className="text-[12px] text-white/55 hover:text-naija-300">
                Ingestion status (JSON)
              </a>
            </li>
            <li>
              <a href="/engine/population/live" className="text-[12px] text-white/55 hover:text-naija-300">
                Live payload (JSON)
              </a>
            </li>
          </ul>
          <p className="mt-5 text-[11px] leading-relaxed text-white/40">
            Built for researchers, newsrooms and policy teams. Reuse figures with the confidence
            band and anchor timestamp attached.
          </p>
        </div>
      </div>
      <div className="border-t border-line">
        <div className="shell flex flex-col items-start justify-between gap-2 py-4 font-mono text-[10.5px] uppercase tracking-[0.14em] text-white/40 sm:flex-row sm:items-center">
          <span>© NaijaCensor · {new Date().getUTCFullYear()}</span>
          <span>Estimates, not enumeration · CC BY 4.0 methodology</span>
        </div>
      </div>
    </footer>
  );
}
