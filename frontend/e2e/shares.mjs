// Share a poll/event/location/contact, star a message, pin a chat. TEST database only.
import { launch, open, URL_, TOK } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const H = { Authorization: `Bearer ${TOK.admin}`, 'Content-Type': 'application/json' };
const stamp = Date.now().toString().slice(-7);
const r = await (await fetch(`${URL_}/api/v1/simulator/inbound`, { method: 'POST', headers: H, body: JSON.stringify({ phone: `+23767${stamp}`, name: `Share Test ${stamp}`, text: 'Hello, I would like information' }) })).json();
try {
  const p = await open(b, { path: `/inbox?id=${r.conversation_id}` });
  await p.getByRole('button', { name: 'Take over' }).click(); await p.waitForTimeout(900);
  const plus = async (name) => { await p.getByRole('button', { name: 'Share or reuse text' }).click(); await p.getByRole('button', { name, exact: true }).click(); };
  await plus('Poll');
  await p.getByLabel('Question').fill('Best day?'); await p.getByLabel('Answer 1').fill('Monday'); await p.getByLabel('Answer 2').fill('Saturday');
  await p.getByRole('button', { name: 'Send', exact: true }).click(); await p.locator('.bub', { hasText: 'Reply with the number of your answer.' }).waitFor({ timeout: 8000 });
  ok(true, 'a poll is sent as a clear message');
  await fetch(`${URL_}/api/v1/simulator/inbound`, { method: 'POST', headers: H, body: JSON.stringify({ phone: `+23767${stamp}`, name: `Share Test ${stamp}`, text: '2' }) });
  await p.reload(); await p.getByText('Saturday:').first().waitFor({ timeout: 8000 });
  ok(true, 'the patient answering 2 is counted');
  await plus('Event');
  await p.getByLabel('Title').fill('Screening day'); await p.getByLabel('Starts').fill('Saturday 09:00');
  await p.getByRole('button', { name: 'Send', exact: true }).click(); await p.locator('.bub', { hasText: 'Screening day' }).first().waitFor({ timeout: 8000 });
  ok(true, 'an event is shared');
  await plus('Location');
  await p.getByLabel('Place name').fill('MICEI'); await p.getByLabel('Latitude').fill('3.848'); await p.getByLabel('Longitude').fill('11.502');
  await p.getByRole('button', { name: 'Send', exact: true }).click(); await p.locator('.bub', { hasText: /google\.com\/maps\?q=3\.848000,11\.502000/ }).waitFor({ timeout: 8000 });
  ok(true, 'a location is shared with a map link');
  await plus('Contact');
  await p.getByLabel('Name', { exact: true }).fill('Front desk'); await p.getByLabel('Phone number').fill('677000111');
  await p.getByRole('button', { name: 'Send', exact: true }).click(); await p.locator('.bub', { hasText: '+237677000111' }).first().waitFor({ timeout: 8000 });
  ok(true, 'a contact is shared');
  await p.getByRole('button', { name: 'Star this message' }).first().click(); await p.waitForTimeout(700);
  await p.getByRole('button', { name: 'Starred messages' }).click();
  ok(await p.getByRole('dialog').getByText(`Share Test ${stamp}`).first().isVisible(), 'a starred message is listed');
  await p.keyboard.press('Escape');
  await p.getByRole('button', { name: 'Pin', exact: true }).first().click(); await p.waitForTimeout(900);
  ok(await p.getByText('Pinned', { exact: true }).first().isVisible(), 'the chat is pinned');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
