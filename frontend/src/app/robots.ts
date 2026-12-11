import type { MetadataRoute } from "next";
import { SITE } from "@/lib/site";

/**
 * Crawl every page, keep the plumbing out of the index. `/engine/*` is
 * deliberately *allowed*: it is the JSON representation of the dataset that the
 * Dataset structured data points at, and Google's dataset crawler needs to be
 * able to fetch it. It is JSON, so it never competes with a page for a query.
 */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        disallow: ["/api/", "/api-docs", "/openapi.json", "/_next/"],
      },
      {
        // Google's crawler may show large image previews and full snippets;
        // these pages are reference material, not teaser copy.
        userAgent: "Googlebot",
        allow: "/",
        disallow: ["/api/", "/api-docs", "/openapi.json", "/_next/"],
      },
    ],
    sitemap: `${SITE.url}/sitemap.xml`,
    host: SITE.url,
  };
}
