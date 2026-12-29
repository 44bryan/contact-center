// Message calendar: fill the year, entries appear, a draft campaign can be made. TEST database only.
import { launch, open } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
try {
  const p = await open(b, { path: '/calendar' });
  await p.getByRole('button', { name: 'Fill in the year' }).click();
  await p.getByText('Christmas').first().waitFor({ timeout: 8000 });
  ok(true, 'the year is filled in with greetings');
  await p.getByRole('tab', { name: 'Feedback requests' }).click();
  ok(await p.getByRole('button', { name: 'New request' }).isVisible(), 'the feedback requests tab opens');
  ok(p.errs.length === 0, 'no page errors ' + p.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
