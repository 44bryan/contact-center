// Phone screenshots for review (synthetic demo data): menu closed/open, inbox list, an open chat.
import { launch, open, go } from './app.mjs'; import fs from 'fs'; fs.mkdirSync('e2e/pages', { recursive: true });
const b = await launch(); const p = await open(b, { w: 390, h: 844 });
await go(p, '/overview'); await p.waitForTimeout(1200); await p.screenshot({ path: 'e2e/pages/ph-overview.png' });
await p.getByRole('button', { name: 'Open menu' }).click(); await p.waitForTimeout(700); await p.screenshot({ path: 'e2e/pages/ph-menu-open.png' });
await p.keyboard.press('Escape'); await p.waitForTimeout(500); await p.screenshot({ path: 'e2e/pages/ph-menu-closed.png' });
await go(p, '/inbox'); await p.waitForTimeout(1500); await p.screenshot({ path: 'e2e/pages/ph-inbox.png' });
const row = p.locator('.queue li button, .queue .conv, .list li button').first(); if (await row.count()) { await row.click(); await p.waitForTimeout(1200); await p.screenshot({ path: 'e2e/pages/ph-chat.png' }); }
console.log('DBG', JSON.stringify(p.errs.slice(0, 3)));
await b.close();
