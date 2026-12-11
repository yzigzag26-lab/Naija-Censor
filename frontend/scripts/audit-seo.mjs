#!/usr/bin/env node
/**
 * On-page SEO audit: crawls the sitemap and checks every indexable URL for the
 * things that actually block or waste an indexation:
 *
 *   · HTTP 200 (a soft 404 or 5xx wastes crawl budget)
 *   · a self-referencing <link rel="canonical">
 *   · no `noindex` in <meta name="robots">
 *   · exactly one <h1>
 *   · a <title> and <meta name="description"> of sane length
 *   · parseable JSON-LD
 *   · the page is rendered server-side (the h1 text is in the HTML, not JS-only)
 *
 *   node scripts/audit-seo.mjs                        # http://127.0.0.1:3000
 *   node scripts/audit-seo.mjs https://naijacensor.vercel.app
 */
const base = (process.argv[2] ?? "http://127.0.0.1:3000").replace(/\/$/, "");

const fail = [];
const rows = [];

function text(html, re) {
  const match = html.match(re);
  return match ? match[1].trim() : "";
}

const sitemapRes = await fetch(`${base}/sitemap.xml`);
if (!sitemapRes.ok) {
  console.error(`✗ sitemap.xml → ${sitemapRes.status}`);
  process.exit(1);
}
const sitemap = await sitemapRes.text();
const locs = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
if (locs.length === 0) {
  console.error("✗ sitemap.xml contains no <loc> entries");
  process.exit(1);
}

for (const loc of locs) {
  const url = new URL(loc);
  const path = url.pathname + url.search;
  const problems = [];
  let status = 0;
  let html = "";

  try {
    const res = await fetch(`${base}${path}`, { headers: { "user-agent": "NaijaCensor-SEO-Audit/1.0" } });
    status = res.status;
    html = await res.text();
  } catch (error) {
    problems.push(`fetch failed: ${error.message}`);
  }

  if (status !== 200) problems.push(`status ${status}`);

  const canonical = text(html, /<link rel="canonical" href="([^"]+)"/);
  const expected = `${url.origin}${path === "/" ? "" : path}`.replace(/\/$/, "");
  const got = canonical.replace(/\/$/, "");
  if (!canonical) problems.push("no canonical");
  else if (got !== expected) problems.push(`canonical ${canonical} ≠ ${expected}`);

  const robots = text(html, /<meta name="robots" content="([^"]+)"/);
  if (/noindex/i.test(robots)) problems.push(`noindex (${robots})`);

  const h1s = [...html.matchAll(/<h1[\s>]/g)].length;
  if (h1s !== 1) problems.push(`${h1s} <h1> elements`);

  const title = text(html, /<title>([^<]*)<\/title>/);
  if (!title) problems.push("no title");
  else if (title.length < 15 || title.length > 70) problems.push(`title ${title.length} chars`);

  const description = text(html, /<meta name="description" content="([^"]*)"/);
  if (!description) problems.push("no description");
  else if (description.length < 50 || description.length > 180)
    problems.push(`description ${description.length} chars`);

  const ld = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)];
  if (ld.length === 0) problems.push("no JSON-LD");
  for (const block of ld) {
    try {
      JSON.parse(block[1]);
    } catch {
      problems.push("invalid JSON-LD");
      break;
    }
  }

  const og = text(html, /<meta property="og:image" content="([^"]+)"/);
  if (!og) problems.push("no og:image");

  if (problems.length) fail.push({ path, problems });
  rows.push({ path, status, problems, title });
}

const width = Math.max(...rows.map((row) => row.path.length), 4);
console.log(`SEO audit · ${rows.length} URLs · ${base}\n`);
for (const row of rows) {
  const mark = row.problems.length ? "✗" : "✓";
  console.log(`${mark} ${row.path.padEnd(width)}  ${row.status}  ${row.title.slice(0, 58)}`);
}

console.log("");
if (fail.length) {
  console.error(`${fail.length} of ${rows.length} URLs have problems:\n`);
  for (const { path, problems } of fail) console.error(`  ${path}\n    · ${problems.join("\n    · ")}`);
  process.exit(1);
}
console.log(`All ${rows.length} URLs: 200 · self-canonical · indexable · one h1 · valid JSON-LD · OG image.`);
