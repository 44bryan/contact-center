// Mailbox, incoming message, reply with autosave and attachment, template, scheduling and figures. TEST database only.
import { launch, open, go } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const p = await open(b); p.setDefaultTimeout(10000);
const api = (u, body, method) => p.evaluate(async ([u, body, method]) => { const r = await fetch('/api/v1' + u, { method: method ?? (body ? 'POST' : 'GET'), headers: { Authorization: `Bearer ${sessionStorage.micei_token}`, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); return r.json(); }, [u, body, method]);
const tab = (name) => p.getByRole('tab', { name, exact: true }).or(p.locator('main').getByRole('button', { name, exact: true })).first().click();
const main = () => p.locator('main').innerText();
try {
  await go(p, '/email');
  const uid = String(Date.now()).slice(-6), contact = (await api('/contacts?limit=1')).items[0], address = `mail${uid}@test.local`;
  await api(`/contacts/${contact.id}/subscription`, { email: address }, 'PUT');

  await tab('Mailboxes'); await p.getByRole('button', { name: 'New mailbox' }).click();
  await p.getByRole('dialog').getByLabel('Name').fill('Desk ' + uid); await p.getByRole('dialog').getByLabel('Address').fill(`desk${uid}@hospital.test`);
  await p.getByRole('dialog').getByRole('button', { name: 'Save', exact: true }).click(); await p.getByRole('cell', { name: 'Desk ' + uid }).waitFor(); ok(true, 'mailbox created');
  await tab('Templates'); await p.getByRole('button', { name: 'New template' }).click();
  await p.getByLabel('Name', { exact: true }).fill('Visit ' + uid); await p.getByLabel('Subject (English)').fill('Your visit'); await p.getByLabel('Message (English)').fill('Dear {name}, we open at **7:30**.');
  await p.getByRole('dialog').getByRole('button', { name: 'Save', exact: true }).click(); await p.getByRole('cell', { name: 'Visit ' + uid }).waitFor(); ok(true, 'template saved');
  await tab('My signature'); await p.getByLabel('Signature').fill('Reception ' + uid); await p.locator('main').getByRole('button', { name: 'Save', exact: true }).click(); await p.waitForTimeout(800);

  await tab('Mail'); await p.getByRole('button', { name: 'Simulate an incoming email' }).click();
  const d = p.getByRole('dialog');
  await d.getByLabel('Mailbox').selectOption({ label: 'Desk ' + uid }); await d.getByLabel('From').fill(address); await d.getByLabel('Subject').fill('Hours ' + uid); await d.getByLabel('Message').fill('When do you open?');
  await d.getByRole('button', { name: 'Receive' }).click(); await p.getByRole('button', { name: 'Hours ' + uid }).or(p.getByRole('link', { name: 'Hours ' + uid })).first().click();
  await p.getByRole('button', { name: 'Reply' }).click();
  await p.getByLabel('Template').selectOption({ label: 'Visit ' + uid });
  if (await p.getByRole('dialog').count()) await p.getByRole('dialog').getByRole('button', { name: 'Replace' }).click();
  const written = await p.getByLabel('Message').inputValue();
  ok(written.includes('Dear ') && !written.includes('{name}'), 'template fills the name');
  await p.getByText('Draft saved').waitFor(); ok(true, 'draft saved while writing');
  await p.getByLabel('Attach a file').setInputFiles({ name: 'map.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-1.4 test') });
  await p.locator('main li', { hasText: 'map.pdf' }).waitFor(); ok(true, 'file attached');
  await p.screenshot({ path: 'e2e/shots/email-write.jpg' });
  await p.getByRole('button', { name: 'Send email' }).click(); await p.locator('article').nth(1).waitFor();
  let text = await main();
  ok(/Simulated/.test(text) && text.includes('Reception ' + uid) && text.includes('map.pdf'), 'reply recorded as simulated with signature and file');
  ok(await p.locator('.richmail b').count() > 0, 'bold is shown');
  await p.screenshot({ path: 'e2e/shots/email-thread.jpg' });

  await p.getByRole('button', { name: 'Reply' }).click(); await p.getByLabel('Message').fill('A later note');
  const later = new Date(Date.now() + 86400000); later.setMinutes(later.getMinutes() - later.getTimezoneOffset());
  await p.getByLabel('Send later').fill(later.toISOString().slice(0, 16));
  await p.getByRole('button', { name: 'Schedule', exact: true }).click(); await p.getByRole('button', { name: 'Cancel sending' }).click();
  await p.waitForTimeout(800); ok((await main()).includes('Cancelled before sending'), 'scheduled, then cancelled');
  await tab('Figures'); await p.getByText('Waiting for a reply').waitFor(); ok(true, 'figures shown');
  await tab('Mail');
  await p.setViewportSize({ width: 375, height: 800 }); await p.waitForTimeout(600);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= 376), 'no sideways scroll at 375');
  console.log('page errors', p.errs.filter((x) => !/Failed to load/.test(x)));
} catch (e) { console.log('FAIL', String(e).slice(0, 600)); await p.screenshot({ path: 'e2e/shots/email-fail.png' }); }
await b.close();
