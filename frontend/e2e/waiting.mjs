// Waiting list: add, see the next free place, remove. Attendance buttons on past appointments. TEST database only.
import { launch, open, go } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const p = await open(b); p.setDefaultTimeout(8000);
try {
  await go(p, '/appointments');
  await p.getByRole('tab', { name: 'Waiting list' }).or(p.getByRole('button', { name: 'Waiting list', exact: true })).first().click();
  const name = 'Waiting ' + String(Date.now()).slice(-6);
  await p.getByRole('button', { name: 'Add patient' }).click();
  await p.getByLabel('Patient full name').fill(name);
  await p.getByRole('dialog').getByLabel('Phone').fill('+2376' + String(Date.now()).slice(-8));
  await p.getByRole('dialog').getByRole('button', { name: 'Add', exact: true }).click();
  const row = p.locator('tbody tr').filter({ hasText: name }); await row.waitFor();
  ok(true, 'patient added to the waiting list');
  await p.screenshot({ path: 'e2e/shots/waiting-list.jpg' });
  await row.getByRole('button', { name: 'Remove', exact: true }).click();
  await p.getByRole('dialog').getByRole('button', { name: 'Remove', exact: true }).click(); await row.waitFor({ state: 'detached' });
  ok(true, 'removed');
  await p.getByRole('tab', { name: 'Appointments' }).or(p.locator('main').getByRole('button', { name: 'Appointments', exact: true })).first().click();
  await p.getByLabel('From day').fill(''); await p.getByLabel('Status').selectOption(''); await p.waitForTimeout(1200);
  console.log('     attendance buttons shown:', await p.getByRole('button', { name: 'Did not attend' }).count());
  console.log('page errors', p.errs.filter((x) => !/Failed to load/.test(x)));
} catch (e) { console.log('FAIL', String(e).slice(0, 600)); await p.screenshot({ path: 'e2e/shots/waiting-fail.png' }); }
await b.close();
