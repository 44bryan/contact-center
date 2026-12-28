// Quality evaluations, reply targets, alerts and countdowns, used by several roles in a real browser. TEST copy only.
import { launch, open, go, URL_, TOK } from './app.mjs';
const b = await launch(), out = [], uid = Date.now().toString(36);
const ok = (name, v, note = '') => { out.push([v ? 'ok  ' : 'FAIL', name, note]); };
const api = async (role, path, body, method) => { const r = await fetch(`${URL_}/api/v1${path}`, { method: method ?? (body ? 'POST' : 'GET'), headers: { Authorization: `Bearer ${TOK[role]}`, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); return { s: r.status, d: await r.json().catch(() => null) }; };
const text = p => p.locator('main').innerText(), btn = (p, n) => p.locator('main').getByRole('button', { name: n, exact: true });
const shot = (p, n) => process.env.E2E_SHOTS && p.screenshot({ path: `${process.env.E2E_SHOTS}/${n}.png` });
const dlg = p => p.getByRole('dialog').last();
try {
  // 1. The administrator adds a target with working hours for every priority, through the form.
  const admin = await open(b, { role: 'admin', path: '/sla' });
  for (const pr of ['normal', 'high', 'urgent']) {
    await btn(admin, 'New policy').click(); const d = dlg(admin);
    await d.locator('[name=name]').fill(`Test ${pr} ${uid}`); await d.locator('[name=priority]').selectOption(pr); await d.locator('[name=first]').fill('5');
    if (pr === 'normal') { await d.locator('[name=from]').fill('18:00'); await d.locator('[name=to]').fill('08:00'); await d.getByRole('button', { name: 'Create policy' }).click(); ok('hours that end too early are refused', await d.getByText('Working hours must end after they start').waitFor({ timeout: 3000 }).then(() => true, () => false)); }
    await d.getByRole('switch').first().click(); await d.getByRole('button', { name: 'Create policy' }).click(); await d.waitFor({ state: 'detached' });
  }
  ok('policies are listed', await admin.getByText(`Test urgent ${uid}`).waitFor({ timeout: 4000 }).then(() => true, () => false)); await shot(admin, 'targets');

  // 2. A patient needs staff. The agent sees an alert and a countdown.
  const m = await api('admin', '/simulator/inbound', { phone: '+2370000' + String(Date.now()).slice(-5), text: 'I want to talk to a person' }), conv = m.d?.conversation_id ?? m.d?.id;
  ok('simulated patient message', !!conv, JSON.stringify(m.d).slice(0, 120));
  const agent = await open(b, { role: 'agent', path: `/inbox?id=${conv}` }); await agent.getByText(/Reply due in \d+ min/).first().waitFor({ timeout: 8000 }).then(() => ok('countdown in the inbox', true), () => ok('countdown in the inbox', false)); await shot(agent, 'inbox');
  await go(agent, '/notifications'); ok('alert reached the agent', /A patient needs staff|A patient needs urgent help/.test(await text(agent)));
  await agent.locator('main .ntmain').first().click(); await agent.waitForURL(/inbox\?id=/); ok('alert opens the conversation', agent.url().includes(conv), agent.url());
  await btn(agent, 'Take over').click(); await agent.locator('main textarea').fill('Hello, I am here to help.'); await agent.getByRole('button', { name: /^(Send|Reply)/ }).last().click();
  await agent.getByText(/Resolve in/).first().waitFor({ timeout: 8000 }).then(() => ok('clock moves on to resolution', true), () => ok('clock moves on to resolution', false));

  // 3. Quality officer: draft, then submit. Supervisor reviews. Manager approves. Agent reads.
  const qa = await open(b, { role: 'qa', path: '/qa' }); await btn(qa, 'New evaluation').click(); let d = dlg(qa);
  const conv1 = (await api('agent', `/conversations/${conv}`)).d, phone = conv1.contact.phone;
  await d.getByRole('combobox').first().fill(phone); await d.getByRole('option').first().click(); await d.locator('select[name=staff]:enabled').waitFor();
  for (const k of ['professionalism', 'accuracy', 'communication']) await d.locator(`input[name=${k}][value="4"]`).check({ force: true });
  await d.getByRole('switch').click(); await d.locator('[name=note]').fill(`Advice ${uid}`); await d.getByRole('button', { name: 'Save as draft' }).click(); await d.waitFor({ state: 'detached' });
  ok('unfinished draft cannot be submitted', await btn(qa, 'Submit evaluation').isDisabled());
  const id = new URL(qa.url()).searchParams.get('id');
  await btn(qa, 'Edit').click(); d = dlg(qa); for (const r of await d.locator('input[value="4"]').all()) await r.check({ force: true }); await d.getByRole('button', { name: 'Save', exact: true }).click(); await d.waitFor({ state: 'detached' });
  await btn(qa, 'Submit evaluation').click(); await qa.getByText('A different person must review it.').waitFor(); ok('writer cannot review own work', !(await btn(qa, 'Mark as reviewed').count()));
  const sup = await open(b, { role: 'supervisor', path: `/qa?id=${id}` }); await btn(sup, 'Mark as reviewed').click(); await sup.getByText('A manager must approve it.').waitFor(); ok('supervisor cannot approve', !(await btn(sup, 'Approve').count()));
  const man = await open(b, { role: 'manager', path: `/qa?id=${id}` }); await btn(man, 'Approve').click(); await dlg(man).getByRole('button', { name: 'Approve' }).click(); await man.getByText('Final. The person evaluated can read it.').waitFor(); ok('manager approves', true); await shot(man, 'quality');
  await go(agent, '/qa'); const mine = await text(agent); ok('agent reads own evaluation, no actions', mine.includes(`Advice ${uid}`) && !/New evaluation|Edit|Delete|Export/.test(mine));
  for (const role of ['auditor', 'aiadmin']) { const p = await open(b, { role, path: '/qa' }); const s = await text(p); ok(`${role} reads only`, /Average score/.test(s) && !/New evaluation|Export CSV|Edit\n|Delete/.test(s)); await p.context().close(); }

  // 4. Results, French, and names.
  await go(sup, '/sla'); await sup.getByRole('button', { name: 'Results' }).or(sup.getByRole('tab', { name: 'Results' })).click(); await sup.getByText('First replies on time').first().waitFor(); ok('results open', !/New policy/.test(await text(sup))); await shot(sup, 'results');
  const [dl] = await Promise.all([sup.waitForEvent('download'), btn(sup, 'Export CSV').click()]); ok('results download', /micei-sla/.test(dl.suggestedFilename()));
  for (const [path, tab] of [['/sla'], ['/sla', 'Résultats'], ['/qa'], ['/integrations'], ['/notifications']]) { const p = await open(b, { role: 'admin', lang: 'fr', path }); if (tab) await p.getByRole('button', { name: tab }).or(p.getByRole('tab', { name: tab })).click(); await p.waitForTimeout(600); const s = await text(p); const en = s.match(/\b(the|Not set|Ready|Late|Target|Approved|needs|What is|by day|A reply|Monday)\b/g); ok(`French ${path} ${tab ?? ''}`, !en, String(en ?? '')); await shot(p, 'fr' + path.replace('/', '-') + (tab ? '-r' : '')); await p.context().close(); }
  const errs = [admin, agent, qa, sup, man].flatMap(p => p.errs); ok('no page errors', !errs.length, errs.slice(0, 5).join(' | '));
} catch (e) { ok('run finished', false, String(e).slice(0, 700)); }
finally {
  for (const p of (await api('admin', '/sla/policies')).d?.items ?? []) if (p.name.endsWith(uid)) await api('admin', `/sla/policies/${p.id}`, null, 'DELETE');
  await b.close(); for (const o of out) console.log(...o); process.exit(out.some(o => o[0] === 'FAIL') ? 1 : 0);
}
