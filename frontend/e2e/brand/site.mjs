import * as pw from 'playwright-core';
const b = await pw.chromium.launch({ channel: 'chrome' }), p = await b.newPage({ viewport: { width: 1440, height: 900 } });
await p.goto('https://www.micei.org', { waitUntil: 'domcontentloaded', timeout: 45000 }).catch(e => console.log('goto', e.message.slice(0, 80)));
await p.waitForTimeout(4000);
await p.screenshot({ path: 'e2e/brand/micei-home.png' });
const o = await p.evaluate(() => {
  const cnt = {}; for (const e of document.querySelectorAll('*')) { const s = getComputedStyle(e); for (const k of ['color', 'backgroundColor', 'borderTopColor']) { const v = s[k]; if (v && !/rgba\(0, 0, 0, 0\)|rgb\(0, 0, 0\)|rgb\(255, 255, 255\)/.test(v)) cnt[v] = (cnt[v] || 0) + 1; } }
  const imgs = [...document.images].filter(i => /logo/i.test(i.src + i.alt + i.className)).map(i => i.src).slice(0, 4);
  return { top: Object.entries(cnt).sort((a, b) => b[1] - a[1]).slice(0, 12), imgs, fonts: [...new Set([...document.querySelectorAll('h1,h2,p,a,button')].slice(0, 80).map(e => getComputedStyle(e).fontFamily.split(',')[0]))] };
});
console.log(JSON.stringify(o, null, 1)); await b.close();
