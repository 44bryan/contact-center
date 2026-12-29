// Optical shop page and the default Appointments tab. TEST database only.
import { launch, open, URL_, TOK } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const H = { Authorization: `Bearer ${TOK.admin}`, 'Content-Type': 'application/json' };
const stamp = Date.now().toString().slice(-7);
const c = await (await fetch(`${URL_}/api/v1/contacts`, { method: 'POST', headers: H, body: JSON.stringify({ display_name: `Optical Test ${stamp}`, phone: `+23766${stamp}` }) })).json();
const o = await (await fetch(`${URL_}/api/v1/optical/orders`, { method: 'POST', headers: H, body: JSON.stringify({ contact_id: c.id, patient_name: `Mikarla ${stamp}`, description: 'Child glasses' }) })).json();
try {
  const p = await open(b, { path: '/optical' });
  await p.getByText(`Mikarla ${stamp}`).waitFor({ timeout: 8000 });
  ok(true, 'the order is listed');
  await p.getByRole('button', { name: 'Sent to the lab' }).first().click(); await p.waitForTimeout(900);
  await p.getByRole('button', { name: 'Mark as ready' }).first().click(); await p.waitForTimeout(900);
  ok(await p.getByRole('button', { name: /Tell the patient/ }).first().isVisible(), 'a ready order offers to tell the patient');
  const again = await (await fetch(`${URL_}/api/v1/optical/orders?status=ready&limit=200`, { headers: H })).json();
  ok(again.items.some((x) => x.id === o.id), 'the status is saved');
  const a = await open(b, { path: '/appointments' });
  ok(await a.getByRole('tab', { name: 'Appointments' }).getAttribute('aria-selected') === 'true' || await a.getByRole('tab', { name: 'Appointments' }).getAttribute('aria-pressed') === 'true', 'Appointments opens on the booked list');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
