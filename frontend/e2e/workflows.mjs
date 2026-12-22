// Workflow editor in the browser. TEST database only; a test run changes nothing.
import { launch, open } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const uid = Date.now().toString().slice(-6);
try {
  const p = await open(b, { w: 1400, h: 1000, path: '/workflows' });
  await p.getByRole('button', { name: 'New workflow' }).click();
  await p.getByLabel('Start from').selectOption({ label: 'AI hands over to a person' });
  await p.getByLabel('Workflow name').fill(`Handover ${uid}`);
  await p.getByRole('button', { name: 'Create workflow' }).click();
  await p.getByRole('button', { name: 'Edit the design' }).waitFor();
  ok(true, 'a ready-made workflow is created');
  await p.getByRole('button', { name: 'Test' }).click();
  await p.getByRole('button', { name: 'Run the test' }).click();
  await p.getByText(/would create the follow-up/).waitFor({ timeout: 8000 });
  ok(true, 'a test shows what each step would do without doing it');
  await p.getByRole('button', { name: 'Close' }).first().click();
  await p.getByRole('button', { name: 'Edit the design' }).click();
  await p.getByLabel('Add a step').selectOption({ label: 'Wait' });
  await p.getByRole('button', { name: 'Add step' }).click();
  await p.getByRole('button', { name: 'Save design' }).click(); await p.getByText('Design saved').waitFor();
  ok(true, 'a step can be added and the design saved');
  await p.getByText('changes not published').first().waitFor().catch(() => {});
  await p.getByRole('button', { name: 'Publish' }).first().click();
  await p.getByText('Published', { exact: true }).first().waitFor();
  ok(true, 'the workflow is published as a version');
  await p.evaluate(axeSrc);
  const v = await p.evaluate(async () => (await axe.run(document.body, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 90)}`));
  ok(!v.length, 'no accessibility violations ' + v.join(' | '));
  await p.getByRole('button', { name: 'Run history' }).click();
  await p.getByRole('dialog').getByText('Test', { exact: true }).first().waitFor();
  ok(true, 'run history lists the test run and marks it as a test');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
