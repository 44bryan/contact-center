// Consent on the patient record, a campaign written and approved in the screens, then run by the worker. TEST database only.
import { launch, open, go } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const p = await open(b); p.setDefaultTimeout(8000);
const api = (u, body, method) => p.evaluate(async ([u, body, method]) => { const r = await fetch('/api/v1' + u, { method: method ?? (body ? 'POST' : 'GET'), headers: { Authorization: `Bearer ${sessionStorage.micei_token}`, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); return r.json(); }, [u, body, method]);
const main = () => p.locator('main');
try {
  await go(p, '/contacts');
  const contact = (await api('/contacts?limit=50')).items.find((c) => /^\+2/.test(c.phone));
  await go(p, '/contacts?id=' + contact.id);
  await p.getByRole('button', { name: 'Change', exact: true }).click();
  await p.getByLabel('Email address').fill(`e2e${Date.now()}@test.local`);
  await p.getByLabel('WhatsApp and SMS').selectOption('opted_in');
  await main().getByRole('button', { name: 'Save', exact: true }).click(); await p.waitForTimeout(900);
  ok(/Messages the patient agreed to[\s\S]*Given/.test(await main().innerText()), 'consent recorded on the patient record');

  await go(p, '/campaigns');
  const name = 'E2E screening ' + String(Date.now()).slice(-6);
  await p.getByRole('button', { name: 'New campaign' }).click();
  await p.getByLabel('Campaign name').fill(name);
  await p.getByRole('dialog').getByLabel('Channel').selectOption('sms');
  await p.getByLabel('Message (English)').fill('Free eye screening on Friday.');
  await p.getByRole('button', { name: 'Create campaign' }).click(); await p.waitForTimeout(1200);
  ok(/Would receive it now/.test(await main().innerText()), 'audience shown before approval');
  for (const [button, yes] of [['Submit for approval', 'Submit for approval'], ['Approve', 'Approve']]) {
    await main().getByRole('button', { name: button, exact: true }).click();
    await p.getByRole('dialog').getByRole('button', { name: yes, exact: true }).click(); await p.waitForTimeout(900);
  }
  const id = (await api('/campaigns?limit=50')).items.find((c) => c.name === name).id;
  await api(`/campaigns/${id}/schedule`, { schedule_at: new Date(Date.now() + 3000).toISOString() });
  let c; for (let i = 0; i < 26; i++) { await p.waitForTimeout(5000); c = await api('/campaigns/' + id); if (c.status === 'completed') break; }
  ok(c.status === 'completed' && c.recipient_stats.simulated > 0 && !c.recipient_stats.sent, `worker ran it: ${JSON.stringify(c.recipient_stats)}`);
  await go(p, '/campaigns'); await main().getByRole('button', { name, exact: true }).click(); await p.waitForTimeout(1200);
  await main().getByText('Simulated', { exact: true }).waitFor({ timeout: 22000 });
  ok(!/^Sent$/m.test(await main().innerText()), 'result shown as simulated, not sent');
  await p.screenshot({ path: 'e2e/shots/outbound-campaign.jpg' });
  await go(p, '/newsletters/email'); await p.waitForTimeout(800);
  await p.screenshot({ path: 'e2e/shots/outbound-news.jpg' });
  await p.setViewportSize({ width: 375, height: 800 }); await go(p, '/campaigns'); await p.waitForTimeout(900);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= 376), 'no sideways scroll at 375');
  console.log('page errors', p.errs.filter((x) => !/Failed to load/.test(x)));
} catch (e) { console.log('FAIL', String(e).slice(0, 600)); await p.screenshot({ path: 'e2e/shots/outbound-fail.png' }); }
await b.close();
