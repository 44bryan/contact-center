const {chromium}=require("playwright")
async function run(){
 const b=await chromium.launch({channel:"chrome",args:["--disable-gpu"]})
 try{
 for(const port of [5174,5173]){
 const p=await b.newPage({viewport:{width:1440,height:900}})
 await p.addInitScript(()=>{
 window.lcp=0
 new PerformanceObserver(list=>window.lcp=list.getEntries().at(-1).startTime).observe({type:'largest-contentful-paint',buffered:true})
 })
 await p.goto('http://127.0.0.1:'+port)
 await p.waitForSelector('input[type=email]')
 await p.waitForTimeout(1200)
 console.log(port,await p.evaluate(()=>[window.lcp,performance.getEntriesByType('resource').reduce((n,e)=>n+e.transferSize,0)]))
 await p.addScriptTag({path:require.resolve('axe-core/axe.min.js')})
 for(const width of [1440,390]){
 await p.setViewportSize({width,height:900})
 console.log(width,await p.evaluate(async()=>{const a=await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}});return [a.passes.length,a.violations.map(v=>[v.id,v.nodes[0].target.join(',')])]}))
 await p.screenshot({path:(port===5174?'before':'stable')+'/login'+width+'.png'})
 }
 await p.close()
 }
 }finally{await b.close()}
}
run()
