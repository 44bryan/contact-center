// Accessibility of the interactive parts: dialogs, menus, the chat bar, forms and the keyboard. TEST database only.
// axe-core on each open state (WCAG 2.x A and AA), accessible names, focus moving into and back out of dialogs, Escape, the live regions.
import fs from 'fs';
import { launch, open, go, URL_, TOK } from './app.mjs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(); let bad = 0;
const H = { Authorization: `Bearer ${TOK.admin}`, 'Content-Type': 'application/json' };
const sent = await (await fetch(`${URL_}/api/v1/simulator/inbound`, { method: 'POST', headers: H, body: JSON.stringify({ phone: `+23769${Date.now().toString().slice(-7)}`, name: 'Access Test', text: 'Hello, can I speak to a person please' }) })).json();
const axe = async (p, label) => {
  await p.evaluate(axeSrc);
  const r = await p.evaluate(() => axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'], resultTypes: ['violations'] }));
  const v = r.violations.filter((x) => !['region', 'landmark-one-main', 'page-has-heading-one'].includes(x.id) || label === 'x');
  console.log(v.length ? 'FAIL' : 'ok  ', `axe: ${label}`, v.map((x) => `${x.id}(${x.nodes.length}) ${x.nodes[0].target.join(' ')} ${x.nodes[0].html.slice(0, 90)}`).join(' | ').slice(0, 400));
  if (v.length) bad++;
};
const check = (c, m) => { console.log(c ? 'ok  ' : 'FAIL', m); if (!c) bad++; };
try {
  for (const dark of [false, true]) {
    const p = await open(b, { w: 1280, h: 900, dark }); const tag = dark ? ' (dark)' : '';
    await go(p, '/contacts'); await p.getByRole('button', { name: 'Import', exact: true }).click(); await p.waitForTimeout(400);
    await axe(p, 'import dialog' + tag);
    check(await p.evaluate(() => !!document.activeElement?.closest('dialog')), 'focus moves inside the import dialog' + tag);
    await p.keyboard.press('Escape'); await p.waitForTimeout(300);
    check(await p.evaluate(() => !document.querySelector('dialog[open]')), 'Escape closes the dialog' + tag);
    check(await p.evaluate(() => document.activeElement?.textContent?.trim() === 'Import'), 'focus returns to the Import button' + tag);
    await go(p, '/surveys'); await p.getByRole('button', { name: 'New survey' }).first().click(); await p.waitForTimeout(400);
    await axe(p, 'survey editor' + tag);
    await p.keyboard.press('Escape');
    await go(p, '/inbox?id=' + sent.conversation_id); await p.getByRole('button', { name: 'Take over' }).first().click({ timeout: 3000 }).catch(() => {}); await p.waitForTimeout(800);
    await axe(p, 'conversation with the chat bar' + tag);
    await p.getByRole('button', { name: 'Emoji' }).click(); await p.waitForTimeout(300);
    await axe(p, 'emoji picker open' + tag);
    check(await p.getByRole('button', { name: 'Emoji' }).getAttribute('aria-expanded') === 'true', 'the emoji button says it is expanded' + tag);
    await p.keyboard.press('Escape'); await p.waitForTimeout(200);
    check(await p.evaluate(() => document.activeElement?.getAttribute('aria-label') === 'Emoji'), 'Escape closes the emoji picker and focus goes back to its button' + tag);
    await p.getByRole('button', { name: 'Share or reuse text' }).click(); await p.waitForTimeout(300);
    await axe(p, 'plus menu open' + tag);
    await p.keyboard.press('Escape');
    const named = await p.evaluate(() => [...document.querySelectorAll('form.composer button, form.composer textarea, form.composer input:not([hidden])')].filter((e) => !(e.getAttribute('aria-label') || e.textContent.trim() || e.labels?.length)).map((e) => e.outerHTML.slice(0, 80)));
    check(!named.length, 'every control in the chat bar has a name ' + named.join(','));
    await go(p, '/email'); await p.getByRole('button', { name: /New email|Write/ }).first().click().catch(() => {}); await p.waitForTimeout(600);
    await axe(p, 'new email form' + tag);
    await go(p, '/wallboard').catch(() => {}); await p.waitForTimeout(800);
    await axe(p, 'wall display' + tag);
    await p.context().close();
  }
  // the page announces changes: a toast must live in a status region
  const p = await open(b, { w: 1280, h: 900 }); await go(p, '/');
  check(await p.evaluate(() => !!document.querySelector('[role=status],[aria-live]')), 'there is a live region for announcements');
  check(await p.evaluate(() => document.querySelectorAll('main').length === 1 && !!document.querySelector('nav[aria-label],nav')), 'one main landmark and a navigation landmark');
  check(await p.evaluate(() => !!document.querySelector('a.skip,.skip')), 'a skip link exists');
  // keyboard only: Tab reaches the first interactive element in main from the skip link
  await p.keyboard.press('Tab'); await p.waitForTimeout(100);
  check(await p.evaluate(() => document.activeElement && document.activeElement !== document.body), 'Tab lands on a focusable element');
} catch (e) { console.log('FAIL', e.message); bad++; }
await b.close(); if (bad) process.exitCode = 1;
