// Start a WhatsApp chat, archive and unarchive, block and unblock. TEST database only.
import { launch, open, URL_, TOK } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const H = { Authorization: `Bearer ${TOK.admin}`, 'Content-Type': 'application/json' };
const stamp = Date.now().toString().slice(-7);
const c = await (await fetch(`${URL_}/api/v1/contacts`, { method: 'POST', headers: H, body: JSON.stringify({ display_name: `Chat Start ${stamp}`, phone: `+23767${stamp}` }) })).json();
await fetch(`${URL_}/api/v1/contacts/${c.id}`, { method: 'PATCH', headers: H, body: JSON.stringify({ consent_status: 'opted_in', consent_note: 'test' }) });
try {
  const p = await open(b, { path: '/inbox' });
  await p.getByRole('button', { name: 'New chat' }).click();
  await p.getByLabel('Find a patient who agreed to WhatsApp messages').fill(`Chat Start ${stamp}`); await p.waitForTimeout(900);
  await p.getByRole('button', { name: 'Start chat' }).first().click();
  await p.getByText(/24-hour WhatsApp window is closed/).waitFor({ timeout: 8000 });
  ok(await p.getByRole('button', { name: 'Send an approved template' }).isVisible(), 'a new chat opens and offers an approved template, not free text');
  await p.getByRole('button', { name: 'Archive', exact: true }).first().click(); await p.waitForTimeout(900);
  ok(await p.getByText('Archived', { exact: true }).first().isVisible(), 'the chat is archived');
  await p.getByRole('tab', { name: 'Archived' }).click().catch(async () => { await p.getByText('Archived', { exact: true }).first().click(); }); await p.waitForTimeout(900);
  ok(await p.getByText(`Chat Start ${stamp}`).first().isVisible(), 'it is listed under Archived');
  await p.getByRole('button', { name: 'Unarchive' }).first().click(); await p.waitForTimeout(700);
  await p.getByRole('button', { name: 'Block', exact: true }).first().click(); await p.getByRole('button', { name: 'Block', exact: true }).last().click(); await p.waitForTimeout(900);
  ok(await p.getByText('This contact is blocked. Nothing can be sent to them.').isVisible(), 'a blocked contact cannot be written to');
  await p.getByRole('button', { name: 'Unblock', exact: true }).first().click(); await p.getByRole('button', { name: 'Unblock', exact: true }).last().click(); await p.waitForTimeout(900);
  ok(await p.getByRole('button', { name: 'Send an approved template' }).isVisible(), 'unblocking brings the template button back');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
