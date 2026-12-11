import type { MetadataRoute } from "next";
import { SITE, absolute } from "@/lib/site";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: `${SITE.name} — ${SITE.tagline}`,
    short_name: SITE.name,
    description: SITE.shortDescription,
    id: "/",
    start_url: "/?utm_source=pwa",
    scope: "/",
    display: "standalone",
    orientation: "portrait",
    background_color: "#040706",
    theme_color: "#040706",
    lang: SITE.lang,
    dir: "ltr",
    categories: ["reference", "education", "news", "statistics"],
    icons: [
      { src: absolute("/brand/icon-48.png"), sizes: "48x48", type: "image/png" },
      { src: absolute("/brand/icon-96.png"), sizes: "96x96", type: "image/png" },
      { src: absolute("/brand/icon-192.png"), sizes: "192x192", type: "image/png", purpose: "any" },
      { src: absolute("/brand/icon-512.png"), sizes: "512x512", type: "image/png", purpose: "any" },
      {
        src: absolute("/brand/maskable-512.png"),
        sizes: "512x512",
        type: "image/png",
        purpose: "maskable",
      },
    ],
    shortcuts: [
      { name: "Nigeria live population", url: "/", description: "The national ticker" },
      { name: "All 36 states + FCT", url: "/states", description: "Population by state" },
      { name: "Methodology", url: "/methodology", description: "How the number is produced" },
    ],
  };
}
