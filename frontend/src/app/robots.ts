import type { MetadataRoute } from "next";
import { SITE } from "@/lib/site";

/**
 * Crawl every page, keep the plumbing out of the index.
 *
 * Two deliberate decisions:
 *   - `/engine/*` is *allowed*: it is the JSON representation of the dataset the
 *     Dataset structured data points at, and Google's dataset crawler must be
 *     able to fetch it. It is JSON, so it never competes with a page for a query.
 *   - `/_next/*` is *not* blocked. Search engines need the CSS and JS chunks to
 *     render and evaluate the page; blocking them is a classic self-inflicted
 *     rendering problem.
 */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        disallow: ["/api/", "/api-docs", "/openapi.json"],
      },
      {
        // Google's crawler may show large image previews and full snippets;
        // these pages are reference material, not teaser copy.
        userAgent: "Googlebot",
        allow: "/",
        disallow: ["/api/", "/api-docs", "/openapi.json"],
      },
    ],
    sitemap: `${SITE.url}/sitemap.xml`,
    host: SITE.url,
  };
}
