// Every theme in light and dark, on representative pages: axe accessibility rules on the rendered page, plus
// non-text contrast (WCAG 1.4.11) of control borders, focus rings and chart series against their surface.
import { launch, open, go, settle, slug } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const PAGES = ['/', '/command', '/inbox', '/tickets', '/appointments', '/sentiment', '/costs', '/users', '/health', '/appearance', '/ai/playground', '/campaigns', '/design-system'];
const themes = ['micei', 'graphite', 'contrast'], dir = 'e2e/shots/themes';
fs.mkdirSync(dir, { recursive: true });
const b = await launch(); let views = 0; const bad = [];
for (const dark of [false, true]) {
  for (const theme of themes) await (async () => {
    const p = await open(b, { dark });
    await p.evaluate(([t, d]) => { localStorage.setItem('micei_theme', t); localStorage.setItem('micei_mode', d ? 'dark' : 'light'); }, [theme, dark]);
    await p.reload(); await settle(p); await p.evaluate(axeSrc);
    const k = `${theme}-${dark ? 'dark' : 'light'}`;
    const low = await p.evaluate(() => {
      const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
      const rgb = (name) => { const e = document.createElement('i'); e.style.color = `var(${name})`; document.body.append(e); c.fillStyle = getComputedStyle(e).color; e.remove(); c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
      const lum = (v) => v.map((x) => x / 255).map((x) => (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4)).reduce((a, x, i) => a + x * [0.2126, 0.7152, 0.0722][i], 0);
      const ratio = (a, b) => { const [x, y] = [lum(rgb(a)), lum(rgb(b))].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); };
      const pairs = [...['--control', '--focus', '--primary', '--h5', '--c-ai', '--c-staff', '--c-wait', '--ch-whatsapp', '--ch-webchat', '--ch-voice', '--ch-sms'].map((f) => [f, '--surface', 3]), ['--mark-node', '--rail', 3], ['--ink-3', '--ground', 4.5], ['--ink-3', '--sunken', 4.5], ['--on-primary', '--primary-hover', 4.5]];
      return pairs.filter(([f, bg, min]) => ratio(f, bg) < min).map(([f, bg, min]) => `${f} on ${bg} ${ratio(f, bg).toFixed(2)} < ${min}`);
    });
    bad.push(...low.map((x) => `${k} | tokens | ${x}`));
    for (const r of PAGES) {
      p.errs.length = 0; await go(p, r);
      if (r === '/inbox') { await p.locator('.q').first().click().catch(() => {}); await settle(p); }
      const v = await p.evaluate(async () => (await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] })).violations.map((x) => `${x.id} x${x.nodes.length}: ${x.nodes[0].html.slice(0, 90)} ${x.nodes[0].any[0]?.message?.slice(0, 110) ?? ''}`));
      views++; bad.push(...v.map((x) => `${k} | ${r} | ${x}`), ...p.errs.map((x) => `${k} | ${r} | ${x}`));
      await p.screenshot({ path: `${dir}/${slug(r)}-${k}.jpg`, type: 'jpeg', quality: 70 });
    }
    await p.context().close();
  })();
}
await b.close();
console.log('views', views, 'problems', bad.length); for (const x of bad.slice(0, 50)) console.log(x);
if (bad.length) console.log(`FAIL themes: ${bad.length} accessibility problems`);
