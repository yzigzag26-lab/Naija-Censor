import type { MetadataRoute } from "next";
import { absolute } from "@/lib/site";
import { DATASET_VINTAGE, STATES, slugify } from "@/lib/states-list";

/**
 * Every indexable URL, with the dataset vintage as `lastModified` — the honest
 * answer to "when did this change?" while the numbers themselves move every
 * second.
 */
export default function sitemap(): MetadataRoute.Sitemap {
  const vintage = new Date(DATASET_VINTAGE || Date.now());
  const now = new Date();

  return [
    {
      url: absolute("/"),
      lastModified: now,
      changeFrequency: "hourly",
      priority: 1,
    },
    {
      url: absolute("/states"),
      lastModified: now,
      changeFrequency: "daily",
      priority: 0.9,
    },
    ...STATES.map((state) => ({
      url: absolute(`/states/${slugify(state.name)}`),
      lastModified: now,
      changeFrequency: "daily" as const,
      priority: 0.8,
    })),
    {
      url: absolute("/methodology"),
      lastModified: now,
      changeFrequency: "weekly",
      priority: 0.7,
    },
    {
      url: absolute("/about"),
      lastModified: vintage,
      changeFrequency: "monthly",
      priority: 0.5,
    },
  ];
}

export const dynamic = "force-static";
