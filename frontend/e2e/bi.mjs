// Dashboard filters in the browser. TEST database only.
import { launch, open } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
try {
  const p = await open(b, { w: 1400, h: 1000, path: '/' });
  await p.getByText('Conversations', { exact: true }).first().waitFor();
  for (const label of ['24 h', '7 days', '12 months', '30 days']) { await p.getByRole('button', { name: label, exact: true }).click(); await p.waitForTimeout(900); ok(!/NaN|undefined/.test(await p.locator('main').innerText()), 'period ' + label + ' shows no broken values'); }
  // The free date range, channel and department filters were removed from the dashboard on purpose; one period selector remains.
  ok(await p.getByLabel('From').count() === 0 && await p.getByRole('button', { name: 'Export CSV' }).count() === 0, 'dashboard has no date inputs and no export button');
  await p.evaluate(axeSrc);
  const v = await p.evaluate(async () => (await axe.run(document.body, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 90)}`));
  ok(!v.length, 'no accessibility violations on the dashboard ' + v.join(' | '));
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
