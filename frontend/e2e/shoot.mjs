// Full-size screenshot of every page. Usage: node e2e/shoot.mjs <folder> [width] [height] [light|dark] [en|fr] [routes]
import { launch, open, go, ROUTES, slug } from './app.mjs';
import fs from 'fs';
const [dir, w = 1440, h = 900, mode = 'light', lang = 'en', only] = process.argv.slice(2);
fs.mkdirSync(dir, { recursive: true });
const b = await launch(), p = await open(b, { w: +w, h: +h, dark: mode === 'dark', lang });
for (const r of only ? only.split(',') : ROUTES) { await go(p, r); await p.screenshot({ path: `${dir}/${slug(r)}-${w}.jpg`, type: 'jpeg', quality: 72 }); }
console.log('errors', p.errs.length, p.errs.slice(0, 5));
await b.close();
