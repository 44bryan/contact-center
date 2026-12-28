// Shell check: expanded, collapsed (tooltip + accessible names), tablet rail, phone drawer. Screenshots to e2e/ds/.
import { launch, open, go, settle } from './app.mjs';
import fs from 'fs'; fs.mkdirSync('e2e/ds', { recursive: true });
const b = await launch(), bad = [];
let p = await open(b, { w: 1440, h: 900 }); await go(p, '/'); await p.waitForTimeout(500);
await p.screenshot({ path: 'e2e/ds/shell-expanded.png' });
await p.getByRole('button', { name: /Collapse menu/ }).click(); await p.waitForTimeout(300);
const link = p.locator('.rail .navlink').nth(1); await link.hover(); await p.waitForTimeout(300);
const name = await link.evaluate((e) => e.textContent.trim()); if (!name) bad.push('collapsed link has no accessible name');
if (!(await p.locator('.railtip').isVisible())) bad.push('no tooltip on hover'); await p.waitForTimeout(250); await p.screenshot({ path: 'e2e/ds/shell-collapsed.png' });
await p.keyboard.press('Escape'); await p.waitForTimeout(200); if (await p.locator('.railtip').count()) bad.push('Escape did not dismiss tooltip');
await p.context().close();
p = await open(b, { w: 900, h: 800 }); await go(p, '/'); await p.waitForTimeout(400); await p.screenshot({ path: 'e2e/ds/shell-tablet.png' }); await p.context().close();
p = await open(b, { w: 390, h: 844 }); await go(p, '/'); await p.waitForTimeout(400); await p.screenshot({ path: 'e2e/ds/shell-phone.png' });
await p.getByRole('button', { name: 'More' }).click(); await p.waitForTimeout(500); await p.screenshot({ path: 'e2e/ds/shell-phone-menu.png' });
await p.context().close(); await b.close();
if (bad.length) { bad.forEach((x) => console.log('FAIL', x)); process.exit(1); } console.log('shell ok');
