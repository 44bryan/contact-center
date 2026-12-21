const ts=require("typescript"),fs=require("fs");let strings=new Set()
for(const file of ["Admin","AI"]){
let s=fs.readFileSync("src/pages/"+file+".tsx","utf8"),t=ts.createSourceFile("x.tsx",s,99,true)
function visit(n){if(ts.isJsxText(n)||ts.isStringLiteral(n)||ts.isTemplateExpression(n)){
let a=n.text?.trim()??n.getText()
if(!/^(className|queryKey|type|variant|tone|key|method|size|value|htmlFor|pattern|name|autoComplete|inputMode|role|aria-live)$/.test(n.parent.name?.text)&&/[a-z]/i.test(a)&&!a.startsWith("/")&&(!/^[a-z._]+$/.test(a)||ts.isJsxText(n)))strings.add(a)}
ts.forEachChild(n,visit)}
visit(t)}
fs.writeFileSync("../qa/strings.json",JSON.stringify([...strings]));console.log([...strings].map((s,i)=>i+" "+s).join("\n"))
