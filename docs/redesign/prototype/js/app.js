// Shell, routing and event handling.
import { S, save, t, esc, icon, ib, btn, can, PAGES, ACT, on, setDraw, stateBlock, ROLES, raw, closeDialog, confirm, toast, badge, select } from './core.js';
import { D } from './data.js';
import './pages/overview.js'; import './pages/inbox.js'; import './pages/work.js'; import './pages/patients.js';
import './pages/marketing.js'; import './pages/ai.js'; import './pages/analytics.js'; import './pages/admin.js';

// Same sections, paths, icons and permissions as frontend/src/App.tsx.
export const NAV = [
  ['Workspace', [['/', 'Overview', 'layout-dashboard', ['dashboard.view']], ['/inbox', 'Inbox', 'inbox', ['conversations.view']], ['/calls', 'Calls', 'phone', ['conversations.view']], ['/tickets', 'Tickets', 'ticket', ['tickets.view']], ['/notifications', 'Notifications', 'bell', ['conversations.view']]]],
  ['Patient Engagement', [['/contacts', 'Contacts', 'users', ['contacts.view']], ['/appointments', 'Appointments', 'calendar-days', ['appointments.view']], ['/feedback', 'Feedback', 'star', ['dashboard.view', 'tickets.view']], ['/referrals', 'Referrals', 'arrow-right-left', ['appointments.view']], ['/outreach', 'Outreach', 'globe', ['appointments.view']]]],
  ['Marketing', [['/campaigns', 'Campaigns', 'megaphone', ['settings.manage']], ['/newsletters/email', 'Newsletters', 'mail', ['settings.manage']], ['/newsletters/whatsapp', 'WhatsApp', 'send', ['settings.manage']], ['/webchat', 'Web Chat', 'message-circle', ['settings.manage']]]],
  ['AI & Automation', [['/ai/agents', 'AI Agents', 'bot', ['ai.view']], ['/knowledge', 'Knowledge Base', 'book-open', ['knowledge.view']], ['/automation', 'Automation', 'workflow', ['settings.manage']], ['/workflows', 'Workflows', 'git-branch', ['settings.manage']], ['/ai/playground', 'Playground', 'flask-conical', ['ai.playground']], ['/ai/providers', 'Providers', 'cloud', ['ai.view']], ['/ai/governance', 'Governance', 'shield-check', ['governance.manage', 'ai.view']]]],
  ['Analytics', [['/reports', 'Reports', 'bar-chart-3', ['dashboard.view']], ['/costs', 'Costs', 'wallet', ['costs.view']], ['/sentiment', 'Sentiment', 'heart-pulse', ['dashboard.view']], ['/workforce', 'Workforce', 'briefcase', ['users.manage']], ['/qa', 'QA', 'award', ['dashboard.view']], ['/bi-assistant', 'BI Assistant', 'sparkles', ['dashboard.view']]]],
  ['Administration', [['/services', 'Services & Pricing', 'stethoscope', ['services.view']], ['/sla', 'SLA Policies', 'timer', ['settings.manage']], ['/users', 'Users & Roles', 'user-cog', ['users.manage']], ['/integrations', 'Integrations', 'link-2', ['settings.manage']], ['/audit', 'Audit Logs', 'scroll-text', ['audit.view']], ['/health', 'System Health', 'activity', ['health.view']], ['/backups', 'Backups', 'database-backup', ['settings.manage']], ['/settings', 'Settings', 'settings', ['settings.manage']], ['/account', 'My Account', 'circle-user', []]]],
];
window.__routes = NAV.flatMap(([, i]) => i.map(x => x[0]));
const flat = NAV.flatMap(([s, i]) => i.map(([p, l, ic, perms]) => ({ s, p, l, ic, perms })));
const path = () => (location.hash.slice(1) || '/').split('?')[0];
const cur = () => flat.find(x => x.p === path());
const counts = () => ({ '/inbox': D.convs.filter(c => c.holder === 'waiting' && !c.closed).length, '/notifications': D.notifications.filter(n => !n.read).length });
const mark = `<span class="mark">${icon('eye', 22)}</span>`;

const link = ([p, l, ic], c) => `<li><a class="navlink" href="#${p}" ${path() === p ? 'aria-current="page"' : ''} title="${esc(t(l))}">${icon(ic, 18)}<span>${t(l)}</span>${c[p] ? `<span class="count">${c[p]}<span class="sr"> ${t(p === '/inbox' ? 'waiting' : 'unread')}</span></span>` : ''}</a></li>`;
const rail = () => {
  const c = counts(), active = cur()?.s;
  return `<div class="rail"><div class="brand">${mark}<span><b>MICEI</b><small>${t('Contact Centre')}</small></span></div><nav aria-label="${esc(t('Main'))}">${NAV.map(([s, items], i) => {
    const ok = items.filter(x => can(...x[3])); if (!ok.length) return '';
    const shut = (S.closed[s] ?? i > 1) && s !== active;
    return `<div class="navgroup"><button type="button" class="navhead" aria-expanded="${!shut}" data-act="navGroup" data-arg="${esc(s)}">${t(s)}${icon('chevron-down', 14)}</button><ul ${shut ? 'style="display:none"' : ''}>${ok.map(x => link(x, c)).join('')}</ul></div>`;
  }).join('')}</nav></div>`;
};
const AV = { available: 'Available', busy: 'Busy', away: 'Away', offline: 'Offline' };
const bar = c => `<header class="bar"><span class="only-m">${ib('menu', 'Open menu', 'openNav')}</span><span class="hide-m">${ib('panel-left', 'Collapse menu', 'compact')}</span>
  <span class="crumb">${c ? t(c.s) + ' /' : ''}</span><h1 class="trunc">${c ? t(c.l) : t('Page not found')}</h1><span class="hide-m">${badge('Demo data')}</span>
  <span class="row end"><span class="conn hide-m"><span class="row g4 small sec">${icon(S.view === 'offline' ? 'wifi-off' : 'check', 14)}${t(S.view === 'offline' ? 'Offline' : 'Connected')}</span></span>
  <button type="button" class="searchbtn hide-m" data-act="openSearch">${icon('search', 16)}<span class="trunc">${t('Search patients or pages')}</span></button><span class="only-m">${ib('search', 'Search patients or pages', 'openSearch')}</span>
  ${can('conversations.reply') ? `<span class="hide-m">${select('availability', S.availability, Object.entries(AV), { change: 'availability', label: 'Your availability', cls: 'sel' })}</span>` : ''}
  <span class="lang hide-m" role="group" aria-label="${esc(t('Language'))}">${['en', 'fr'].map(l => `<button type="button" aria-pressed="${S.lang === l}" data-act="lang" data-arg="${l}" lang="${l}" aria-label="${l === 'en' ? 'EN, English' : 'FR, Français'}">${l.toUpperCase()}</button>`).join('')}</span>
  <span class="hide-m">${ib(S.theme === 'dark' ? 'sun' : 'moon', S.theme === 'dark' ? 'Use light theme' : 'Use dark theme', 'theme')}</span>
  ${can('conversations.view') ? ib('bell', 'Notifications', 'go', '/notifications', counts()['/notifications'] ? '<i></i>' : '') : ''}
  <span class="pop hide-m"><button type="button" class="row" data-act="userMenu" aria-expanded="${!!S.menu}"><span class="avatar" aria-hidden="true">DA</span><span class="username b trunc">Demo Agent One</span><span class="sr">${t('Your account')}</span></button>${S.menu ? `<div class="popbox down"><button type="button" data-act="go" data-arg="/account">${t('My Account')}</button><button type="button" data-act="signOut">${t('Sign out')}</button></div>` : ''}</span></span></header>`;
const tabbar = () => { const p = path(), c = counts(); return `<nav class="tabbar" aria-label="${esc(t('Quick links'))}">${['/', '/inbox', '/calls', '/tickets'].map(x => flat.find(f => f.p === x)).filter(f => can(...f.perms)).map(f => `<a href="#${f.p}" ${p === f.p ? 'aria-current="page"' : ''}>${icon(f.ic, 20)}${t(f.p === '/' ? 'Overview#tab' : f.l)}${f.p === '/inbox' && c['/inbox'] ? `<span class="sr"> ${c['/inbox']} ${t('waiting')}</span>` : ''}</a>`).join('')}<button type="button" data-act="openNav">${icon('menu', 20)}${t('More')}</button></nav>`; };

const review = () => S.review ? `<div class="review" role="region" aria-label="${esc(t('Prototype controls'))}"><label>${t('State')}${select('v', S.view, [['normal', 'Normal'], ['loading', 'Loading'], ['empty', 'Empty'], ['error', 'Error'], ['offline', 'Offline'], ['denied', 'No permission']], { change: 'setView' })}</label><label>${t('Role')}<select class="in" data-change="setRole">${Object.keys(ROLES).map(r => `<option value="${r}" ${r === S.role ? 'selected' : ''}>${t(r)}</option>`).join('')}</select></label><a class="btn sm" href="review.html">${t('All pages')}</a>${ib('x', 'Close', 'review')}</div>` : `<button type="button" class="reviewbtn" data-act="review">${t('Prototype controls')}</button>`;

const denied = () => `<div class="page"><section class="panel">${stateBlock('lock', 'You cannot open this page', 'Ask an administrator if you need access.', btn('Go to My Account', { act: 'go', arg: '/account' }))}</section></div>`;
const content = () => {
  const c = cur(), p = c && PAGES[c.p];
  if (!c || !p) return `<div class="page"><section class="panel">${stateBlock('search', 'Page not found', 'Check the address, or choose a page from the menu.', btn('Go to Overview', { act: 'go', arg: '/' }))}</section></div>`;
  if (S.view === 'denied' || !can(...c.perms)) return denied();
  return `<div class="page ${p.full ? 'full' : ''}">${p.render()}</div>`;
};

let last = null, dirty = false;
const paint = () => {
  document.documentElement.dataset.theme = S.theme; document.documentElement.lang = S.lang;
  if (new URLSearchParams(location.search).has('embed')) document.body.classList.add('embed');
  const root = document.getElementById('root'), p = path();
  if (p === '/login' || !S.signedIn) { root.innerHTML = PAGES['/login'].render() + review(); document.title = `${t('Sign in')} · MICEI`; last = '/login'; return; }
  // Keep focus, caret and scroll positions across a redraw of the same page.
  const a = document.activeElement, inside = a && root.contains(a);
  const key = !inside ? null : a.id ? '#' + CSS.escape(a.id) : a.dataset.act ? `[data-act="${a.dataset.act}"][data-arg="${CSS.escape(a.dataset.arg || '')}"]` : a.dataset.change ? `[data-change="${a.dataset.change}"]` : a.name ? `[name="${a.name}"]` : null, caret = inside ? a.selectionStart : null;
  const pos = p === last ? [...root.querySelectorAll('[data-keep],.rail nav')].map(e => e.scrollTop) : null;
  root.innerHTML = `<a class="skip" href="#main" data-act="skip">${t('Skip to content')}</a><div class="app ${S.compact ? 'compact' : ''}">${rail()}<div class="col">${bar(cur())}${S.view === 'offline' ? `<div class="banner" role="alert" style="background:var(--urgent-soft);color:var(--urgent-ink)">${icon('wifi-off', 18)}${t('You are offline. Changes are not saved until the connection returns.')}</div>` : ''}${!D.ai.enabled ? `<div class="banner" role="status" style="background:var(--wait-soft);color:var(--wait-ink)">${icon('bot', 18)}${t('AI replies are off. Staff must answer every new conversation.')}</div>` : ''}<main class="content" id="main" tabindex="0" data-keep>${content()}</main>${tabbar()}</div></div>${review()}`;
  document.title = `${t(cur()?.l || 'Page not found')} · MICEI`;
  if (pos) [...root.querySelectorAll('[data-keep],.rail nav')].forEach((e, i) => { e.scrollTop = pos[i] || 0; });
  if (key) { const n = root.querySelector(key); if (n) { n.focus({ preventScroll: true }); try { if (caret != null) n.setSelectionRange(caret, caret); } catch { /* not a text control */ } } }
  // Set scrollTop directly: scrollIntoView would also scroll a page that frames this one.
  if (p !== last) { const n = root.querySelector('.rail nav'), c = n?.querySelector('[aria-current]'); if (c && c.getBoundingClientRect().bottom > n.getBoundingClientRect().bottom) n.scrollTop = c.offsetTop - n.clientHeight / 2; }
  root.querySelectorAll('[data-bottom]').forEach(e => { e.scrollTop = e.scrollHeight; });
  if (last !== null && p !== last) document.getElementById('main').focus({ preventScroll: true });
  last = p;
};
setDraw(paint);

on({
  go: p => { S.menu = false; closeDialog(); location.hash = '#' + p; },
  skip: () => { document.getElementById('main').focus(); return false; },
  navGroup: s => { const i = NAV.findIndex(n => n[0] === s); S.closed[s] = !(S.closed[s] ?? i > 1); save(); },
  compact: () => { S.compact = !S.compact; save(); }, theme: () => { S.theme = S.theme === 'dark' ? 'light' : 'dark'; save(); }, lang: l => { S.lang = l; save(); },
  userMenu: () => { S.menu = !S.menu; }, signOut: () => { S.menu = false; S.signedIn = false; location.hash = '#/login'; },
  availability: (_, el) => { S.availability = el.value; toast('Availability updated'); }, review: () => { S.review = !S.review; },
  setView: (_, el) => { S.view = el.value; }, setRole: (_, el) => { S.role = el.value; save(); },
  openNav: () => {
    const d = raw('navd', rail() + `<div style="position:absolute;top:8px;right:8px;display:flex;gap:4px">${btn(S.lang === 'en' ? 'FR' : 'EN', { raw: 1, sm: 1, act: 'navLang' })}${btn(S.theme === 'dark' ? 'Light' : 'Dark', { sm: 1, act: 'navTheme' })}</div>`);
    d.setAttribute('aria-label', t('Menu')); d.removeAttribute('aria-labelledby'); d.querySelectorAll('a').forEach(a => a.addEventListener('click', () => setTimeout(closeDialog))); return false;
  },
  navLang: () => { S.lang = S.lang === 'en' ? 'fr' : 'en'; save(); closeDialog(); }, navTheme: () => { ACT.theme(); closeDialog(); },
  openSearch: () => { const d = raw('cmd', `<h2 class="sr" id="dlg-t">${t('Search')}</h2><div class="withicon">${icon('search', 20)}<input class="in" type="search" aria-label="${esc(t('Search patients or pages'))}" placeholder="${esc(t('Search patients or pages'))}" data-input="searching"></div><ul></ul>`); const i = d.querySelector('input'); ACT.searching('', i); i.focus(); return false; },
  searching: (_, el) => {
    const q = el.value.toLowerCase(), pages = flat.filter(f => can(...f.perms) && t(f.l).toLowerCase().includes(q)).slice(0, q ? 6 : 5), ppl = q && can('contacts.view') ? D.contacts.filter(c => (c.name + c.phone).toLowerCase().includes(q)).slice(0, 5) : [];
    el.closest('dialog').querySelector('ul').innerHTML = pages.map(f => `<li><button type="button" data-act="go" data-arg="${f.p}">${icon(f.ic, 18)}<span>${t(f.l)}</span><span class="end mut small">${t(f.s)}</span></button></li>`).join('') + ppl.map(c => `<li><button type="button" data-act="openContact" data-arg="${c.id}">${icon('user', 18)}<span>${esc(c.name)}</span><span class="end mut small num">${c.phone}</span></button></li>`).join('') || `<li class="mut" style="padding:14px">${t('Nothing matches your search.')}</li>`; return false;
  },
});

const run = (name, arg, el, e) => { const f = ACT[name]; if (!f) { console.error('No action', name); return; } if (f(arg, el, e) !== false) paint(); };
document.addEventListener('click', e => {
  const el = e.target.closest('[data-act]'); if (S.menu && !e.target.closest('.pop')) { S.menu = false; if (!el) paint(); }
  if (!el || el.disabled) return; if (el.tagName === 'TR' && e.target.closest('button,a,input,select')) return; if (el.tagName === 'A') e.preventDefault(); run(el.dataset.act, el.dataset.arg, el, e);
});
document.addEventListener('submit', e => {
  const f = e.target.closest('[data-form]'); if (!f) return; e.preventDefault();
  if (S.view === 'offline') { toast('You are offline. Nothing was saved.'); return; }
  dirty = false; run(f.dataset.form, f.dataset.arg, f, e);
});
document.addEventListener('change', e => { const el = e.target.closest('[data-change]'); if (el) run(el.dataset.change, el.dataset.arg, el, e); });
document.addEventListener('input', e => { if (e.target.closest('[data-guard]')) dirty = true; const el = e.target.closest('[data-input]'); if (el) run(el.dataset.input, el.dataset.arg, el, e); });
document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); run('openSearch'); }
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') e.target.closest?.('form')?.requestSubmit();
  if (e.key === 'Escape' && S.menu) { S.menu = false; paint(); }
  const tab = e.target.closest?.('[role=tab]');
  if (tab && /^Arrow(Left|Right)$/.test(e.key)) { const all = [...tab.parentNode.children], n = all[(all.indexOf(tab) + (e.key === 'ArrowRight' ? 1 : -1) + all.length) % all.length]; n.focus(); n.click(); }
});
let back = false;
addEventListener('hashchange', e => {
  if (back) { back = false; return; }
  if (dirty) { const to = location.hash; back = true; location.hash = new URL(e.oldURL).hash || '#/'; confirm('Leave without saving?', 'The changes on this page will be lost.', 'Leave page', () => { dirty = false; location.hash = to; }, true); return; }
  closeDialog(); paint();
});
window.__set = o => { Object.assign(S, o); paint(); };
paint(); document.fonts?.ready.then(() => { document.body.dataset.ready = '1'; });
