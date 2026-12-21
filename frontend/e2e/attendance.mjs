// Records attendance on a past appointment. Needs one booked appointment in the past. TEST database only.
import { launch, open, go } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const p = await open(b); p.setDefaultTimeout(8000);
try {
  await go(p, '/appointments');
  await p.getByRole('tab', { name: 'Appointments' }).or(p.locator('main').getByRole('button', { name: 'Appointments', exact: true })).first().click();
  await p.getByLabel('From day').fill(''); await p.getByLabel('Status').selectOption('booked'); await p.waitForTimeout(1200);
  const row = p.locator('tbody tr').filter({ has: p.getByRole('button', { name: 'Did not attend' }) }).first();
  const ref = (await row.locator('.mono').innerText()).trim();
  await row.getByRole('button', { name: 'Did not attend' }).click(); await p.waitForTimeout(900);
  await p.getByLabel('Status').selectOption('no_show'); await p.waitForTimeout(1200);
  ok(await p.locator('tbody tr').filter({ hasText: ref }).count() === 1, 'recorded as did not attend');
  ok(/did not/.test(await p.locator('main').innerText()), 'attendance line shown');
  await p.screenshot({ path: 'e2e/shots/attendance.jpg' });
  console.log('page errors', p.errs.filter((x) => !/Failed to load/.test(x)));
} catch (e) { console.log('FAIL', String(e).slice(0, 600)); await p.screenshot({ path: 'e2e/shots/attendance-fail.png' }); }
await b.close();
