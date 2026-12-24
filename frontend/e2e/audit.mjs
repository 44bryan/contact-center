// Responsive audit. Usage: node e2e/audit.mjs <outDir> [routes|all] [widths]
// Every page x phone/tablet/laptop sizes x light/dark. Screenshots plus measured problems:
// page-level sideways scroll, clipped text, touch targets under 44px (phone and tablet), contrast failures.
// Writes <outDir>/report.json. Runs one browser context at a time (low memory).
import { launch, open, go, ROUTES, slug } from './app.mjs';
import fs from 'fs';
const [dir = process.env.AUDIT_DIR ?? 'e2e/audit', routesArg = process.env.AUDIT_ROUTES ?? 'all', widthsArg = process.env.AUDIT_SIZES] = process.argv.slice(2);
const routes = routesArg === 'all' ? ROUTES : routesArg.split(',');
const sizes = (widthsArg ? widthsArg.split(',') : ['360x740', '390x844', '768x1024', '1024x768', '1440x900']).map((s) => s.split('x').map(Number));
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
fs.mkdirSync(dir, { recursive: true });
const b = await launch(), out = [];
for (const [w, h] of sizes) for (const dark of [false, true]) {
  const p = await open(b, { w, h, dark });
  await p.evaluate(axeSrc);
  const touch = w <= 1024;
  const visit = async (label, r, before) => {
    p.errs.length = 0; await go(p, r); if (before) await before(p);
    const o = await p.evaluate(async (touch) => {
      const vw = innerWidth, de = document.documentElement, main = document.querySelector('main');
      const nm = (e) => `${e.tagName.toLowerCase()}.${String(e.className?.baseVal ?? e.className).slice(0, 24)} "${(e.textContent || e.getAttribute('aria-label') || '').trim().slice(0, 24)}"`;
      const inScroller = (e) => { for (let x = e.parentElement; x && x !== document.body; x = x.parentElement) { const s = getComputedStyle(x); if (/auto|scroll|hidden/.test(s.overflowX) && x.scrollWidth >= x.clientWidth) return x !== main; } return false; };
      const over = [], clip = [], small = [];
      for (const e of document.querySelectorAll('#root *')) {
        const q = e.getBoundingClientRect(); if (!q.width || !q.height || e.closest('.sr,.skip,svg,.recharts-wrapper')) continue;
        const st = getComputedStyle(e); if (st.visibility === 'hidden' || st.display === 'none') continue;
        if (q.right > vw + 1 && !inScroller(e)) over.push(nm(e));
        if (e.children.length === 0 && e.scrollWidth > e.clientWidth + 2 && st.overflowX === 'visible' && st.display !== 'inline') clip.push(nm(e));
        if (touch && e.matches('button,a[href],input:not([type=hidden]):not([type=checkbox]):not([type=radio]),select,textarea,[role=tab],[role=option]') && !e.closest('label,.sr') && (q.height < 44 || q.width < 44)) small.push(nm(e) + ` ${Math.round(q.width)}x${Math.round(q.height)}`);
      }
      const ctl = [...document.querySelectorAll('main select, main input:not([type=hidden]):not([type=checkbox]):not([type=radio]), main [role=combobox]')].filter((e) => !e.closest('.fpanel') && e.getBoundingClientRect().width && e.getBoundingClientRect().top < 700).length;
      const ax = await axe.run(document, { runOnly: ['color-contrast'], resultTypes: ['violations'] });
      return { ctl, wide: Math.max(de.scrollWidth - vw, main ? main.scrollWidth - main.clientWidth : 0), over: [...new Set(over)].length, overEx: [...new Set(over)].slice(0, 4), clip: [...new Set(clip)].length, clipEx: [...new Set(clip)].slice(0, 3), small: small.length, smallEx: [...new Set(small)].slice(0, 4), contrast: ax.violations.reduce((n, v) => n + v.nodes.length, 0), contrastEx: ax.violations.flatMap((v) => v.nodes.slice(0, 2).map((n) => n.target.join(' ').slice(0, 50))).slice(0, 3) };
    }, touch);
    out.push({ page: label, size: `${w}x${h}`, theme: dark ? 'dark' : 'light', ...o, errs: [...p.errs].slice(0, 3) });
    await p.screenshot({ path: `${dir}/${label}-${w}-${dark ? 'dark' : 'light'}.png` });
  };
  for (const r of routes) await visit(slug(r), r).catch((e) => out.push({ page: slug(r), size: `${w}x${h}`, theme: dark ? 'dark' : 'light', fatal: String(e).slice(0, 120) }));
  if (routesArg === 'all' || routes.includes('/inbox')) {
    await visit('inbox-thread', '/inbox', async (pg) => { await pg.locator('.queue ul li button, .queue ul li a').first().click({ timeout: 4000 }).catch(() => pg.errs.push('NO CONVERSATION TO OPEN')); await pg.waitForTimeout(900); }).catch(() => {});
  }
  await p.context().close();
  fs.writeFileSync(`${dir}/report.json`, JSON.stringify(out, null, 1));
  console.log('done', w, dark ? 'dark' : 'light', out.length);
}
await b.close();
