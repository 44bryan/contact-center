// Template, signature, compose to a patient with an address, then read it under Sent. TEST database only.
import { launch, open, go } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const p = await open(b); p.setDefaultTimeout(8000);
const api = (u, body, method) => p.evaluate(async ([u, body, method]) => { const r = await fetch('/api/v1' + u, { method: method ?? (body ? 'POST' : 'GET'), headers: { Authorization: `Bearer ${sessionStorage.micei_token}`, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); return r.json(); }, [u, body, method]);
const tab = (name) => p.getByRole('tab', { name, exact: true }).or(p.locator('main').getByRole('button', { name, exact: true })).first().click();
try {
  await go(p, '/email');
  const uid = String(Date.now()).slice(-6), contact = (await api('/contacts?limit=1')).items[0];
  await api(`/contacts/${contact.id}/subscription`, { email: `mail${uid}@test.local` }, 'PUT');
  await tab('Templates'); await p.getByRole('button', { name: 'New template' }).click();
  await p.getByLabel('Name', { exact: true }).fill('Visit ' + uid); await p.getByLabel('Subject (English)').fill('Your visit'); await p.getByLabel('Message (English)').fill('Dear {name}, see you soon.');
  await p.getByRole('dialog').getByRole('button', { name: 'Save', exact: true }).click(); await p.getByRole('cell', { name: 'Visit ' + uid }).waitFor(); ok(true, 'template saved');
  await tab('My signature'); await p.getByLabel('Signature').fill('Reception ' + uid); await p.locator('main').getByRole('button', { name: 'Save', exact: true }).click(); await p.waitForTimeout(800);
  await tab('Write'); await p.getByLabel('Find a patient with an email address').fill(`mail${uid}`); await p.waitForTimeout(900);
  await p.locator('main ul button, main ul a').first().click();
  await p.getByLabel('Template').selectOption({ label: 'Visit ' + uid });
  ok((await p.getByLabel('Message').inputValue()).includes('Dear ') && !(await p.getByLabel('Message').inputValue()).includes('{name}'), 'template fills the name');
  await p.screenshot({ path: 'e2e/shots/email-write.jpg' });
  await p.getByRole('button', { name: 'Send email' }).click(); await p.locator('tbody tr').first().waitFor();
  await p.locator('tbody tr').first().getByRole('button').first().click(); await p.waitForTimeout(500);
  const text = await p.locator('main').innerText();
  ok(/Simulated/.test(text) && text.includes('Reception ' + uid), 'listed as simulated, with the signature');
  await p.setViewportSize({ width: 375, height: 800 }); await p.waitForTimeout(500);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= 376), 'no sideways scroll at 375');
  console.log('page errors', p.errs.filter((x) => !/Failed to load/.test(x)));
} catch (e) { console.log('FAIL', String(e).slice(0, 600)); await p.screenshot({ path: 'e2e/shots/email-fail.png' }); }
await b.close();
