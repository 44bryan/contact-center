// Inbox screenshots (synthetic demo data): desktop three-pane, phone list, phone conversation, phone details.
import { launch, open, go, settle } from './app.mjs';
import fs from 'fs'; const dir = process.env.DS_DIR ?? 'e2e/ds'; fs.mkdirSync(dir, { recursive: true });
const b = await launch();
for (const dark of [false, true]) {
  const s = dark ? '-dark' : '';
  let p = await open(b, { w: 1440, h: 900, dark }); await go(p, '/inbox'); await p.locator('.q').first().click(); await settle(p); await p.waitForTimeout(500);
  await p.screenshot({ path: `${dir}/inbox-desktop${s}.png` }); await p.context().close();
  p = await open(b, { w: 390, h: 844, dark }); await go(p, '/inbox'); await p.waitForTimeout(500); await p.screenshot({ path: `${dir}/inbox-phone-list${s}.png` });
  await p.locator('.q').first().click(); await settle(p); await p.waitForTimeout(500); await p.screenshot({ path: `${dir}/inbox-phone-chat${s}.png` });
  await p.context().close();
}
await b.close(); console.log('shots ok');
