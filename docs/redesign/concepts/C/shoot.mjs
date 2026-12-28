import * as pw from 'file:///C:/Users/GROD/Pictures/micei-contact-centre%202/frontend/node_modules/playwright-core/index.mjs';
import path from 'node:path'; import {fileURLToPath,pathToFileURL} from 'node:url';
const dir=path.dirname(fileURLToPath(import.meta.url));
const only=process.argv.slice(2);
const S=[['desktop-dashboard',1440,900],['desktop-inbox',1440,900],['mobile-dashboard',390,844],['mobile-conversations',390,844],['mobile-chat',390,844],['desktop-contacts',1440,900],['desktop-settings',1440,900],['tokens',1440,900]];
const b=await pw.chromium.launch({channel:'chrome'});
for(const [n,w,h] of S){ if(only.length&&!only.includes(n))continue;
  const m=w<500; const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:m?2:1,isMobile:m,hasTouch:m});
  const p=await ctx.newPage(); const errs=[]; p.on('pageerror',e=>errs.push(e.message)); p.on('console',c=>c.type()==='error'&&errs.push(c.text()));
  await p.goto(pathToFileURL(path.join(dir,n+'.html')).href); await p.evaluate(()=>document.fonts.ready); await p.waitForTimeout(250);
  await p.screenshot({path:path.join(dir,'shots',n+'.png')});
  if(n!=='tokens') await p.screenshot({path:path.join(dir,'shots',n+'-full.png'),fullPage:true});
  const ov=await p.evaluate(()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}));
  console.log(n,JSON.stringify(ov),ov.sw>ov.cw?'OVERFLOW':'ok',errs.length?errs:'');
  await ctx.close();
}
await b.close();
