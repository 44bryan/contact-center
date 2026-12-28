/* MICEI Connect — Concept A prototype helpers (icons, sidebar, chart, small interactions). Vanilla JS, no build. */
const P = {
  home:'<path d="M3 11l9-8 9 8"/><path d="M5 9.5V20h14V9.5"/><path d="M10 20v-6h4v6"/>',
  inbox:'<path d="M21 15a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  phone:'<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.8 2z"/>',
  ticket:'<path d="M3 9a2 2 0 0 0 0 6v3h18v-3a2 2 0 0 1 0-6V6H3z"/><path d="M13 6v12" stroke-dasharray="2 2"/>',
  users:'<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20v-1a5.5 5.5 0 0 1 5.5-5.5h2a5.5 5.5 0 0 1 5.5 5.5v1"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8"/><path d="M18 13.8a5.5 5.5 0 0 1 3.5 5.2v1"/>',
  cal:'<rect x="3" y="4.5" width="18" height="16.5" rx="2"/><path d="M16 2.5v4M8 2.5v4M3 10h18"/>',
  chart:'<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/>',
  bot:'<rect x="4" y="8" width="16" height="12" rx="2"/><path d="M12 8V4"/><circle cx="12" cy="3.5" r="1"/><path d="M9 14h.01M15 14h.01"/>',
  book:'<path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H20v17H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M4 21.5V4.5"/>',
  gear:'<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
  shield:'<path d="M12 3l8 3v6c0 4.5-3.2 8-8 9-4.8-1-8-4.5-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
  search:'<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
  bell:'<path d="M6 8a6 6 0 0 1 12 0c0 7 3 8.5 3 8.5H3S6 15 6 8z"/><path d="M10 21h4"/>',
  send:'<path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4z"/>',
  clip:'<path d="M21 12l-8.6 8.6a5 5 0 0 1-7-7L14 5a3.3 3.3 0 0 1 4.7 4.7l-8.6 8.6a1.7 1.7 0 0 1-2.4-2.4L15 8"/>',
  left:'<path d="M15 18l-6-6 6-6"/>', right:'<path d="M9 18l6-6-6-6"/>', down:'<path d="M6 9l6 6 6-6"/>',
  arrl:'<path d="M19 12H5M12 19l-7-7 7-7"/>',
  filter:'<path d="M3 5h18l-7 8v6l-4 2v-8z"/>',
  more:'<circle cx="12" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="12" cy="19" r="1"/>',
  panel:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/>',
  sidebar:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  check:'<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  checks:'<path d="M2 12.5L6.5 17 15 8"/><path d="M12 15.5l1.5 1.5L22 8"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  lock:'<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  file:'<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h6"/>',
  tpl:'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/>',
  zap:'<path d="M13 2L3 14h8l-1 8 10-12h-8z"/>',
  x:'<path d="M18 6L6 18M6 6l12 12"/>',
  mail:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
  globe:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
  arrup:'<path d="M7 17L17 7M8 7h9v9"/>',
  swap:'<path d="M7 4L3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7"/>',
  mic:'<rect x="9" y="3" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
  tag:'<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1"/>',
  edit:'<path d="M4 20h4L19 9l-4-4L4 16z"/>',
  ext:'<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
  dl:'<path d="M12 3v12M7 10l5 5 5-5M4 20h16"/>',
  info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/>',
  menu:'<path d="M4 7h16M4 12h16M4 17h16"/>',
  stethoscope:'<path d="M6 3v6a4 4 0 0 0 8 0V3"/><path d="M10 13v2a5 5 0 0 0 10 0v-1"/><circle cx="20" cy="12" r="2"/>'
};
function ic(n){return '<svg class="i" viewBox="0 0 24 24" aria-hidden="true">'+(P[n]||'')+'</svg>'}
function hydrate(root=document){root.querySelectorAll('i[data-i]').forEach(e=>{const t=document.createElement('template');t.innerHTML=ic(e.dataset.i);const s=t.content.firstChild;if(e.className)s.setAttribute('class','i '+e.className);if(e.dataset.s)s.style.cssText='width:'+e.dataset.s+'px;height:'+e.dataset.s+'px';e.replaceWith(s)})}

/* Sidebar (desktop) */
const NAV=[
 ['Workspace',[['home','Overview','dashboard'],['inbox','Inbox','inbox',7],['phone','Calls','calls'],['ticket','Tickets','tickets',3]]],
 ['Patients',[['users','Contacts','contacts'],['cal','Appointments','appts'],['mail','Outreach','outreach']]],
 ['Automation',[['bot','AI agents','agents'],['book','Knowledge base','kb']]],
 ['Insight',[['chart','Reports','reports'],['shield','Quality','quality']]],
 ['Administration',[['gear','Settings','settings']]]
];
const HREF={dashboard:'desktop-dashboard.html',inbox:'desktop-inbox.html',contacts:'desktop-contacts.html',settings:'desktop-settings.html'};
function buildSide(el){
  const act=el.dataset.active;
  let h='<div class="brand"><img src="micei-logo.png" alt="MICEI — Magrabi ICO Cameroon Eye Institute"><span class="prod">Connect</span></div><nav class="nav" aria-label="Main">';
  NAV.forEach(([g,items])=>{h+='<h6>'+g+'</h6>';items.forEach(([i,l,k,c])=>{h+='<a href="'+(HREF[k]||'#')+'"'+(k===act?' aria-current="page"':'')+' title="'+l+'">'+ic(i)+'<span class="lbl">'+l+'</span>'+(c?'<span class="cnt'+(k==='tickets'?' quiet':'')+'">'+c+'</span>':'')+'</a>'});});
  h+='</nav><div class="side-foot"><span class="avatar">AN</span><div class="who"><b>Aline Ngo</b><span>Supervisor</span></div><button class="btn ghost icon" id="collapse" aria-label="Collapse sidebar" title="Collapse sidebar">'+ic('sidebar')+'</button></div>';
  el.innerHTML=h;
  el.querySelector('#collapse').onclick=()=>el.closest('.app').classList.toggle('rail');
}
document.querySelectorAll('aside.side[data-active]').forEach(buildSide);
document.querySelectorAll('[data-sheet]').forEach(b=>b.addEventListener('click',()=>document.body.classList.toggle('sheet-open')));
document.querySelectorAll('.sheet-bg').forEach(b=>b.addEventListener('click',()=>document.body.classList.remove('sheet-open')));
document.querySelectorAll('.seg,.chips,.modes').forEach(g=>g.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;g.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));}));
document.querySelectorAll('[role=tablist]').forEach(g=>g.addEventListener('click',e=>{const b=e.target.closest('[role=tab]');if(!b)return;g.querySelectorAll('[role=tab]').forEach(x=>x.setAttribute('aria-selected',x===b));}));

/* Area/line chart -> inline SVG. series: [{name,color,data,fill}] */
function areaChart(el,{labels,series,h=240,ymax,yticks=4,fmtX}){
  const w=el.clientWidth||600,m={l:36,r:8,t:12,b:26},iw=w-m.l-m.r,ih=h-m.t-m.b;
  const max=ymax||Math.ceil(Math.max(...series.flatMap(s=>s.data))/yticks/10)*yticks*10;
  const x=i=>m.l+iw*i/(labels.length-1),y=v=>m.t+ih-ih*v/max;
  let s='<svg class="chart" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" role="img" aria-label="'+(el.dataset.label||'Chart')+'">';
  for(let k=0;k<=yticks;k++){const v=max*k/yticks,yy=y(v);s+='<line x1="'+m.l+'" x2="'+(w-m.r)+'" y1="'+yy+'" y2="'+yy+'" stroke="'+(k?'#E6EAED':'#C4CDD3')+'"/><text x="'+(m.l-8)+'" y="'+(yy+4)+'" text-anchor="end">'+v+'</text>'}
  const step=w<500?3:1;
  labels.forEach((l,i)=>{if(step===1?true:i%step===0)s+='<text x="'+x(i)+'" y="'+(h-8)+'" text-anchor="'+(i===0?'start':i===labels.length-1?'end':'middle')+'">'+l+'</text>'});
  series.forEach(se=>{
    const pts=se.data.map((v,i)=>[x(i),y(v)]);
    const d=pts.map((p,i)=>(i?'L':'M')+p[0].toFixed(1)+' '+p[1].toFixed(1)).join(' ');
    if(se.fill)s+='<path d="'+d+' L'+x(labels.length-1)+' '+(m.t+ih)+' L'+m.l+' '+(m.t+ih)+'Z" fill="'+se.color+'" fill-opacity=".10"/>';
    s+='<path d="'+d+'" fill="none" stroke="'+se.color+'" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"'+(se.dash?' stroke-dasharray="'+se.dash+'"':'')+'/>';
    const L=pts[pts.length-1];s+='<circle cx="'+L[0]+'" cy="'+L[1]+'" r="3.5" fill="#fff" stroke="'+se.color+'" stroke-width="2"/>';
  });
  el.innerHTML=s+'</svg>';
}
document.fonts&&document.fonts.ready.then(()=>{});
hydrate();
window.__ready=true;
