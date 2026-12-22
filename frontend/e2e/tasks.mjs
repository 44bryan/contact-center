// Patient records and follow-up tasks in the browser. TEST database only.
import { launch, open, go, URL_, TOK } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const uid = Date.now().toString().slice(-7), name = `Browser Patient ${uid}`, phone = `+23766${uid}`;
const axe = async (p, what) => { await p.evaluate(axeSrc); const v = await p.evaluate(async () => (await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 80)}`)); ok(!v.length, `no accessibility violations: ${what} ${v.join(' | ')}`); };
try {
  const p = await open(b, { path: '/contacts' });
  await p.getByRole('button', { name: 'Add patient' }).click();
  const d = () => p.getByRole('dialog');
  await d().getByLabel('Full name').fill(name); await d().getByLabel('Phone', { exact: true }).fill(phone); await d().getByLabel('Tags').fill('Insurance, VIP');
  await d().getByRole('button', { name: 'Add patient' }).click();
  await p.getByRole('heading', { name }).waitFor();
  ok(true, 'a patient can be added and opens straight away');
  await p.getByRole('button', { name: 'Edit patient' }).click();
  await d().getByLabel('Messages (phone)').selectOption('opted_in');
  await d().getByLabel('Where did the patient say so?').fill('At the front desk');
  await d().getByRole('button', { name: 'Save', exact: true }).click();
  await p.getByText('Consent history').waitFor();
  ok(/At the front desk/.test(await p.locator('main').innerText()), 'a consent change is kept with where it came from');

  await p.getByRole('button', { name: 'Add a follow-up' }).first().click();
  await d().getByLabel('What needs to be done').fill('Call about the new glasses');
  await d().getByLabel('Type').selectOption('optical_order');
  await d().getByRole('button', { name: 'Add follow-up' }).click();
  await p.getByText('Call about the new glasses').first().waitFor();
  ok(true, 'a follow-up added from the patient record appears on it');
  await axe(p, 'patient record');

  await go(p, '/tasks');
  await p.getByText('Call about the new glasses').waitFor();
  ok(true, 'the follow-up is in my list');
  await p.getByRole('tab', { name: 'Calendar' }).click().catch(() => p.getByRole('button', { name: 'Calendar' }).click());
  await p.waitForTimeout(500); await p.getByRole('tab', { name: 'List' }).click().catch(() => p.getByRole('button', { name: 'List' }).click());
  await p.getByRole('button', { name: /Complete: Call about the new glasses/ }).click();
  await d().getByLabel('What happened').fill('Patient told');
  await d().getByRole('button', { name: 'Mark as done' }).click();
  await p.waitForFunction(() => !document.body.innerText.includes('Call about the new glasses'), null, { timeout: 8000 });
  ok(true, 'completing a follow-up removes it from my open list');
  await axe(p, 'follow-ups page');

  await go(p, '/contacts');
  await p.getByRole('button', { name: 'Possible duplicates' }).click();
  await p.getByRole('dialog').waitFor();
  ok(true, 'the duplicates review opens for a supervisor-level role');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
