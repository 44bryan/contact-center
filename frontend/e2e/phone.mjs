// Phone screenshots for review (synthetic demo data): menu closed/open, inbox list, an open chat.
import { launch, open, go } from './app.mjs'; import fs from 'fs'; fs.mkdirSync('e2e/pages', { recursive: true });
const b = await launch(); const p = await open(b, { w: 390, h: 844 });
await go(p, '/overview'); await p.waitForTimeout(1200); await p.screenshot({ path: 'e2e/pages/ph-overview.png' });
await p.getByRole('button', { name: 'Open menu' }).click(); await p.waitForTimeout(700); await p.screenshot({ path: 'e2e/pages/ph-menu-open.png' });
await p.keyboard.press('Escape'); await p.waitForTimeout(500); await p.screenshot({ path: 'e2e/pages/ph-menu-closed.png' });
await go(p, '/inbox'); await p.waitForTimeout(1500); await p.screenshot({ path: 'e2e/pages/ph-inbox.png' });
const row = p.locator('.queue li button, .queue .conv, .list li button').first(); if (await row.count()) { await row.click(); await p.waitForTimeout(1200); await p.screenshot({ path: 'e2e/pages/ph-chat.png' }); }
// Keyboard open: shrink the visual viewport the way a phone does and check the messages keep real room and the typing bar stays at the bottom.
await p.getByRole('button', { name: 'Take over' }).first().click().catch(() => {}); await p.waitForTimeout(800);
await p.setViewportSize({ width: 390, height: 400 }); await p.evaluate(() => document.documentElement.classList.add('kbd')); await p.waitForTimeout(400);
const g = await p.evaluate(() => { const l = document.querySelector('.log')?.getBoundingClientRect(), c = document.querySelector('.composer')?.getBoundingClientRect(); return { log: Math.round(l?.height ?? -1), composerTop: Math.round(c?.top ?? -1), vh: innerHeight }; });
console.log('KBD', JSON.stringify(g)); await p.screenshot({ path: 'e2e/pages/ph-keyboard.png' });
console.log('DBG', JSON.stringify(p.errs.slice(0, 3)));
await b.close();
