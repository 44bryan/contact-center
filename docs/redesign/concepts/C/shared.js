/* MICEI Connect concept C — icons, top bar, palette, bottom nav, chart helpers (vanilla) */
(function(){
const P={
search:'<circle cx="11" cy="11" r="7.5"/><path d="m21 21-4.3-4.3"/>',
inbox:'<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
home:'<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
users:'<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
down:'<path d="m6 9 6 6 6-6"/>',left:'<path d="m15 18-6-6 6-6"/>',right:'<path d="m9 18 6-6-6-6"/>',
send:'<path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/>',
clip:'<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
phone:'<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/>',
more:'<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>',
x:'<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
check:'<path d="M20 6 9 17l-5-5"/>',
checks:'<path d="M18 6 7 17l-5-5"/><path d="m22 10-7.5 7.5L13 16"/>',
spark:'<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3z"/>',
clock:'<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
bell:'<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
sliders:'<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
panel:'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M15 3v18"/>',
filter:'<path d="M22 3H2l8 9.46V19l4 2v-8.54z"/>',
plus:'<path d="M5 12h14M12 5v14"/>',
lock:'<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
arrowl:'<path d="m12 19-7-7 7-7M19 12H5"/>',
chart:'<path d="M12 20V10M18 20V4M6 20v-4"/>',
msg:'<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
cal:'<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
zap:'<path d="M13 2 3 14h9l-1 8 10-12h-9z"/>',
dl:'<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
up:'<path d="M7 17 17 7M7 7h10v10"/>',
tmpl:'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/>',
bolt:'<path d="m13 2-9 12h7l-1 8 9-12h-7z"/>',
mail:'<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
globe:'<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20"/>',
shield:'<path d="M20 13c0 5-3.5 7.5-8 9-4.5-1.5-8-4-8-9V5l8-3 8 3z"/>',
book:'<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"/><path d="M4 19.5V21h16"/>',
bot:'<rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/><path d="M12 7v4M8 16h.01M16 16h.01"/>',
grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
tick:'<path d="m3 8 3 3 7-7"/>',
user:'<circle cx="12" cy="8" r="4"/><path d="M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1"/>',
arr_up:'<path d="m3 9 4-5 4 5"/>',
};
window.ic=(n,s)=>'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"'+(s?' style="width:'+s+'px;height:'+s+'px"':'')+'>'+(P[n]||'')+'</svg>';
const fill=r=>(r||document).querySelectorAll('i[data-ic]').forEach(e=>{e.innerHTML=ic(e.dataset.ic,e.dataset.s)});

const MENUS=[
 ['Workspace',[['inbox','Inbox','desktop-inbox.html','46'],['phone','Calls','#',''],['msg','Tickets','#','12'],['bell','Notifications','#','']]],
 ['Engagement',[['users','Contacts','desktop-contacts.html',''],['cal','Appointments','#',''],['smile','Patient feedback','#',''],['mail','Campaigns','#','']]],
 ['Automation',[['bot','AI assistant','#',''],['book','Knowledge base','#',''],['zap','Workflows','#','']]],
 ['Insights',[['chart','Overview','desktop-dashboard.html',''],['clock','SLA & targets','#',''],['users','Team performance','#',''],['dl','Reports','#','']]],
 ['Admin',[['sliders','Settings','desktop-settings.html',''],['users','Users & roles','#',''],['shield','Audit log','#',''],['globe','Integrations','#','']]]
];
P.smile='<circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01"/>';

window.buildTop=function(active,page){
  const t=document.createElement('header');t.className='topbar';
  t.innerHTML='<a class="brand" href="#"><img src="micei-logo.png" alt="MICEI"><span class="sep"></span><b>Connect</b></a><nav class="menus" aria-label="Main">'+
  MENUS.map(([n,items])=>'<div class="menu'+(n===active?' active':'')+'"><button aria-expanded="false" aria-haspopup="true">'+n+'<i data-ic="down" data-s="14"></i></button><div class="drop" role="menu">'+
   items.map(([i,l,h,c])=>'<a role="menuitem" href="'+h+'"'+(l===page?' class="cur"':'')+'><i data-ic="'+i+'"></i>'+l+(c?'<small>'+c+'</small>':'')+'</a>').join('')+'</div></div>').join('')+
  '</nav><div class="tb-right"><button class="cmd" id="cmdbtn" aria-label="Search or jump to"><i data-ic="search"></i><span>Search or jump to…</span><kbd>Ctrl K</kbd></button>'+
  '<button class="ib" aria-label="Notifications"><i data-ic="bell" data-s="18"></i><span class="dot"></span></button>'+
  '<div class="lang" role="group" aria-label="Language"><button aria-pressed="true">EN</button><button aria-pressed="false">FR</button></div>'+
  '<span class="avatar" title="Test Supervisor">TS</span></div>';
  document.body.prepend(t);
  t.querySelectorAll('.menu>button').forEach(b=>b.addEventListener('click',e=>{e.stopPropagation();const m=b.parentNode,o=m.classList.contains('open');closeMenus();if(!o){m.classList.add('open');b.setAttribute('aria-expanded','true')}}));
  document.addEventListener('click',closeMenus);
  function closeMenus(){document.querySelectorAll('.menu.open').forEach(m=>{m.classList.remove('open');m.firstChild.setAttribute('aria-expanded','false')})}
  buildPalette();fill();
};
function buildPalette(){
  const s=document.createElement('div');s.className='pal-scrim';s.innerHTML='<div class="pal" role="dialog" aria-label="Command palette"><input placeholder="Search conversations, contacts, pages…" aria-label="Search"><ul></ul></div>';
  document.body.appendChild(s);
  const items=[['Jump to','Overview','Insights'],['Jump to','Inbox','Workspace'],['Jump to','Contacts','Engagement'],['Jump to','Settings','Admin'],['Action','New conversation','N'],['Action','Create ticket','T'],['Contact','Test Patient 0142','+237 6XX XX XX 42'],['Contact','Test Patient 0187','+237 6XX XX XX 87']];
  const ul=s.querySelector('ul'),inp=s.querySelector('input');
  function render(q){ul.innerHTML='';let g='',n=0;items.filter(i=>(i[1]+i[0]).toLowerCase().includes(q.toLowerCase())).forEach(i=>{if(i[0]!==g){g=i[0];ul.insertAdjacentHTML('beforeend','<li class="grp">'+g+'</li>')}ul.insertAdjacentHTML('beforeend','<li role="option"'+(n++===0?' aria-selected="true"':'')+'>'+i[1]+'<small>'+i[2]+'</small></li>')})}
  render('');inp.addEventListener('input',()=>render(inp.value));
  const open=()=>{s.classList.add('on');inp.value='';render('');inp.focus()},close=()=>s.classList.remove('on');
  document.getElementById('cmdbtn').addEventListener('click',open);s.addEventListener('click',e=>{if(e.target===s)close()});
  document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();open()}if(e.key==='Escape')close()});
}
window.buildBottom=function(active){
  const n=document.createElement('nav');n.className='bn';n.setAttribute('aria-label','Main');
  const it=[['home','Overview','mobile-dashboard.html'],['inbox','Inbox','mobile-conversations.html','46'],['users','Contacts','#'],['cal','Agenda','#'],['more','More','#']];
  n.innerHTML=it.map(([i,l,h,b])=>'<a href="'+h+'"'+(l===active?' class="on" aria-current="page"':'')+'><i data-ic="'+i+'"></i>'+l+(b?'<span class="bd">'+b+'</span>':'')+'</a>').join('');
  document.body.appendChild(n);fill();
};
document.addEventListener('DOMContentLoaded',()=>fill());

/* ---------- charts ---------- */
window.rng=function(seed){let s=seed;return()=>{s=(s*1664525+1013904223)%4294967296;return s/4294967296}};
window.mkSeries=function(seed,n,wk,we,start){const r=rng(seed);const a=[];for(let i=0;i<n;i++){const d=(start+i)%7;const base=d>=5?we:wk;const dip=d===0?1.05:d===4?0.94:1;a.push(Math.round(base*dip*(1+0.07*Math.sin(i/2.3)+0.1*(r()-.5)+i*0.002)))}return a};
window.fmt=n=>n.toLocaleString('en-US');
window.spark=function(el,data,o){o=o||{};const w=o.w||96,h=o.h||28,mx=Math.max(...data),mn=Math.min(...data);const pts=data.map((v,i)=>[(i/(data.length-1))*(w-4)+2,h-3-((v-mn)/(mx-mn||1))*(h-8)]);
 const d=pts.map((p,i)=>(i?'L':'M')+p[0].toFixed(1)+' '+p[1].toFixed(1)).join('');const last=pts[pts.length-1];
 el.innerHTML='<svg width="'+(o.fluid?'100%':w)+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" preserveAspectRatio="none" aria-hidden="true"><path d="'+d+' L'+(w-2)+' '+h+' L2 '+h+'Z" fill="'+(o.fill||'#EBF6FA')+'"/><path d="'+d+'" fill="none" stroke="'+(o.stroke||'#1088B0')+'" stroke-width="1.5" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>'+(o.fluid?'':'')};
})();
