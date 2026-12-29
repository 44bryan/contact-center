// Voice notes, attachments and inbox filters. TEST database only.
import { launch, open, go, settle, URL_, TOK } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const stamp = Date.now().toString().slice(-7), phone = `+23769${stamp}`;
// A synthetic patient sends a short voice note (a real Ogg container header; the recording itself is not played).
const ogg = Buffer.concat([Buffer.from('OggS'), Buffer.alloc(60)]);
const form = new FormData(); form.set('phone', phone); form.set('duration_ms', '4200'); form.set('waveform', JSON.stringify([10, 40, 80, 60, 30, 90, 50, 20]));
form.set('file', new Blob([ogg], { type: 'audio/ogg' }), 'note.ogg');
const sent = await (await fetch(`${URL_}/api/v1/simulator/inbound-file`, { method: 'POST', headers: { Authorization: `Bearer ${TOK.admin}` }, body: form })).json();
try {
  const p = await open(b, { path: `/inbox?id=${sent.conversation_id}` });
  await p.getByRole('button', { name: 'Play voice note' }).waitFor();
  ok(true, 'the patient voice note is shown with a player');
  ok(/No speech-to-text service is connected/.test(await p.locator('.log').innerText()), 'the missing transcription is said plainly');
  ok(/Voice note/.test(await p.locator('.queue').innerText()), 'the list shows a label for the voice note');
  await p.getByRole('button', { name: 'Take over' }).first().click(); await p.waitForTimeout(600);
  await p.getByRole('button', { name: 'Type the transcript' }).click();
  await p.getByLabel('Transcript').fill('Bonjour, je voudrais changer mon rendez-vous'); await p.getByRole('button', { name: 'Save', exact: true }).click();
  await p.getByText('Bonjour, je voudrais changer').waitFor();
  ok(true, 'staff can type what the voice note says');

  await p.getByRole('button', { name: 'Record a voice note' }).click();
  await p.getByRole('status', { name: 'Recording' }).waitFor(); await p.waitForTimeout(1500);
  await p.getByRole('button', { name: 'Stop', exact: true }).click();
  await p.getByLabel('Your recording').waitFor({ timeout: 8000 });
  ok(true, 'a voice note can be recorded and reviewed before sending');
  await p.getByRole('button', { name: 'Send voice note' }).click();
  await p.waitForFunction(() => document.querySelectorAll('.msg.out audio').length >= 1, null, { timeout: 8000 });
  ok(true, 'the sent voice note appears in the thread');

  const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64');
  fs.writeFileSync('e2e/shots/_tiny.png', png);
  await p.locator('input[type=file][accept^="image/png"]').setInputFiles('e2e/shots/_tiny.png');
  await p.waitForSelector('.msg.out img', { timeout: 8000 });
  ok(await p.locator('.msg.out img').first().evaluate((i) => i.complete && i.naturalWidth > 0), 'an attached image is shown, fetched with the sign-in');
  await p.locator('input[type=file][accept*="pdf"]').setInputFiles({ name: 'terms.exe', mimeType: 'application/octet-stream', buffer: Buffer.from('MZ\x90\x00\x00\x00') });
  await p.getByText(/Only images/).waitFor();
  ok(true, 'a file type that is not allowed is refused with a plain message');

  await p.evaluate(axeSrc);
  const v = await p.evaluate(async () => (await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map(x => `${x.id}: ${x.nodes[0].html.slice(0, 80)}`));
  ok(!v.length, 'no accessibility violations in the thread ' + v.join(' | '));
  await p.screenshot({ path: 'e2e/shots/inbox-media.jpg', type: 'jpeg', quality: 80 });

  // filters
  await go(p, '/inbox');
  await p.locator('.queue').getByRole('button', { name: /^Filters/ }).click(); await p.locator('.queue').getByLabel('Assigned to').selectOption('me'); await p.locator('.queue').getByRole('button', { name: 'Done' }).click(); await p.waitForTimeout(700);
  ok((await p.locator('.queue li').count()) >= 1, 'filter: assigned to me lists my conversation');
  await p.locator('.queue').getByRole('button', { name: /^Filters/ }).click(); await p.locator('.queue').getByLabel('Handled by').selectOption('ai'); await p.locator('.queue').getByRole('button', { name: 'Done' }).click(); await p.waitForTimeout(700);
  ok((await p.locator('.queue li').count()) === 0 && /Nothing matches/.test(await p.locator('.queue').innerText()), 'filters combine, and an empty result says so');
  await p.getByRole('button', { name: 'Clear filters' }).click(); await p.waitForTimeout(700);
  ok((await p.locator('.queue li').count()) >= 1, 'clear filters brings the list back');
  ok(p.errs.filter((x) => !/415/.test(x)).length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
