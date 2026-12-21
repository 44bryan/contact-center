const {chromium}=require("playwright"),fs=require("fs")
const dir=process.argv[2]||"after",before=dir==="before"
const paths="/ /inbox /calls /contacts /tickets /ai/agents /ai/playground /ai/providers /ai/governance /knowledge /appointments /services /webchat /automation /reports /costs /users /audit /health /backups /settings /account".split(" ")
async function run(){
 const b=await chromium.launch({channel:process.env.BROWSER||"chrome",args:["--disable-gpu","--disable-background-networking"]})
 try{
 const p=await b.newPage({viewport:{width:1440,height:900}})
 const errors=[],results=[]
 p.on('pageerror',e=>errors.push([p.url(),e.message]))
 p.on('response',r=>{if(r.status()>=400)errors.push([r.url().split('?')[0],r.status()])})
 fs.mkdirSync(dir,{recursive:true})
 await p.routeWebSocket("**/*",ws=>{if(ws.url().includes("/ws"))ws.connectToServer();else ws.close()}); await p.goto("http://127.0.0.1:"+(before?5174:5173))
 await p.waitForSelector('input[type=email]',{timeout:15000})
 await p.screenshot({path:dir+"/login.png"})
 console.log(await p.evaluate(()=>[performance.now(),performance.getEntriesByType("resource").reduce((a,e)=>a+e.transferSize,0)]))
 await p.fill("input[type=email]","admin@micei.local")
 await p.fill("input[type=password]",process.env.QA_PASS||"ChangeMe-Demo-2026")
 await p.press("input[type=password]","Enter")
 await p.waitForSelector("input[type=email]",{state:"hidden"});await p.waitForSelector("main",{timeout:12000})
  await p.addScriptTag({path:require.resolve("axe-core/axe.min.js")})
 for(const path of paths){
 await p.evaluate(path=>{history.pushState({},'',path);dispatchEvent(new PopStateEvent('popstate'))},path)
 await p.waitForTimeout(550)
  const issues=await p.evaluate(async()=> (await axe.run({runOnly:["wcag2a","wcag2aa","wcag21aa","wcag22aa"]})).violations.map(v=>[v.id,v.nodes.length,v.nodes[0].target,v.nodes[0].failureSummary]))
 if(issues.length)fs.appendFileSync(dir+"/axe.txt",JSON.stringify([path,issues])+"\n")
 const name=path.slice(1).replace('/','-')||'dashboard'
 for(const width of before?[1440]:[1440,1920,1280,1024,768,390]){
 await p.setViewportSize({width,height:900})
 await p.waitForTimeout(width===1440?350:100)
 if([1440,390].includes(width))await p.screenshot({path:dir+'/'+name+width+'.png',animations:"disabled"})
 const data=await p.evaluate(()=>[location.pathname,document.documentElement.scrollWidth,document.querySelector('main')?.innerText.slice(0,40)])
 results.push({path,width,data})
 if(data[0]!==path||data[1]>width||!data[2])console.log(path,width,data)
 }
 fs.writeFileSync(dir+'/results.json',JSON.stringify({results,errors},null,2))
 }
 console.log(errors)
 }finally{await b.close()}
}
run()



