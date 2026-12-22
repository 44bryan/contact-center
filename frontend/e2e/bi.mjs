// Dashboard filters in the browser. TEST database only.
import { launch, open } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
try {
  const p = await open(b, { w: 1400, h: 1000, path: '/' });
  await p.getByText('Conversations', { exact: true }).first().waitFor();
  const before = await p.locator('main').innerText();
  await p.getByLabel('From').fill('2020-01-01'); await p.getByLabel('To').fill('2020-01-31');
  await p.getByText('No conversations in this period').first().waitFor({ timeout: 10000 });
  ok(true, 'a date range in the past shows an honest empty state, not invented numbers');
  await p.getByRole('button', { name: 'Clear the dates' }).click();
  await p.getByText('Conversations', { exact: true }).first().waitFor();
  await p.getByLabel('Department').selectOption({ index: 1 });
  await p.waitForTimeout(1200);
  ok(!/NaN|undefined/.test(await p.locator('main').innerText()), 'a department filter shows no broken values');
  await p.evaluate(axeSrc);
  const v = await p.evaluate(async () => (await axe.run(document.body, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 90)}`));
  ok(!v.length, 'no accessibility violations on the dashboard with filters ' + v.join(' | '));
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
