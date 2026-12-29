import { ImportDialog } from "../components/contactTools";
import { VipMemory } from "../components/vipMemory";
import { ChatActions, NewChat } from "../components/chatActions";
import { PollResult, ShareDialog, ShareKind, StarButton, StarredList } from "../components/shares";
import { keepPreviousData, useIsMutating, useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { Mic, PanelRightClose, PanelRightOpen, AlertTriangle, ShieldAlert, BookOpen, Bot, CalendarDays, ChevronDown, ChevronLeft, ChevronUp, FlaskConical, History, Inbox as InboxIcon, Lock, MessageCircle, MessageSquarePlus, Pin, Plus, Search, Star, Send, SlidersHorizontal, Smartphone, Ticket, User, Users, X } from "lucide-react";
import { Fragment, ReactNode, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Subscription } from "../components/outbound";
import { SavedSummary } from "../components/summary";
import { Handover, SuggestedReplies } from "../components/workspace";
import { deptName, patientName, SlaChip, useDepartments, useOpenConversation, useStaff } from "../components/records";
import { AttachMenu, EmojiButton, useVoice, VoiceBar } from "../components/composer";
import { MediaView } from "../components/media";
import { TemplateSender, WindowBadge } from "../components/whatsappTemplates";
import { Duplicates, PatientForm, ProfileExtras } from "./Patients";
import { TaskDrawer, TaskList } from "./Tasks";
import { ask, Sect, Badge, Button, channelLabel, CHANNELS, CheckBox, cx, ErrorNote, failed, Field, FormDrawer, Holder, IconButton, Input, Kpis, KV, LinkButton, LoadError, Note, Pager, Panel, SearchBox, Select, Skeleton, State, Status, Tabs, Textarea, toast, useDebounced, FilterSheet } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, hospitalNow, isToday, local, newKey, time, utc, when, words } from "../lib/format";

const DM: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" };
const LANG: Record<string, string> = { en: "English", fr: "French" };
const CONSENT: Record<string, [string, "" | "ok" | "bad"]> = { opted_in: ["Given", "ok"], opted_out: ["Refused", "bad"], unknown: ["Not asked yet", ""] };
export const Consent = ({ value }: { value: string }) => { const [l, tone] = CONSENT[value] ?? [words(value), ""]; return <Badge tone={tone}>{l}</Badge>; };
const initialsOf = (n: string) => (n.match(/\p{L}+/gu) ?? []).slice(0, 2).map((w) => w[0].toUpperCase()).join("");
const toneOf = (s: string) => { let h = 0; for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) >>> 0; return h % 6; };
/** A patient's initials in a tinted circle, with the channel in a small badge. Without a name it shows a person. */
function Avatar({ name, channel, size = 40 }: { name: string; channel?: string; size?: number }) {
  const { t } = useApp(); const ini = initialsOf(name), C = channel ? CHANNELS[channel]?.icon : null;
  return (
    <span className={`av tone${toneOf(name)}`} style={{ width: size, height: size, fontSize: Math.round(size * 0.36) }} aria-hidden="true">
      {ini || <User size={Math.round(size * 0.46)} />}
      {C && <i className="avch" title={t(channelLabel(channel!))}><C size={Math.max(9, Math.round(size * 0.26))} /></i>}
    </span>
  );
}
const short = (iso: string) => { const d = utc(iso); return isToday(d) ? time(d) : date(d, DM); };
// Unsent text stays when the user opens another conversation, another page, or reloads. It lives in this tab only (session storage)
// and is gone when the tab closes or the person signs out.
const DRAFTS = "micei.drafts";
const drafts = {
  get: (k: string): string | undefined => { try { return JSON.parse(sessionStorage.getItem(DRAFTS) || "{}")[k]; } catch { return undefined; } },
  set: (k: string, v: string) => { try { const all = JSON.parse(sessionStorage.getItem(DRAFTS) || "{}"); all[k] = v; sessionStorage.setItem(DRAFTS, JSON.stringify(all)); } catch { /* storage full or blocked: the draft stays on screen only */ } },
  delete: (k: string) => { try { const all = JSON.parse(sessionStorage.getItem(DRAFTS) || "{}"); delete all[k]; sessionStorage.setItem(DRAFTS, JSON.stringify(all)); } catch { /* nothing to do */ } },
};
/** Fills the placeholders a saved reply may contain. */
const fillReply = (s: string, patient: string, agent: string) => s.replace(/\{\{\s*first_name\s*\}\}/g, patient.split(/\s+/)[0] || "").replace(/\{\{\s*name\s*\}\}/g, patient).replace(/\{\{\s*agent\s*\}\}/g, agent).replace(/\{\{\s*hospital\s*\}\}/g, "Magrabi ICO Cameroon Eye Institute");

/* ---------- Simulator (demo and test modes) ---------- */
/** Text messages the demo adapter "sent", such as one-time codes, so that demo flows can be completed. */
export function DemoOutbox() {
  const { user, can, t } = useApp();
  const on = user?.app_mode === "demo" && can("conversations.reply", "ai.playground");
  const q = useQuery({ queryKey: ["outbox"], queryFn: () => api("/simulator/outbox"), refetchInterval: 4000, enabled: on });
  if (!on) return null;
  return (
    <Panel title="Demo SMS outbox" sub="Text messages the demo would have sent. None left this computer." flush q={q} n={2} empty={!q.data?.items?.length && { icon: Smartphone, title: "No messages", text: "Simulated text messages appear here." }}>
      <ul className="divide">{q.data?.items.slice(0, 5).map((m: any, i: number) => <li key={i} style={{ padding: "10px 20px" }}><span className="row small"><b className="b num">{m.recipient}</b><span className="mut end num">{when(utc(m.created_at))}</span></span><p className="small sec">{m.body}</p></li>)}</ul>
    </Panel>
  );
}
function Simulator({ onClose, onDone }: { onClose: () => void; onDone: (id?: string) => void }) {
  const qc = useQueryClient();
  const send = useMutation({
    mutationFn: (v: any) => api("/simulator/inbound", { body: { phone: v.phone.replace(/\s/g, ""), text: v.text, name: "Simulated patient", channel: v.channel } }),
    onSuccess: (r) => { qc.invalidateQueries({ queryKey: ["conversations"] }); qc.invalidateQueries({ queryKey: ["conversation"] }); onDone(r.conversation_id); },
  });
  return (
    <FormDrawer title="Simulate a patient message" submit="Send as patient" onClose={onClose} busy={send.isPending} error={send.error} onSubmit={(v) => send.mutate(v)}>
      <Note>This tool is for testing. It is not available in production.</Note>
      <Field label="Channel"><Select name="channel" opts={["whatsapp", "webchat", "sms"].map((k): [string, string] => [k, CHANNELS[k].label])} /></Field>
      <Field label="Phone number"><Input name="phone" type="tel" required pattern="\+?[\d ]{8,20}" defaultValue="+237000000900" /></Field>
      <Field label="Message"><Textarea name="text" required maxLength={2000} placeholder="What the patient writes" autoFocus /></Field>
      <DemoOutbox />
    </FormDrawer>
  );
}

/* ---------- Conversation ---------- */
function SavedReplies({ french, onPick }: { french: boolean; onPick: (text: string) => void }) {
  const { t } = useApp(); const box = useRef<HTMLSpanElement>(null);
  const [open, setOpen] = useState(false); const [find, setFind] = useState("");
  const q = useQuery({ queryKey: ["saved-replies"], queryFn: () => api("/saved-replies?limit=100"), enabled: open });
  useEffect(() => {
    if (!open) return;
    const away = (e: MouseEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", away); return () => document.removeEventListener("mousedown", away);
  }, [open]);
  const text = (r: any): string => (french && r.body_fr ? r.body_fr : r.body_en || r.body_fr);
  const all: any[] = q.data?.items ?? [], list = all.filter((r) => `${r.title} ${r.category} ${r.body_en} ${r.body_fr}`.toLowerCase().includes(find.trim().toLowerCase()));
  return (
    <span className="pop" ref={box} onKeyDown={(e) => { if (e.key === "Escape") setOpen(false); }}>
      <Button kind="quiet" icon={BookOpen} aria-expanded={open} onClick={() => setOpen(!open)}>Saved replies</Button>
      {open && <div className="popbox" role="group" aria-label={t("Saved replies")}>
        {all.length > 6 && <div style={{ padding: 8 }}><SearchBox label="Search saved replies" value={find} onChange={setFind} /></div>}
        {q.isLoading ? <Skeleton n={3} /> : q.error ? <LoadError q={q} /> : !list.length ? <p className="small sec" style={{ padding: 14 }}>{t(all.length ? "Nothing matches your search." : "There are no saved replies yet.")}</p>
          : list.map((r) => <button key={r.id} type="button" onClick={() => { onPick(text(r)); setOpen(false); setFind(""); api(`/saved-replies/${r.id}/use`, { method: "POST" }).catch(() => undefined); }}><b className="b">{r.title}</b>{r.category && <span className="cap mut"> {r.category}</span>}<span className="small sec trunc" style={{ display: "block" }}>{text(r)}</span></button>)}
      </div>}
    </span>
  );
}

function Rate({ id }: { id: string }) {
  const { t, can } = useApp(); const [done, setDone] = useState("");
  if (!can("conversations.reply")) return null;
  const rate = (verdict: string) => api(`/messages/${id}/feedback`, { body: { verdict } }).then(() => { setDone(verdict); toast("Rating saved"); }, failed);
  return <div className="row wrap g4 rate" role="group" aria-label={t("Rate this AI reply")}>{([["good", "Helpful"], ["wrong", "Wrong"], ["unsafe", "Unsafe"]] as const).map(([v, l]) => <button key={v} type="button" className="chip" aria-pressed={done === v} style={done === v ? { borderColor: "var(--brand)", fontWeight: 600 } : undefined} onClick={() => rate(v)}>{t(l)}</button>)}</div>;
}

function Message({ m, name, staff, resend, retry, first = true, last = true }: { m: any; name: string; staff: (id?: string) => string; resend?: () => void; retry?: () => void; first?: boolean; last?: boolean }) {
  const { t, can } = useApp();
  if (m.sender_type === "system") return <p className="event sysev"><ShieldAlert size={13} aria-hidden="true" />{m.body} <span className="num">· {time(utc(m.created_at))}</span></p>;
  const kind = m.direction === "note" ? "note-m" : m.direction === "in" ? "" : m.sender_type === "ai" ? "ai" : "staff";
  const facts = [m.meta?.intent && t("Subject: {x}", { x: t(words(m.meta.intent)) }), m.meta?.sources?.length && t("Source: {x}", { x: m.meta.sources.map((s: any) => s.title).join(", ") }), m.meta?.provider === "mock" && t("Example AI model"), ...(m.meta?.flags ?? []).map((f: string) => t(words(f)))].filter(Boolean);
  return (
    <article className={cx("msg", m.direction !== "in" && "out", kind, !first && "g-next", !last && "g-more")}>
      {first && <header>
        {kind === "ai" ? <><Bot size={13} aria-hidden="true" /><b>{t("AI assistant")}</b></> : kind === "staff" ? <><User size={13} aria-hidden="true" /><b>{m.sender_user_id ? staff(m.sender_user_id) : t("Automatic message")}</b></> : kind === "note-m" ? <><Lock size={13} aria-hidden="true" /><b>{t("Internal note")}{m.sender_user_id && `, ${staff(m.sender_user_id)}`}</b></> : <b>{name}</b>}
      </header>}
      {(!m.media?.length || m.body !== m.meta?.media_label) && <div className="bub">{m.body}</div>}
      {!!m.media?.length && <MediaView items={m.media} edit={can("conversations.reply")} />}
      {(last || m.delivery_status === "simulated") && m.delivery_status !== "failed" && <p className="meta num">{time(utc(m.created_at))}{m.direction === "out" && `, ${m.delivery_status === "simulated" ? t("simulated, not delivered") : t(words(m.delivery_status)).toLowerCase()}`}</p>}
      {m.meta?.share?.kind === "poll" && <PollResult share={m.meta.share} />}
      {m.direction !== "note" && can("conversations.view") && <div className="row g4"><StarButton m={m} /></div>}
      {kind === "ai" && <Rate id={m.id} />}
      {m.direction === "out" && m.delivery_status === "failed" ? <footer style={{ color: "var(--urgent-ink)", fontWeight: 600 }}><AlertTriangle size={14} aria-hidden="true" />{t("Not sent.")}{m.meta?.delivery_error && <span className="small"> {m.meta.delivery_error.slice(0, 160)}</span>}{m.meta?.kind === "template" ? (retry && m.meta.retryable && !m.meta.retried_by && <LinkButton onClick={retry}>{t("Send again")}</LinkButton>) : resend && <LinkButton onClick={resend}>{t("Send again")}</LinkButton>}</footer> : !!facts.length && <footer>{facts.join(" · ")}</footer>}
    </article>
  );
}

const SEND: Record<string, string> = { whatsapp: "Send on WhatsApp", webchat: "Send on web chat", sms: "Send by SMS" };
function Thread({ id, back, details, wide }: { id: string; back: () => void; details: () => void; wide: { hidden: boolean; toggle: () => void } }) {
  const { user, can, t, live } = useApp(); const qc = useQueryClient(); const staff = useStaff();
  const q = useQuery({ queryKey: ["conversation", id], queryFn: ({ signal }) => api(`/conversations/${id}`, { signal }), refetchInterval: live ? 30000 : 8000 });
  const [headOpen, setHeadOpen] = useState(() => localStorage.getItem("micei_thread_head") === "1"); const flipHead = () => setHeadOpen((v) => { localStorage.setItem("micei_thread_head", v ? "0" : "1"); return !v; });
  const [note, setNote] = useState(false); const key = `${user!.id}:${id}:${note ? "note" : "reply"}`;
  const [body, setBody] = useState(() => drafts.get(key) ?? ""); const log = useRef<HTMLDivElement>(null); const box = useRef<HTMLTextAreaElement>(null);
  const write = (s: string) => { if (s) drafts.set(key, s); else drafts.delete(key); setBody(s); };
  const slash = body.startsWith("/") && !body.includes("\n") ? body.slice(1).trim().toLowerCase() : null;
  const sr = useQuery({ queryKey: ["saved-replies"], queryFn: () => api("/saved-replies?limit=100"), enabled: slash !== null && !note });
  const cv: any = q.data, fr = (cv?.language || cv?.contact?.preferred_language) === "fr", pickText = (r: any) => (fr && r.body_fr ? r.body_fr : r.body_en || r.body_fr);
  const found: any[] = slash === null ? [] : ((sr.data?.items ?? []) as any[]).filter((r) => `${r.title} ${r.category}`.toLowerCase().includes(slash)).slice(0, 6);
  const insert = (r: any) => { write(fillReply(pickText(r), cv?.contact?.display_name || "", user!.full_name)); api(`/saved-replies/${r.id}/use`, { method: "POST" }).catch(() => undefined); box.current?.focus(); };
  const mode = (n: boolean) => { setNote(n); setBody(drafts.get(`${user!.id}:${id}:${n ? "note" : "reply"}`) ?? ""); send.reset(); };
  const done = () => { for (const k of [["conversations"], ["conversation", id], ["waiting"], ["dashboard"]]) qc.invalidateQueries({ queryKey: k }); };
  const act = useMutation({ mutationFn: (name: string) => api(`/conversations/${id}/${name}`, { method: "POST" }), onSuccess: (_, n) => { toast(({ takeover: "You are now answering this patient", release: "Returned to the AI assistant", resolve: "Conversation resolved" } as any)[n]); }, onError: failed, onSettled: done });
  const request = useRef({ id, body: "", token: newKey() });
  const replyToken = (text: string) => {
    if (request.current.id !== id || request.current.body !== text) request.current = { id, body: text, token: newKey() };
    return request.current.token;
  };
  const send = useMutation({ mutationKey: ["reply", id], mutationFn: (m: { body: string; note: boolean; key?: string }) => api(`/conversations/${id}/messages`, { body: { body: m.body, note: m.note, idempotency_key: m.note ? undefined : replyToken(m.body) } }), onSuccess: (_, m) => { if (!m.note) request.current = { id, body: "", token: newKey() }; if (m.key) { drafts.delete(m.key); setBody(""); } }, onSettled: done });
  const [tpl, setTpl] = useState(false); const [share, setShare] = useState<ShareKind | null>(null);
  const voice = useVoice(id, note, () => done());
  const retryTpl = useMutation({ mutationFn: (mid: string) => api(`/conversations/${id}/messages/${mid}/template-retry`, { method: "POST" }), onError: failed, onSettled: done });
  const sending = useIsMutating({ mutationKey: ["reply", id] }) > 0; // also true after the user left and came back
  const c = q.data, last = c?.messages?.at(-1)?.id;
  useEffect(() => { log.current?.scrollTo(0, log.current.scrollHeight); }, [last]);
  useEffect(() => { if (!body && box.current) box.current.style.height = ""; }, [body]);
  useEffect(() => { if (c?.unread && can("conversations.reply")) api(`/conversations/${id}/read`, { method: "POST" }).then(() => qc.invalidateQueries({ queryKey: ["conversations"] })).catch(() => undefined); }, [c?.unread, id, qc]);

  if (!c) return <section className="pane thread"><header className="phd only-m"><IconButton icon={ChevronLeft} label="Back to conversations" onClick={back} /></header>{q.error ? <LoadError q={q} /> : <Skeleton />}</section>;
  const mine = c.control === "human" && c.assigned_user_id === user!.id, other = !!c.assigned_user_id && !mine, closed = c.status === "resolved" || c.status === "closed";
  const reply = can("conversations.reply"), canSend = note || (mine && !closed), busy = sending || act.isPending, name = patientName(c.contact);
  const why = closed ? "This conversation is resolved. You can still add an internal note." : other ? "Another member of staff is answering this patient." : "Take over to reply. The AI assistant stops answering when you do.";
  const addText = (e: string) => { const el = box.current, a = el?.selectionStart ?? body.length, z = el?.selectionEnd ?? body.length; write(body.slice(0, a) + e + body.slice(z)); requestAnimationFrame(() => { el?.focus(); el?.setSelectionRange(a + e.length, a + e.length); }); };
  const submit = () => { if (body.trim() && canSend && !busy) send.mutate({ body, note, key }); else box.current?.focus(); };
  let day = ""; const shown = new Set<string>();
  return (
    <section className="pane thread" aria-label={t("Conversation with {n}", { n: name })}>
      <header className={`phd row wrap thead${headOpen ? " open" : ""}`}>
        <span className="only-m"><IconButton icon={ChevronLeft} label="Back to conversations" onClick={back} /></span>
        <span className="hide-s"><Avatar name={name} channel={c.channel} size={40} /></span>
        <div className="grow" style={{ minWidth: 170 }}><h2 className="trunc">{name}</h2><div className="row wrap g4 chips">{c.priority !== "normal" && !closed && <Badge tone="bad">{words(c.priority)}</Badge>}<Holder c={c} me={user!.id} /><SlaChip sla={c.sla} /><WindowBadge w={c.whatsapp_window} />{c.pinned && <Badge>Pinned</Badge>}{c.blocked && <Badge tone="bad">Blocked</Badge>}{c.archived && <Badge>Archived</Badge>}{c.is_synthetic && <Badge>Demo patient</Badge>}{c.contact.identity_verified && <Badge tone="ok">Verified</Badge>}</div></div>
        <span className="only-m headtoggle"><IconButton icon={headOpen ? ChevronUp : ChevronDown} label={headOpen ? "Hide details and actions" : "Show details and actions"} aria-expanded={headOpen} onClick={flipHead} /></span>
        <div className="row wrap tactions">
          {reply && !other && !closed && <>
            {mine ? <Button disabled={busy} onClick={async () => { if (await ask({ title: "Return this patient to the AI assistant?", text: "The AI assistant will answer the next message.", yes: "Return to AI" })) act.mutate("release"); }}>Return to AI</Button> : <Button kind="primary" busy={act.isPending} disabled={busy} onClick={() => act.mutate("takeover")}>Take over</Button>}
            <Button disabled={busy} onClick={async () => { if (await ask({ title: "Mark this conversation as resolved?", text: "The patient may receive a satisfaction survey.", yes: "Resolve" })) act.mutate("resolve"); }}>Resolve</Button>
          </>}
          <span className="only-wide row g4"><ChatActions c={c} done={done} /></span>
          <span className="only-t"><Button onClick={details}>Details</Button></span><span className="only-wide"><IconButton icon={wide.hidden ? PanelRightOpen : PanelRightClose} label={wide.hidden ? "Show patient details" : "Hide patient details"} onClick={wide.toggle} /></span>
        </div>
      </header>
      {!closed && c.escalations.filter((e: any) => e.status === "open").map((e: any) => <div key={e.id} className="ebanner" style={{ padding: "8px 16px 0" }}><Note tone={/urgent|high/.test(e.priority) ? "bad" : "warn"}><b className="b">{t("Passed to staff: {x}", { x: t(words(e.reason)).toLowerCase() })}</b>, {when(utc(e.created_at))}</Note></div>)}
      <div className="log scroll" ref={log} role="log" aria-label={t("Messages")} tabIndex={0}>
        {c.has_older && <Note>Only the latest 500 messages are shown.</Note>}
        {c.messages.map((m: any, i: number, all: any[]) => {
          const d = date(utc(m.created_at), { weekday: "long", day: "numeric", month: "long" }), newDay = d !== day; day = d;
          // Messages from the same sender within five minutes read as one group: one name, rounded as a stack, one time at the end.
          const same = (a: any, b: any) => !!a && !!b && a.direction === b.direction && a.sender_type === b.sender_type && a.sender_user_id === b.sender_user_id && Math.abs(Date.parse(a.created_at) - Date.parse(b.created_at)) < 300000 && date(utc(a.created_at), { day: "numeric" }) === date(utc(b.created_at), { day: "numeric" });
          const grpFirst = !same(all[i - 1], m), grpLast = !same(m, all[i + 1]);
          const esc = (c.escalations ?? []).filter((e: any) => !shown.has(e.id) && Date.parse(e.created_at) <= Date.parse(m.created_at));
          esc.forEach((e: any) => shown.add(e.id));
          return <Fragment key={m.id}>{newDay && <p className="event">{d}</p>}{esc.map((e: any) => <p key={e.id} className="event sysev urgent"><AlertTriangle size={13} aria-hidden="true" />{t("Passed to staff: {x}", { x: t(words(e.reason)).toLowerCase() })} <span className="num">· {time(utc(e.created_at))}</span></p>)}<Message m={m} first={grpFirst || newDay} last={grpLast} name={name} staff={staff.name} resend={mine && !closed && !busy ? () => send.mutate({ body: m.body, note: false }) : undefined} retry={mine && !closed && !busy ? () => retryTpl.mutate(m.id) : undefined} /></Fragment>;
        })}
        {(c.escalations ?? []).filter((e: any) => !shown.has(e.id)).map((e: any) => <p key={e.id} className="event sysev urgent"><AlertTriangle size={13} aria-hidden="true" />{t("Passed to staff: {x}", { x: t(words(e.reason)).toLowerCase() })} <span className="num">· {time(utc(e.created_at))}</span></p>)}
        {closed && <p className="event">{t("Resolved")}</p>}
      </div>
      {tpl && <TemplateSender id={id} onClose={() => setTpl(false)} onSent={done} />}
      {share && <ShareDialog kind={share} id={id} note={note} onClose={() => setShare(null)} onDone={done} />}
      {!reply ? <div className="composer small sec">{t("Your role can read conversations but not reply.")}</div> : c.blocked ? <div className="composer"><Note tone="warn" icon={AlertTriangle}>{t("This contact is blocked. Nothing can be sent to them. Unblock them above to write again.")}</Note></div> : !note && !closed && c.whatsapp_window?.applies && c.whatsapp_window.enforced && c.whatsapp_window.state === "closed" ? (
        <div className="composer stack g8">
          <div className="tabs" role="group" aria-label={t("Message type")}>{[false, true].map((n) => <button key={String(n)} type="button" className="tab" aria-pressed={note === n} onClick={() => mode(n)}>{t(n ? "Internal note" : "Reply to patient")}</button>)}</div>
          <Note tone="warn" icon={AlertTriangle}>{t("The 24-hour WhatsApp window is closed. You cannot type a free message. Send an approved template instead.")}</Note>
          {!mine ? <p className="small sec">{t(why)}</p> : null}
          <div className="row"><Button kind="primary" icon={Send} disabled={!mine} onClick={() => setTpl(true)}>{t("Send an approved template")}</Button></div>
        </div>
      ) : (
        <form className={`composer stack g8${note ? " isnote" : ""}`} onSubmit={(e) => { e.preventDefault(); submit(); }}>
          {!canSend && <p className="small sec">{t(why)}</p>}
          <div className="sendrow">
            {voice.active ? <VoiceBar v={voice} note={note} /> : <>
              {canSend && <EmojiButton disabled={sending} onPick={(e) => addText(e)} />}
              {canSend && <AttachMenu id={id} note={note} canMedia={!!c.can_send_media} french={(c.language || c.contact.preferred_language) === "fr"} disabled={busy || voice.send.isPending} onShare={setShare} onFile={voice.file} onText={(s) => { write(body.trim() ? `${body}\n${s}` : s); box.current?.focus(); }} />}
              <button type="button" className="iconbtn notebtn" aria-pressed={note} disabled={sending} aria-label={t("Internal note")} title={t(note ? "Writing an internal note: only staff see it. Press to reply to the patient again." : "Write an internal note instead of a reply")} onClick={() => mode(!note)}><Lock size={20} strokeWidth={1.75} aria-hidden="true" /></button>
              <Textarea ref={box} rows={1} maxLength={4000} onInput={(e) => { const x = e.currentTarget; x.style.height = "auto"; x.style.height = `${Math.min(x.scrollHeight, 160)}px`; }} value={body} disabled={!canSend || sending} style={note ? { borderStyle: "dashed" } : undefined} aria-label={t(note ? "Internal note" : "Reply to patient")} placeholder={note ? "Only staff can see this note" : "Write a reply"}
                onFocus={() => { if (window.innerWidth <= 720 && log.current) { const el = log.current; requestAnimationFrame(() => { el.scrollTo(0, el.scrollHeight); const content = el.closest(".content"); if (content) content.scrollTop = 0; }); } }}
                onChange={(e) => write(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); submit(); } else if (e.key === "Enter" && slash !== null && !note && found.length) { e.preventDefault(); insert(found[0]); } else if (e.key === "Escape" && slash !== null) { e.preventDefault(); write(""); } }} />
              {canSend && !body.trim() && (note || c.can_send_media) && !sending
                ? <IconButton icon={Mic} label="Record a voice note" className="micbtn" disabled={busy} onClick={voice.start} />
                : <Button type="submit" kind="primary" className="sendbtn" icon={note ? Lock : Send} busy={sending} disabled={!canSend || busy || !body.trim()}><span className="slabel">{t(note ? "Add note" : SEND[c.channel] ?? "Send reply")}</span></Button>}
            </>}
          </div>
          {slash !== null && !note && canSend && <div className="popbox" role="listbox" aria-label={t("Saved replies")} style={{ position: "static", maxHeight: 220, overflow: "auto" }}>{found.length ? found.map((r) => <button key={r.id} type="button" role="option" aria-selected={false} onClick={() => insert(r)}><b className="b">{r.title}</b>{r.category && <span className="cap mut"> {r.category}</span>}<span className="small sec trunc" style={{ display: "block" }}>{fillReply(pickText(r), c?.contact?.display_name || "", user!.full_name)}</span></button>) : <p className="small sec" style={{ padding: 12 }}>{t(sr.isLoading ? "Loading…" : "No saved reply matches. Press Escape to write freely.")}</p>}<p className="cap mut" style={{ padding: "4px 12px" }}>{t("Enter picks the first one.")}</p></div>}
          <ErrorNote error={send.error} />
        </form>
      )}
    </section>
  );
}

/* ---------- Patient details beside a conversation ---------- */
function Tags({ id, edit }: { id: string; edit: boolean }) {
  const { t } = useApp(); const qc = useQueryClient(); const [adding, setAdding] = useState(false);
  const q = useQuery({ queryKey: ["conversations", "tags", id], queryFn: () => api(`/conversations/${id}/tags`) });
  const done = () => qc.invalidateQueries({ queryKey: ["conversations"] });
  const add = useMutation({ mutationFn: (tag: string) => api(`/conversations/${id}/tags`, { body: { tag } }), onSuccess: () => { setAdding(false); done(); } });
  const remove = useMutation({ mutationFn: (tag: string) => api(`/conversations/${id}/tags/${tag}`, { method: "DELETE" }), onSuccess: done, onError: failed });
  return (
    <div className="row wrap g4" style={{ marginTop: 12 }}>
      {q.data?.items.map((x: any) => <span key={x.id} className="chip">{x.tag}{edit && <button type="button" disabled={remove.isPending} aria-label={t("Remove tag {x}", { x: x.tag })} onClick={() => remove.mutate(x.id)}><X size={12} aria-hidden="true" /></button>}</span>)}
      {edit && <Button sm icon={Plus} onClick={() => { add.reset(); setAdding(true); }}>Tag</Button>}
      {adding && <FormDrawer title="Add a tag" submit="Add tag" onClose={() => setAdding(false)} busy={add.isPending} error={add.error} onSubmit={(v) => add.mutate(v.tag.trim())}><Field label="Tag" hint="Letters without accents, numbers, spaces and hyphens. Example: insurance"><Input name="tag" required maxLength={60} pattern="[a-zA-Z0-9_ \-]+" autoFocus /></Field></FormDrawer>}
    </div>
  );
}
function QuickBook({ contact }: { contact: any }) {
  const { t, lang } = useApp(); const qc = useQueryClient(); const deps = useDepartments();
  const [dep, setDep] = useState(""); const [slot, setSlot] = useState(""); const key = useRef(newKey());
  const q = useQuery({ queryKey: ["slots", "quick", dep], queryFn: () => api(`/appointments/slots?days=14${dep ? `&department=${dep}` : ""}`) });
  const book = useMutation({
    mutationFn: () => api("/appointments", { body: { slot_id: slot, patient_name: patientName(contact), phone: contact.phone, idempotency_key: key.current } }),
    onSuccess: (r) => { toast(t("Appointment {x} booked", { x: r.ref })); setSlot(""); key.current = newKey(); }, onError: failed,
    onSettled: () => { for (const k of ["slots", "appointments", "contact"]) qc.invalidateQueries({ queryKey: [k] }); },
  });
  const free: any[] = (q.data?.items ?? []).filter((s: any) => s.start_at > hospitalNow() && s.booked_count < s.capacity).slice(0, 4);
  const ok = /^\+?\d{8,15}$/.test(contact.phone ?? "") && contact.display_name?.length > 1;
  return (
    <Sect title={t("Book an appointment")} open={false}>
      {contact.is_synthetic || !ok ? <p className="small sec">{t(contact.is_synthetic ? "A demo patient cannot take a real appointment time." : "This patient needs a name and a phone number first. Use the Appointments page.")}</p> : <div className="stack g8">
        <Select label="Department" value={dep} raw opts={[["", t("All departments")], ...(deps.data?.items ?? []).map((d: any): [string, string] => [d.code, deptName(d, lang)])]} onChange={(e) => { setDep(e.target.value); setSlot(""); }} />
        {q.isLoading ? <Skeleton n={3} /> : free.map((s) => <button key={s.id} type="button" className="slot row" aria-pressed={slot === s.id} onClick={() => setSlot(s.id)}><span>{date(local(s.start_at), { weekday: "short", ...DM })}</span><span className="end num">{time(local(s.start_at))}</span></button>)}
        {!q.isLoading && !free.length && <p className="small sec">{t("No free times in the next 14 days.")}</p>}
        <Button block disabled={!slot} busy={book.isPending} onClick={() => book.mutate()}>{slot ? "Book this time" : "Choose a time"}</Button>
      </div>}
    </Sect>
  );
}
function ConversationTasks({ id, contactId }: { id: string; contactId: string }) {
  const { t, can } = useApp(); const [add, setAdd] = useState(false);
  return <Sect title={t("Follow-ups")} action={can("tasks.manage") && <Button sm icon={Plus} onClick={() => setAdd(true)}>Add</Button>}><TaskList filter={{ conversation_id: id }} compact />{add && <TaskDrawer link={{ conversation_id: id, contact_id: contactId }} onClose={() => setAdd(false)} />}</Sect>;
}

function Details({ id, back }: { id: string; back: () => void }) {
  const { t, can } = useApp(); const qc = useQueryClient();
  const q = useQuery({ queryKey: ["conversation", id], queryFn: ({ signal }) => api(`/conversations/${id}`, { signal }) });
  const c = q.data, seeContact = can("contacts.view");
  const rec = useQuery({ queryKey: ["contact", c?.contact.id], queryFn: () => api(`/contacts/${c.contact.id}`), enabled: !!c && seeContact });
  const closed = c && (c.status === "resolved" || c.status === "closed"), past: any[] = (rec.data?.timeline ?? []).filter((x: any) => x.id !== id).slice(0, 6);
  return (
    <aside className="pane details" aria-label={t("Patient details")}>
      <header className="phd row only-m"><IconButton icon={ChevronLeft} label="Back to conversation" onClick={back} /><h2>{t("Patient details")}</h2></header>
      <div className="scroll">{!c ? (q.error ? <LoadError q={q} /> : <Skeleton n={8} />) : <>
        <SavedSummary id={id} />
        <Sect title={t("Chat")}><div className="row wrap"><ChatActions c={c} done={() => qc.invalidateQueries({ queryKey: ["conversation", id] })} full /></div></Sect>
        <Sect title={t("Patient")}>
          <KV rows={[["Phone", <span className="num">{c.contact.phone}</span>], ["Language", t(LANG[c.language || c.contact.preferred_language] ?? "Not known")], ["Identity", c.contact.identity_verified ? <Badge tone="ok">Verified</Badge> : t("Not verified")], seeContact && ["Consent", <Consent value={c.contact.consent_status} />],
            ["Channel", t(channelLabel(c.channel))], ["Subject", c.last_intent ? t(words(c.last_intent)) : "–"], ["Started", when(utc(c.created_at))], ["Last message", when(utc(c.updated_at))], seeContact && !!c.contact.tags?.length && ["Patient tags", c.contact.tags.join(", ")]]} />
          <Tags id={id} edit={can("conversations.reply") && !closed} />
          {seeContact && <p style={{ marginTop: 12 }}><Link className="link small" to={`/contacts?id=${c.contact.id}`}>{t("Open full record")}</Link></p>}
        </Sect>
        {can("conversations.reply") && <Handover c={c} />}
        {can("appointments.manage") && !closed && <QuickBook key={id} contact={c.contact} />}
        {can("tasks.view") && <ConversationTasks id={id} contactId={c.contact.id} />}
        {seeContact && <Sect title={t("History")} open={false}>{rec.isLoading ? <Skeleton n={3} /> : rec.error ? <p className="small sec">{t("The history did not load.")}</p> : past.length ? <Timeline items={past} small /> : <p className="small sec">{t("No earlier activity.")}</p>}</Sect>}
      </>}</div>
    </aside>
  );
}

/* ---------- Inbox ---------- */
type View = "open" | "waiting" | "mine" | "resolved" | "archived" | "all";
const FILTER: Record<View, string> = { open: "status=open", waiting: "status=needs_human", mine: "status=open&mine=true", resolved: "status=resolved", archived: "archived=true", all: "" };
export function Inbox() {
  const { user, can, t } = useApp(); const [params, setParams] = useSearchParams(); const id = params.get("id");
  const [view, setView] = useState<View>(() => (params.get("view") === "waiting" ? "waiting" : "open")); const [channel, setChannel] = useState(""); const [raw, setRaw] = useState(""); const find = useDebounced(raw.trim());
  const [page, setPage] = useState(0); const [details, setDetails] = useState(false); const [simulate, setSimulate] = useState(false);
  const [more, setMore] = useState<Record<string, string>>({}); const setOne = (k: string, v: string) => reset(() => setMore((m) => { const n = { ...m }; if (v) n[k] = v; else delete n[k]; return n; }));
  const reset = (f: () => void) => { f(); setPage(0); };
  const [noDet, setNoDet] = useState(() => { try { return localStorage.getItem("micei_inbox_details") === "0"; } catch { return false; } }); const toggleDet = () => setNoDet((v) => { try { localStorage.setItem("micei_inbox_details", v ? "1" : "0"); } catch { /* not remembered */ } return !v; });
  const [newChat, setNewChat] = useState(false); const [starred, setStarred] = useState(false); const [fopen, setFopen] = useState(false); const nfilters = Object.keys(more).length + (channel ? 1 : 0);
  const pick = (x: string | null) => { setDetails(false); setParams(x ? { id: x } : {}); };
  const url = `/conversations?limit=30&offset=${page * 30}&${FILTER[view]}${channel ? `&channel=${channel}` : ""}${find ? `&q=${encodeURIComponent(find)}` : ""}${Object.entries(more).map(([k, v]) => `&${k}=${encodeURIComponent(v)}`).join("")}`;
  const q = useQuery<any>({ queryKey: ["conversations", url], queryFn: ({ signal }) => api(url, { signal }), refetchInterval: 15000, placeholderData: keepPreviousData });
  const counts = useQueries({ queries: (["open", "waiting", "mine"] as View[]).map((v) => ({ queryKey: ["conversations", "count", v], queryFn: () => api(`/conversations?limit=1&${FILTER[v]}`), refetchInterval: 30000 })) }).map((x) => (x.data as any)?.total ?? null);
  const items: any[] = q.data?.items ?? [], total = q.data?.total ?? 0, filtered = !!(channel || find || Object.keys(more).length);
  const needs = (c: any) => (c.status === "needs_human" || c.priority === "urgent") && !/resolved|closed/.test(c.status);
  const attention = view === "waiting" || view === "resolved" ? [] : items.filter(needs), rest = items.filter((c) => !attention.includes(c));
  const row = (c: any) => {
    const urgent = c.priority === "urgent" && !/resolved|closed/.test(c.status);
    return (
      <li key={c.id}><button type="button" className="q" aria-current={c.id === id} onClick={() => pick(c.id)}>
        <Avatar name={patientName(c.contact)} channel={c.channel} size={40} /><span className="sr">{t(channelLabel(c.channel))}</span>
        <span style={{ minWidth: 0, display: "block" }}>
          <span className="row"><b className="b trunc grow">{c.pinned && <Pin size={12} aria-label={t("Pinned")} style={{ marginRight: 4 }} />}{patientName(c.contact)}</b>{c.unread > 0 && <span className="count">{c.unread}<span className="sr"> {t("unread")}</span></span>}<span className="cap mut num">{short(c.updated_at)}</span></span>
          <span className="small sec trunc" style={{ display: "block", ...(c.unread ? { fontWeight: 600, color: "var(--ink)" } : {}) }}>{c.last_message || "–"}</span>
          <span className="row" style={{ marginTop: 4 }}>{urgent ? <Badge tone="bad">Urgent</Badge> : <Holder c={c} me={user!.id} />}<SlaChip sla={c.sla} /><span className="cap mut trunc">{[c.last_intent && t(words(c.last_intent)), ...c.tags.slice(0, 2)].filter(Boolean).join(", ")}</span></span>
        </span>
      </button></li>
    );
  };
  return (
    <>{newChat && <NewChat onClose={() => setNewChat(false)} onOpen={(x) => pick(x)} />}{starred && <StarredList onClose={() => setStarred(false)} onOpen={(x) => pick(x)} />}
    <div className={cx("inbox", details && "show-details", noDet && "nodet")} data-pane={!id ? "queue" : details && window.innerWidth <= 720 ? "details" : "thread"}>
      <section className="pane queue" aria-label={t("Conversations")}>
        <div className="phd stack g8">
          <Tabs label="Conversations" value={view} onChange={(v) => reset(() => setView(v))} items={[["open", "Open", counts[0]], ["waiting", "Waiting", counts[1]], ["mine", "Mine", counts[2]], ["resolved", "Resolved"], ["archived", "Archived"], ["all", "All"]]} />
          <div className="row"><SearchBox label="Name or phone" value={raw} onChange={(v) => reset(() => setRaw(v))} /><button type="button" className="btn fbtn iconf" aria-label={t("Starred messages")} title={t("Starred messages")} onClick={() => setStarred(true)}><Star size={16} aria-hidden="true" /></button>{can("conversations.reply") && <button type="button" className="btn fbtn iconf" aria-label={t("New chat")} title={t("New chat")} onClick={() => setNewChat(true)}><MessageSquarePlus size={16} aria-hidden="true" /></button>}<button type="button" className="btn fbtn iconf" aria-expanded={fopen} aria-label={t("Filters")} title={t("Filters")} onClick={() => setFopen(true)}><SlidersHorizontal size={16} aria-hidden="true" />{nfilters > 0 && <span className="fcount" aria-label={t("{n} active", { n: nfilters })}>{nfilters}</span>}</button></div>
          {fopen && <div className="fback" onClick={() => setFopen(false)} aria-hidden="true" />}
          <div className={cx("row wrap fpanel", fopen && "open")} style={{ gap: 6 }} role={fopen ? "dialog" : undefined} aria-label={t("Filters")}>
            <div className="fhead"><b>{t("Filters")}</b><button type="button" className="btn sm" onClick={() => reset(() => { setMore({}); setChannel(""); })} disabled={!nfilters}>{t("Clear")}</button><button type="button" className="btn sm primary" onClick={() => setFopen(false)}>{t("Done")}</button></div>
            <Select fit label="Channel" value={channel} opts={[["", "All channels"], ...["whatsapp", "webchat", "voice", "sms"].map((c): [string, string] => [c, CHANNELS[c].label])]} onChange={(e) => reset(() => setChannel(e.target.value))} />
            <Select fit label="Assigned to" value={more.assigned ?? ""} opts={[["", "Anyone"], ["me", "Me"], ["none", "Unassigned"]]} onChange={(e) => setOne("assigned", e.target.value)} />
            <Select fit label="Handled by" value={more.control ?? ""} opts={[["", "AI or staff"], ["ai", "AI"], ["human", "Staff"]]} onChange={(e) => setOne("control", e.target.value)} />
            <Select fit label="Priority" value={more.priority ?? ""} opts={[["", "Any priority"], ["urgent", "Urgent"], ["high", "High"], ["normal", "Normal"], ["low", "Low"]]} onChange={(e) => setOne("priority", e.target.value)} />
            <CheckBox label="Unread" checked={more.unread === "true"} onChange={(e) => setOne("unread", e.target.checked ? "true" : "")} />
            <CheckBox label="Waiting for a person" checked={more.handover === "true"} onChange={(e) => setOne("handover", e.target.checked ? "true" : "")} />
            <CheckBox label="Search message text" checked={more.in_messages === "true"} onChange={(e) => setOne("in_messages", e.target.checked ? "true" : "")} />
        </div>
        </div>
        <div className="scroll" style={{ padding: 6 }}>
          {q.isLoading ? <Skeleton n={9} /> : q.error && !q.data ? <LoadError q={q} /> : items.length ? (attention.length && rest.length ? <><h3 className="qgrp" aria-level={2}>{t("Needs attention")}<span className="num">{attention.length}</span></h3><ul>{attention.map(row)}</ul><h3 className="qgrp" aria-level={2}>{t("Other conversations")}<span className="num">{rest.length}</span></h3><ul>{rest.map(row)}</ul></> : <ul>{items.map(row)}</ul>)
            : filtered ? <State icon={Search} title="Nothing matches" text="Change the filters or search for another name." action={<Button onClick={() => reset(() => { setRaw(""); setChannel(""); setMore({}); })}>Clear filters</Button>} />
            : <State icon={InboxIcon} title={view === "waiting" ? "No one is waiting" : "No conversations"} text={view === "mine" ? "Conversations you take over appear here." : "New messages from patients will appear here."} />}
        </div>
        {total > 30 && <Pager page={page} pages={Math.ceil(total / 30)} onPage={setPage} busy={q.isFetching} />}
        {user!.app_mode !== "production" && can("conversations.reply") && <div style={{ borderTop: "1px solid var(--line)", padding: 6 }}><Button kind="quiet" sm block icon={FlaskConical} onClick={() => setSimulate(true)}>Simulate a patient message</Button></div>}
      </section>
      {id ? <><Thread key={id} id={id} back={() => pick(null)} details={() => setDetails(!details)} wide={{ hidden: noDet, toggle: toggleDet }} /><Details key={`d${id}`} id={id} back={() => setDetails(false)} /></> : <><section className="pane thread"><State icon={MessageCircle} title="Choose a conversation" text="Select a patient in the list to read and reply." /></section><aside className="pane details" /></>}
      {simulate && <Simulator onClose={() => setSimulate(false)} onDone={(x) => { setSimulate(false); reset(() => setView("open")); if (x) pick(x); }} />}
    </div></>
  );
}

/* ---------- Contacts ---------- */
const KIND = { conversation: MessageCircle, appointment: CalendarDays, ticket: Ticket } as const;
function Timeline({ items, small }: { items: any[]; small?: boolean }) {
  const { t, can } = useApp(); const open = useOpenConversation(); const go = useNavigate();
  const link = (x: any): ReactNode => {
    if (x.type === "conversation") { const s = `${t(channelLabel(x.channel))}${x.intent ? `: ${t(words(x.intent)).toLowerCase()}` : ""}`; return can("conversations.view") ? <LinkButton onClick={() => open(x.id)}>{s}</LinkButton> : s; }
    if (x.type === "ticket" && can("tickets.view")) return <LinkButton onClick={() => go(`/tickets?id=${x.id}`)}>{x.ref}</LinkButton>;
    return <>{t(words(x.type))} {x.ref}</>;
  };
  return <ol className={cx("timeline", small && "small")}>{items.map((x) => { const I = KIND[x.type as keyof typeof KIND] ?? History; return <li key={x.type + x.id}><I size={17} aria-hidden="true" /><div className="row wrap"><div className="grow">{link(x)}<div className="cap mut">{when(utc(x.at))}</div></div><Status value={x.status} /></div></li>; })}</ol>;
}
function Record({ id, back }: { id: string; back: () => void }) {
  const { t, can } = useApp(); const open = useOpenConversation();
  const q = useQuery({ queryKey: ["contact", id], queryFn: () => api(`/contacts/${id}`) });
  const c = q.data, last = c?.timeline.find((x: any) => x.type === "conversation");
  const most = (n: number, cap: number) => (n >= cap ? `${n}+` : n); // the API returns the latest 20 or 10 only
  return (
    <div className="stack g16">
      <Panel q={q} n={5}>{c && <div className="stack g16">
        <div className="row wrap"><span className="only-m"><Button sm icon={ChevronLeft} onClick={back}>Back</Button></span><span className="avatar lg" aria-hidden="true">{patientName(c).slice(0, 1)}</span><div className="grow"><h2 style={{ fontSize: 20 }}>{patientName(c)}</h2><p className="sec num">{c.phone}</p></div>{c.is_synthetic && <Badge>Demo patient</Badge>}{last && can("conversations.view") && <Button icon={MessageCircle} onClick={() => open(last.id)}>Open conversation</Button>}</div>
        <div className="grid c2"><KV rows={[["Language", t(LANG[c.preferred_language] ?? "Not known")], ["Identity", c.identity_verified ? <Badge tone="ok">Verified</Badge> : t("Not verified")], ["Consent", <Consent value={c.consent_status} />]]} /><KV rows={[["Added", date(utc(c.created_at))], ["Hospital number", c.patient_ref || "–"], ["Tags", c.tags.length ? <span className="row wrap g4">{c.tags.map((x: string) => <span key={x} className="chip">{x}</span>)}</span> : t("None")]]} /></div>
        <Subscription id={c.id} />
        <ProfileExtras id={c.id} />
        <VipMemory id={c.id} />
      </div>}</Panel>
      {c && <><Kpis small items={[{ label: "Conversations", value: most(c.stats.conversations, 20) }, { label: "Appointments", value: most(c.stats.appointments, 10) }, { label: "Tickets", value: most(c.stats.tickets, 10) }]} />
        <Panel title="Everything so far" sub="Conversations, appointments and tickets, newest first." empty={!c.timeline.length && { icon: History, title: "Nothing yet", text: "Activity for this patient appears here." }}><Timeline items={c.timeline} /></Panel></>}
    </div>
  );
}
export function Contacts() {
  const { t } = useApp(); const [params, setParams] = useSearchParams(); const id = params.get("id");
  const { can } = useApp(); const [raw, setRaw] = useState(""); const find = useDebounced(raw.trim()); const [page, setPage] = useState(0); const [segment, setSegment] = useState(""); const [adding, setAdding] = useState(false); const [dups, setDups] = useState(false); const [imp, setImp] = useState(false);
  const seg = useQuery<any>({ queryKey: ["contacts", "segments"], queryFn: () => api("/segments"), staleTime: 60000 });
  const q = useQuery<any>({ queryKey: ["contacts", find, page, segment], queryFn: ({ signal }) => api(`/contacts?limit=50&offset=${page * 50}${find ? `&q=${encodeURIComponent(find)}` : ""}${segment ? `&segment=${segment}` : ""}`, { signal }), placeholderData: keepPreviousData });
  const items: any[] = q.data?.items ?? [];
  return (
    <div className="grid side-main split frame2" data-open={!!id}>
      <section className="panel"><div className="pbody flush">
        <div className="row wrap" style={{ padding: "2px 14px 12px", gap: 6 }}><SearchBox label="Name or phone" value={raw} onChange={(v) => { setRaw(v); setPage(0); }} />
          <FilterSheet active={segment ? 1 : 0} clear={() => { setSegment(""); setPage(0); }}><Select fit label="Group" value={segment} opts={[["", "All patients"], ...(seg.data?.items ?? []).filter((x: any) => x.key !== "all").map((x: any): [string, string] => [x.key, `${t(x.label)} (${x.count})`])]} onChange={(e) => { setSegment(e.target.value); setPage(0); }} /></FilterSheet>
          {can("contacts.manage") && <Button sm icon={Plus} onClick={() => setAdding(true)}>Add patient</Button>}{can("contacts.manage") && <Button sm onClick={() => setImp(true)}>Import</Button>}{can("contacts.merge") && <Button sm onClick={() => setDups(true)}>Possible duplicates</Button>}</div>
        {imp && <ImportDialog onClose={() => setImp(false)} />}
        {adding && <PatientForm onClose={() => setAdding(false)} onSaved={(r) => setParams({ id: r.id })} />}{dups && <Duplicates onClose={() => setDups(false)} />}
        {q.isLoading ? <Skeleton n={9} /> : q.error && !q.data ? <LoadError q={q} /> : !items.length ? <State icon={Users} title={find ? "Nothing matches" : "No patients yet"} text={find ? "Search for another name or phone number." : "A patient is added with the first message."} />
          : <ul className="list" style={{ borderTop: "1px solid var(--line)" }}>{items.map((x) => <li key={x.id}><button type="button" aria-current={x.id === id} onClick={() => setParams({ id: x.id })}><span className="row"><span className="avatar" aria-hidden="true">{patientName(x).slice(0, 1)}</span><span className="grow"><b className="b trunc" style={{ display: "block" }}>{patientName(x)}</b><span className="small mut num">{x.phone}</span></span>{x.consent_status === "opted_out" && <Badge tone="bad">Refused consent</Badge>}<span className="cap mut">{(x.preferred_language ?? "").toUpperCase()}</span></span></button></li>)}</ul>}
        {(page > 0 || items.length === 50) && <Pager page={page} more={items.length === 50} onPage={setPage} busy={q.isFetching} />}
      </div></section>
      {id ? <Record key={id} id={id} back={() => setParams({})} /> : <Panel empty={{ icon: User, title: "No patient selected", text: "Choose a patient to see the full record." }} />}
    </div>
  );
}
