// "/" quick replies with variables, and drafts that survive a reload. TEST database only.
import { launch, open, URL_, TOK } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const H = { Authorization: `Bearer ${TOK.admin}`, 'Content-Type': 'application/json' };
const stamp = Date.now().toString().slice(-7);
await fetch(`${URL_}/api/v1/saved-replies`, { method: 'POST', headers: H, body: JSON.stringify({ title: `Greeting ${stamp}`, category: 'general', body_en: 'Hello {{first_name}}, this is {{agent}} at {{hospital}}.', body_fr: 'Bonjour {{first_name}}, ici {{agent}}.' }) });
const sent = await (await fetch(`${URL_}/api/v1/simulator/inbound`, { method: 'POST', headers: H, body: JSON.stringify({ phone: `+23769${stamp}`, name: 'Amina Test', text: 'Hello, can I speak to a person please?', channel: 'whatsapp' }) })).json();
try {
  const p = await open(b, { path: `/inbox?id=${sent.conversation_id}` });
  await p.getByRole('button', { name: 'Take over' }).first().click(); await p.waitForTimeout(700);
  const box = p.getByLabel('Reply to patient');
  await box.fill(`/Greeting ${stamp}`);
  await p.getByRole('listbox', { name: 'Saved replies' }).waitFor(); await p.getByRole('listbox', { name: 'Saved replies' }).getByRole('option').first().waitFor(); await p.waitForTimeout(300);
  await box.press('Enter');
  const v = await box.inputValue();
  ok(/Hello Amina, this is .+ at Magrabi/.test(v) && !v.includes('{{'), 'the slash menu inserts the saved reply with the patient and agent filled in: ' + v.slice(0, 60));
  await box.fill('A half written answer'); await p.waitForTimeout(300);
  await p.reload(); await p.getByLabel('Reply to patient').waitFor();
  ok((await p.getByLabel('Reply to patient').inputValue()) === 'A half written answer', 'an unsent draft is still there after a reload');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
