// Design system check: all six appearances (3 themes x light/dark). Every colour pair on /design-system must meet its minimum
// (4.5:1 text, 3:1 borders/focus/graphics) with the values the browser really computes. Also: no sideways scroll, screenshots.
import { launch, open, go, settle } from './app.mjs';
import fs from 'fs';
const dir = process.env.DS_DIR ?? 'e2e/ds'; fs.mkdirSync(dir, { recursive: true });
const b = await launch(), bad = [];
for (const theme of ['micei', 'graphite', 'contrast']) for (const mode of ['light', 'dark']) {
  const p = await open(b, { w: 1280, h: 2400, dark: mode === 'dark' });
  await p.evaluate(([t, m]) => { localStorage.setItem('micei_theme', t); localStorage.setItem('micei_mode', m); }, [theme, mode]);
  await p.reload(); await settle(p); await go(p, '/design-system'); await p.waitForSelector('tr[data-pair]'); await p.waitForTimeout(400);
  const o = await p.evaluate(() => ({ t: document.documentElement.dataset.theme, dark: document.documentElement.classList.contains('dark'), wide: document.documentElement.scrollWidth - innerWidth,
    fails: [...document.querySelectorAll('tr[data-pair]')].filter((r) => /Fail/.test(r.textContent)).map((r) => r.dataset.pair + ' ' + r.children[1].textContent), n: document.querySelectorAll('tr[data-pair]').length }));
  if (o.t !== theme || o.dark !== (mode === 'dark')) bad.push(`${theme}/${mode}: applied ${o.t}/${o.dark}`);
  if (o.n < 13) bad.push(`${theme}/${mode}: only ${o.n} pairs measured`);
  if (o.fails.length) bad.push(`${theme}/${mode}: FAIL ${o.fails.join('; ')}`);
  if (o.wide > 1) bad.push(`${theme}/${mode}: sideways scroll +${o.wide}`);
  await p.screenshot({ path: `${dir}/design-system-${theme}-${mode}.png`, fullPage: true });
  console.log('checked', theme, mode, o.n, 'pairs');
  await p.context().close();
}
await b.close();
if (bad.length) { for (const x of bad) console.log('FAIL', x); process.exit(1); } else console.log('all six appearances pass');
