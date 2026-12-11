import type { Metadata } from "next";
import { SITE, absolute } from "./site";

const OG_IMAGE = {
  url: absolute("/brand/og-1200x630.png"),
  width: 1200,
  height: 630,
  alt: "NaijaCensor — the estimated population of Nigeria, live, with a published confidence band",
  type: "image/png",
} as const;

/**
 * Every page builds its head from here so a canonical URL, an OG image and a
 * Twitter card can never be forgotten on a new route. Next does not deep-merge
 * `openGraph`/`twitter` between layouts and pages, so the shared fields are
 * repeated deliberately.
 */
export function pageMeta(options: {
  title: string;
  /** Emit `title` verbatim instead of running it through the layout template. */
  absoluteTitle?: boolean;
  description: string;
  path: string;
  keywords?: string[];
  type?: "website" | "article";
  image?: { url: string; width: number; height: number; alt: string };
  noindex?: boolean;
}): Metadata {
  const {
    title,
    description,
    path,
    keywords = [],
    type = "website",
    image,
    noindex,
    absoluteTitle,
  } = options;
  const url = absolute(path);
  const ogImage = image
    ? { ...image, type: "image/png" as const }
    : { ...OG_IMAGE };

  return {
    // Titles are a hard budget: Google shows roughly 60 characters. State pages
    // use `absoluteTitle` so the brand suffix cannot push them past it.
    title: absoluteTitle ? { absolute: title } : title,
    description,
    ...(keywords.length ? { keywords } : {}),
    alternates: {
      canonical: path,
      languages: { "en-NG": path, en: path, "x-default": path },
    },
    openGraph: {
      type,
      siteName: SITE.name,
      locale: SITE.locale,
      url,
      title,
      description,
      images: [ogImage],
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
      images: [ogImage.url],
    },
    ...(noindex ? { robots: { index: false, follow: false } } : {}),
  };
}
