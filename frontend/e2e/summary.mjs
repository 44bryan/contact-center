// Saved conversation summary in the inbox: made at handover, editable, versioned. TEST database only.
import { launch, open, URL_, TOK } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const H = { Authorization: `Bearer ${TOK.admin}`, 'Content-Type': 'application/json' };
const stamp = Date.now().toString().slice(-7);
const sent = await (await fetch(`${URL_}/api/v1/simulator/inbound`, { method: 'POST', headers: H, body: JSON.stringify({ phone: `+23769${stamp}`, name: 'Summary Test', text: 'Hello, I want to speak to a person about my appointment', channel: 'whatsapp' }) })).json();
try {
  const p = await open(b, { path: `/inbox?id=${sent.conversation_id}` });
  const panel = p.getByRole('region', { name: 'Conversation summary' });
  await panel.getByText('Made from the record by fixed rules').waitFor();
  ok(/At handover/.test(await panel.innerText()) && /not verified clinical/.test(await panel.innerText()), 'a summary was made at handover and says it is not verified');
  await p.getByRole('button', { name: 'Take over' }).first().click(); await p.waitForTimeout(600);
  await panel.getByRole('button', { name: 'Edit', exact: true }).click();
  await panel.getByLabel('Reason for contact').fill('Wants to move an appointment to next week');
  await panel.getByRole('button', { name: 'Save as a new version' }).click();
  await panel.getByText('Edited by staff').first().waitFor();
  ok(/Wants to move an appointment/.test(await panel.innerText()), 'a staff edit becomes the current summary');
  await panel.getByRole('button', { name: /Earlier versions/ }).click();
  await panel.locator('details').first().waitFor();
  ok(await panel.locator('details').count() >= 1, 'the earlier version stays in the history');
  await p.waitForTimeout(1500); // let the toast finish its entrance animation before scanning
  await p.evaluate(axeSrc);
  const v = await p.evaluate(async () => (await axe.run(document.body, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 90)}`));
  ok(!v.length, 'no accessibility violations ' + v.join(' | '));
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); }
await b.close();
