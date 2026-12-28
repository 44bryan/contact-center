// Inbox screenshots (synthetic demo data): desktop three-pane, taken over with composer, phone list, phone conversation.
import { launch, open, go, settle } from './app.mjs';
import fs from 'fs'; const dir = process.env.DS_DIR ?? 'e2e/ds'; fs.mkdirSync(dir, { recursive: true });
const b = await launch();
for (const dark of [false, true]) {
  const s = dark ? '-dark' : '';
  let p = await open(b, { w: 1440, h: 900, dark }); await go(p, '/inbox'); await p.locator('.q').first().click(); await settle(p); await p.waitForTimeout(500);
  await p.screenshot({ path: `${dir}/inbox-desktop${s}.png` });
  const take = p.getByRole('button', { name: 'Take over' }); if (await take.count()) { await take.first().click(); await p.waitForTimeout(900); await p.locator('textarea').first().fill('Thank you for contacting us. A nurse will call you within ten minutes.'); await p.waitForTimeout(300); await p.screenshot({ path: `${dir}/inbox-desktop-reply${s}.png` });
    await p.getByRole('button', { name: 'Return to AI' }).first().click().catch(() => {}); await p.keyboard.press('Enter').catch(() => {}); }
  await p.context().close();
  p = await open(b, { w: 390, h: 844, dark }); await go(p, '/inbox'); await p.waitForTimeout(500); await p.screenshot({ path: `${dir}/inbox-phone-list${s}.png` });
  await p.locator('.q').first().click(); await settle(p); await p.waitForTimeout(500); await p.screenshot({ path: `${dir}/inbox-phone-chat${s}.png` });
  await p.context().close();
}
await b.close(); console.log('shots ok');
