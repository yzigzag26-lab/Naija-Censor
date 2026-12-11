import type { Metadata, Viewport } from "next";
import "./globals.css";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { JsonLd } from "@/components/JsonLd";
import { SITE, KEYWORDS, absolute } from "@/lib/site";
import { organizationLd, websiteLd } from "@/lib/seo";

const title = "Nigeria Population 2026 — Live Counter, by State";
const description =
  "How many people live in Nigeria? A live, sourced estimate: births, deaths and migration per second, a published 95% interval, and a live population for all 36 states + FCT.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE.url),
  title: {
    default: title,
    template: `%s · ${SITE.name}`,
  },
  description,
  applicationName: SITE.name,
  keywords: KEYWORDS,
  authors: [{ name: `${SITE.name} — Nigeria demographic intelligence`, url: SITE.url }],
  creator: SITE.name,
  publisher: SITE.name,
  category: "reference",
  classification: "Demography · Population statistics · Nigeria",
  referrer: "origin-when-cross-origin",
  formatDetection: { telephone: false, address: false, email: false },
  alternates: {
    canonical: "/",
    languages: {
      "en-NG": "/",
      en: "/",
      "x-default": "/",
    },
  },
  openGraph: {
    type: "website",
    siteName: SITE.name,
    locale: SITE.locale,
    url: SITE.url,
    title,
    description: SITE.shortDescription,
    images: [
      {
        url: absolute("/brand/og-1200x630.png"),
        width: 1200,
        height: 630,
        alt: "NaijaCensor — estimated population of Nigeria, live, with a ±2.42% confidence band",
        type: "image/png",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title,
    description:
      "Nigeria's population, live and sourced: per-second births and deaths, a published 95% interval, and every state counted.",
    images: [absolute("/brand/og-1200x630.png")],
  },
  icons: {
    // Google shows the favicon in results; it wants a square that is a multiple
    // of 48px. 512 is the highest it will use.
    icon: [
      { url: "/favicon.ico", sizes: "16x16 32x32 48x48", type: "image/x-icon" },
      { url: "/brand/icon-48.png", sizes: "48x48", type: "image/png" },
      { url: "/brand/icon-96.png", sizes: "96x96", type: "image/png" },
      { url: "/brand/icon-192.png", sizes: "192x192", type: "image/png" },
      { url: "/brand/icon-512.png", sizes: "512x512", type: "image/png" },
      { url: "/brand/mark.svg", type: "image/svg+xml" },
    ],
    apple: [{ url: "/brand/apple-icon-180.png", sizes: "180x180", type: "image/png" }],
    shortcut: ["/favicon.ico"],
  },
  manifest: "/manifest.webmanifest",
  appleWebApp: {
    capable: true,
    title: SITE.name,
    statusBarStyle: "black-translucent",
  },
  robots: {
    index: true,
    follow: true,
    nocache: false,
    googleBot: {
      index: true,
      follow: true,
      "max-video-preview": -1,
      "max-image-preview": "large",
      "max-snippet": -1,
    },
  },
  ...(SITE.verification.google || SITE.verification.bing || SITE.verification.yandex
    ? {
        verification: {
          google: SITE.verification.google,
          other: {
            ...(SITE.verification.bing ? { "msvalidate.01": SITE.verification.bing } : {}),
            ...(SITE.verification.yandex ? { yandex: SITE.verification.yandex } : {}),
          },
        },
      }
    : {}),
  other: {
    "geo.region": "NG",
    "geo.placename": "Nigeria",
    "content-language": SITE.lang,
    "revisit-after": "1 day",
    rating: "general",
  },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: dark)", color: "#040706" },
    { media: "(prefers-color-scheme: light)", color: "#040706" },
  ],
  colorScheme: "dark",
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // `suppressHydrationWarning` covers nodes injected by browser extensions and
    // `translate="no"` keeps machine translation from rewriting text nodes that
    // React is hydrating (the classic source of this exact error).
    <html lang={SITE.lang} translate="no" suppressHydrationWarning>
      <body className="min-h-screen font-sans" suppressHydrationWarning>
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-naija-500 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-ink-950"
        >
          Skip to content
        </a>
        <JsonLd data={[organizationLd(), websiteLd()]} />
        <SiteHeader />
        <main id="main">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
