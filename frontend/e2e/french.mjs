// Lists English text that has no French, on every page.
import { launch, open, go, ROUTES } from './app.mjs';
const b = await launch(), p = await open(b, { lang: 'fr' });
for (const r of ROUTES) await go(p, r);
console.log(JSON.stringify(await p.evaluate(() => [...window.__missing])));
console.log('errors', p.errs.length, p.errs.slice(0, 8));
await b.close();
