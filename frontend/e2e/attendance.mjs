// Records attendance on a past appointment it creates itself. TEST database only.
import { launch, open, go } from './app.mjs';
import { execFileSync } from 'child_process';
// Each run creates its own past appointment, so it does not depend on earlier runs or other tests.
const seeded = execFileSync(process.env.E2E_PYTHON || 'python', ['tools/seed_past_appointment.py'], { cwd: '../backend', env: { ...process.env, PYTHONPATH: '.' } }).toString().trim().split(/\s+/).pop();
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const p = await open(b); p.setDefaultTimeout(8000);
try {
  await go(p, '/appointments');
  await p.getByRole('tab', { name: 'Appointments' }).or(p.locator('main').getByRole('button', { name: 'Appointments', exact: true })).first().click();
  await p.getByLabel('From day').fill(''); await p.getByLabel('Status').selectOption('booked'); await p.waitForTimeout(1200);
  const row = p.locator('tbody tr').filter({ hasText: seeded }).filter({ has: p.getByRole('button', { name: 'Did not attend' }) }).first();
  const ref = (await row.locator('.mono').innerText()).trim();
  await row.getByRole('button', { name: 'Did not attend' }).click(); await p.waitForTimeout(900);
  await p.getByLabel('Status').selectOption('no_show'); await p.waitForTimeout(1200);
  ok(await p.locator('tbody tr').filter({ hasText: ref }).count() === 1, 'recorded as did not attend');
  ok(/did not/.test(await p.locator('main').innerText()), 'attendance line shown');
  await p.screenshot({ path: 'e2e/shots/attendance.jpg' });
  console.log('page errors', p.errs.filter((x) => !/Failed to load/.test(x)));
} catch (e) { console.log('FAIL', String(e).slice(0, 600)); process.exitCode = 1; await p.screenshot({ path: 'e2e/shots/attendance-fail.png' }); }
await b.close();
