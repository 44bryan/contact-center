import * as pw from 'file:///C:/Users/GROD/Pictures/micei-contact-centre%202/frontend/node_modules/playwright-core/index.mjs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import fs from 'node:fs';
const dir = path.dirname(fileURLToPath(import.meta.url));
fs.mkdirSync(path.join(dir, 'shots'), { recursive: true });
const D = { width: 1440, height: 900 }, M = { width: 390, height: 844 };
const screens = [
  ['desktop-dashboard', D], ['desktop-inbox', D], ['desktop-contacts', D], ['desktop-settings', D],
  ['mobile-dashboard', M], ['mobile-conversations', M], ['mobile-chat', M], ['tokens', { width: 1440, height: 900, full: true }],
];
const only = process.argv.slice(2);
const browser = await pw.chromium.launch({ channel: 'chrome' });
const report = [];
for (const [name, vp] of screens) {
  if (only.length && !only.includes(name)) continue;
  const mobile = vp.width === 390;
  const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, deviceScaleFactor: mobile ? 2 : 1, isMobile: mobile, hasTouch: mobile });
  const page = await ctx.newPage();
  const file = path.join(dir, name + '.html');
  if (!fs.existsSync(file)) { await ctx.close(); continue; }
  await page.goto(pathToFileURL(file).href, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(400);
  const o = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, font: getComputedStyle(document.body).fontFamily, loaded: document.fonts.check('14px "IBM Plex Sans"') }));
  await page.screenshot({ path: path.join(dir, 'shots', name + '.png'), fullPage: !!vp.full });
  report.push(`${name}: scrollWidth=${o.sw} innerWidth=${o.iw} overflow=${o.sw > o.iw} plexLoaded=${o.loaded}`);
  await ctx.close();
}
await browser.close();
console.log(report.join('\n'));

