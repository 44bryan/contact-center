// Real application: every route x size x theme x language. Errors, overflow, clipped text, small targets, axe, untranslated text.
import { launch, open, go, ROUTES, slug, settle } from './app.mjs';
import fs from 'fs';
const axeSrc = fs.readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const only = process.argv[2] && process.argv[2] !== 'all' ? process.argv[2].split(',') : ROUTES, dir = 'e2e/shots';
const b = await launch(), out = []; fs.mkdirSync(dir, { recursive: true }); const miss = new Set();
const combos = [[1440, 900, 0, 'en'], [1920, 1080, 1, 'fr'], [1024, 768, 0, 'fr'], [768, 1024, 1, 'en'], [375, 812, 0, 'fr'], [375, 812, 1, 'en']];
const axeOn = process.argv[3] !== 'noaxe';
await Promise.all(combos.map(async ([w, h, dark, lang]) => {
  const p = await open(b, { w, h, dark, lang }); if (axeOn) await p.evaluate(axeSrc);
  for (const r of only) {
    p.errs.length = 0; await go(p, r);
    const o = await p.evaluate(async (axeOn) => {
      const vw = innerWidth, over = [], small = [], de = document.documentElement, main = document.querySelector('main');
      const scrollable = e => { for (let x = e.parentElement; x; x = x.parentElement) { const s = getComputedStyle(x); if (/auto|scroll|hidden/.test(s.overflowX) && x !== main && x.scrollWidth > x.clientWidth) return true; if (s.position === 'fixed' || s.clipPath !== 'none') return true; } return false; };
      const nm = e => `${e.tagName}.${String(e.className?.baseVal ?? e.className).slice(0, 30)} "${(e.textContent || '').trim().slice(0, 30)}"`;
      for (const e of document.querySelectorAll('#root *')) {
        const q = e.getBoundingClientRect(); if (!q.width || !q.height || e.closest('.sr,.skip,.tip,.recharts-wrapper')) continue;
        if (q.right > vw + 1 && !scrollable(e)) over.push(nm(e));
        if (!e.closest('thead,svg') && e.children.length === 0 && e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX === 'visible' && getComputedStyle(e).display !== 'inline') over.push('CLIP ' + nm(e));
        if (vw < 500 && e.matches('button,a[href],input:not([type=hidden]),select') && !e.closest('label') && (q.height < 24 || q.width < 24)) small.push(nm(e) + ` ${Math.round(q.width)}x${Math.round(q.height)}`);
      }
      const ax = axeOn ? await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'], resultTypes: ['violations'] }) : { violations: [] };
      return { h1: document.querySelectorAll('h1').length, wide: Math.max(de.scrollWidth - vw, main.scrollWidth - main.clientWidth), over: [...new Set(over)].slice(0, 5), small: [...new Set(small)].slice(0, 5), axe: ax.violations.map(v => `${v.id} x${v.nodes.length}: ${v.nodes[0].html.slice(0, 120)} ${v.id === 'color-contrast' ? v.nodes[0].any[0]?.message?.slice(0, 130) : ''}`) };
    }, axeOn);
    out.push({ r, k: `${w}-${dark ? 'dark' : 'light'}-${lang}`, ...o, errs: [...p.errs] });
    await p.screenshot({ path: `${dir}/${slug(r)}-${w}-${dark ? 'dark' : 'light'}-${lang}.png` });
  }
  if (lang === 'fr') for (const x of await p.evaluate(() => [...(window.__missing ?? [])])) miss.add(x);
}));
await b.close();
const bad = o => o.wide > 1 || o.over.length || o.small.length || o.axe.length || o.errs.length || o.h1 !== 1, f = out.filter(bad);
console.log('views', out.length, 'with problems', f.length); const agg = {};
for (const x of f) for (const [t, L] of [['over', x.over], ['small', x.small], ['axe', x.axe], ['err', x.errs], ['wide', x.wide > 1 ? [`${x.wide}px`] : []], ['h1', x.h1 !== 1 ? [String(x.h1)] : []]]) for (const s of L) (agg[`${t} | ${x.r} | ${s}`] ||= []).push(x.k);
for (const [k, v] of Object.entries(agg).slice(0, 60)) console.log(k, '->', v.length > 3 ? v.length + ' views' : v.join(' '));
console.log('untranslated', miss.size); fs.writeFileSync(dir + '/untranslated.txt', [...miss].join('\n'));
