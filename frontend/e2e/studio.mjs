// Newsletter studio in the browser. TEST database only; nothing is sent anywhere.
import { launch, open, go } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const uid = Date.now().toString().slice(-6), name = `Studio ${uid}`;
try {
  const p = await open(b, { w: 1600, h: 1000, path: '/newsletters/email' });
  await p.getByRole('button', { name: 'New newsletter' }).click();
  const d = () => p.getByRole('dialog');
  await d().getByLabel('Name').fill(name); await d().getByLabel('Subject').fill('Eye health this month');
  await d().getByRole('button', { name: 'Create' }).click(); await p.waitForTimeout(800);
  await p.getByRole('button', { name: 'Design in the studio' }).click();
  await p.getByRole('heading', { name: /Newsletter studio/ }).waitFor();
  await d().getByRole('button', { name: /Browse \d+ templates/ }).click(); const gal = p.locator('dialog[open]').last(); ok(await gal.locator('.tplcard').count() >= 30, 'gallery offers at least 30 templates'); await gal.getByRole('button', { name: /^Eye-health tips\./ }).first().click();
  await p.waitForTimeout(900);
  ok((await d().locator('.studio-block').count()) >= 5, 'a template fills the canvas with blocks');
  // AI drafts: with no provider chosen the studio must say so, never invent a draft; personal details are refused.
  await p.getByRole('button', { name: 'Describe it with AI' }).first().click();
  const ai = p.locator('dialog[open]').last();
  await ai.getByLabel('What should it say?').fill('Write to jean@example.com about glaucoma screening day'); await ai.getByRole('button', { name: 'Write a draft' }).click();
  await ai.getByText(/phone number or email address/).waitFor({ timeout: 8000 }); ok(true, 'AI refuses a description with personal details');
  await ai.getByLabel('What should it say?').fill('A friendly reminder about a free glaucoma screening day for adults over forty'); await ai.getByRole('button', { name: 'Write a draft' }).click();
  await ai.getByText(/No AI provider is chosen/).waitFor({ timeout: 8000 }); ok((await ai.getByRole('button', { name: 'Use this draft' }).count()) === 0, 'no provider: honest message, no invented draft');
  await ai.getByRole('button', { name: 'Cancel' }).click();
  const frame = p.frameLocator('iframe[title="Newsletter preview"]');
  await frame.getByText('Looking after your eyes').waitFor({ timeout: 8000 });
  ok(true, 'the preview shows the designed email');
  await d().locator('.studio-pal').getByRole('button', { name: 'Button' }).click();
  await d().getByLabel('Button text').fill('Book a visit'); await d().getByLabel('Link', { exact: true }).fill('javascript:alert(1)');
  await p.waitForTimeout(900);
  ok(/must start with https/.test(await d().innerText()), 'an unsafe link is flagged as a problem to fix');
  await d().getByLabel('Link', { exact: true }).fill('https://example.org/book');
  await d().getByLabel('Show as').selectOption('m'); await p.waitForTimeout(300);
  const w = await d().locator('iframe').evaluate((f) => f.getBoundingClientRect().width);
  ok(w <= 361, 'the phone preview is phone-width');
  // reorder with the keyboard-accessible controls
  const first = await d().locator('.studio-block').first().innerText();
  await d().locator('.studio-block').first().getByRole('button', { name: 'Move down' }).click();
  ok((await d().locator('.studio-block').nth(1).innerText()) === first, 'a block can be moved with the buttons');
  await d().getByLabel('Subject (French)').fill('La santé des yeux ce mois-ci');
  await d().getByRole('button', { name: 'Save design' }).click(); await p.getByText('Design saved').waitFor();
  await d().getByLabel('Staff email address').fill(process.env.E2E_ADMIN_EMAIL);
  await d().getByRole('button', { name: 'Send test' }).click();
  await p.getByText(/nothing was delivered/i).waitFor({ timeout: 8000 });
  ok(true, 'the test email is kept in the test mailbox and the screen says nothing was delivered');
  await p.evaluate(axeSrc);
  const v = await p.evaluate(async () => (await axe.run(document.querySelector('dialog'), { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 90)}`));
  ok(!v.length, 'no accessibility violations in the studio ' + v.join(' | '));
  await p.screenshot({ path: 'e2e/shots/newsletter-studio.jpg', type: 'jpeg', quality: 80 });
  await d().getByRole('button', { name: 'Close' }).click();
  await p.getByText('People who will not receive emails').waitFor();
  ok(true, 'the suppression list is on the newsletters page');
  const real = p.errs.filter((x) => !/sandboxed|ai-draft|status of 4(09|22)/.test(x)); ok(real.length === 0, 'no page errors ' + real.join(' | '));  // the test harness runs a script inside the sandboxed preview frame
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
