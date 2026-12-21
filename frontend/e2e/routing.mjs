// Turn automatic assignment on in Settings, send "agent" as a patient, see the owner and the workload panel. TEST database only.
import { launch, open, go } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const p = await open(b); p.setDefaultTimeout(8000);
const api = (u, body, method) => p.evaluate(async ([u, body, method]) => { const r = await fetch('/api/v1' + u, { method: method ?? (body ? 'POST' : 'GET'), headers: { Authorization: `Bearer ${sessionStorage.micei_token}`, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); return r.json(); }, [u, body, method]);
const save = async (auto) => { await go(p, '/settings'); await p.getByRole('tab', { name: 'Routing' }).or(p.getByRole('button', { name: 'Routing', exact: true })).first().click(); await p.getByLabel('Assign automatically').selectOption(auto); await p.getByLabel('Most open conversations per agent').fill('100'); await p.locator('main').getByRole('button', { name: 'Save', exact: true }).click(); await p.waitForTimeout(900); };
try {
  await save('yes');
  ok((await api('/settings')).values.routing.auto_assign === true, 'routing switched on in Settings');
  await api('/auth/me/availability', { availability: 'available' }, 'PUT');
  const phone = '+2376' + String(Date.now()).slice(-8);
  await api('/simulator/inbound', { phone, text: 'agent' });
  const c = (await api('/conversations?q=' + encodeURIComponent(phone))).items[0];
  ok(c.status === 'awaiting_human' && !!c.assigned_user_id, `"agent" reaches a person and is assigned (${c.status})`);
  await go(p, '/command'); await p.getByRole('heading', { name: 'Team workload' }).waitFor(); await p.getByText('Automatic assignment is on.').waitFor();
  ok(true, 'workload panel shown');
  await p.getByRole('heading', { name: 'Team workload' }).scrollIntoViewIfNeeded(); await p.screenshot({ path: 'e2e/shots/routing-command.jpg' });
  await save('no');
  ok((await api('/settings')).values.routing.auto_assign === false, 'switched off again');
  await go(p, '/users'); await p.getByRole('button', { name: 'Routing', exact: true }).first().click();
  const d = p.getByRole('dialog'); await d.getByLabel('French').check(); await d.getByLabel('Appointments').check(); await d.getByRole('button', { name: 'Save', exact: true }).click(); await d.waitFor({ state: 'detached' });
  ok((await api('/users?limit=200')).items.some((u) => u.languages.includes('fr') && u.skills.includes('appointment')), 'languages and skills saved on a user');
  console.log('page errors', p.errs.filter((x) => !/Failed to load/.test(x)));
} catch (e) { console.log('FAIL', String(e).slice(0, 600)); await p.screenshot({ path: 'e2e/shots/routing-fail.png' }); }
await b.close();
