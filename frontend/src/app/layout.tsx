import type { Metadata, Viewport } from "next";
import "./globals.css";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";

export const metadata: Metadata = {
  metadataBase: new URL("https://naijacensor.vercel.app"),
  title: {
    default: "NaijaCensor — Nigeria Live Demographic Intelligence",
    template: "%s · NaijaCensor",
  },
  description:
    "A transparent, weighted-ensemble live population estimate for Nigeria: synchronized counter, confidence band, 36 states + FCT breakdown, and AI-verified demographic signals from NPC, NIMC and NBS.",
  keywords: [
    "Nigeria population",
    "live population counter",
    "NPC",
    "NIMC",
    "NBS",
    "demographics",
    "GRID3",
    "WorldPop",
    "census 2026",
    "Nigeria states population",
  ],
  authors: [{ name: "NaijaCensor" }],
  openGraph: {
    title: "NaijaCensor — Nigeria Live Demographic Intelligence",
    description:
      "The most transparent live population estimate for Nigeria: ensemble weights, uncertainty band, 37-state explorer and verified NPC/NIMC/NBS signals.",
    type: "website",
    locale: "en_NG",
    siteName: "NaijaCensor",
  },
  twitter: {
    card: "summary_large_image",
    title: "NaijaCensor — Nigeria Live Demographic Intelligence",
    description:
      "Weighted-ensemble live population estimate for Nigeria with a published confidence band.",
  },
  robots: { index: true, follow: true },
  alternates: { canonical: "/" },
};

export const viewport: Viewport = {
  themeColor: "#040706",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // `suppressHydrationWarning` covers nodes injected by browser extensions and
    // `translate="no"` keeps machine translation from rewriting text nodes that
    // React is hydrating (the classic source of this exact error).
    <html lang="en-NG" translate="no" suppressHydrationWarning>
      <body className="min-h-screen font-sans" suppressHydrationWarning>
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-naija-500 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-ink-950"
        >
          Skip to content
        </a>
        <SiteHeader />
        <main id="main">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
