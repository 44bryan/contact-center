// State, translation, components and charts shared by every page.
import { ICONS } from './icons.js';
import { FR } from './fr.js';

const saved = JSON.parse(localStorage.getItem('micei-proto') || '{}');
const qs = new URLSearchParams(location.search);
export const S = {
  theme: qs.get('theme') || saved.theme || 'light',
  lang: qs.get('lang') || saved.lang || 'en',
  role: qs.get('role') || saved.role || 'Super Administrator',
  view: qs.get('state') || 'normal',
  compact: saved.compact || false, closed: saved.closed || {},
  availability: 'available', review: false, signedIn: true,
};
export const save = () => { try { localStorage.setItem('micei-proto', JSON.stringify({ theme: S.theme, lang: S.lang, role: S.role, compact: S.compact, closed: S.closed })); } catch { /* storage blocked */ } };

// ---- translation. Untranslated strings are collected so a test can fail on them.
export const missing = new Set(); window.__missing = missing;
export const seen = new Set(); window.__seen = seen;
export const t = (s, v) => {
  if (s == null || s === '') return '';
  s = String(s); seen.add(s);
  let o = s.replace(/#\w+$/, ''); // "Open#verb" keeps two meanings of one English word apart
  if (S.lang === 'fr') { if (FR[s] == null) { if (/[a-z]{2}/.test(s)) missing.add(s); } else o = FR[s]; }
  return v ? o.replace(/\{(\w+)\}/g, (_, k) => v[k]) : o;
};
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const loc = () => S.lang === 'fr' ? 'fr-FR' : 'en-GB';
export const num = n => n.toLocaleString(loc());
export const xaf = n => n.toLocaleString('fr-FR').replace(/\u202f/g, '\u00a0') + '\u00a0FCFA';
export const dec = n => n.toLocaleString(loc(), { minimumFractionDigits: 1, maximumFractionDigits: 1 });
export const usd = (n, d = 2) => '$' + n.toFixed(d);
export const NOW = new Date('2026-12-21T14:10:00');
export const date = (d, o = { day: 'numeric', month: 'short', year: 'numeric' }) => new Date(d).toLocaleDateString(loc(), o);
export const time = d => new Date(d).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
export const when = d => `${date(d, { day: 'numeric', month: 'short' })}, ${time(d)}`;
export const day = (n, h = '09:00') => { const d = new Date(NOW); d.setDate(d.getDate() + n); const [a, b] = h.split(':'); d.setHours(+a, +b, 0, 0); return d; };

// ---- permissions, copied from backend/app/core/security.py
const VIEW = ['dashboard.view', 'conversations.view', 'contacts.view', 'knowledge.view', 'appointments.view', 'services.view', 'tickets.view', 'ai.view', 'costs.view', 'health.view', 'audit.view', 'campaigns.view', 'referrals.view', 'qa.view', 'reports.view'];
export const ROLES = {
  'Super Administrator': ['*'],
  'IT Administrator': [...VIEW, 'users.manage', 'settings.manage', 'ai.manage', 'ai.playground'],
  'AI Administrator': ['dashboard.view', 'ai.view', 'ai.manage', 'ai.playground', 'governance.manage', 'knowledge.view', 'conversations.view', 'costs.view', 'health.view'],
  'Contact Centre Manager': ['dashboard.view', 'conversations.view', 'conversations.reply', 'contacts.view', 'tickets.view', 'tickets.manage', 'appointments.view', 'appointments.manage', 'services.view', 'knowledge.view', 'ai.view', 'ai.playground', 'governance.manage', 'costs.view'],
  'Contact Centre Supervisor': ['dashboard.view', 'conversations.view', 'conversations.reply', 'contacts.view', 'tickets.view', 'tickets.manage', 'appointments.view', 'appointments.manage', 'services.view', 'knowledge.view'],
  'Contact Centre Agent': ['conversations.view', 'conversations.reply', 'contacts.view', 'tickets.view', 'tickets.manage', 'appointments.view', 'appointments.manage', 'services.view', 'knowledge.view'],
  'Knowledge Base Manager': ['knowledge.view', 'knowledge.manage', 'ai.playground', 'services.view'],
  'Knowledge Base Approver': ['knowledge.view', 'knowledge.approve', 'services.view', 'pricing.approve'],
  'Appointment Officer': ['appointments.view', 'appointments.manage', 'contacts.view', 'services.view'],
  'Department Manager': ['dashboard.view', 'appointments.view', 'tickets.view', 'tickets.manage', 'services.view', 'knowledge.view'],
  'Quality Assurance Officer': ['dashboard.view', 'conversations.view', 'tickets.view', 'ai.view', 'ai.playground', 'knowledge.view'],
  'Finance Manager': ['dashboard.view', 'costs.view', 'services.view', 'services.manage', 'pricing.approve'],
  'Auditor': VIEW, 'Read-only Executive': ['dashboard.view', 'costs.view'],
};
export const can = (...p) => { const g = ROLES[S.role] || []; return !p.length || g.includes('*') || p.some(x => g.includes(x)); };

// ---- page and action registry
export const PAGES = {}; export const ACT = {};
export const page = (path, def) => { PAGES[path] = def; };
export const on = o => Object.assign(ACT, o);
let drawer_ = () => {}; export const setDraw = f => { drawer_ = f; }; export const draw = () => drawer_();

// ---- components
export const icon = (n, s = 18, extra = '') => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${s < 18 ? 2 : 1.75}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${ICONS[n] || (console.error('icon', n), '')}</svg>`;
const at = o => Object.entries(o).map(([k, v]) => v === true ? k : v === false || v == null ? '' : `${k}="${esc(v)}"`).join(' ');
export const btn = (label, { act, arg, kind = '', ic, sm, type = 'button', dis, cls = '', raw, title } = {}) =>
  `<button type="${type}" class="btn ${kind} ${sm ? 'sm' : ''} ${cls}" ${at({ 'data-act': act, 'data-arg': arg, disabled: dis, title: title && t(title) })}>${ic ? icon(ic, 16) : ''}${raw ? esc(label) : t(label)}</button>`;
export const ib = (name, label, act, arg, extra = '') => `<button type="button" class="iconbtn" aria-label="${esc(t(label))}" title="${esc(t(label))}" ${at({ 'data-act': act, 'data-arg': arg })}>${icon(name, 20)}${extra}</button>`;
const ICO = { ai: 'bot', ok: 'check', warn: 'clock', bad: 'alert-triangle' };
export const badge = (label, tone = '', ic) => `<span class="badge ${tone}">${ic === null ? '' : ic || ICO[tone] ? icon(ic || ICO[tone], 12) : ''}${t(label)}</span>`;
const ST = {
  ok: 'resolved completed approved published active available verified ok sent delivered read attended confirmed opted_in healthy enabled configured booked reviewed claimed positive simulated-ok',
  warn: 'open in_progress awaiting_human pending pending_approval under_review review scheduled planned needs_template degraded busy received contacted submitted paused running mixed away synthetic simulated mock illustrative not_configured warning in_call',
  bad: 'failed escalated cancelled urgent high overdue lost no_show rejected down disputed negative disabled opted_out blocked',
};
const TONE = {}; for (const k in ST) ST[k].split(' ').forEach(s => TONE[s] = k);
export const words = s => { const w = String(s).replace(/_/g, ' '); return w[0].toUpperCase() + w.slice(1); };
export const status = s => badge(words(s), TONE[s] || '', TONE[s] === 'bad' && /cancel|lost|disabled|show|out/.test(s) ? 'circle-x' : undefined);
export const holder = c => c.closed ? badge('Resolved', '', 'check') : c.holder === 'ai' ? badge('AI assistant', 'ai') : c.holder === 'waiting' ? badge('Waiting', 'warn') : badge(c.mine ? 'With you' : 'Staff', 'ok', 'user');
export const CH = { whatsapp: ['WhatsApp', 'message-circle'], webchat: ['Web chat', 'message-square'], voice: ['Voice', 'phone'], sms: ['SMS', 'smartphone'], email: ['Email', 'mail'] };
export const initials = n => n.split(' ').filter(Boolean).slice(0, 1).concat(n.split(' ').slice(-1)).map(x => x[0]).join('');

export const stateBlock = (ic, title, text, b, color = 'var(--ink-3)') => `<div class="state"><span style="color:${color}">${icon(ic, 26)}</span><h3>${t(title)}</h3><p>${t(text)}</p>${b || ''}</div>`;
const skeleton = n => `<div class="stack g16" aria-hidden="true">${Array.from({ length: n }, (_, i) => `<span class="sk" style="width:${[92, 70, 84, 58, 76][i % 5]}%"></span>`).join('')}</div>`;
const waitText = () => `<span class="sr" role="status">${t('Loading')}</span>`;
/** Page-level data state. `empty` is [icon, title, text, button]. */
export const dataState = (empty, n = 6) => {
  if (S.view === 'loading') return waitText() + `<div style="padding:18px 20px">${skeleton(n)}</div>`;
  if (S.view === 'error') return stateBlock('alert-triangle', 'This did not load', 'Check the connection, then try again.', btn('Try again', { act: 'retry', ic: 'refresh-cw' }), 'var(--urgent-ink)');
  if (S.view === 'empty' && empty) return stateBlock(...empty);
  return null;
};
export const panel = ({ title, sub, acts = '', body, flush, cls = '', empty, n, id, live = true }) => {
  const st = live ? dataState(empty, n) : null;
  return `<section class="panel ${cls}" ${id ? `id="${id}"` : ''}>${title ? `<div class="phead"><div><h2>${t(title)}</h2>${sub ? `<p>${sub}</p>` : ''}</div>${acts && !(st && S.view !== 'empty') ? `<div class="row wrap">${acts}</div>` : ''}</div>` : ''}<div class="pbody ${flush || st ? 'flush' : ''}">${st ?? body}</div></section>`;
};
/** cols: [heading, class]. Classes: n number, main title cell, st status cell, ac actions cell. Rows: {cells, act, arg, on}. */
export const table = (cols, rows, { caption, cards = true } = {}) => `<div class="tw ${cards ? 'cards' : ''}" ${cards ? '' : 'tabindex="0" role="region" aria-label="' + esc(t(caption || 'Table')) + '"'}><table>${caption ? `<caption class="sr">${t(caption)}</caption>` : ''}<thead><tr>${cols.map(([h, c = '']) => `<th scope="col" class="${c === 'n' ? 'n' : ''}">${h ? t(h) : `<span class="sr">${t('Actions')}</span>`}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr class="${r.on ? 'on' : ''}" ${r.act ? `data-act="${r.act}" data-arg="${esc(r.arg)}"` : ''}>${r.cells.map((c, i) => `<td class="${cols[i][1] || ''}" data-l="${esc(t(cols[i][0]))}">${c ?? ''}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
export const linkBtn = (label, act, arg) => `<button type="button" class="link" data-act="${act}" data-arg="${esc(arg)}">${esc(label)}</button>`;

export const field = (label, control, { hint, cls = '' } = {}) => `<label class="field ${cls}"><span>${t(label)}</span>${control}${hint ? `<small>${t(hint)}</small>` : ''}</label>`;
export const input = (name, value = '', o = {}) => `<input class="in" ${at({ name, value, ...o, placeholder: o.placeholder && t(o.placeholder) })}>`;
export const area = (name, value = '', o = {}) => `<textarea class="in" ${at({ name, rows: 3, ...o, placeholder: o.placeholder && t(o.placeholder) })}>${esc(value)}</textarea>`;
/** opts: strings or [value,label]. raw labels are not translated. */
export const select = (name, value, opts, { change, label, raw, cls = '', ...o } = {}) => `<select class="in ${cls}" ${at({ name, 'data-change': change, 'aria-label': label && t(label), ...o })}>${opts.map(x => { const [v, l] = Array.isArray(x) ? x : [x, x]; return `<option value="${esc(v)}" ${String(v) === String(value) ? 'selected' : ''}>${raw ? esc(l) : t(words(l || ' '))}</option>`; }).join('')}</select>`;
export const toggle = (name, on_, label, hint, o = {}) => `<label class="switch"><input type="checkbox" role="switch" ${at({ name, checked: !!on_, ...o })}><span><b>${t(label)}</b>${hint ? `<small>${t(hint)}</small>` : ''}</span></label>`;
export const search = (name, value, label, inputAct) => `<div class="withicon grow">${icon('search', 16)}<input class="in" type="search" id="${name}" ${at({ name, value, placeholder: t(label), 'aria-label': t(label), 'data-input': inputAct })}></div>`;
export const note = (text, tone = '', ic) => `<div class="note ${tone}" ${tone === 'bad' ? 'role="alert"' : ''}>${icon(ic || (tone === 'ok' ? 'circle-check' : tone ? 'alert-triangle' : 'info'), 18)}<div class="grow">${text}</div></div>`;
export const tabs = (items, cur, act, label) => `<div class="tabs" role="tablist" aria-label="${esc(t(label || 'Views'))}">${items.map(([k, l, c]) => `<button type="button" class="tab" role="tab" aria-selected="${k === cur}" data-act="${act}" data-arg="${k}">${t(l)}${c != null ? `<b>${c}</b>` : ''}</button>`).join('')}</div>`;
export const head = (left, right) => `<div class="pagehead">${left ? `<div class="grow">${left}</div>` : ''}${right ? `<div class="row wrap end">${right}</div>` : ''}</div>`;
export const kv = (rows, cls = '') => `<dl class="kv ${cls}">${rows.map(([k, v]) => `<dt>${t(k)}</dt><dd>${v}</dd>`).join('')}</dl>`;
export const change = (p, goodUp = true) => p == null ? '' : `<span class="chg ${p === 0 ? '' : (p > 0) === goodUp ? 'good' : 'bad'}">${icon(p > 0 ? 'arrow-up-right' : p < 0 ? 'arrow-down-right' : 'minus', 14)}${Math.abs(p)}%<span class="sr">${t(p >= 0 ? 'up on the previous period' : 'down on the previous period')}</span></span>`;
export const strip = (items, sm) => `<section class="strip" aria-label="${esc(t('Key figures'))}">${items.map(k => `<div class="kpi ${sm ? 'sm' : ''}"><span>${t(k.l)}</span><div class="v"><b class="num">${S.view === 'loading' ? '<i class="sk" style="width:80px;height:24px;display:inline-block"></i>' : S.view === 'error' ? '<span aria-label="' + esc(t('Not available')) + '">–</span>' : S.view === 'empty' ? (k.zero ?? '0') : k.v}</b>${S.view === 'normal' ? (k.c || '') + (k.spark ? `<span class="spark" aria-hidden="true">${k.spark.map(x => `<i style="height:${Math.max(6, x)}%"></i>`).join('')}</span>` : '') : ''}</div>${k.s && S.view === 'normal' ? `<small>${k.s}</small>` : ''}</div>`).join('')}</section>`;
export const pager = (label) => `<div class="pager"><span role="status">${label}</span>${btn('Previous', { sm: 1, dis: true })}${btn('Next', { sm: 1, dis: true })}</div>`;
export const stars = n => `<span class="stars" role="img" aria-label="${esc(t('{n} out of 5', { n }))}">${[1, 2, 3, 4, 5].map(i => `<span class="${i <= n ? 'f' : ''}">${icon('star', 15)}</span>`).join('')}</span>`;

// ---- charts
const niceMax = m => { const p = 10 ** Math.floor(Math.log10(Math.max(m, 1))); return [1, 2, 4, 5, 8, 10].map(x => x * p).find(x => x >= m) || m; };
/** data: [{l, tip, v, parts:[{v,c,l}], part}] */
export const columns = (data, { h = 240, unit = 'conversations', x, label, old = 0 } = {}) => {
  const tot = d => d.parts ? d.parts.reduce((a, p) => a + p.v, 0) : d.v, max = niceMax(Math.max(...data.map(tot)));
  return `<figure role="group" aria-label="${esc(label)}"><div class="cols" style="--ch:${h}px">${[0, .25, .5, .75, 1].map(g => `<div class="gl" style="bottom:${g * 100}%"><span>${num(max * g)}</span></div>`).join('')}${data.map((d, i) => `<div class="cb ${d.part ? 'part' : ''} ${i < data.length * .15 ? 'l' : i > data.length * .85 ? 'r' : ''} ${i < old ? 'old' : ''}" tabindex="0" role="img" aria-label="${esc(d.tip || d.l)}: ${num(tot(d))} ${esc(t(unit))}">${d.parts ? d.parts.map(p => `<i style="height:${p.v / max * 100}%;background:${p.c}"></i>`).join('') : `<i style="height:${d.v / max * 100}%"></i>`}<span class="tip">${esc(d.tip || d.l)}<b>${num(tot(d))} ${t(unit)}</b>${d.parts ? d.parts.map(p => `${esc(p.l)}: ${num(p.v)}`).join('<br>') : ''}</span></div>`).join('')}</div><div class="xax" aria-hidden="true">${(x || data.map(d => d.l)).map(s => `<span>${esc(s)}</span>`).join('')}</div></figure>`;
};
export const bars = (rows, { fmt = num, max } = {}) => { const m = max || Math.max(...rows.map(r => r[1]), 1); return `<div class="hb">${rows.map(([l, v, c]) => `<span>${l}</span><span class="t"><i style="width:${v / m * 100}%${c ? `;background:${c}` : ''}"></i></span><b>${fmt(v)}</b>`).join('')}</div>`; };
export const legend = items => `<ul class="legend">${items.map(([l, c]) => `<li><span class="sw" style="background:${c}"></span>${l}</li>`).join('')}</ul>`;
export const donut = (parts, centre) => {
  const sum = parts.reduce((a, p) => a + p.v, 0), R = 58, C = 2 * Math.PI * R; let off = 0;
  const arcs = parts.map(p => { const f = p.v / sum, len = Math.max(f * C - 2, 2.5); const s = `<circle r="${R}" cx="70" cy="70" fill="none" stroke="${p.c}" stroke-width="20" stroke-dasharray="${len} ${C - len}" stroke-dashoffset="${-off}" transform="rotate(-90 70 70)"/>`; off += f * C; return s; }).join('');
  return `<div class="donut"><svg viewBox="0 0 140 140" role="img" aria-label="${esc(parts.map(p => `${p.l} ${p.v}`).join(', '))}">${arcs}<text x="70" y="70" text-anchor="middle" font-size="22" font-weight="600" fill="var(--ink)">${num(sum)}</text><text x="70" y="88" text-anchor="middle" font-size="12" fill="var(--ink-3)">${esc(t(centre))}</text></svg><ul>${parts.map(p => `<li><span class="sw" style="background:${p.c}"></span><span><span class="sec small">${p.l}</span><b class="b" style="display:block">${num(p.v)} (${p.v && p.v / sum < .005 ? '&lt; 1' : Math.round(p.v / sum * 100)}%)</b></span></li>`).join('')}</ul></div>`;
};
export const segbar = parts => `<div class="segbar" role="img" aria-label="${esc(parts.map(p => `${p[0]} ${p[1]}`).join(', '))}">${parts.map(p => `<i style="flex:${p[1]};background:${p[2]}"></i>`).join('')}</div>`;

// ---- dialogs and messages
const host = () => document.getElementById('dialogs');
export const closeDialog = () => { const d = host().querySelector('dialog'); if (d) { d.close(); d.remove(); } };
const open_ = (cls, html) => {
  closeDialog(); const back = document.activeElement, d = document.createElement('dialog'); d.className = cls; d.innerHTML = html; d.setAttribute('aria-labelledby', 'dlg-t'); host().append(d);
  d.addEventListener('close', () => { d.remove(); if (back?.isConnected) back.focus(); }); d.addEventListener('click', e => { if (e.target === d) d.close(); }); d.showModal(); return d;
};
const dh = title => `<div class="dh"><h2 id="dlg-t">${title}</h2>${ib('x', 'Close', 'closeDialog')}</div>`;
export const drawer = (title, body, { form, submit = 'Save', foot = '' } = {}) => open_('drawer', dh(title) + (form ? `<form data-form="${form}" novalidate><div class="db">${body}</div><div class="df">${foot}${btn('Cancel', { act: 'closeDialog' })}${btn(submit, { kind: 'primary', type: 'submit' })}</div></form>` : `<div class="db">${body}</div>${foot ? `<div class="df">${foot}</div>` : ''}`));
let onYes = null;
export const confirm = (title, text, yes, fn, danger) => { onYes = fn; return open_('', dh(t(title)) + `<div class="db"><p class="sec">${t(text)}</p></div><div class="df">${btn('Cancel', { act: 'closeDialog' })}${btn(yes, { act: 'confirmYes', kind: danger ? 'danger' : 'primary' })}</div>`); };
export const raw = open_;
export const toast = s => { const d = document.createElement('div'); d.className = 'toast'; d.innerHTML = icon('circle-check', 18) + `<span>${t(s)}</span>`; document.getElementById('toasts').append(d); setTimeout(() => d.remove(), 4000); };
on({
  closeDialog: () => { closeDialog(); return false; },
  confirmYes: () => { const f = onYes; closeDialog(); f?.(); },
  retry: () => { S.view = 'loading'; setTimeout(() => { S.view = 'normal'; draw(); }, 700); },
});
/** Marks invalid controls and focuses the first. Returns the values, or null. */
export const read = f => {
  let first; f.querySelectorAll('.err').forEach(e => e.remove());
  for (const el of f.elements) {
    if (!el.name || (el.type === 'radio' && el !== f.elements[el.name][0])) continue; const bad = !el.checkValidity() || (el.required && el.type !== 'radio' && !String(el.value).trim()); el.removeAttribute('aria-invalid'); el.removeAttribute('aria-describedby');
    if (bad) {
      el.setAttribute('aria-invalid', 'true'); const v = el.validity, id = 'e-' + el.name; const m = v.valueMissing || !el.value.trim() ? 'Enter a value.' : v.rangeUnderflow || v.rangeOverflow ? 'Enter a number in the allowed range.' : v.tooShort ? 'Enter more characters.' : 'Check the format.';
      (el.type === 'radio' ? el.closest('.score') : el).insertAdjacentHTML('afterend', `<small class="err" id="${id}">${icon('alert-triangle', 12)}${t(m)}</small>`); el.setAttribute('aria-describedby', id); first ||= el;
    }
  }
  if (first) { first.focus(); return null; }
  const o = Object.fromEntries(new FormData(f)); f.querySelectorAll('input[type=checkbox]').forEach(c => { if (c.name) o[c.name] = c.checked; }); return o;
};
export const split = (total, w) => { const s = w.reduce((a, b) => a + b, 0), r = w.map(x => Math.floor(total * x / s)); let left = total - r.reduce((a, b) => a + b, 0); w.map((x, i) => [total * x / s - r[i], i]).sort((a, b) => b[0] - a[0]).slice(0, left).forEach(([, i]) => r[i]++); return r; };
