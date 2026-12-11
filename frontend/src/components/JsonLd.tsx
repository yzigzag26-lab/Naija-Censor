import type { JsonLdObject } from "@/lib/seo";

/**
 * One `<script type="application/ld+json">` per graph. `<` is escaped so a
 * dataset string can never terminate the script tag early.
 */
export function JsonLd({ data }: { data: JsonLdObject | JsonLdObject[] | null }) {
  if (!data) return null;
  const graph = Array.isArray(data) ? data : [data];
  if (graph.length === 0) return null;
  const payload = { "@context": "https://schema.org", "@graph": graph };
  return (
    <script
      type="application/ld+json"
      // eslint-disable-next-line react/no-danger
      dangerouslySetInnerHTML={{
        __html: JSON.stringify(payload).replace(/</g, "\\u003c"),
      }}
    />
  );
}
