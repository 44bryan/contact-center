// Widths the sweep does not cover (1280, 320), the collapsed menu, the phone drawer and the sign-in page.
import { launch, open, go, ROUTES, URL_, settle } from './app.mjs';
const b = await launch(), bad = [];
for (const [w, h] of [[1280, 800], [320, 640]]) {
  const p = await open(b, { w, h });
  for (const r of ROUTES) { await go(p, r); const x = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth); if (x > 1) bad.push(`${w} ${r} +${x}px`); }
  if (w === 320) { await go(p, '/'); await p.getByRole('button', { name: 'Open menu' }).click(); await p.waitForTimeout(500); await p.screenshot({ path: 'e2e/shots/drawer-320.jpg' }); }
  else { await go(p, '/'); await p.getByRole('button', { name: /(Collapse|Hide|Show|Toggle).*(menu|sidebar|navigation)|sidebar|menu/i }).first().click().catch(() => bad.push('no collapse button')); await p.waitForTimeout(500); await p.screenshot({ path: 'e2e/shots/collapsed-1280.jpg' }); }
  await p.context().close();
}
for (const [w, h] of [[1440, 900], [375, 812], [320, 640]]) { const c = await b.newContext({ viewport: { width: w, height: h } }), p = await c.newPage(); await p.goto(URL_ + '/'); await p.waitForTimeout(1500); const x = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth); if (x > 1) bad.push(`${w} sign-in +${x}px`); await p.screenshot({ path: `e2e/shots/signin-${w}.jpg` }); await c.close(); }
console.log('overflow or missing:', bad.length, bad.slice(0, 20));
await b.close();
