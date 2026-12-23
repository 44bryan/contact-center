// Password reset by an administrator and the forced change at the next sign-in. TEST database only.
import { launch, open, go, settle } from './app.mjs';
const b = await launch(), ok = (c, m) => { if (!c) throw Error(m); console.log('ok  ', m); };
const uid = Date.now().toString(36), email = `reset${uid}@test.local`, first = 'Testing-2026-Pass', mine = 'Brand-New-Pass-77', admin = process.env.E2E_ADMIN_PASSWORD;
try {
  const p = await open(b); await go(p, '/users');
  await p.getByRole('button', { name: 'Create user' }).click();
  const d = () => p.getByRole('dialog');
  await d().getByLabel('Full name').fill('Reset ' + uid); await d().getByLabel('Email').fill(email);
  await d().locator('[name=role]').selectOption({ label: 'Contact Centre Agent' });
  await d().getByLabel('Temporary password').fill(first); await d().getByRole('button', { name: 'Create user' }).click();
  await p.getByText('User created').waitFor(); await p.waitForTimeout(500);
  await p.getByPlaceholder('Filter these rows').fill(uid); await p.waitForTimeout(400);

  await p.getByRole('button', { name: 'Reset password' }).first().click();
  await d().getByLabel('Your password').fill('not-my-password'); await d().getByRole('button', { name: 'Reset password' }).click(); await p.waitForTimeout(800);
  ok(/Enter your own password/.test(await d().innerText()), 'a wrong password does not reset anything');
  await d().getByLabel('Your password').fill(admin); await d().getByRole('button', { name: 'Reset password' }).click();
  const temp = (await p.getByTestId('temp-password').innerText()).trim();
  ok(temp.length >= 14 && temp !== first, 'a one-time password is shown');
  await d().getByRole('button', { name: 'Done' }).click();

  const q = await open(b, { role: null });
  await q.getByLabel('Email').fill(email); await q.getByLabel('Password', { exact: true }).fill(temp); await q.getByRole('button', { name: 'Sign in' }).click();
  await q.getByRole('heading', { name: 'Choose your own password' }).waitFor();
  ok(true, 'the first sign-in asks for a new password');
  ok(!(await q.locator('nav, .rail').count()), 'nothing else is reachable meanwhile');
  await q.getByLabel('Temporary password').fill(temp); await q.getByLabel('New password', { exact: true }).fill(mine); await q.getByLabel('New password again').fill(mine);
  await q.getByRole('button', { name: 'Change password' }).click(); await q.locator('main nav, .rail, aside').first().waitFor();
  ok(await q.locator('.rail').count() > 0, 'after choosing a password the application opens');
  ok(q.errs.filter((x) => !/403/.test(x)).length === 0, 'no page errors ' + q.errs.join(' | '));
} catch (e) { console.log('FAIL', e.message); process.exitCode = 1; }
await b.close();
