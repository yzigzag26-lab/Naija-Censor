#!/usr/bin/env node
/**
 * Regenerates every raster brand asset from the vector sources in `public/brand`.
 *
 *   node scripts/build-brand.mjs
 *
 * Outputs:
 *   public/brand/icon-{48,96,192,512}.png   favicon / PWA icon set (Google needs a
 *                                           square that is a multiple of 48px)
 *   public/brand/apple-icon-180.png         iOS home screen
 *   public/brand/maskable-512.png           Android adaptive icon (safe-zone padded)
 *   public/favicon.ico                      legacy /favicon.ico (16+32+48)
 *   public/brand/og-1200x630.png            1200×630 social card / Discover image
 *
 * Icons and the OG card are referenced explicitly from the `metadata` export in
 * `src/app/layout.tsx`, so nothing here relies on Next's file conventions and
 * there is exactly one tag per asset.
 *
 * Requires `sharp` (devDependency). The generated files are committed, so the
 * site build itself never runs this script.
 */
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import sharp from "sharp";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const brand = path.join(root, "public", "brand");

const png = (opts = {}) => sharp(opts.input ?? "", { density: 1200 });

async function fromSvg(svgPath, outPath, width, height = width, background) {
  await mkdir(path.dirname(outPath), { recursive: true });
  let pipeline = sharp(svgPath, { density: 1200 }).resize(width, height, { fit: "contain" });
  if (background) pipeline = pipeline.flatten({ background });
  const info = await pipeline.png({ compressionLevel: 9 }).toFile(outPath);
  console.log(`  ${path.relative(root, outPath).padEnd(38)} ${info.width}×${info.height}  ${(info.size / 1024).toFixed(1)} kB`);
  return outPath;
}

const mark = path.join(brand, "mark.svg");
const markPad = path.join(brand, ".maskable.svg");
const lockup = path.join(brand, "logo.svg");
const og = path.join(brand, "og.svg");

// Maskable icons need a 20% safe zone: re-render the mark inside a padded tile.
const rawMark = await sharp(mark, { density: 1200 }).resize(320, 320).toBuffer();
await sharp({
  create: { width: 512, height: 512, channels: 4, background: "#06110B" },
})
  .composite([{ input: rawMark, top: 96, left: 96 }])
  .png()
  .toFile(markPad);

console.log("Brand assets");
for (const size of [48, 96, 192, 512]) {
  await fromSvg(mark, path.join(brand, `icon-${size}.png`), size);
}
await fromSvg(mark, path.join(brand, "apple-icon-180.png"), 180);
await fromSvg(markPad, path.join(brand, "maskable-512.png"), 512);

// favicon.ico — ImageMagick handles the multi-resolution ICO container.
const ico = path.join(root, "public", "favicon.ico");
const sizes = [16, 32, 48];
const buffers = await Promise.all(
  sizes.map((size) => sharp(mark, { density: 1200 }).resize(size, size).png().toBuffer()),
);
const { execFile } = await import("node:child_process");
const tmp = await Promise.all(
  buffers.map(async (buf, i) => {
    const p = path.join("/tmp", `fav-${sizes[i]}.png`);
    await writeFile(p, buf);
    return p;
  }),
);
await new Promise((resolve, reject) =>
  execFile("convert", [...tmp, ico], (error) => (error ? reject(error) : resolve())),
);
console.log(`  ${path.relative(root, ico).padEnd(38)} 16+32+48 ICO`);

if (lockup) await fromSvg(lockup, path.join(brand, "logo-1200.png"), 1200, 300, "#040706");
await fromSvg(og, path.join(brand, "og-1200x630.png"), 1200, 630);

await import("node:fs/promises").then((fs) => fs.rm(markPad, { force: true }));
console.log("Done.");
