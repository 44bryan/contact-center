// Signs in once for each role and keeps the tokens in e2e/.tokens.json (not saved in Git).
// The server allows 10 sign-ins in 5 minutes for one address, so the script waits when it is refused.
import { URL_, saveTokens, TOK } from './app.mjs';
const roles = { admin: 'Super Administrator', agent: 'Contact Centre Agent', supervisor: 'Contact Centre Supervisor', auditor: 'Auditor', executive: 'Read-only Executive', qa: 'Quality Assurance Officer', officer: 'Appointment Officer', kbm: 'Knowledge Base Manager', kba: 'Knowledge Base Approver', finance: 'Finance Manager', it: 'IT Administrator', aiadmin: 'AI Administrator', manager: 'Contact Centre Manager', dept: 'Department Manager' };
const { E2E_ADMIN_EMAIL: mail, E2E_ADMIN_PASSWORD: pass, E2E_TEST_PASSWORD: test } = process.env;
if (!mail || !pass || !test) throw Error('Set E2E_ADMIN_EMAIL, E2E_ADMIN_PASSWORD and E2E_TEST_PASSWORD.');
const call = async (u, body, tok) => { const r = await fetch(URL_ + '/api/v1' + u, { method: body ? 'POST' : 'GET', headers: { 'Content-Type': 'application/json', ...(tok && { Authorization: 'Bearer ' + tok }) }, body: body && JSON.stringify(body) }); return [r.status, await r.json().catch(() => null)]; };
const signIn = async (email, password) => { for (;;) { const [s, j] = await call('/auth/login', { email, password }); if (s === 200) return j.access_token; if (s !== 429) throw Error(`${email}: ${s} ${JSON.stringify(j)}`); console.log('waiting for the sign-in limit'); await new Promise(r => setTimeout(r, 30000)); } };
TOK.admin = await signIn(mail, pass); const [, rs] = await call('/roles', null, TOK.admin); const list = rs.items ?? rs;
for (const [k, name] of Object.entries(roles)) if (k !== 'admin') { await call('/users', { email: `${k}@test.local`, full_name: `Test ${k}`, password: test, role: name, role_name: name, role_id: list.find(r => r.name === name)?.id }, TOK.admin); TOK[k] = await signIn(`${k}@test.local`, test); saveTokens(TOK); console.log('ok', k); }
