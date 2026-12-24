// Renders the app icon from the SVG drawings: icon.ico (one drawing per size) and icon.png (256 px).
//   node render_icons.mjs <folder with the SVG files> <output folder>
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const [, , from, to] = process.argv;
// Windows picks the image by size; 32 px comes first for programs that only read the first one.
const SIZES = [32, 16, 20, 24, 40, 48, 64, 128, 256];
const drawing = (size) => (size >= 48 ? 'large' : size >= 24 ? 'medium' : 'small');
const browser = await chromium.launch();
const images = [];
for (const size of SIZES) {
  const page = await browser.newPage({ viewport: { width: size, height: size } });
  const svg = readFileSync(join(from, `icon-${drawing(size)}.svg`), 'utf8');
  await page.setContent(`<style>body{margin:0}svg{display:block;width:${size}px;height:${size}px}</style>${svg}`);
  images.push(await page.screenshot({ omitBackground: true }));
  await page.close();
}
await browser.close();
const head = Buffer.alloc(6 + 16 * SIZES.length);
head.writeUInt16LE(1, 2);
head.writeUInt16LE(SIZES.length, 4);
let offset = head.length;
SIZES.forEach((size, i) => {
  const at = 6 + 16 * i;
  head.writeUInt8(size % 256, at);
  head.writeUInt8(size % 256, at + 1);
  head.writeUInt16LE(1, at + 4);
  head.writeUInt16LE(32, at + 6);
  head.writeUInt32LE(images[i].length, at + 8);
  head.writeUInt32LE(offset, at + 12);
  offset += images[i].length;
});
writeFileSync(join(to, 'icon.ico'), Buffer.concat([head, ...images]));
writeFileSync(join(to, 'icon.png'), images[SIZES.indexOf(256)]);
