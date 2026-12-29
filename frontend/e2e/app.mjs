// Shared helpers. Set E2E_URL to a TEST copy of the application. Never use the hospital's real database.
import * as pw from 'playwright-core';
import fs from 'fs';
export const URL_ = process.env.E2E_URL ?? 'http://127.0.0.1:5173';
const file = new URL('./.tokens.json', import.meta.url);
// Any line that starts with FAIL makes the whole script exit with a failure, so a caught error can never look like a pass.
const _log = console.log;
console.log = (...a) => { if (typeof a[0] === 'string' && /^(FAIL|not ok)/.test(a[0])) process.exitCode = 1; _log(...a); };
export const TOK = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : {};
export const saveTokens = (t) => fs.writeFileSync(file, JSON.stringify(t));
export const ROUTES = ['/', '/command', '/inbox', '/calls', '/tickets', '/notifications', '/contacts', '/appointments', '/feedback', '/referrals', '/optical', '/surgery', '/calendar', '/outreach', '/campaigns', '/surveys', '/newsletters/email', '/newsletters/whatsapp', '/webchat', '/ai/agents', '/knowledge', '/automation', '/workflows', '/ai/playground', '/ai/providers', '/ai/governance', '/reports', '/costs', '/sentiment', '/workforce', '/qa', '/bi-assistant', '/services', '/sla', '/users', '/integrations', '/audit', '/health', '/backups', '/settings', '/appearance', '/account'];
export const slug = r => r === '/' ? 'overview' : r.slice(1).replace(/\//g, '-');
/** E2E_BROWSER: chrome (the installed one, default), firefox or webkit (install these first with playwright-core). */
export const launch = () => { const n = process.env.E2E_BROWSER ?? 'chrome'; return n === 'chrome' ? pw.chromium.launch({ channel: 'chrome', args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] }) : pw[n].launch(); };
export async function open(b, { role = 'admin', w = 1440, h = 900, lang = 'en', dark = false, path = '/' } = {}) {
  const chrome = b.browserType().name() === 'chromium';
  const c = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: 'reduce', acceptDownloads: true, ...(chrome && { permissions: ['clipboard-read', 'clipboard-write', 'microphone'] }) });
  await c.addInitScript(([t, l, d]) => { try { if (!sessionStorage.getItem('seeded')) { if (t) sessionStorage.setItem('micei_token', t); sessionStorage.setItem('seeded', '1'); localStorage.setItem('micei_lang', l); localStorage.setItem('micei_dark', d ? '1' : '0'); } } catch { /* a sandboxed frame has no storage */ } }, [role && TOK[role], lang, dark]);
  const p = await c.newPage(); p.errs = [];
  p.on('console', m => m.type() === 'error' && p.errs.push(m.text().slice(0, 220))); p.on('pageerror', e => p.errs.push('PAGEERROR ' + e.message)); p.on('response', r => r.status() >= 400 && p.errs.push(`${r.status()} ${r.request().method()} ${r.url().split('/api/v1')[1] ?? r.url()}`));
  await p.goto(URL_ + path); await settle(p); return p;
}
export const settle = async p => { await p.waitForFunction(() => document.querySelector('main') && !document.querySelector('.sk'), null, { timeout: 12000 }).catch(() => p.errs.push('STILL LOADING')); await p.waitForTimeout(250); };
export const go = async (p, r) => { await p.evaluate(r => { history.pushState(null, '', r); dispatchEvent(new PopStateEvent('popstate', { state: null })); }, r); await p.waitForTimeout(80); await settle(p); };

/** A second person (an Administrative Director) reviews and approves what the signed-in admin submitted. The two-person rule applies to every bulk message. */
export async function approveAsDirector(base, name) {
  const get = async (u, tok, body) => { const r = await fetch(URL_ + '/api/v1' + u, { method: body ? 'POST' : 'GET', headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); if (!r.ok) throw Error(`${u}: ${r.status} ${await r.text()}`); return r.json(); };
  const item = (await get(base + '?limit=100', TOK.admin)).items.find((x) => x.name === name); if (!item) throw Error('not found: ' + name);
  for (const step of ['review', 'approve']) await get(`${base}/${item.id}/${step}`, TOK.director, { comment: '' });
  return item.id;
}
