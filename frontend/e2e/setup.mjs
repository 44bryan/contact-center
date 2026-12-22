// AI tasks, costs ledger and the integration setup centre in the browser. TEST database only.
import { launch, open, go } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const axe = async (p, what) => { await p.evaluate(axeSrc); const v = await p.evaluate(async () => (await axe.run(document.body, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 90)}`)); ok(!v.length, `no accessibility violations on ${what} ${v.join(' | ')}`); };
try {
  const p = await open(b, { w: 1400, h: 1000, path: '/ai/providers' }); p.setDefaultTimeout(9000);
  const tasks = p.getByRole('table', { name: 'AI tasks' }).or(p.locator('table').filter({ hasText: 'Patient chatbot' })).first();
  await tasks.waitFor();
  ok(await tasks.getByText('Conversation summaries').count() === 1 && await tasks.getByText('Speech to text').count() === 1, 'every AI task is listed');
  await tasks.locator('tr').filter({ hasText: 'Translation' }).getByRole('button', { name: 'Change' }).click();
  const d = p.locator('dialog[open]');
  await d.getByLabel('Time limit (seconds)').fill('7'); await d.getByRole('button', { name: 'Save', exact: true }).click();
  await p.locator('.toast, [role=status]').filter({ hasText: 'AI task saved' }).first().waitFor();
  await tasks.locator('tr').filter({ hasText: 'Translation' }).getByText(/\b7 s\b/).waitFor();
  ok(true, 'a task keeps its own time limit');
  await tasks.locator('tr').filter({ hasText: 'Patient chatbot' }).getByRole('button', { name: 'Test' }).click();
  await tasks.locator('tr').filter({ hasText: 'Patient chatbot' }).getByText('Answered').waitFor();
  ok(true, 'the chatbot task can be tested');
  await axe(p, 'AI providers');

  await go(p, '/costs');
  await p.getByText('Month by month').first().waitFor();
  ok(await p.getByText('By provider and model').count() >= 1, 'usage by provider and model is shown');
  await p.getByLabel('Invoice or receipt number').fill('INV-E2E-1'); await p.getByLabel('Amount').fill('42');
  await p.getByRole('button', { name: 'Add cost' }).click();
  await p.locator('.toast, [role=status]').filter({ hasText: 'Cost saved' }).first().waitFor();
  const t2 = p.getByRole('table', { name: 'Typed-in costs' }).or(p.locator('table').filter({ hasText: 'INV-E2E-1' })).first();
  ok(/Billed/.test(await t2.innerText()) && /INV-E2E-1/.test(await t2.innerText()), 'a billed amount is kept, labelled as billed');
  await axe(p, 'costs');

  await go(p, '/integrations');
  const row = p.locator('li').filter({ hasText: 'Background worker' }).first();
  await row.getByRole('button', { name: 'Test the connection' }).click();
  await row.getByText(/Test (passed|failed)/).waitFor();
  ok(/background worker/i.test(await row.innerText()), 'the worker can be tested from the setup centre');
  const mail = p.locator('li', { has: p.locator('b.b', { hasText: /^Email$/ }) }).first();
  await mail.getByRole('button', { name: 'Test the connection' }).click();
  await mail.getByText('Test failed').waitFor();
  ok(/SMTP_HOST/.test(await mail.innerText()), 'email says exactly what is missing');
  await axe(p, 'the setup centre');
  await go(p, '/sentiment');
  await p.getByText('Not enough', { exact: false }).first().waitFor().catch(() => {});
  ok(await p.getByText('They do not say how a person feels').count() === 1, 'sentiment says it reads wording, not people');
  ok(await p.getByRole('combobox', { name: 'Channel' }).count() === 1 && await p.getByRole('combobox', { name: 'Department' }).count() === 1, 'sentiment can be filtered by channel and department');
  await axe(p, 'sentiment');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); }
await b.close();
