/* MICEI website chat widget — dependency-free, embeddable on any page.
   <script src="https://YOUR-PLATFORM/widget.js" data-api="https://YOUR-PLATFORM" data-lang="fr" defer></script> */
(function () {
  "use strict";
  var script = document.currentScript;
  var API = ((script && script.getAttribute("data-api")) || window.location.origin).replace(/\/$/, "") + "/api/v1/public/webchat";
  var lang = (script && script.getAttribute("data-lang")) === "en" ? "en" : ((script && script.getAttribute("data-lang")) === "fr" ? "fr" : ((navigator.language || "en").slice(0, 2) === "fr" ? "fr" : "en"));
  var T = {
    en: { open: "Chat with us", title: "MICEI assistant", notice: "You will chat with an AI assistant; our staff can join the conversation. Messages are stored so we can help you. Please do not share medical details here — for an emergency, come to the hospital or call emergency services.", start: "I agree — start chat", placeholder: "Type your message…", send: "Send", waiting: "Thank you. A member of our team will reply here.", error: "The chat is unavailable right now. Please try again later.", you: "You", agent: "Staff", bot: "Assistant", lang: "Français" },
    fr: { open: "Discuter avec nous", title: "Assistant MICEI", notice: "Vous allez échanger avec un assistant IA ; notre personnel peut rejoindre la conversation. Les messages sont conservés afin de vous aider. Merci de ne pas partager de détails médicaux ici — en cas d'urgence, rendez-vous à l'hôpital ou appelez les secours.", start: "J'accepte — démarrer", placeholder: "Écrivez votre message…", send: "Envoyer", waiting: "Merci. Un membre de notre équipe vous répondra ici.", error: "Le chat est indisponible pour le moment. Veuillez réessayer plus tard.", you: "Vous", agent: "Personnel", bot: "Assistant", lang: "English" }
  };
  var token = null, seen = {}, timer = null, busy = false;

  function el(tag, style, text) {
    var e = document.createElement(tag);
    if (style) e.style.cssText = style;
    if (text != null) e.textContent = text; // textContent only: nothing from the server is ever inserted as HTML
    return e;
  }
  function call(path, method, body) {
    return fetch(API + path, { method: method, headers: body ? { "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined })
      .then(function (r) { return r.json().then(function (d) { if (!r.ok) throw new Error((d && d.detail) || "error"); return d; }); });
  }

  var font = "font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;";
  var bubble = el("button", font + "position:fixed;right:20px;bottom:20px;z-index:2147483000;background:#173f70;color:#fff;border:0;border-radius:999px;padding:12px 18px;font-size:15px;font-weight:600;cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.25)");
  var panel = el("div", font + "position:fixed;right:20px;bottom:76px;z-index:2147483000;width:min(360px,calc(100vw - 24px));height:min(520px,calc(100vh - 100px));background:#fff;color:#0f172a;border-radius:12px;box-shadow:0 12px 40px rgba(0,0,0,.3);display:none;flex-direction:column;overflow:hidden;font-size:14px");
  panel.setAttribute("role", "dialog");
  bubble.type = "button";
  bubble.setAttribute("aria-expanded", "false");
  var header = el("div", "background:#173f70;color:#fff;padding:12px 14px;display:flex;justify-content:space-between;align-items:center;font-weight:600");
  var title = el("span");
  var langBtn = el("button", "background:transparent;color:#cbd5e1;border:1px solid #64748b;border-radius:6px;padding:2px 8px;font-size:12px;cursor:pointer");
  langBtn.type = "button";
  langBtn.style.minHeight = "36px";
  header.appendChild(title); header.appendChild(langBtn);
  var body = el("div", "flex:1;overflow-y:auto;padding:12px;background:#f8fafc;display:flex;flex-direction:column;gap:8px");
  body.setAttribute("aria-live", "polite");
  var form = el("form", "display:none;gap:6px;padding:10px;border-top:1px solid #e2e8f0;background:#fff");
  var input = el("input", "flex:1;border:1px solid #cbd5e1;border-radius:8px;padding:9px 10px;font-size:14px;min-width:0");
  input.maxLength = 1000;
  var send = el("button", "background:#0c7d71;color:#fff;border:0;border-radius:8px;padding:0 14px;font-weight:600;cursor:pointer");
  send.type = "submit";
  form.appendChild(input); form.appendChild(send);
  var consent = el("div", "padding:14px;display:flex;flex-direction:column;gap:12px");
  consent.style.overflowY = "auto";
  var notice = el("p", "margin:0;line-height:1.45;color:#334155");
  var startBtn = el("button", "background:#173f70;color:#fff;border:0;border-radius:8px;padding:10px;font-weight:600;cursor:pointer");
  startBtn.type = "button";
  var error = el("div", "padding:0 12px;color:#991b1b;line-height:1.6");
  error.setAttribute("role", "alert");
  consent.appendChild(notice); consent.appendChild(startBtn);
  panel.appendChild(header); panel.appendChild(consent); panel.appendChild(body); panel.appendChild(error); panel.appendChild(form);
  body.style.display = "none";

  function labels() {
    var t = T[lang];
    bubble.textContent = t.open; title.textContent = t.title; langBtn.textContent = t.lang; notice.textContent = t.notice;
    startBtn.textContent = t.start; input.placeholder = t.placeholder; input.setAttribute("aria-label", t.placeholder); send.textContent = t.send;
    panel.lang = bubble.lang = lang; panel.setAttribute("aria-label", t.title);
  }
  function add(who, text, id) {
    if (id) { if (seen[id]) return; seen[id] = true; }
    var mine = who === "you";
    var wrap = el("div", "display:flex;flex-direction:column;align-items:" + (mine ? "flex-end" : "flex-start"));
    wrap.appendChild(el("span", "font-size:11px;color:#475569;margin:0 4px 2px", mine ? T[lang].you : who === "agent" ? T[lang].agent : T[lang].bot));
    wrap.appendChild(el("div", "max-width:85%;white-space:pre-wrap;word-break:break-word;padding:8px 10px;border-radius:10px;line-height:1.4;" + (mine ? "background:#173f70;color:#fff" : who === "agent" ? "background:#d5f2ed" : "background:#fff;border:1px solid #e2e8f0"), text));
    body.appendChild(wrap);
    body.scrollTop = body.scrollHeight;
  }
  function poll() {
    if (!token || busy || document.hidden || panel.style.display === "none") return;
    call("/messages", "POST", { token: token }).then(function (d) {
      (d.items || []).forEach(function (m) { add(m.from, m.body, m.id); });
    }).catch(function () { error.textContent = T[lang].error; });
  }
  startBtn.onclick = function () {
    startBtn.disabled = true;
    call("/session", "POST", { consent: true, language: lang }).then(function (d) {
      token = d.token; error.textContent = "";
      consent.style.display = "none"; body.style.display = "flex"; form.style.display = "flex";
      input.focus();
      timer = setInterval(poll, 4000);
    }).catch(function () { startBtn.disabled = false; error.textContent = T[lang].error; });
  };
  form.onsubmit = function (e) {
    e.preventDefault();
    var text = input.value.trim();
    if (!text || !token || busy) return;
    input.readOnly = true; busy = true; send.disabled = true;
    call("/message", "POST", { token: token, text: text }).then(function (d) {
      busy = false; send.disabled = false;
      input.readOnly = false; error.textContent = "";
      if (d.handled_by === "system" && d.reply) { error.textContent = d.reply; return; }
      input.value = ""; poll();
      if (!d.reply && !d.silent) add("bot", T[lang].waiting);
    }).catch(function () { busy = false; send.disabled = false; input.readOnly = false; error.textContent = T[lang].error; });
  };
  langBtn.onclick = function () { lang = lang === "en" ? "fr" : "en"; labels(); };
  bubble.onclick = function () {
    var open = panel.style.display === "none";
    panel.style.display = open ? "flex" : "none";
    bubble.setAttribute("aria-expanded", String(open));
    if (open) { (token ? input : startBtn).focus(); poll(); }
    else bubble.focus();
  };
  panel.onkeydown = function (event) {
    if (event.key === "Escape") bubble.click();
  };
  labels();
  function mount() { document.body.appendChild(panel); document.body.appendChild(bubble); }
  if (document.body) mount(); else document.addEventListener("DOMContentLoaded", mount);
  window.addEventListener("beforeunload", function () { if (timer) clearInterval(timer); });
})();
