// Screenshots of the module pages for design review (synthetic demo data). Output: e2e/pages/<name>.png
import { launch, open, go } from './app.mjs'; import fs from 'fs'; fs.mkdirSync('e2e/pages', { recursive: true });
const routes = (process.env.ROUTES ?? 'command,email,calls,tasks,contacts,appointments,feedback,referrals,outreach,campaigns,newsletters/email,newsletters/whatsapp,tickets').split(',');
const b = await launch(); const w = Number(process.env.W ?? 1440);
for (const r of routes) { const p = await open(b, { w, h: 900 }); await go(p, '/' + r); await p.waitForTimeout(1500); await p.screenshot({ path: `e2e/pages/${r.replace('/', '-')}-${w}.png` }); await p.context().close(); }
await b.close(); console.log('pages ok');
