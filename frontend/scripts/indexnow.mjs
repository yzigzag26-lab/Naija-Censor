#!/usr/bin/env node
/**
 * IndexNow submission — Bing, Yandex, Seznam and Naver accept a URL list in one
 * POST, with no account and no quota. Google does not use IndexNow; its own
 * queue is what the sitemap feeds.
 *
 *   node scripts/indexnow.mjs                 # submits every sitemap URL
 *   node scripts/indexnow.mjs --dry-run       # prints the request instead
 *   node scripts/indexnow.mjs https://naijacensor.vercel.app
 *
 * The key file is `public/<key>.txt` (32 hex chars) and is served at
 * `https://<host>/<key>.txt` — IndexNow fetches it to prove ownership.
 */
import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const publicDir = path.resolve(here, "..", "public");
const args = process.argv.slice(2);
const dryRun = args.includes("--dry-run");
const base = (args.find((arg) => arg.startsWith("http")) ?? "https://naijacensor.vercel.app").replace(
  /\/$/,
  "",
);

const keyFile = (await readdir(publicDir)).find((name) => /^[a-f0-9]{32}\.txt$/.test(name));
if (!keyFile) {
  console.error("✗ no IndexNow key file found in public/ (expected a 32-hex .txt file)");
  process.exit(1);
}
const key = (await readFile(path.join(publicDir, keyFile), "utf8")).trim();

const sitemapRes = await fetch(`${base}/sitemap.xml`);
if (!sitemapRes.ok) {
  console.error(`✗ ${base}/sitemap.xml → ${sitemapRes.status}`);
  process.exit(1);
}
const urlList = [...(await sitemapRes.text()).matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
if (urlList.length === 0) {
  console.error("✗ sitemap lists no URLs");
  process.exit(1);
}

const payload = {
  host: new URL(base).host,
  key,
  keyLocation: `${base}/${keyFile}`,
  urlList,
};

console.log(`IndexNow · ${payload.host} · ${urlList.length} URLs · key ${key}`);
if (dryRun) {
  console.log(JSON.stringify(payload, null, 2));
  process.exit(0);
}

const res = await fetch("https://api.indexnow.org/indexnow", {
  method: "POST",
  headers: { "content-type": "application/json; charset=utf-8" },
  body: JSON.stringify(payload),
});

// 200 = accepted, 202 = accepted pending key validation, 4xx = rejected.
console.log(`→ api.indexnow.org ${res.status} ${res.statusText}`);
const body = await res.text();
if (body.trim()) console.log(body.trim().slice(0, 500));
process.exit(res.status < 300 ? 0 : 1);
