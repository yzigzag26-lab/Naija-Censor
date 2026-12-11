# Search, sharing and indexing

Everything a crawler or a social card needs is generated from code — there is no
hand-edited `<head>` anywhere. This page documents what ships, how to verify it,
and what to do once a custom domain replaces `naijacensor.vercel.app`.

## 1 · What is indexed

| URL | What it is | Rendering | `priority` in the sitemap |
|---|---|---|---|
| `/` | National live ticker + long-form explainer + FAQ | dynamic SSR | 1.0, hourly |
| `/states` | All 37 divisions ranked, with zone rollups | ISR, 15 min | 0.9, daily |
| `/states/<slug>` (×37) | One page per state: estimate, method, rank, neighbours | ISR, 15 min | 0.8, daily |
| `/methodology` | Formula, weights, Monte-Carlo interval, licences | dynamic SSR | 0.7, weekly |
| `/about` | What the number is/is not, sources, how to cite | static | 0.5, monthly |

`/sitemap.xml` lists all 41 URLs. `/robots.txt` allows every page, blocks
`/api/*`, `/api-docs`, `/openapi.json` and `/_next/`, and deliberately **allows**
`/engine/*` so Google's dataset crawler can fetch the JSON that the `Dataset`
structured data points at.

## 2 · Structured data (`schema.org`)

Emitted as one `@graph` per document, all values derived from the live payload:

- **Organization** + **WebSite** — every page (root layout), with logo, `sameAs`
  to the repository and `inLanguage: en-NG`.
- **Dataset** — the national estimate: `spatialCoverage` Nigeria, `temporalCoverage`
  2006/2026, licence (CC BY 4.0), `variableMeasured`, `isBasedOn` the four upstream
  datasets, and `distribution` pointing at the JSON endpoints. This is what makes
  the site eligible for Google Dataset Search.
- **FAQPage** — 8 questions, and the answers are the *same strings* rendered in the
  visible `<details>` blocks (required: the answer must be on the page).
- **ItemList** — the 37 states in rank order, on `/` and `/states`.
- **Dataset + WebPage + BreadcrumbList** — per state page.
- **TechArticle** — `/methodology`.

## 3 · Icons, social cards and metadata

| Asset | Path | Size |
|---|---|---|
| Favicon (multi-res ICO) | `/favicon.ico` | 16, 32, 48 |
| PNG icons | `/brand/icon-{48,96,192,512}.png` | multiples of 48 (Google's requirement) |
| Apple touch icon | `/brand/apple-icon-180.png` | 180 |
| Maskable PWA icon | `/brand/maskable-512.png` | 512, 20% safe zone |
| Social card / Discover image | `/brand/og-1200x630.png` | 1200×630 |
| Vector mark | `/brand/mark.svg`, `/brand/logo.svg` | vector |

Sources of truth are the SVGs in `frontend/public/brand/`. Regenerate every raster
with:

```bash
cd frontend
node scripts/build-brand.mjs   # needs the `sharp` devDependency
```

The metadata export in `src/app/layout.tsx` references them explicitly (one tag per
asset), and `src/lib/seo-meta.ts` gives every page a canonical, an OG image, a
Twitter card and `hreflang` alternates.

## 4 · Submitting to Google Search Console

1. **Add the property.** Choose *URL prefix* → `https://naijacensor.vercel.app`
   (or, if you later attach a custom domain, add that as a *Domain* property and
   verify by DNS).
2. **Verify.** The HTML-file method is already wired up: Google's
   `google68071db9e2fb44d6.html` is committed at `frontend/public/` and is served
   verbatim from the site root (`https://naijacensor.vercel.app/google68071db9e2fb44d6.html`
   → `google-site-verification: google68071db9e2fb44d6.html`). Click **Verify** in
   Search Console; do not delete that file, Google re-checks it.
   The alternatives remain available:
   - **HTML tag** — copy the `content` value from Google's meta tag, add it in
     Vercel → project `naijacensor` → Settings → Environment Variables as
     `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION`, then redeploy. The tag is emitted by
     `src/app/layout.tsx` only when the variable is set.
   - **HTML file** — drop Google's verification file (any `google*.html`) into
     `frontend/public/` and redeploy; it is served from the site root. (Currently
     `google68071db9e2fb44d6.html`.)
   - **DNS** — only once a custom domain exists.
3. **Submit the sitemap** → `https://naijacensor.vercel.app/sitemap.xml`.
4. **Request indexing** for `/`, `/states`, `/states/kano`, `/states/lagos` and
   `/methodology` (URL Inspection → *Request indexing*). Everything else is
   discovered from the sitemap and internal links.
5. **Bing / Yandex** (optional): same file-tag pattern with
   `NEXT_PUBLIC_BING_SITE_VERIFICATION` / `NEXT_PUBLIC_YANDEX_SITE_VERIFICATION`.

`robots.ts` and `sitemap.ts` read the canonical origin from
`NEXT_PUBLIC_SITE_URL`, falling back to `VERCEL_PROJECT_PRODUCTION_URL` and then to
`https://naijacensor.vercel.app`. **Set that variable and redeploy before switching
domains**, or canonicals will keep pointing at the old host.

## 5 · Honest expectations

- New domains take days-to-weeks to be indexed, and head terms such as
  *"nigeria population"* are occupied by Worldometer, the UN and Wikipedia. What
  these pages are built to win are the specific, answerable queries:
  *"kano population 2026"*, *"nigeria population by state"*,
  *"how many people live in nigeria"*, *"nigeria population live"*.
- Rankings follow impressions; impressions follow indexing. Check
  *Page indexing* and *Performance* in Search Console after ~72 hours rather than
  after an hour.
- Nothing here buys rankings: no cloaking, no keyword stuffing, no hidden text. The
  FAQ answers under the tables are the same text as the schema, and every number
  carries its caveat.

## 6 · Verifying locally

```bash
cd frontend
npm run build && npm start            # http://127.0.0.1:3000
curl -s localhost:3000/ | grep -o '<meta[^>]*og:[^>]*>'
curl -s localhost:3000/robots.txt
curl -s localhost:3000/sitemap.xml | grep -c '<url>'   # 41
curl -s localhost:3000/states/kano | python3 -c "import sys,re,json;[print(json.loads(m)['@graph'][0]['@type']) for m in re.findall(r'application/ld\+json\">(.*?)</script>',sys.stdin.read(),re.S)]"
```

Rich-result and schema validators to run against the deployed host:
[Rich Results Test](https://search.google.com/test/rich-results?url=https%3A%2F%2Fnaijacensor.vercel.app),
[Schema Markup Validator](https://validator.schema.org/#url=https%3A%2F%2Fnaijacensor.vercel.app),
[PageSpeed Insights](https://pagespeed.web.dev/analysis?url=https%3A%2F%2Fnaijacensor.vercel.app).

## 7 · After the sitemap: the indexing queue

Submitting `sitemap.xml` puts all 41 URLs in Google's queue. Nothing else needs
to be built or "optimised" for them to be found — they are already discoverable
three ways: the sitemap, 37 internal links from the homepage, and cross-links on
`/states`.

### Google's queue, in order of what to expect

| Day | What normally happens |
|---|---|
| 0 | Sitemap status goes *Success*; URLs appear as **Discovered – currently not indexed** |
| 1–3 | Googlebot fetches a first batch; the home page and `/states` usually flip to **Indexed** |
| 3–7 | State pages flip; **Crawled – currently not indexed** is the usual waiting state, not an error |
| 7–14 | Most of the 41 indexed; first impressions on long-tail queries |

Two statuses are *not* problems and should not be "fixed": **Discovered – currently
not indexed** and **Crawled – currently not indexed**. They mean Google knows the
URL and has not decided yet. Real problems look different: *Excluded by
'noindex'*, *Soft 404*, *Blocked by robots.txt*, *Alternate page with proper
canonical tag* on a URL that should be canonical.

### Request-indexing quota

URL Inspection → *Request indexing* is rate-limited (roughly ten URLs a day per
property, less for a brand-new site), so spend it where it moves the most:
`/`, `/states`, `/states/kano`, `/states/lagos`, `/states/katsina`,
`/states/oyo`, `/states/kaduna`, `/methodology`, `/about` — then stop. The
remaining 28 state pages are one click deep from `/states` and will be discovered
by crawling; burning quota on them changes nothing. If the quota is exhausted,
wait for the next day — no workaround exists and none is needed.

### Bing, Yandex, Seznam, Naver — no quota, no account

IndexNow pushes everything in the sitemap in one request. Google does not
participate in IndexNow, so this is a second-engine lever only:

```bash
cd frontend
npm run indexnow              # posts all 41 URLs to api.indexnow.org
npm run indexnow -- --dry-run # print the payload without sending
```

The ownership key is `public/<32-hex>.txt`, served at `https://<host>/<key>.txt`.
Bing Webmaster Tools also accepts a sitemap submission and its own verification
file (`NEXT_PUBLIC_BING_SITE_VERIFICATION`).

### Re-run the on-page audit any time

```bash
cd frontend
npm run seo:audit                              # local build on :3000
npm run seo:audit -- https://naijacensor.vercel.app
```

It walks the sitemap and fails the build if any URL is not 200, has no
self-referencing canonical, is `noindex`, has zero or two `<h1>`s, has a missing
or oversized title/description, has invalid JSON-LD, or has no `og:image`. The
41/41 pass is the baseline: if a future deploy breaks one of those, the audit
says which.
