// Overview screenshots (demo data): desktop and phone, light and dark.
import { launch, open, go } from './app.mjs';
import fs from 'fs'; const dir = process.env.DS_DIR ?? 'e2e/ds'; fs.mkdirSync(dir, { recursive: true });
const b = await launch();
for (const dark of [false, true]) {
  const s = dark ? '-dark' : '';
  let p = await open(b, { w: 1440, h: 1500, dark }); await go(p, '/'); await p.waitForTimeout(1500); await p.screenshot({ path: `${dir}/dash-desktop${s}.png` }); await p.context().close();
  p = await open(b, { w: 390, h: 844, dark }); await go(p, '/'); await p.waitForTimeout(1500); await p.screenshot({ path: `${dir}/dash-phone${s}.png`, fullPage: true }); await p.context().close();
}
await b.close(); console.log('dash shots ok');
