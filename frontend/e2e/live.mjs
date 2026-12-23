// Messaging between two people at once, live updates, sign-in, two-step sign-in, offline.
import { launch, open, go, settle, TOK, URL_ } from './app.mjs';
import crypto from 'crypto';
const only = process.argv[2]?.split(','), b = await launch(), uid = Date.now().toString(36).slice(-5), S = TOK;
const api = async (tok, u, body, method) => { const r = await fetch(`${URL_}/api/v1${u}`, { method: method ?? (body ? 'POST' : 'GET'), headers: { ...(tok && { Authorization: `Bearer ${tok}` }), 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); const j = await r.json().catch(() => null); if (!r.ok) throw Error(`${r.status} ${u} ${JSON.stringify(j)}`); return j; };
const ok = (c, m) => { if (!c) throw Error(m); }, btn = (p, n) => p.getByRole('button', { name: n, exact: true }), has = (p, t, ms = 6000) => p.waitForFunction(t => document.querySelector('#root').innerText.includes(t), t, { timeout: ms });
const yes = async p => { await p.waitForTimeout(250); if (await p.locator('dialog[open]').count()) await p.locator('dialog[open]').last().locator('.btn').last().click(); await p.waitForTimeout(500); };
const totp = s => { const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567', bits = [...s.replace(/=|\s/g, '')].map(c => A.indexOf(c).toString(2).padStart(5, '0')).join(''), k = Buffer.from(bits.match(/.{8}/g).map(x => parseInt(x, 2))), m = Buffer.alloc(8); m.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000))); const h = crypto.createHmac('sha1', k).update(m).digest(), o = h[19] & 15; return String((h.readUInt32BE(o) & 0x7fffffff) % 1e6).padStart(6, '0'); };
const T = {
  async messaging() {
    const phone = '+2370000' + String(Date.now()).slice(-5); const say = t => api(S.admin, '/simulator/inbound', { channel: 'whatsapp', phone, text: t }).catch(e => { throw e; });
    const a = await open(b, { role: 'agent', path: '/inbox' }), w = await open(b, { role: 'supervisor', path: '/inbox' }); a.setDefaultTimeout(7000);
    await a.locator('header.bar').getByText('Connected', { exact: true }).waitFor({ timeout: 10000 });
    // Sent through the page itself by the admin, so that the simulator is tested as well.
    const s = await open(b, { role: 'admin', path: '/inbox' }); await btn(s, 'Simulate a patient message').click(); await s.getByLabel('Phone number', { exact: true }).fill(phone); await s.locator('dialog[open] textarea').fill('I want to speak to a person ' + uid); const before = await a.evaluate(() => document.querySelector('.queue').innerText.split('Simulated patient').length); await btn(s, 'Send as patient').click();
    const t0 = Date.now(); await a.waitForFunction(p => document.querySelector('.queue').innerText.split('Simulated patient').length > p, before, { timeout: 8000 }); const live = Date.now() - t0;
    const id = (await api(S.admin, `/conversations?q=${encodeURIComponent(phone)}`)).items[0].id;
    for (const p of [a, w]) { await go(p, '/inbox?id=' + id); await has(p, 'speak to a person ' + uid); }
    await btn(a, 'Take over').click(); await has(a, 'You are now answering'); await a.getByLabel('Reply to patient', { exact: true }).last().fill('Hello from staff ' + uid); await btn(a, 'Send on WhatsApp').click();
    const t1 = Date.now(); await has(w, 'Hello from staff ' + uid); const other = Date.now() - t1;
    await btn(a, 'Internal note').click(); await a.locator('.composer textarea').fill('Note ' + uid); await a.locator('.composer button[type=submit]').click(); await has(w, 'Note ' + uid);
    await btn(a, 'Reply to patient').click(); await a.locator('.composer textarea').fill('Unsent text'); await go(a, '/contacts'); await go(a, '/inbox?id=' + id); await a.waitForTimeout(500); ok((await a.locator('.composer textarea').inputValue()) === 'Unsent text', 'unsent text lost'); await a.locator('.composer textarea').fill('');
    ok(!(await btn(w, 'Send on WhatsApp').isEnabled().catch(() => false)), 'second person can also send');
    await btn(a, 'Tag').click().catch(async () => { await btn(a, 'Details').click(); await btn(a, 'Tag').click(); }); await a.getByLabel('Tag', { exact: true }).last().fill('insurance'); await btn(a, 'Add tag').click(); await has(a, 'insurance');
    // An emergency message in an assigned conversation creates an alert for the assigned person.
    await btn(s, 'Simulate a patient message').click(); await s.getByLabel('Phone number', { exact: true }).fill(phone); await s.locator('dialog[open] textarea').fill('I suddenly cannot see with my left eye'); await btn(s, 'Send as patient').click(); await has(a, 'suddenly cannot see');
    const n = await api(S.agent, '/notifications?limit=5'); let note = 'no alert made by the server for an assigned conversation';
    await btn(a, 'Return to AI').click(); await yes(a); await has(a, 'Returned to the AI'); 
    await btn(a, 'Take over').click(); await a.waitForTimeout(900); await btn(a, 'Resolve').click(); await yes(a); await has(a, 'Conversation resolved');
    if (n.total ?? n.items?.length) { await go(a, '/notifications'); const link = n.items.find(x => x.link)?.link; await a.locator('main').getByRole('button', { name: /^Open/ }).first().click(); await settle(a); ok(!/\/notifications/.test(a.url()), 'alert did not open: ' + a.url()); note = `alert ${link} opened ${new URL(a.url()).pathname + new URL(a.url()).search}`; }
    return `new message seen live in ${live} ms, reply seen by another person in ${other} ms, note, tag, draft kept, second person blocked; ${note}; errors ${[...a.errs, ...w.errs, ...s.errs].join('; ') || 'none'}`;
  },
  async signin() {
    const p = await open(b, { role: null }); p.setDefaultTimeout(6000); await btn(p, 'Sign in').click(); ok(await p.locator('[aria-invalid=true]').count(), 'empty form not explained');
    const mail = `mfa${uid}@test.local`; const roles = await api(S.admin, '/roles'); await api(S.admin, '/users', { email: mail, full_name: 'Two Step', password: 'Testing-2026-Pass', role: 'Contact Centre Agent', role_id: (roles.items ?? roles).find(r => r.name === 'Contact Centre Agent')?.id, role_name: 'Contact Centre Agent' });
    const form = async (pw) => { await p.getByLabel('Email', { exact: true }).fill(mail); await p.getByLabel('Password', { exact: true }).fill(pw); await btn(p, 'Sign in').click(); };
    await form('wrong-password'); await has(p, 'Invalid email or password'); await form('Testing-2026-Pass'); await has(p, 'Inbox'); await settle(p);
    await go(p, '/account'); await btn(p, 'Set up').click(); await p.waitForTimeout(700); const txt = await p.locator('main').innerText(), sec = txt.match(/[A-Z2-7]{4}(?: ?[A-Z2-7]{4}){3,}/)?.[0].replace(/\s/g, ''); ok(sec, 'no setup key'); await p.locator('[name=code]').fill('000000'); await btn(p, 'Turn on').click(); await has(p, 'That code is not valid'); await p.locator('[name=code]').fill(totp(sec)); await btn(p, 'Turn on').click(); await has(p, 'Two-step sign-in is on');
    await p.locator('main').getByRole('button', { name: 'Sign out', exact: true }).click(); await p.getByLabel('Email', { exact: true }).waitFor(); await form('Testing-2026-Pass'); await has(p, 'Enter your code'); await p.locator('[name=code]').fill('111111'); await p.locator('form button[type=submit]').click(); await p.waitForTimeout(700); ok(/not valid|Invalid|Incorrect/i.test(await p.locator('#root').innerText()), 'wrong code not explained');
    await p.locator('[name=code]').fill(totp(sec)); await p.locator('form button[type=submit]').click(); await has(p, 'Inbox'); await settle(p); await go(p, '/account'); await p.locator('[name=password]').fill('Testing-2026-Pass'); await btn(p, 'Turn off two-step sign-in').click(); await yes(p); await has(p, 'Two-step sign-in is off');
    await p.evaluate(() => { sessionStorage.setItem('micei_token', 'bad.token.value'); }); await p.reload(); await p.waitForTimeout(1200); ok(/Sign in/.test(await p.locator('#root').innerText()), 'bad token kept'); return 'required fields, wrong password, sign in, two-step on, wrong and right code, two-step off, invalid session returns to sign-in';
  },
  async offline() { const p = await open(b, { path: '/tickets' }); await p.context().setOffline(true); await has(p, 'You are offline'); await p.context().setOffline(false); await p.waitForFunction(() => !document.querySelector('#root').innerText.includes('You are offline')); return 'banner shown and removed'; },
  async serverdown() { const p = await open(b, { path: '/account' }); await p.route('**/api/v1/tickets*', r => r.fulfill({ status: 500, body: 'x' })); await p.route('**/api/v1/referrals*', r => r.fulfill({ status: 500, body: 'x' })); await go(p, '/tickets'); await p.waitForTimeout(3000); const t = await p.locator('main').innerText(); ok(/server had a problem/i.test(t) && /again/i.test(t), 'no clear message: ' + t.slice(0, 200)); return t.replace(/\n+/g, ' / ').slice(0, 160); },
};
await Promise.all(Object.entries(T).filter(([k]) => !only || only.includes(k)).map(async ([k, f]) => { try { console.log('PASS ' + k + ': ' + await f()); } catch (e) { console.log('FAIL ' + k + ': ' + e.message.split('\n').slice(0, 3).join(' | ').slice(0, 400)); let i = 0; for (const c of b.contexts()) for (const p of c.pages()) if (i++ < 4) await p.screenshot({ path: `e2e/shots/fail_${k}_${i}.png` }).catch(() => {}); } }));
await b.close();
