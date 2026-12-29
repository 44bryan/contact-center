// Agent workspace: assign, priority, summary and a suggested reply that is edited before sending. TEST database only.
import { launch, open, go, settle, TOK, URL_ } from './app.mjs';
const b = await launch(), phone = '+2376' + String(Date.now()).slice(-8), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const p = await open(b); p.setDefaultTimeout(8000);
try {
  await go(p, '/inbox');
  const id = await p.evaluate(async (phone) => { const h = { Authorization: `Bearer ${sessionStorage.micei_token}`, 'Content-Type': 'application/json' }; await fetch('/api/v1/simulator/inbound', { method: 'POST', headers: h, body: JSON.stringify({ phone, text: 'What are your opening hours?' }) }); return (await (await fetch('/api/v1/conversations?q=' + encodeURIComponent(phone), { headers: h })).json()).items[0].id; }, phone);
  await go(p, '/inbox?id=' + id);
  const side = p.getByRole('complementary', { name: 'Patient details' });
  await side.getByLabel('Priority').selectOption('high'); await p.waitForTimeout(700);
  ok(await side.getByLabel('Priority').inputValue() === 'high', 'priority saved');
  await side.getByLabel('Assigned to').selectOption({ index: 0 }).catch(() => {});
  await p.getByRole('button', { name: 'Take over', exact: true }).click(); await p.waitForTimeout(900);
  ok(await side.getByLabel('Assigned to').inputValue() !== '', 'takeover shows me as assigned');
  await p.getByRole('button', { name: 'Share or reuse text' }).click(); await p.getByRole('button', { name: 'Suggested replies' }).click();
  await p.locator('.plusmenu .opt').first().click();
  const box = p.locator('main textarea'); ok((await box.inputValue()).length > 10, 'suggestion fills the reply box, nothing sent');
  ok(/Patient messages/.test(await side.innerText()), 'summary shown');
  await p.screenshot({ path: 'e2e/shots/workspace-1440.jpg' });
  await side.getByLabel('Assigned to').selectOption(''); await p.waitForTimeout(900);
  ok(/returned the conversation to the queue/.test(await p.locator('main').innerText()), 'returned to the queue');
  console.log('page errors', p.errs.filter(x => !/Failed to load/.test(x)));
} catch (e) { console.log('FAIL', String(e).slice(0, 500)); await p.screenshot({ path: 'e2e/shots/workspace-fail.png' }); }
await b.close();
