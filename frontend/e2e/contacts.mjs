// Importing patients, extra phone numbers and emails, and surveys. TEST database only.
import { launch, open } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const stamp = Date.now().toString().slice(-6);
const csv = `Nom;Téléphone;Téléphone 2;Email\nImport Un ${stamp};6${stamp}11;+23769${stamp}22;un${stamp}@example.org\nImport Deux ${stamp};6${stamp}33;;\nImport Doublon ${stamp};6${stamp}11;;\n`;
try {
  const p = await open(b, { path: '/contacts' });
  await p.getByRole('button', { name: 'Import', exact: true }).click();
  await p.locator('input[type=file]').setInputFiles({ name: 'p.csv', mimeType: 'text/csv', buffer: Buffer.from(csv) });
  await p.getByRole('button', { name: 'Check the file' }).click();
  await p.getByText('Preview. Nothing has been saved yet.').waitFor();
  ok(await p.getByText('Skipped: 1').isVisible() && await p.getByText('New: 2').isVisible(), 'the preview counts 2 new and 1 skipped (same number twice)');
  await p.getByRole('button', { name: 'Import 2 patients' }).click();
  await p.getByText('Done.').waitFor();
  await p.keyboard.press('Escape');
  await p.getByLabel('Name or phone').fill(`Import Un ${stamp}`); await p.waitForTimeout(900);
  await p.getByRole('button', { name: new RegExp(`Import Un ${stamp}`) }).first().click(); await p.waitForTimeout(700);
  ok(await p.getByText(`Import Un ${stamp}`).first().isVisible(), 'the imported patient appears in the list');
  // extra numbers: search finds the patient by the second number
  await p.getByLabel('Name or phone').fill(`69${stamp}22`); await p.waitForTimeout(900);
  ok(await p.getByRole('button', { name: new RegExp(`Import Un ${stamp}`) }).first().isVisible(), 'searching the second number finds the same patient');
  await p.getByRole('button', { name: new RegExp(`Import Un ${stamp}`) }).first().click(); await p.waitForTimeout(500);
  await p.getByRole('button', { name: 'Edit' }).first().click();
  await p.getByText('Other phone numbers and emails').waitFor();
  await p.getByText(`+23769${stamp}22`).waitFor({ timeout: 6000 }); ok(true, 'the extra number is listed in the edit form');
  await p.getByLabel('Number', { exact: true }).fill(`6${stamp}11`); await p.getByRole('button', { name: 'Add', exact: true }).click(); await p.waitForTimeout(700);
  await p.getByText('This patient already has it').first().waitFor({ timeout: 4000 }); ok(true, 'a number the patient already has is refused');
  await p.keyboard.press('Escape');
  // survey
  await p.goto(p.url().split('/contacts')[0] + '/surveys'); await p.getByRole('button', { name: 'New survey' }).first().waitFor();
  await p.getByRole('button', { name: 'New survey' }).first().click();
  await p.getByLabel('Title', { exact: true }).fill(`Visit survey ${stamp}`);
  await p.getByLabel('Question', { exact: true }).fill('How was your visit?');
  await p.getByRole('button', { name: 'Save', exact: true }).click();
  await p.getByRole('cell', { name: `Visit survey ${stamp}` }).waitFor();
  await p.getByRole('row', { name: new RegExp(`Visit survey ${stamp}`) }).getByRole('button', { name: 'Open', exact: true }).click(); await p.waitForTimeout(700);
  ok(await p.getByRole('row', { name: new RegExp(`Visit survey ${stamp}`) }).getByRole('button', { name: 'Copy link' }).isVisible(), 'an opened survey offers its link');
  const bad = p.errs.filter((e) => !/409 POST .*points|status of 409/.test(e)); ok(bad.length === 0, 'no page errors ' + bad.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
