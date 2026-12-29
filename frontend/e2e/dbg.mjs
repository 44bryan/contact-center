import { launch, open, go } from './app.mjs';
const b = await launch(); const p = await open(b, { w: 1440, h: 1000 }); await go(p, '/ai/providers'); await p.waitForTimeout(1500);
await p.getByRole('button', { name: 'Connect Groq' }).click(); await p.waitForTimeout(1500);
await p.screenshot({ path: 'e2e/pages/groq.png' }); console.log('DBG', JSON.stringify(p.errs.slice(0, 3)));
await b.close();
