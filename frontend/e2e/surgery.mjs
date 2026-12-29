// Surgery status page: add a case, see it, and the update list. TEST database only.
import { launch, open, URL_, TOK } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const H = { Authorization: `Bearer ${TOK.admin}`, 'Content-Type': 'application/json' };
const stamp = Date.now().toString().slice(-7);
const c = await (await fetch(`${URL_}/api/v1/contacts`, { method: 'POST', headers: H, body: JSON.stringify({ display_name: `Surgery Test ${stamp}`, phone: `+23765${stamp}` }) })).json();
try {
  const p = await open(b, { path: '/surgery' });
  await p.getByRole('button', { name: 'New case' }).click();
  await p.getByLabel('EHR number').fill(`E${stamp}`); await p.getByLabel('Date of birth').fill('1985-03-14');
  await p.getByLabel('Patient name').fill(`Joseph ${stamp}`); await p.getByLabel('Procedure').fill('Cataract surgery');
  await p.getByRole('button', { name: 'Save', exact: true }).click();
  await p.getByText(`Joseph ${stamp}`).first().waitFor({ timeout: 8000 });
  ok(true, 'a surgery case is added and listed');
  await p.getByRole('tab', { name: /Updates to send/ }).click();
  ok(await p.getByText('Nothing waiting').isVisible() || await p.getByText(/Open chat/).first().isVisible(), 'the updates list opens');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
