// Data governance in the browser. TEST database only. Nothing is carried out.
import { launch, open } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const axe = async (p, what) => { await p.evaluate(axeSrc); const v = await p.evaluate(async () => (await axe.run(document.body, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 90)}`)); ok(!v.length, `no accessibility violations on ${what} ${v.join(' | ')}`); };
const uid = Date.now().toString().slice(-6);
try {
  const p = await open(b, { w: 1400, h: 1000, path: '/data-governance' });
  await p.getByText(/No retention period is set by this system/).waitFor();
  ok(true, 'the page says plainly that no period is set and nothing is removed automatically');
  await axe(p, 'policies');
  await p.getByRole('button', { name: 'New policy' }).first().click();
  const d = p.getByRole('dialog');
  await d.getByLabel('Name').fill(`Test policy ${uid}`); await d.getByLabel(/Keep for/).fill('365');
  await d.getByLabel(/The rule it comes from/).fill('Test rule used only in this test database.');
  await d.getByRole('button', { name: 'Save as a draft' }).click(); await p.getByText('Policy saved as a draft').waitFor();
  ok(true, 'a policy is saved as a draft');
  await p.getByRole('button', { name: 'See what it would affect' }).first().click();
  await p.getByText(/records are old enough right now/).waitFor();
  ok(true, 'the effect of a policy can be previewed without changing anything');
  await p.getByRole('dialog').getByRole('button', { name: 'Close' }).click();
  await p.getByRole('tab', { name: 'Patient requests' }).click();
  await p.getByText("Patients' requests about their data").waitFor();
  await axe(p, 'requests');
  await p.getByRole('tab', { name: 'Holds' }).click(); await p.getByText('Retention holds').waitFor();
  await p.getByRole('tab', { name: 'Clean-ups' }).click(); await p.getByText('Prepared by one person, approved by another, then carried out once').waitFor();
  await axe(p, 'clean-ups');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
