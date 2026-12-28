import * as pw from 'file:///C:/Users/GROD/Pictures/micei-contact-centre%202/frontend/node_modules/playwright-core/index.mjs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
const dir = path.dirname(fileURLToPath(import.meta.url));
fs.mkdirSync(path.join(dir, 'shots'), { recursive: true });
const only = process.argv.slice(2);
const screens = [
  ['desktop-dashboard', 1440, 900, false], ['desktop-inbox', 1440, 900, false],
  ['mobile-dashboard', 390, 844, true], ['mobile-conversations', 390, 844, true], ['mobile-chat', 390, 844, true],
  ['desktop-contacts', 1440, 900, false], ['desktop-settings', 1440, 900, false], ['tokens', 1440, 900, false, true]
];
const browser = await pw.chromium.launch({ channel: 'chrome' });
for (const [name, w, h, mobile, full] of screens) {
  if (only.length && !only.includes(name)) continue;
  if (!fs.existsSync(path.join(dir, name + '.html'))) continue;
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: mobile ? 2 : 1, isMobile: mobile, hasTouch: mobile });
  const page = await ctx.newPage();
  await page.goto(pathToFileURL(path.join(dir, name + '.html')).href, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  const ov = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, font: getComputedStyle(document.body).fontFamily.slice(0, 20), loaded: document.fonts.check('14px Inter') }));
  console.log(name, JSON.stringify(ov), mobile && ov.sw > ov.cw ? 'HORIZONTAL OVERFLOW' : 'ok');
  await page.screenshot({ path: path.join(dir, 'shots', name + '.png'), fullPage: !!full });
  await ctx.close();
}
await browser.close();
