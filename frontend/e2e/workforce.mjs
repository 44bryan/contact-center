// Workforce pages in the browser. TEST database only.
import { launch, open } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const axe = async (p, what) => { await p.evaluate(axeSrc); const v = await p.evaluate(async () => (await axe.run(document.body, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 90)}`)); ok(!v.length, `no accessibility violations on ${what} ${v.join(' | ')}`); };
const day = new Date(Date.now() + (3 + Math.floor(Math.random() * 300)) * 86400000).toISOString().slice(0, 10);  // a fresh day each run: the test database keeps earlier runs
try {
  const p = await open(b, { w: 1500, h: 1000, path: '/workforce' });
  await p.getByRole('heading', { name: /Workforce/i }).first().waitFor();
  await p.getByText('Staff now').first().waitFor();
  ok(true, 'the live board loads');
  await axe(p, 'the board');
  await p.getByRole('tab', { name: 'Schedule' }).click();
  await p.getByRole('button', { name: 'Plan a shift' }).click();
  const d = p.getByRole('dialog');
  const person = d.getByLabel('Person');
  const options = await person.locator('option').allTextContents();
  await person.selectOption({ index: Math.min(1, options.length - 1) });
  await d.getByLabel('Day').fill(day);
  await d.getByLabel('Break from').fill('12:00'); await d.getByLabel('Break to').fill('12:30');
  await d.getByRole('button', { name: 'Save shift' }).click();
  await p.getByText('Shift saved').waitFor();
  ok(true, 'a shift with a break is planned');
  await p.getByRole('button', { name: /\d\d:\d\d–\d\d:\d\d/ }).first().waitFor();
  ok(true, 'the shift appears in the week');
  await d.waitFor({ state: 'detached' }).catch(() => {});
  await p.getByRole('button', { name: 'Plan a shift' }).click();
  await p.getByRole('dialog').getByLabel('Person').selectOption({ index: Math.min(1, options.length - 1) });
  await p.getByRole('dialog').getByLabel('Day').fill(day);
  await p.getByRole('dialog').getByRole('button', { name: 'Save shift' }).click();
  await p.getByText(/already has a shift/).waitFor();
  ok(true, 'a clashing shift is refused with the reason');
  await p.getByRole('dialog').getByRole('button', { name: 'Close' }).click();
  await axe(p, 'the schedule');
  await p.getByRole('tab', { name: 'Cover' }).click();
  await p.getByText('Cover for the next 7 days').waitFor();
  await axe(p, 'cover');
  await p.getByRole('tab', { name: 'Leave' }).click();
  await p.getByRole('tab', { name: 'Holidays' }).click();
  await p.getByText('Hospital holidays').waitFor();
  ok(true, 'leave and holidays open');
  await p.goto(p.url().replace('/workforce', '/my-schedule')); await p.getByText('My shifts').waitFor();
  await axe(p, 'my schedule');
  const real = p.errs.filter((x) => !/409|Conflict/.test(x)); ok(real.length === 0, 'no page errors ' + real.join(' | '));  // the 409 is the clash this test causes on purpose
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
