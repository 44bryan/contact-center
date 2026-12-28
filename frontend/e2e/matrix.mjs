// Mobile matrix: widths x portrait/landscape x views. Reports page-level sideways scroll, controls cut off, touch targets under 44 px
// (at 1100 px and below), and whether the reply box stays inside the visible screen. Screenshots go to e2e/matrix/ (not committed).
// This is browser EMULATION (Chromium or WebKit with a phone viewport). It is not a physical-device test.
import { launch, open, go, settle } from './app.mjs';
import fs from 'fs'; const dir = process.env.MATRIX_DIR ?? 'e2e/matrix'; fs.mkdirSync(dir, { recursive: true });
const SIZES = (process.env.MATRIX_SIZES ?? '320,360,375,390,414,430,768,1024').split(',').map(Number), ENGINE = process.env.E2E_BROWSER ?? 'chrome', LANDSCAPE = process.env.MATRIX_LANDSCAPE !== '0';
const b = await launch(); const rows = []; const bad = [];
const VIEWS = [['dashboard', '/', null], ['inbox-list', '/inbox', null], ['conversation', '/inbox', 'open'], ['design-system', '/design-system', null]];
async function measure(p, w) {
  return p.evaluate((w) => {
    const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && r.bottom > 0 && r.top < innerHeight; };
    const doc = document.documentElement, wide = doc.scrollWidth - innerWidth;
    const cut = [...document.querySelectorAll('main button, main a, main [role=tab], header button, header a, nav a, nav button, .tabbar a, .tabbar button, main input, main select, main textarea')].filter(vis).filter((e) => { const r = e.getBoundingClientRect(); if (e.closest('form.composer>.row') || e.closest('.queue .tabs')) return false; return r.right > innerWidth + 1 || r.left < -1; }).map((e) => (e.getAttribute('aria-label') || e.textContent || e.tagName).trim().slice(0, 30));
    const small = w <= 1100 ? [...document.querySelectorAll('button, a[href], [role=tab], input:not([type=hidden]), select, textarea')].filter(vis).filter((e) => { const r = e.getBoundingClientRect(); return (r.height < 43.5 || r.width < 43.5) && !e.closest('.skip,.sr,table,.recharts-wrapper,.cards') && getComputedStyle(e).position !== 'absolute'; }).map((e) => `${(e.getAttribute('aria-label') || e.textContent || e.tagName).trim().slice(0, 22)} ${Math.round(e.getBoundingClientRect().width)}x${Math.round(e.getBoundingClientRect().height)}`) : [];
    const ta = document.querySelector('form.composer textarea'); let composer = null; if (ta) { const r = ta.getBoundingClientRect(); const tb = document.querySelector('.tabbar'); const top = tb && getComputedStyle(tb).display !== 'none' ? tb.getBoundingClientRect().top : innerHeight; composer = r.bottom <= top + 1 && r.top >= 0; }
    return { wide, cut, small: small.length, smallList: small.slice(0, 6), composer, h: innerHeight };
  }, w);
}
for (const w of SIZES) for (const land of w < 700 && LANDSCAPE ? [false, true] : [false]) {
  const W = land ? Math.round(w * 2.05) : w, H = land ? w : (w < 700 ? Math.round(w * 2.16) : (w === 768 ? 1024 : 768));
  for (const [name, route, act] of VIEWS) {
    const p = await open(b, { w: W, h: H }); await go(p, route);
    if (act) { await p.locator('.q').first().click(); await settle(p); const t = p.getByRole('button', { name: 'Take over' }); if (await t.count()) { await t.first().click().catch(() => {}); await p.waitForTimeout(700); } }
    await p.waitForTimeout(350);
    const m = await measure(p, W), key = `${ENGINE}-${name}-${W}x${H}${land ? '-landscape' : ''}`;
    await p.screenshot({ path: `${dir}/${key}.png` });
    rows.push({ key, ...m });
    if (m.wide > 1) bad.push(`${key}: sideways scroll +${m.wide}px`);
    if (m.cut.length) bad.push(`${key}: cut off: ${m.cut.slice(0, 4).join(' | ')}`);
    if (m.small > 0) bad.push(`${key}: ${m.small} touch targets under 44px: ${m.smallList.join('; ')}`);
    if (m.composer === false) bad.push(`${key}: reply box not fully visible`);
    if (p.errs.filter((x) => !/415|STILL LOADING/.test(x)).length) bad.push(`${key}: page errors ${p.errs.slice(0, 2).join(' | ')}`);
    await p.context().close();
  }
}
await b.close();
fs.writeFileSync(`${dir}/matrix-${ENGINE}.json`, JSON.stringify(rows, null, 1));
console.log(`matrix ${ENGINE}: ${rows.length} views, ${bad.length} problems`); for (const x of bad.slice(0, 60)) console.log('FAIL', x);
