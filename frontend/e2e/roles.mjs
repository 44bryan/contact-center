// Every role: open each page in its menu, expect no refused request; try each other page by address, expect no data.
import { launch, open, go, ROUTES } from './app.mjs';
const roles = (process.argv[2] ?? 'agent,supervisor,auditor,executive').split(','), b = await launch(), res = {};
await Promise.all(roles.map(async role => {
  const p = await open(b, { role }); const r = res[role] = { menu: [], errs: [], buttons: {}, blocked: [], leak: [] };
  r.errs.push(...p.errs.map(e => '/ ' + e));
  await p.evaluate(() => { for (const x of document.querySelectorAll('nav button[aria-expanded=false]')) x.click(); }); await p.waitForTimeout(200);
  r.menu = await p.evaluate(() => [...new Set([...document.querySelectorAll('nav a[href]')].map(a => a.getAttribute('href')))]);
  for (const u of r.menu) { p.errs.length = 0; await go(p, u); r.errs.push(...p.errs.map(e => u + ' ' + e)); r.buttons[u] = await p.evaluate(() => [...new Set([...document.querySelectorAll('main button')].map(x => (x.getAttribute('aria-label') || x.textContent).trim().slice(0, 40)))]); const t = await p.evaluate(() => document.querySelector('main').innerText); if (/cannot see|do not have permission|did not load/.test(t)) r.errs.push(u + ' TEXT ' + t.match(/.{0,60}(cannot see|do not have permission|did not load).{0,60}/)[0]); }
  for (const u of ROUTES.filter(x => !r.menu.includes(x))) { p.errs.length = 0; await go(p, u); const o = await p.evaluate(() => [location.pathname, document.querySelector('main').innerText.slice(0, 80).replace(/\n/g, ' / ')]); r.blocked.push(`${u} -> ${o[0]}: ${o[1]}`); if (p.errs.length) r.leak.push(u + ' ' + p.errs.join(';')); }
  await p.context().close();
}));
await b.close();
for (const [k, r] of Object.entries(res)) { console.log(`== ${k}: ${r.menu.length} pages, blocked ${r.blocked.length}`); console.log('  errs', r.errs); if (r.leak.length) console.log('  requests on blocked pages', r.leak); console.log('  blocked sample', r.blocked[0]); }
