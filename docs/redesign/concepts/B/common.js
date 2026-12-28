/* Shared prototype helpers: icon sprite, hydration of <i data-i>, <i data-ch>, rail + tab bar. Load at end of <body>. */
(function () {
  const P = {
    home: '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    inbox: '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    msg: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    wa: '<path d="M3 21l1.7-4.9A9 9 0 1 1 8 19.4z"/><path d="M9 9.5c0 3 2.5 5.5 5.5 5.5l1-1.5-2-1-1 .8a4 4 0 0 1-1.8-1.8l.8-1-1-2z"/>',
    phone: '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9"/><path d="M16 3.1a4 4 0 0 1 0 7.8"/>',
    calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    ticket: '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M9 12h6M9 16h4"/>',
    book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    chart: '<path d="M3 3v18h18"/><path d="M7 15v3M12 9v9M17 5v13"/>',
    settings: '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    filter: '<path d="M3 5h18l-7 8.5V20l-4-2v-4.5z"/>',
    paperclip: '<path d="m21.4 11.1-9.2 9.2a6 6 0 0 1-8.5-8.5l9.2-9.2a4 4 0 0 1 5.7 5.7l-9.2 9.2a2 2 0 0 1-2.8-2.8l8.5-8.5"/>',
    send: '<path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/>',
    sparkles: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 3v4M17 5h4M5 17v4M3 19h4"/>',
    lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    check2: '<path d="M18 6 7 17l-5-5"/><path d="m22 10-7.5 7.5L13 16"/>',
    alert: '<circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/>',
    clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    more: '<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>',
    cl: '<path d="m15 18-6-6 6-6"/>', cr: '<path d="m9 18 6-6-6-6"/>', cd: '<path d="m6 9 6 6 6-6"/>', cu: '<path d="m18 15-6-6-6 6"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    tag: '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8z"/><circle cx="7" cy="7" r="1.2"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1"/>',
    transfer: '<path d="M17 3l4 4-4 4"/><path d="M3 7h18"/><path d="M7 21l-4-4 4-4"/><path d="M21 17H3"/>',
    checkc: '<circle cx="12" cy="12" r="10"/><path d="m8 12 3 3 5-6"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20z"/>',
    mail: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
    sms: '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',
    bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.9 1.9 0 0 0 3.4 0"/>',
    zap: '<path d="M13 2 3 14h9l-1 8 10-12h-9z"/>',
    image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    reply: '<path d="M9 17 4 12l5-5"/><path d="M20 18v-2a4 4 0 0 0-4-4H4"/>',
    template: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/>',
    mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M19 10a7 7 0 0 1-14 0M12 17v5"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    flag: '<path d="M4 22V4M4 4h13l-2 4 2 4H4"/>',
    help: '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
    menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
    grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    pin: '<path d="M12 22s7-6.2 7-12a7 7 0 0 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',
    pause: '<path d="M8 5v14M16 5v14"/>',
    route: '<circle cx="6" cy="19" r="3"/><path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/><circle cx="18" cy="5" r="3"/>'
  };
  const sprite = '<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;width:0;height:0" aria-hidden="true">' +
    Object.entries(P).map(([k, v]) => `<symbol id="i-${k}" viewBox="0 0 24 24">${v}</symbol>`).join('') + '</svg>';
  document.body.insertAdjacentHTML('afterbegin', sprite);

  const svg = (n, cls) => `<svg class="i ${cls || ''}" aria-hidden="true" focusable="false"><use href="#i-${n}"/></svg>`;
  const CH = {
    wa: ['wa', 'WhatsApp'], web: ['globe', 'Web chat'], voice: ['phone', 'Voice'], sms: ['sms', 'SMS'], mail: ['mail', 'Email']
  };
  window.MC = { svg, CH, P };

  function hydrate(root) {
    root.querySelectorAll('i[data-i]').forEach(el => {
      el.outerHTML = svg(el.dataset.i, el.className);
    });
    root.querySelectorAll('i[data-ch]').forEach(el => {
      const [ic, label] = CH[el.dataset.ch];
      el.outerHTML = `<span class="ch ${el.dataset.ch} ${el.className}" role="img" aria-label="${label}">${svg(ic)}</span>`;
    });
  }
  window.MC.hydrate = hydrate;

  // desktop rail
  const rail = document.querySelector('nav.rail[data-active]');
  if (rail) {
    const a = rail.dataset.active;
    const items = [
      ['dash', 'home', 'My workspace', 'desktop-dashboard.html'],
      ['inbox', 'inbox', 'Inbox', 'desktop-inbox.html', 9],
      ['calls', 'phone', 'Calls', '#'],
      ['contacts', 'users', 'Contacts', 'desktop-contacts.html'],
      ['appts', 'calendar', 'Appointments', '#'],
      ['tickets', 'ticket', 'Tickets', '#'],
      ['kb', 'book', 'Knowledge base', '#'],
      ['reports', 'chart', 'Reports', '#']
    ];
    rail.setAttribute('aria-label', 'Main');
    rail.innerHTML = `<a class="mark" href="desktop-dashboard.html" data-tip="MICEI Connect" aria-label="MICEI Connect home" style="position:relative"></a>` +
      items.map(([k, ic, t, h, n]) => `<a class="rail-btn" href="${h}" data-tip="${t}" aria-label="${t}${n ? ', ' + n + ' unread' : ''}"${k === a ? ' aria-current="page"' : ''}>${svg(ic)}${n ? `<span class="dot" aria-hidden="true"></span>` : ''}</a>`).join('') +
      `<span class="sp"></span>` +
      `<a class="rail-btn" href="desktop-settings.html" data-tip="Settings" aria-label="Settings"${a === 'settings' ? ' aria-current="page"' : ''}>${svg('settings')}</a>` +
      `<a class="rail-btn" href="#" data-tip="Aline M. - Available" aria-label="Account: Aline M., available"><span class="av me c2">AM</span></a>`;
  }
  // mobile tab bar
  const tb = document.querySelector('nav.tabbar[data-active]');
  if (tb) {
    const a = tb.dataset.active;
    const items = [
      ['home', 'home', 'Home', 'mobile-dashboard.html'],
      ['inbox', 'inbox', 'Inbox', 'mobile-conversations.html', 9],
      ['calls', 'phone', 'Calls', '#'],
      ['contacts', 'users', 'Contacts', '#'],
      ['more', 'grid', 'More', '#']
    ];
    tb.setAttribute('aria-label', 'Main');
    tb.innerHTML = items.map(([k, ic, t, h, n]) => `<a href="${h}"${k === a ? ' aria-current="page"' : ''}>${svg(ic)}<span>${t}</span>${n ? `<span class="dot" aria-label="${n} unread">${n}</span>` : ''}</a>`).join('');
  }
  hydrate(document);
})();
