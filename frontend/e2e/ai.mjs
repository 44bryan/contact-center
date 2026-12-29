// Rate an AI reply, summarise, draft a reply, save limits, see the rating under Governance. TEST database only.
import { launch, open, go } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const p = await open(b); p.setDefaultTimeout(10000);
const api = (u, body, method) => p.evaluate(async ([u, body, method]) => { const r = await fetch('/api/v1' + u, { method: method ?? (body ? 'POST' : 'GET'), headers: { Authorization: `Bearer ${sessionStorage.micei_token}`, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) }); return r.json(); }, [u, body, method]);
try {
  await go(p, '/inbox');
  const phone = '+2376' + String(Date.now()).slice(-8);
  await api('/simulator/inbound', { phone, text: 'What are your opening hours?' });
  const c = (await api('/conversations?q=' + encodeURIComponent(phone))).items[0];
  await go(p, '/inbox?id=' + c.id);
  await p.getByRole('group', { name: 'Rate this AI reply' }).first().getByRole('button', { name: 'Unsafe' }).click();
  await p.getByText('Rating saved').waitFor(); ok(true, 'AI reply rated');
  if (!(await p.getByRole('button', { name: 'Summarise' }).isVisible())) await p.getByRole('button', { name: /details/i }).first().click();
  await p.getByRole('button', { name: 'Summarise' }).click(); await p.getByText('not by AI').waitFor(); ok(true, 'summary shown and labelled as rules');
  await p.getByRole('button', { name: /take over/i }).first().click(); await p.getByRole('dialog').getByRole('button').last().click({ timeout: 2000 }).catch(() => {});
  await p.getByRole('button', { name: 'Share or reuse text' }).click(); await p.getByRole('button', { name: 'Suggested replies' }).click(); await p.getByRole('button', { name: 'Draft a reply' }).click();
  await p.waitForTimeout(1200);
  const box = await p.locator('main textarea').first().inputValue();
  const toasted = await p.locator('body').innerText();
  ok(box.length > 0 || toasted.includes('No published document'), box.length ? 'draft placed in the reply box, not sent' : 'no draft without a matching document');
  await p.screenshot({ path: 'e2e/shots/ai-inbox.jpg' });
  await go(p, '/ai/governance');
  await p.getByLabel('Model requests per day').fill('5000'); await p.locator('main').getByRole('button', { name: 'Save', exact: true }).click(); await p.getByText('Limits saved').waitFor();
  ok((await api('/settings')).values.ai_limits.daily_requests === 5000, 'limit saved');
  await api('/settings/ai_limits', { value: { daily_requests: 0, daily_tokens: 0, stop_at_budget: false, max_replies_per_conversation: 0, external_assist: false } }, 'PUT');
  ok((await p.locator('main').innerText()).includes('Staff ratings of AI replies'), 'ratings shown under Governance');
  await p.screenshot({ path: 'e2e/shots/ai-governance.jpg', fullPage: true });
  console.log('page errors', p.errs.filter((x) => !/Failed to load/.test(x)));
} catch (e) { console.log('FAIL', String(e).slice(0, 600)); await p.screenshot({ path: 'e2e/shots/ai-fail.png' }); }
await b.close();
