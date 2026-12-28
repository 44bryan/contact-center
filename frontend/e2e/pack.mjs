// Acceptance screenshot pack: real browser renders of the foundation screens (synthetic demo data only). Output: PACK_DIR (default e2e/pack).
import { launch, open, go, settle } from './app.mjs';
import fs from 'fs'; const dir = process.env.PACK_DIR ?? 'e2e/pack'; fs.mkdirSync(dir, { recursive: true });
const b = await launch(); const shot = (p, n, o = {}) => p.screenshot({ path: `${dir}/${n}.png`, ...o });
const theme = (p, t, m) => p.evaluate(([t, m]) => { localStorage.setItem('micei_theme', t); localStorage.setItem('micei_mode', m); }, [t, m]);
async function inboxOpen(p, takeover) {
  await go(p, '/inbox'); await p.locator('.q').first().click(); await settle(p); await p.waitForTimeout(500);
  if (takeover) { const t = p.getByRole('button', { name: /Take over|Prendre/ }); if (await t.count()) { await t.first().click(); await p.waitForTimeout(900); } }
}
// desktop light
let p = await open(b, { w: 1440, h: 1500 }); await go(p, '/'); await p.waitForTimeout(1800); await shot(p, 'desktop-dashboard-light'); await p.context().close();
p = await open(b, { w: 1440, h: 900 }); await inboxOpen(p, false); await shot(p, 'desktop-inbox-light'); 
await p.getByRole('button', { name: /Take over/ }).first().click().catch(() => {}); await p.waitForTimeout(900); await p.locator('textarea').first().fill('Thank you for contacting us. A nurse will call you within ten minutes.').catch(() => {}); await shot(p, 'desktop-inbox-reply-light');
await p.getByRole('button', { name: /Expand menu/ }).click().catch(() => {}); await p.waitForTimeout(400); await shot(p, 'desktop-inbox-menu-open-light'); await p.context().close();
p = await open(b, { w: 1440, h: 900 }); await go(p, '/'); await p.waitForTimeout(800); await p.getByRole('button', { name: 'Collapse menu' }).click(); await p.waitForTimeout(300); await p.locator('.rail .navlink').nth(2).hover(); await p.waitForTimeout(300); await shot(p, 'desktop-menu-collapsed-light'); await p.context().close();
p = await open(b, { w: 1440, h: 2300 }); await go(p, '/design-system'); await p.waitForSelector('tr[data-pair]'); await p.waitForTimeout(500); await shot(p, 'desktop-design-system-light'); await p.context().close();
// dark and other themes
for (const [t, m] of [['micei', 'dark'], ['graphite', 'light'], ['contrast', 'light']]) {
  p = await open(b, { w: 1440, h: 1500, dark: m === 'dark' }); await theme(p, t, m); await p.reload(); await go(p, '/'); await p.waitForTimeout(1500); await shot(p, `desktop-dashboard-${t}-${m}`); await p.context().close();
  p = await open(b, { w: 1440, h: 900, dark: m === 'dark' }); await theme(p, t, m); await p.reload(); await inboxOpen(p, true); await shot(p, `desktop-inbox-${t}-${m}`); await p.context().close();
}
// French
p = await open(b, { w: 1440, h: 1500, lang: 'fr' }); await go(p, '/'); await p.waitForTimeout(1500); await shot(p, 'desktop-dashboard-fr'); await p.context().close();
p = await open(b, { w: 1440, h: 900, lang: 'fr' }); await inboxOpen(p, true); await shot(p, 'desktop-inbox-fr'); await p.context().close();
// tablet
p = await open(b, { w: 768, h: 1024 }); await go(p, '/'); await p.waitForTimeout(1500); await shot(p, 'tablet-dashboard-light'); await p.context().close();
p = await open(b, { w: 1024, h: 768 }); await inboxOpen(p, true); await shot(p, 'tablet-inbox-landscape-light'); await p.context().close();
// phone
p = await open(b, { w: 390, h: 844 }); await go(p, '/'); await p.waitForTimeout(1500); await shot(p, 'phone-dashboard-top-light'); await p.context().close();
p = await open(b, { w: 390, h: 3300 }); await go(p, '/'); await p.waitForTimeout(1800); await shot(p, 'phone-dashboard-full-light'); await p.context().close();
p = await open(b, { w: 390, h: 844 }); await go(p, '/inbox'); await p.waitForTimeout(600); await shot(p, 'phone-inbox-list-light');
await p.locator('.q').first().click(); await settle(p); await p.waitForTimeout(500); await shot(p, 'phone-conversation-light');
await p.getByRole('button', { name: /Take over/ }).first().click().catch(() => {}); await p.waitForTimeout(900); await p.locator('textarea').first().fill('Thank you. A nurse will call you shortly.').catch(() => {}); await shot(p, 'phone-conversation-reply-light'); await p.context().close();
p = await open(b, { w: 390, h: 844 }); await go(p, '/'); await p.getByRole('button', { name: 'More' }).click(); await p.waitForTimeout(500); await shot(p, 'phone-menu-drawer-light'); await p.context().close();
p = await open(b, { w: 390, h: 844, dark: true }); await go(p, '/inbox'); await p.locator('.q').first().click(); await settle(p); await p.waitForTimeout(500); await shot(p, 'phone-conversation-dark'); await p.context().close();
p = await open(b, { w: 390, h: 844, dark: true }); await go(p, '/'); await p.waitForTimeout(1500); await shot(p, 'phone-dashboard-top-dark'); await p.context().close();
p = await open(b, { w: 390, h: 844, lang: 'fr' }); await go(p, '/inbox'); await p.waitForTimeout(600); await shot(p, 'phone-inbox-list-fr'); await p.context().close();
p = await open(b, { w: 390, h: 844, lang: 'fr' }); await go(p, '/'); await p.waitForTimeout(1500); await shot(p, 'phone-dashboard-top-fr'); await p.context().close();
p = await open(b, { w: 390, h: 2600 }); await go(p, '/design-system'); await p.waitForSelector('tr[data-pair]'); await p.waitForTimeout(400); await shot(p, 'phone-design-system-light'); await p.context().close();
await b.close(); console.log('pack ok', fs.readdirSync(dir).length);
