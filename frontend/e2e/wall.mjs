// Wall display and saved appearance. TEST database only.
import { launch, open, go, settle, URL_, TOK } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const api = async (role, path, body, method) => { const r = await fetch(`${URL_}/api/v1${path}`, { method: method ?? (body ? 'PUT' : 'GET'), headers: { Authorization: `Bearer ${TOK[role]}`, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); return r.status; };
try {
  const p = await open(b, { w: 1920, h: 1080 });
  await go(p, '/wallboard');
  const text = await p.locator('main').innerText();
  ok(/Patients waiting/.test(text) && /Longest wait/.test(text) && /Staff available/.test(text), 'wall display shows the main figures');
  ok(!(await p.locator('.rail, nav').count()), 'no navigation on the wall display');
  ok(!/\+237|@/.test(text), 'no phone numbers or addresses on the wall display');
  await p.evaluate(axeSrc);
  const v = await p.evaluate(async () => (await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 80)}`));
  ok(!v.length, 'wall display has no accessibility violations ' + v.join(' | '));
  await p.screenshot({ path: 'e2e/shots/wallboard-1920.jpg', type: 'jpeg', quality: 80 });
  await p.setViewportSize({ width: 1280, height: 720 }); await p.waitForTimeout(300);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'no sideways scroll at 1280');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));

  const q = await open(b); await go(q, '/appearance');
  await q.getByRole('radio', { name: /Neutral Graphite/ }).check({ force: true }); await q.waitForTimeout(600);
  ok(await q.evaluate(() => document.documentElement.dataset.theme) === 'graphite', 'theme changes at once');
  await q.evaluate(() => localStorage.clear()); await q.reload(); await settle(q);
  ok(await q.evaluate(() => document.documentElement.dataset.theme) === 'graphite', 'theme is kept with the account, not only the browser');
  await q.getByRole('radio', { name: /MICEI Blue/ }).check({ force: true }); await q.waitForTimeout(400);
  await q.getByLabel('Default theme').selectOption('contrast'); await q.waitForTimeout(700);
  ok(await api('admin', '/auth/me/appearance', { theme: '' }) === 200, 'own choice removed');
  await q.evaluate(() => localStorage.clear()); await q.reload(); await settle(q);
  ok(await q.evaluate(() => document.documentElement.dataset.theme) === 'contrast', 'the hospital default applies to someone with no choice of their own');
  await q.getByLabel('Default theme').selectOption(''); await q.waitForTimeout(600);
  // a theme saved before the reduction to three maps to the nearest current one
  ok(await api('admin', '/auth/me/appearance', { theme: 'ocean' }) === 200, 'legacy theme still accepted');
  await q.evaluate(() => localStorage.clear()); await q.reload(); await settle(q);
  ok(await q.evaluate(() => document.documentElement.dataset.theme) === 'micei', 'a saved earlier theme (ocean) shows as MICEI Blue');
  await api('admin', '/auth/me/appearance', { theme: '' });
  ok(await api('agent', '/wallboard') === 403 && await api('executive', '/wallboard') === 200, 'wall display figures need supervisor or dashboard access');
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
