import type { Metadata } from "next";
import Link from "next/link";
import { JsonLd } from "@/components/JsonLd";
import { breadcrumbLd, organizationLd, type JsonLdObject } from "@/lib/seo";
import { SITE, absolute } from "@/lib/site";
import { pageMeta } from "@/lib/seo-meta";

const TITLE = "About NaijaCensor — who produces Nigeria's live population number";
const DESCRIPTION =
  "NaijaCensor is an independent, open-methodology estimate of Nigeria's population. What it is, what it is not, which sources it uses, how to cite it and how to report an error.";

export const metadata: Metadata = pageMeta({
  title: TITLE,
  description: DESCRIPTION,
  path: "/about",
  keywords: ["about NaijaCensor", "Nigeria population sources", "cite Nigeria population estimate"],
});

const SOURCES = [
  {
    name: "UN World Population Prospects 2024",
    role: "Cohort curve and vital flows (births, deaths, net migration)",
    href: "https://population.un.org/wpp/",
    licence: "CC BY 3.0 IGO",
  },
  {
    name: "World Bank — SP.POP.TOTL",
    role: "Corroborating national series",
    href: "https://data.worldbank.org/indicator/SP.POP.TOTL?locations=NG",
    licence: "CC BY 4.0",
  },
  {
    name: "GRID3 / WorldPop Nigeria v3.0",
    role: "Bottom-up settlement footprint, weighted most heavily",
    href: "https://data.humdata.org/organization/grid3",
    licence: "CC BY 4.0",
  },
  {
    name: "NPC / NBS 2022 projection",
    role: "Official census lineage and state baselines",
    href: "https://nationalpopulation.gov.ng/",
    licence: "Government of Nigeria publication",
  },
];

export default function AboutPage() {
  const graph: JsonLdObject[] = [
    organizationLd(),
    {
      "@type": "AboutPage",
      name: TITLE,
      description: DESCRIPTION,
      url: absolute("/about"),
      inLanguage: "en-NG",
      isPartOf: { "@id": `${absolute("/")}#website` },
    },
    breadcrumbLd([
      { name: "Home", path: "/" },
      { name: "About", path: "/about" },
    ]),
  ];

  return (
    <>
      <JsonLd data={graph} />
      <div className="h-[2px] w-full bg-gradient-to-r from-naija-600 via-naija-300 to-naija-600" aria-hidden />

      <div className="shell py-10 lg:py-14">
        <nav aria-label="Breadcrumb" className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-white/40">
          <Link href="/" className="hover:text-naija-300">
            Home
          </Link>
          <span aria-hidden> / </span>
          <span className="text-white/60">About</span>
        </nav>

        <header className="mt-5 max-w-3xl">
          <p className="eyebrow">Transparency</p>
          <h1 className="mt-2 text-[32px] font-semibold leading-[1.12] tracking-tight sm:text-[42px]">
            An estimate you can audit
          </h1>
          <p className="mt-4 text-[14px] leading-relaxed text-white/60">
            {SITE.name} is an independent demographic-intelligence project for the Federal Republic of
            Nigeria. It exists to answer one question honestly — roughly how many people live in
            Nigeria right now — and to publish everything needed to disagree with the answer.
          </p>
        </header>

        <div className="mt-10 grid gap-4 lg:grid-cols-[1.4fr_1fr]">
          <article className="panel p-6">
            <h2 className="text-[19px] font-semibold tracking-tight">What it is</h2>
            <ul className="mt-3 space-y-2.5 text-[13px] leading-relaxed text-white/60">
              <li>
                A <strong className="text-white/85">weighted ensemble</strong> of four dated sources,
                combined by inverse variance with a shared uncertainty floor, advanced to the current
                instant with UN WPP vital rates.
              </li>
              <li>
                A <strong className="text-white/85">published interval</strong>: ±2.42% at the 95%
                level, floored by the 20-year census gap, with the derivation shown line by line on
                the{" "}
                <Link href="/methodology" className="text-naija-300/90 hover:text-naija-200">
                  methodology page
                </Link>
                .
              </li>
              <li>
                A <strong className="text-white/85">reconciled state picture</strong>: all 36 states
                plus the FCT, each with a live count that sums exactly to the national ticker.
              </li>
              <li>
                An <strong className="text-white/85">open API</strong> returning the anchor
                timestamp, source vintage and confidence band with every figure, so a citation can be
                reproduced later.
              </li>
            </ul>

            <h2 className="mt-7 text-[19px] font-semibold tracking-tight">What it is not</h2>
            <ul className="mt-3 space-y-2.5 text-[13px] leading-relaxed text-white/60">
              <li>Not a census, and not an official publication of the NPC, NBS or NIMC.</li>
              <li>
                Not a claim of precision. The honest reading of any state figure here is
                &ldquo;around this many, give or take a wide margin&rdquo;.
              </li>
              <li>
                Not a news outlet: extracted signals are shown for context and only verified,
                high-trust-domain items can influence anything.
              </li>
            </ul>

            <h2 className="mt-7 text-[19px] font-semibold tracking-tight">Who runs it</h2>
            <p className="mt-3 text-[13px] leading-relaxed text-white/60">
              {SITE.name} is built and maintained in the open by its authors. The engine, the
              calibration dataset and the full interface are public at{" "}
              <a
                href={SITE.repo}
                target="_blank"
                rel="noreferrer"
                className="text-naija-300/90 hover:text-naija-200"
              >
                github.com/yzigzag26-lab/Naija-Censor
              </a>
              , where every calibration change is recorded with an actor and a reason. Corrections,
              disagreements and data challenges are welcome as issues on that repository.
            </p>

            <h2 className="mt-7 text-[19px] font-semibold tracking-tight">How to cite</h2>
            <div className="mt-3 rounded-xl border border-line bg-white/[0.02] p-4 font-mono text-[11.5px] leading-relaxed text-white/55">
              {SITE.name}. &ldquo;Nigeria live population estimate&rdquo;. {SITE.url}. Accessed{" "}
              {new Date().toISOString().slice(0, 10)}. Ensemble ±2.42% (95%); dataset vintage
              2026-12-10. Licence: CC BY 4.0.
            </div>
          </article>

          <aside className="space-y-4">
            <div className="panel p-5">
              <h2 className="text-[14px] font-semibold text-white">Sources in the ensemble</h2>
              <ul className="mt-3 space-y-3">
                {SOURCES.map((source) => (
                  <li key={source.href}>
                    <a
                      href={source.href}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[12.5px] font-medium text-white/80 hover:text-naija-300"
                    >
                      {source.name} ↗
                    </a>
                    <p className="mt-0.5 text-[11px] leading-relaxed text-white/45">{source.role}</p>
                    <p className="mt-0.5 font-mono text-[10px] uppercase tracking-[0.12em] text-white/30">
                      {source.licence}
                    </p>
                  </li>
                ))}
              </ul>
            </div>

            <div className="panel p-5">
              <h2 className="text-[14px] font-semibold text-white">Machine access</h2>
              <ul className="mt-3 space-y-1.5 font-mono text-[11px]">
                <li>
                  <a className="text-naija-300/90 hover:text-naija-200" href="/engine/population/live">
                    /api/v1/population/live
                  </a>
                </li>
                <li>
                  <a className="text-naija-300/90 hover:text-naija-200" href="/engine/population/states">
                    /api/v1/population/states
                  </a>
                </li>
                <li>
                  <a className="text-naija-300/90 hover:text-naija-200" href="/engine/methodology">
                    /api/v1/methodology
                  </a>
                </li>
                <li>
                  <a className="text-naija-300/90 hover:text-naija-200" href="/engine/data/provenance">
                    /api/v1/data/provenance
                  </a>
                </li>
              </ul>
            </div>

            <div className="panel p-5">
              <p className="text-[11.5px] leading-relaxed text-white/45">
                Corrections are treated as a feature. If a source has published a newer vintage, or a
                state figure looks wrong, open an issue — the audit trail will show the change.
              </p>
              <a href={`${SITE.repo}/issues`} target="_blank" rel="noreferrer" className="btn mt-4 inline-flex">
                Report an issue
              </a>
            </div>
          </aside>
        </div>
      </div>
    </>
  );
}
