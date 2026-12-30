import { WhatsAppDesigns } from "../components/waDesigns";
﻿/** Calls, notifications, marketing, web chat, automation, reports, backups and the user's own account. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BarChart3, Bell, CalendarDays, Check, CheckCheck, Copy, DatabaseBackup, Download, Eye, FileText, LogOut, LucideIcon, Mail, Megaphone, MessageCircle, Minus, Phone, PhoneOff, Play, Plus, RefreshCw, Send, Settings, Star, Ticket, User, Workflow, Award, Timer } from "lucide-react";
import { Fragment, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bars, Columns } from "../components/charts";
import { ApprovalPanel } from "../components/approval";
import { Delivery, LANGUAGES } from "../components/outbound";
import { ask, Badge, Button, Channel, CHANNELS, ErrorNote, failed, Field, Form, FormDrawer, Input, KV, Kpis, LinkButton, Note, PageHead, Pager, Panel, Select, Stars, Status, Steps, Table, Tabs, Textarea, toast, Toggle, Values } from "../components/ui";
import { api, download } from "../lib/api";
import { ChangePasswordForm } from "../components/password";
import { Studio, SuppressionList } from "./NewsletterStudio";
import { useApp } from "../lib/app";
import { date, dec, isToday, num, utc, when, words } from "../lib/format";
import { DemoOutbox } from "./Inbox";

/* ---------- Calls (simulated) ---------- */
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.round(s) % 60).padStart(2, "0")}`;
type Line = { who: "ai" | "caller" | "system"; text: string };
function Lines({ list }: { list: Line[] }) {
  const { t } = useApp();
  return <ul className="stack g8">{list.map((l, i) => <li key={i}>{l.who === "system" ? <p className="small mut">{t(l.text)}</p> : <><span className={`cap b ${l.who === "ai" ? "" : "mut"}`} style={l.who === "ai" ? { color: "var(--ai-ink)" } : undefined}>{t(l.who === "ai" ? "AI assistant" : "Caller")}</span><p>{l.text}</p></>}</li>)}</ul>;
}
function CallSimulator({ onEnd }: { onEnd: (id: string) => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const [call, setCall] = useState<any>(null); const [lines, setLines] = useState<Line[]>([]); const [text, setText] = useState(""); const log = useRef<HTMLDivElement>(null); const box = useRef<HTMLInputElement>(null);
  const done = () => qc.invalidateQueries({ queryKey: ["calls"] });
  const start = useMutation({ mutationFn: (v: Values) => api("/calls/simulate/start", { body: { phone: v.phone.replace(/\s/g, "") } }), onSuccess: (c) => { setCall(c); setLines([{ who: "system", text: "The call is connected. Type what the caller says, or press a key." }]); done(); } });
  const say = useMutation({ mutationFn: (b: { text?: string; dtmf?: string }) => api(`/calls/${call.id}/say`, { body: b }), onSuccess: (r, b) => { if (b.text) setText(""); setCall(r.call); setLines((l) => [...l, { who: "caller", text: r.heard }, ...(r.spoken ? [{ who: "ai", text: r.spoken } as Line] : []), ...(r.transferred ? [{ who: "system", text: "The caller was passed to staff. This transfer is simulated." } as Line] : [])]); done(); } });
  const end = useMutation({ mutationFn: () => api(`/calls/${call.id}/hangup`, { method: "POST" }), onSuccess: () => { toast("Call ended"); onEnd(call.id); setCall(null); done(); } });
  useEffect(() => { log.current?.scrollTo(0, log.current.scrollHeight); if (!say.isPending) box.current?.focus(); }, [lines, say.isPending]);
  const live = call?.status === "in_progress", busy = say.isPending || end.isPending;
  if (!call) return <Panel title="Call simulator"><Form className="stack" error={start.error} onSubmit={(v) => start.mutate(v)}><Field label="Caller number"><Input name="phone" type="tel" required pattern="\+?[\d ]{8,20}" defaultValue="+237000000950" /></Field><div><Button type="submit" kind="primary" icon={Phone} busy={start.isPending}>Start call</Button></div></Form></Panel>;
  return (
    <Panel title="Call simulator" acts={<Status value={call.status} />}><div className="stack">
      <div ref={log} role="log" aria-label={t("Call transcript")} tabIndex={0} style={{ background: "var(--sunken)", borderRadius: 8, padding: 14, maxHeight: 270, overflow: "auto" }}><Lines list={lines} /></div>
      {live && <><form className="row" onSubmit={(e) => { e.preventDefault(); if (text.trim() && !busy) say.mutate({ text: text.trim() }); }}><input ref={box} className="in" aria-label={t("What the caller says")} placeholder={t("What the caller says")} autoComplete="off" maxLength={1000} disabled={busy} value={text} onChange={(e) => setText(e.target.value)} /><Button type="submit" kind="primary" busy={say.isPending} disabled={busy || !text.trim()}>Say</Button></form>
        <div className="grid" role="group" aria-label={t("Keypad")} style={{ gridTemplateColumns: "repeat(5,1fr)", gap: 6 }}>{"1234567890".split("").map((k) => <Button key={k} disabled={busy} onClick={() => say.mutate({ dtmf: k })}>{k}</Button>)}</div></>}
      <ErrorNote error={say.error ?? end.error} /><Button kind="danger" icon={PhoneOff} disabled={busy} onClick={() => end.mutate()}>Hang up</Button>
    </div></Panel>
  );
}
export function Calls() {
  const { t, can, user } = useApp(); const [sel, setSel] = useState<string | null>(null); const [page, setPage] = useState(0);
  const q = useQuery({ queryKey: ["calls", page], queryFn: () => api(`/calls?limit=50&offset=${page * 50}`), refetchInterval: 10000 }), list: any[] = q.data?.items ?? [], x = list.find((c) => c.id === sel);
  const conv = useQuery({ queryKey: ["conversation", x?.conversation_id], queryFn: () => api(`/conversations/${x.conversation_id}`), enabled: !!x?.conversation_id });
  const lines: Line[] = (conv.data?.messages ?? []).filter((m: any) => m.direction !== "note" && (!x?.ended_at || (m.created_at >= x.started_at && m.created_at <= x.ended_at))).map((m: any) => ({ who: m.direction === "in" ? "caller" : "ai", text: m.body }));
  const sim = user!.app_mode !== "production" && can("conversations.reply", "ai.playground");
  return (
    <>
      <Note tone="warn" icon={Phone}>The telephone system is not connected. This page simulates calls with typed text.</Note>
      <div className={`grid ${sim ? "main-side" : ""}`}>
        <div className="stack g16">
          <Panel title="Call history" flush q={q} empty={!!q.data && !list.length && { icon: Phone, title: "No calls yet", text: "Finished calls appear here." }}>
            <Table caption="Call history" rows={list} rowKey={(c) => c.id} onRow={(c) => setSel(c.id)} isOn={(c) => c.id === sel} cols={[{ h: "Caller", c: "main", s: (c) => c.phone, v: (c) => <LinkButton onClick={() => setSel(c.id)}><span className="num">{c.phone}</span></LinkButton> }, { h: "Started", s: (c) => c.started_at, v: (c) => when(utc(c.started_at)) }, { h: "Result", s: (c) => c.disposition, v: (c) => (c.disposition ? t(words(c.disposition)) : "–") }, { h: "Turns", c: "n", s: (c) => c.turns, v: (c) => num(c.turns) }, { h: "Duration", c: "n", s: (c) => c.duration_seconds, v: (c) => clock(c.duration_seconds ?? 0) }, { h: "Status", c: "st", s: (c) => c.status, v: (c) => <Status value={c.status} /> }]} />
            {(page > 0 || list.length === 50) && <Pager page={page} more={list.length === 50} busy={q.isFetching} onPage={setPage} />}
          </Panel>
          {x && <Panel title="Call transcript" sub={<>{x.phone}, {when(utc(x.started_at))}</>} acts={x.is_simulated && <Badge tone="warn">Simulated</Badge>} q={x.conversation_id ? conv : undefined} empty={(!x.conversation_id || (!!conv.data && !lines.length)) && { icon: Phone, title: "No transcript", text: "Nothing was said in this call." }}><Lines list={lines} /></Panel>}
        </div>
        {sim && <details className="stack g16 simbox" open><summary className="small sec">{t("Demo tools")}</summary><CallSimulator onEnd={setSel} /><DemoOutbox /></details>}
      </div>
    </>
  );
}

/* ---------- Notifications ---------- */
const KIND: Record<string, [LucideIcon, string]> = { escalation: [AlertTriangle, "Escalation"], ticket: [Ticket, "Ticket"], appointment: [CalendarDays, "Appointment"], system: [Settings, "System"], mention: [User, "Mention"], sla_warning: [Timer, "Reply target"], sla_breach: [AlertTriangle, "Late"], quality: [Award, "Quality"] };
export function Notifications() {
  const { t } = useApp(); const qc = useQueryClient(); const go = useNavigate(); const [tab, setTab] = useState<"all" | "new">("all"); const [page, setPage] = useState(0);
  const q = useQuery({ queryKey: ["notifications", tab, page], queryFn: () => api(`/notifications?limit=50&offset=${page * 50}${tab === "new" ? "&unread_only=true" : ""}`), refetchInterval: 30000 });
  const done = () => { qc.invalidateQueries({ queryKey: ["notifications"] }); qc.invalidateQueries({ queryKey: ["notif-count"] }); };
  const read = useMutation({ mutationFn: (id: string) => api(`/notifications/${id}/read`, { method: "POST" }), onError: failed, onSettled: done }), all = useMutation({ mutationFn: () => api("/notifications/read-all", { method: "POST" }), onError: failed, onSettled: done });
  const list: any[] = q.data?.items ?? [], unread = q.data?.unread ?? null;
  // Links are paths inside this application. Anything else is ignored.
  const open = (n: any) => { if (!n.is_read) read.mutate(n.id); go(n.link); }, safe = (l?: string) => !!l && /^\/(?![\/\\])[^\s\\]*$/.test(l);
  const group = (title: string, items: any[]) => !!items.length && <Fragment key={title}><h2 style={{ fontSize: 13, padding: "14px 20px 6px", color: "var(--ink-3)" }}>{t(title)}</h2><ul className="divide">{items.map((n) => { const [I, l] = KIND[n.kind] ?? KIND.system; return (
    <li key={n.id} className="row top nt" style={{ padding: "14px 20px", gap: 14, background: n.is_read ? undefined : "var(--selected)" }}><span className="chan" style={/^(escalation|sla_breach)$/.test(n.kind) && !n.is_read ? { background: "var(--urgent-soft)", color: "var(--urgent-ink)", borderColor: "transparent" } : undefined}><I size={16} aria-hidden="true" /></span>
      <button type="button" className="grow ntmain" onClick={() => (safe(n.link) ? open(n) : !n.is_read && read.mutate(n.id))}><span className="row wrap g4"><b className="b">{t(n.title)}</b>{!n.is_read && <Badge tone="ai" icon={null}>New</Badge>}</span>{n.body && <span className="sec ntbody">{n.body}</span>}<span className="cap mut">{t(l)}, {when(utc(n.created_at))}</span></button>
      <div className="acts">{!n.is_read && <Button sm kind="quiet" disabled={read.isPending} onClick={() => read.mutate(n.id)}>Mark as read</Button>}</div></li>); })}</ul></Fragment>;
  return (
    <>
      <PageHead left={<Tabs label="Notifications" value={tab} onChange={(v) => { setTab(v); setPage(0); }} items={[["all", "All"], ["new", "Unread", unread]]} />}>{!!unread && <Button icon={CheckCheck} busy={all.isPending} onClick={() => all.mutate()}>Mark all as read</Button>}</PageHead>
      <Panel flush q={q} empty={!!q.data && !list.length && { icon: Bell, title: "You are up to date", text: tab === "new" ? "No unread notifications." : "New alerts about patients and tickets appear here." }}>{group("Today", list.filter((n) => isToday(utc(n.created_at))))}{group("Earlier", list.filter((n) => !isToday(utc(n.created_at))))}{(q.data?.total ?? 0) > 50 && <Pager page={page} pages={Math.ceil(q.data.total / 50)} busy={q.isFetching} onPage={setPage} />}</Panel>
    </>
  );
}

/* ---------- Marketing: shared schedule form. The API stores UTC. ---------- */
function Schedule({ title, busy, error, onClose, onSave }: { title: string; busy: boolean; error: unknown; onClose: () => void; onSave: (iso: string) => void }) {
  const min = new Date(Date.now() + 3600000 - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);
  return <FormDrawer title={title} submit="Schedule" busy={busy} error={error} onClose={onClose} onSubmit={(v) => onSave(new Date(v.at).toISOString().slice(0, 19))}><Field label="Date and time" hint="In the time zone of this computer."><Input name="at" type="datetime-local" required min={min} /></Field><Note tone="warn">Sending is simulated unless the server has been set up for real delivery.</Note></FormDrawer>;
}

/* ---------- Campaigns ---------- */
const CTYPE: [string, string][] = [["one_time", "One time"], ["recurring", "Recurring"], ["drip", "Series"]], CSTATES = ["draft", "pending_approval", "reviewed", "approved", "scheduled", "running", "completed"];
const ctype = (k: string) => CTYPE.find((x) => x[0] === k)?.[1] ?? words(k);
export function Campaigns() {
  const { t } = useApp(); const qc = useQueryClient(); const [status, setStatus] = useState(""); const [sel, setSel] = useState<string | null>(null); const [form, setForm] = useState<"" | "new" | "edit" | "when">(""); const [page, setPage] = useState(0);
  const q = useQuery({ queryKey: ["campaigns", status, page], refetchInterval: 15000, refetchOnMount: "always", queryFn: () => api(`/campaigns?limit=50&offset=${page * 50}${status ? `&status=${status}` : ""}`) }), list: any[] = q.data?.items ?? [], id = list.some((x) => x.id === sel) ? sel : list[0]?.id;
  const one = useQuery({ queryKey: ["campaigns", "one", id], refetchInterval: 15000, refetchOnMount: "always", queryFn: () => api(`/campaigns/${id}`), enabled: !!id }), c = one.data ?? list.find((x) => x.id === id), done = () => qc.invalidateQueries({ queryKey: ["campaigns"] });
  const act = useMutation({ mutationFn: (x: { to: string; body?: object }) => api(`/campaigns/${id}/${x.to}`, { method: "POST", body: x.body }), onSuccess: (_, x) => { toast(x.to === "cancel" ? "Campaign cancelled" : "Campaign updated"); setForm(""); }, onError: (e, x) => { if (x.to !== "schedule") failed(e); }, onSettled: done });
  const save = useMutation({ mutationFn: (v: Values) => { const body = { name: v.name.trim(), description: v.text.trim(), channel: v.channel, content: { text: v.message.trim(), text_fr: v.message_fr.trim() }, audience_filter: v.language ? { language: v.language } : {}, ...(form === "new" ? { campaign_type: v.type } : {}) }; return form === "new" ? api("/campaigns", { body }) : api(`/campaigns/${id}`, { method: "PUT", body }); }, onSuccess: (r) => { toast(form === "new" ? "Campaign created" : "Campaign saved"); setForm(""); setStatus(""); setSel(r.id); }, onSettled: done });
  const go = async (to: string, a: Parameters<typeof ask>[0]) => { if (await ask(a)) act.mutate({ to }); }, show = (f: "new" | "edit" | "when") => { save.reset(); act.reset(); setForm(f); };
  return (
    <>
      <Note tone="warn">Only patients who agreed to messages are written to. WhatsApp campaigns reach nobody in live use: use a broadcast with an approved template.</Note>
      <PageHead left={<Tabs label="Status" value={status} onChange={(v) => { setStatus(v); setPage(0); }} items={[["", "All"], ["draft", "Draft"], ["pending_approval", "Waiting for review"], ["reviewed", "Reviewed"], ["approved", "Approved"], ["scheduled", "Scheduled"], ["completed", "Completed"], ["failed", "Failed"], ["cancelled", "Cancelled"]]} />}><Button kind="primary" icon={Plus} onClick={() => show("new")}>New campaign</Button></PageHead>
      <div className="grid main-side">
        <Panel title="Campaigns" flush q={q} empty={!!q.data && !list.length && { icon: Megaphone, title: status ? "No campaigns with this status" : "No campaigns yet", text: "Prepare a message for a group of patients." }}><Table caption="Campaigns" rows={list} rowKey={(x) => x.id} onRow={(x) => setSel(x.id)} isOn={(x) => x.id === id} cols={[{ h: "Name", c: "main", s: (x) => x.name, v: (x) => <LinkButton onClick={() => setSel(x.id)}>{x.name}</LinkButton> }, { h: "Type", s: (x) => t(ctype(x.campaign_type)), v: (x) => t(ctype(x.campaign_type)) }, { h: "Channel", s: (x) => x.channel, v: (x) => <Channel value={x.channel} /> }, { h: "Scheduled", s: (x) => x.schedule_at, v: (x) => (x.schedule_at ? when(utc(x.schedule_at)) : <span className="mut">{t("Not set")}</span>) }, { h: "Status", c: "st", s: (x) => x.status, v: (x) => <Status value={x.status} /> }]} />
          {(page > 0 || list.length === 50) && <Pager page={page} more={list.length === 50} busy={q.isFetching} onPage={setPage} />}</Panel>
        {c && <Panel title={<>{c.name}</>} sub={ctype(c.campaign_type)}><div className="stack g16">
          {CSTATES.includes(c.status) ? <Steps list={["Draft", "Review", "Reviewed", "Approved", "Scheduled", c.status === "running" ? "Running" : "Done"]} at={Math.min(5, CSTATES.indexOf(c.status))} /> : <div><Status value={c.status} /></div>}
          {c.description && <p>{c.description}</p>}<KV rows={[["Reference", <span className="mono">{c.ref}</span>], ["Channel", <Channel value={c.channel} />], ["Scheduled", c.schedule_at ? when(utc(c.schedule_at)) : t("Not set")], ["Created", date(utc(c.created_at))]]} />
          {c.content?.text ? <p className="bub">{c.content.text}</p> : <Note tone="warn">Write the message before submitting it.</Note>}
          <ApprovalPanel base="/campaigns" id={c.id} status={c.status} refresh={done} />
          <Delivery base="/campaigns" id={c.id} />
          <div className="row wrap">
            {c.status === "draft" && <><Button kind="primary" disabled={act.isPending || !c.content?.text} onClick={() => go("submit", { title: "Submit this campaign for approval?", text: "A different person must review and approve it. Changing it afterwards cancels those approvals.", yes: "Submit for approval" })}>Submit for approval</Button></>}{["draft", "pending_approval", "reviewed", "approved", "scheduled"].includes(c.status) && <Button onClick={() => show("edit")}>Edit</Button>}
            {c.status === "approved" && <Button kind="primary" icon={CalendarDays} onClick={() => show("when")}>Schedule</Button>}
            {["draft", "pending_approval", "reviewed", "approved", "scheduled", "running"].includes(c.status) && <Button disabled={act.isPending} onClick={() => go("cancel", { title: "Cancel this campaign?", text: "A cancelled campaign cannot be started again.", yes: "Cancel campaign", danger: true })}>Cancel campaign</Button>}
          </div></div></Panel>}
      </div>
      {form === "when" && <Schedule title="Schedule campaign" busy={act.isPending} error={act.error} onClose={() => setForm("")} onSave={(at) => act.mutate({ to: "schedule", body: { schedule_at: at } })} />}
      {(form === "new" || form === "edit") && <FormDrawer title={form === "new" ? "New campaign" : "Edit campaign"} submit={form === "new" ? "Create campaign" : "Save"} busy={save.isPending} error={save.error} onClose={() => setForm("")} onSubmit={(v) => save.mutate(v)}><div className="form">
        <Field label="Campaign name" wide><Input name="name" required minLength={2} maxLength={200} defaultValue={form === "edit" ? c.name : ""} /></Field>{form === "new" && <Field label="Type"><Select name="type" opts={CTYPE} /></Field>}<Field label="Channel"><Select name="channel" defaultValue={form === "edit" ? c.channel : "email"} opts={["email", "sms", "whatsapp"].map((k): [string, string] => [k, CHANNELS[k].label])} /></Field><Field label="Message (English)" wide><Textarea name="message" required maxLength={1500} defaultValue={form === "edit" ? c.content?.text ?? "" : ""} /></Field><Field label="Message (French)" wide hint="Sent to patients who prefer French."><Textarea name="message_fr" maxLength={1500} defaultValue={form === "edit" ? c.content?.text_fr ?? "" : ""} /></Field><Field label="Send to"><Select name="language" opts={LANGUAGES} defaultValue={form === "edit" ? c.audience_filter?.language ?? "" : ""} /></Field><Field label="Description" wide><Textarea name="text" maxLength={4000} defaultValue={form === "edit" ? c.description : ""} /></Field></div></FormDrawer>}
    </>
  );
}

/* ---------- Email newsletters ---------- */
const TEMPLATES = ["blank", "hospital_news", "eye_health", "glaucoma", "cataract", "pediatric", "retina", "outreach", "world_sight_day", "events", "new_services", "conferences", "partners", "staff", "research"], NSTATES = ["draft", "pending_approval", "reviewed", "approved", "scheduled", "sent"];
function Newsletter({ n, act, when: plan }: { n: any; act: any; when: () => void }) {
  const [studio, setStudio] = useState(false); const { t } = useApp(); const qc = useQueryClient(); const [fr, setFr] = useState(false); const [html, setHtml] = useState(!!n.html_content && !n.text_content); const [live, setLive] = useState({ subject: n.subject, fr: n.subject_fr, text: n.text_content, html: n.html_content }); const [dirty, setDirty] = useState(false); const edit = n.status === "draft";
  const save = useMutation({ mutationFn: (v: Values) => api(`/newsletters/${n.id}`, { method: "PUT", body: { name: v.name.trim(), subject: v.subject.trim(), subject_fr: v.fr.trim(), preheader: v.pre.trim(), template_key: v.template, text_content: v.text, html_content: v.html, audience_filter: v.language ? { language: v.language } : {} } }), onSuccess: () => { toast("Newsletter saved"); setDirty(false); }, onSettled: () => qc.invalidateQueries({ queryKey: ["newsletters"] }) });
  const go = async (to: string, a: Parameters<typeof ask>[0]) => { if (await ask(a)) act.mutate({ id: n.id, to }); }, set = (k: string) => (e: { target: { value: string } }) => setLive((x) => ({ ...x, [k]: e.target.value }));
  return (
    <div className="grid c2">
      {studio && <Studio id={n.id} onClose={() => { setStudio(false); qc.invalidateQueries({ queryKey: ["newsletters"] }); }} />}
      <Panel title={edit ? "Edit newsletter" : <>{n.name}</>} sub={edit ? <>{n.name}</> : undefined}><div className="stack g16">
        <Steps list={["Draft", "Review", "Reviewed", "Approved", "Scheduled", "Sent"]} at={Math.max(0, NSTATES.indexOf(n.status === "sending" ? "scheduled" : n.status))} />
        {edit ? <Form className="form" guard error={save.error} onEdit={() => { save.reset(); setDirty(true); }} onSubmit={(v) => save.mutate(v)}>
          <Field label="Name"><Input name="name" required minLength={2} maxLength={200} defaultValue={n.name} /></Field><Field label="Template"><Select name="template" opts={TEMPLATES} defaultValue={n.template_key} /></Field>
          <Field label="Subject (English)" wide><Input name="subject" required maxLength={300} defaultValue={n.subject} onChange={set("subject")} /></Field><Field label="Subject (French)" wide><Input name="fr" maxLength={300} defaultValue={n.subject_fr} onChange={set("fr")} /></Field><Field label="Preview text" wide hint="Shown after the subject in the inbox."><Input name="pre" maxLength={300} defaultValue={n.preheader} /></Field><Field label="Send to" wide><Select name="language" opts={LANGUAGES} defaultValue={n.audience_filter?.language ?? ""} /></Field>
          {n.has_design ? <div className="w2"><Note>This newsletter was designed in the studio. Open the studio to change its content.</Note></div> : <Field label="Content" wide hint="Plain text. Used by every email program."><Textarea name="text" rows={9} defaultValue={n.text_content} onChange={set("text")} /></Field>}
          <div className="w2" hidden={!html || n.has_design}><Field label="HTML version" hint="Optional. Used by email programs that show pictures and layout."><Textarea name="html" rows={7} className="mono" spellCheck={false} defaultValue={n.html_content} onChange={set("html")} /></Field></div>
          <div className="row wrap w2"><Button type="submit" kind={dirty ? "primary" : undefined} busy={save.isPending}>Save</Button><Button disabled={dirty} title={dirty ? "Save your changes first" : undefined} onClick={() => setStudio(true)}>{n.has_design ? "Open the studio" : "Design in the studio"}</Button><Button kind={dirty ? undefined : "primary"} disabled={dirty || act.isPending} title={dirty ? "Save your changes first" : undefined} onClick={() => go("submit", { title: "Submit this newsletter for review?", text: "You cannot edit it while it is being checked.", yes: "Submit for review" })}>Submit for review</Button><Button kind="primary" disabled={dirty || act.isPending} title={dirty ? "Save your changes first" : undefined} onClick={() => go("send-now", { title: "Send this newsletter now?", text: "It will be queued for immediate delivery to all eligible contacts.", yes: "Send now" })}>Send now</Button>{!html && <Button kind="quiet" onClick={() => setHtml(true)}>Add HTML version</Button>}
            <Button kind="quiet" disabled={act.isPending} onClick={() => go("delete", { title: "Delete this newsletter?", text: "The draft is removed for good.", yes: "Delete", danger: true })}>Delete</Button></div>
        </Form> : <><KV rows={[["Subject (English)", n.subject], ["Subject (French)", n.subject_fr], ["Preview text", n.preheader], ["Template", t(words(n.template_key))], ["Created", date(utc(n.created_at))], !!n.schedule_at && ["Scheduled", when(utc(n.schedule_at))]]} />
          <ApprovalPanel base="/newsletters" id={n.id} status={n.status} refresh={() => qc.invalidateQueries({ queryKey: ["newsletters"] })} />{n.status === "approved" && <div><Button kind="primary" icon={CalendarDays} onClick={plan}>Schedule</Button></div>}
          {["draft", "pending_approval", "reviewed", "approved", "scheduled", "sending"].includes(n.status) && <div><Button disabled={act.isPending} onClick={() => go("cancel", { title: "Cancel this newsletter?", text: "A cancelled newsletter cannot be started again.", yes: "Cancel newsletter", danger: true })}>Cancel newsletter</Button></div>}</>}
        <Delivery base="/newsletters" id={n.id} />
      </div></Panel>
      <Panel title="Preview" acts={<Tabs label="Preview language" value={fr ? "fr" : "en"} onChange={(v) => setFr(v === "fr")} items={[["en", "English"], ["fr", "French"]]} />}>
        <div className="mailprev"><header>MICEI</header><div><b style={{ display: "block", fontSize: 20, lineHeight: "26px", marginBottom: 12 }}>{(fr ? live.fr : live.subject) || <span className="mut">{t("No subject yet")}</span>}</b>
          {live.html ? <iframe title={t("Newsletter content")} sandbox="" srcDoc={live.html} style={{ width: "100%", height: 340, border: 0, background: "#fff" }} /> : <span>{live.text || <span className="mut">{t("Nothing written yet")}</span>}</span>}</div><footer>Magrabi ICO Cameroon Eye Institute</footer></div>
        {fr && <p className="small mut" style={{ marginTop: 8 }}>{t("Only the subject has a French version.")}</p>}
      </Panel>
    </div>
  );
}
export function EmailNewsletter() {
  const { t } = useApp(); const qc = useQueryClient(); const [sel, setSel] = useState<string | null>(null); const [form, setForm] = useState<"" | "new" | "when">(""); const [page, setPage] = useState(0);
  const q = useQuery({ queryKey: ["newsletters", page], refetchInterval: 15000, refetchOnMount: "always", queryFn: () => api(`/newsletters?limit=50&offset=${page * 50}`) }), list: any[] = q.data?.items ?? [], n = list.find((x) => x.id === sel) ?? list[0], done = () => qc.invalidateQueries({ queryKey: ["newsletters"] });
  const act = useMutation({ mutationFn: (x: { id: string; to: string; body?: object }) => (x.to === "delete" ? api(`/newsletters/${x.id}`, { method: "DELETE" }) : api(`/newsletters/${x.id}/${x.to}`, { method: "POST", body: x.body })), onSuccess: (_, x) => { toast(x.to === "delete" ? "Newsletter deleted" : x.to === "cancel" ? "Newsletter cancelled" : "Newsletter updated"); setForm(""); }, onError: (e, x) => { if (x.to !== "schedule") failed(e); }, onSettled: done });
  const add = useMutation({ mutationFn: (v: Values) => api("/newsletters", { body: { name: v.name.trim(), template_key: v.template, subject: v.subject.trim() } }), onSuccess: (r) => { toast("Newsletter created"); setForm(""); setPage(0); setSel(r.id); }, onSettled: done });
  return (
    <>
      <Note tone="warn" icon={Mail}>Only patients who agreed to news by email, and who have not unsubscribed or bounced, receive it. Opens and clicks are not tracked. With no mail provider connected, nothing is delivered to anyone.</Note>
      <PageHead><Button kind="primary" icon={Plus} onClick={() => { add.reset(); setForm("new"); }}>New newsletter</Button></PageHead>
      <Panel title="Newsletters" flush q={q} n={4} empty={!!q.data && !list.length && { icon: Mail, title: "No newsletters yet", text: "Write the first one." }}><Table caption="Newsletters" rows={list} rowKey={(x) => x.id} onRow={(x) => setSel(x.id)} isOn={(x) => x.id === n?.id} cols={[{ h: "Name", c: "main", s: (x) => x.name, v: (x) => <LinkButton onClick={() => setSel(x.id)}>{x.name}</LinkButton> }, { h: "Subject", s: (x) => x.subject, v: (x) => x.subject }, { h: "Sent to", c: "n", s: (x) => x.sent_count, v: (x) => (x.sent_count ? num(x.sent_count) : "–") }, { h: "Status", c: "st", s: (x) => x.status, v: (x) => <Status value={x.status} /> }]} />
        {(page > 0 || list.length === 50) && <Pager page={page} more={list.length === 50} busy={q.isFetching} onPage={setPage} />}</Panel>
      <SuppressionList />
      {n && <Newsletter key={n.id + n.status} n={n} act={act} when={() => { act.reset(); setForm("when"); }} />}
      {form === "when" && <Schedule title="Schedule newsletter" busy={act.isPending} error={act.error} onClose={() => setForm("")} onSave={(at) => act.mutate({ id: n.id, to: "schedule", body: { schedule_at: at } })} />}
      {form === "new" && <FormDrawer title="New newsletter" submit="Create" busy={add.isPending} error={add.error} onClose={() => setForm("")} onSubmit={(v) => add.mutate(v)}><Field label="Name"><Input name="name" required minLength={2} maxLength={200} /></Field><Field label="Template" hint="A label for the subject. It does not fill in the content."><Select name="template" opts={TEMPLATES} /></Field><Field label="Subject (English)"><Input name="subject" required maxLength={300} /></Field></FormDrawer>}
    </>
  );
}

/* ---------- WhatsApp broadcasts ---------- */
export function WhatsAppBroadcasts() {
  const { t, lang } = useApp(); const qc = useQueryClient(); const [tab, setTab] = useState<"b" | "t" | "d">("b"); const [sel, setSel] = useState<string | null>(null); const [form, setForm] = useState<"" | "new" | { id: string }>("");
  const tq = useQuery({ queryKey: ["wa", "templates"], queryFn: () => api("/whatsapp/templates") }), bq = useQuery({ queryKey: ["wa", "broadcasts"], refetchInterval: 15000, refetchOnMount: "always", queryFn: () => api("/whatsapp/broadcasts?limit=200") }), set = useQuery({ queryKey: ["settings"], queryFn: () => api("/settings") });
  const T: any[] = tq.data?.items ?? [], B: any[] = bq.data?.items ?? [], x = T.find((k) => k.id === sel) ?? T.find((k) => k.id === B[0]?.template_id) ?? T[0], done = () => qc.invalidateQueries({ queryKey: ["wa"] }), live = set.data?.environment?.whatsapp_live_enabled;
  const usable = T.filter((k) => /^approved$/i.test(k.status));
  const sync = useMutation({ mutationFn: () => api("/whatsapp/templates/sync", { method: "POST" }), onSuccess: (r) => (r.ok ? toast("Templates updated") : toast(r.message ?? "The templates were not updated", true)), onError: failed, onSettled: done });
  const act = useMutation({ mutationFn: (v: { id: string; to: string; body?: object }) => api(`/whatsapp/broadcasts/${v.id}/${v.to}`, { method: "POST", body: v.body }), onSuccess: (_, v) => { toast(v.to === "submit" ? "Submitted for approval" : v.to === "approve" ? "Broadcast approved" : v.to === "cancel" ? "Broadcast cancelled" : "Broadcast scheduled"); setForm(""); }, onError: (e, v) => { if (v.to !== "schedule") failed(e); }, onSettled: done });
  const add = useMutation({ mutationFn: (v: Values) => api("/whatsapp/broadcasts", { body: { name: v.name.trim(), template_id: v.template } }), onSuccess: (r) => { toast("Broadcast created"); setForm(""); setTab("b"); setSel(r.template_id); }, onSettled: done });
  const go = async (id: string, to: string, a: Parameters<typeof ask>[0]) => { if (await ask(a)) act.mutate({ id, to }); }, n0 = (v: number) => (v ? num(v) : "–");
  return (
    <>
      {set.data && !live && <Note tone="warn">WhatsApp is not connected. Broadcasts can be prepared, but they reach nobody.</Note>}
      <PageHead left={<Tabs label="View" value={tab} onChange={setTab} items={[["b", "Broadcasts", bq.data ? B.length : null], ["t", "Templates", tq.data ? T.length : null], ["d", "Designs", 30]]} />}><Button icon={RefreshCw} busy={sync.isPending} onClick={() => sync.mutate()}>Update templates</Button><Button kind="primary" icon={Plus} onClick={() => { add.reset(); setForm("new"); }}>New broadcast</Button></PageHead>
      {tab === "d" ? <WhatsAppDesigns /> : <div className="grid main-side">
        {tab === "b" ? <Panel title="Broadcasts" flush q={bq} empty={!!bq.data && !B.length && { icon: Send, title: "No broadcasts yet", text: "Send one approved template to a group." }}><Table caption="Broadcasts" rows={B} rowKey={(b) => b.id} isOn={(b) => b.template_id === x?.id} cols={[{ h: "Name", c: "main", s: (b) => b.name, v: (b) => <div><LinkButton onClick={() => setSel(b.template_id)}>{b.name}</LinkButton><div className="cap mut mono" style={{ fontWeight: 400 }}>{b.template_name}</div></div> }, { h: "Recipients", c: "n", s: (b) => b.recipient_count, v: (b) => num(b.recipient_count) }, { h: "Delivered", c: "n", s: (b) => b.delivered_count, v: (b) => n0(b.delivered_count) }, { h: "Read", c: "n", s: (b) => b.read_count, v: (b) => n0(b.read_count) }, { h: "Failed", c: "n", s: (b) => b.failed_count, v: (b) => n0(b.failed_count) }, { h: "Status", c: "st", s: (b) => b.status, v: (b) => <div><Status value={b.status} />{b.schedule_at && <div className="cap mut">{when(utc(b.schedule_at))}</div>}</div> },
          { h: "", c: "ac", v: (b) => /draft|pending_approval|reviewed|approved|scheduled/.test(b.status) && <div className="acts">{b.status === "draft" && <Button sm disabled={act.isPending} onClick={() => go(b.id, "submit", { title: "Submit this broadcast for approval?", text: "A different person must review and approve it. Changing it afterwards cancels those approvals.", yes: "Submit for approval" })}>Submit</Button>}{b.status === "approved" && <Button sm onClick={() => { act.reset(); setForm({ id: b.id }); }}>Schedule</Button>}<Button sm kind="quiet" disabled={act.isPending} onClick={() => go(b.id, "cancel", { title: "Cancel this broadcast?", text: "A cancelled broadcast cannot be started again.", yes: "Cancel broadcast", danger: true })}>Cancel</Button></div> }]} /></Panel>
          : <Panel title="Message templates" sub="Copied from WhatsApp. Templates are written and approved there." flush q={tq} empty={!!tq.data && !T.length && { icon: FileText, title: "No templates copied yet", text: "This needs WhatsApp Business access." }}><Table caption="Message templates" rows={T} rowKey={(k) => k.id} onRow={(k) => setSel(k.id)} isOn={(k) => k.id === x?.id} cols={[{ h: "Name", c: "main", s: (k) => k.name, v: (k) => <LinkButton onClick={() => setSel(k.id)}>{k.name}</LinkButton> }, { h: "Language", s: (k) => k.language, v: (k) => (/^fr/.test(k.language) ? t("French") : /^en/.test(k.language) ? t("English") : k.language) }, { h: "Category", s: (k) => k.category, v: (k) => t(words(String(k.category).toLowerCase())) }, { h: "Copied", s: (k) => k.synced_at, v: (k) => (k.synced_at ? when(utc(k.synced_at)) : "–") }, { h: "Status", c: "st", s: (k) => k.status, v: (k) => <Status value={String(k.status).toLowerCase()} /> }]} /></Panel>}
        <Panel title="Message preview" sub={x && <span className="mono">{x.name}</span>} q={tq} empty={!!tq.data && !x && { icon: MessageCircle, title: "Nothing to preview", text: "Templates appear here after they are copied from WhatsApp." }}>{x && <div className="phone"><header><span className="mark" style={{ width: 30, height: 30 }}><Eye size={18} aria-hidden="true" /></span><b className="b">MICEI</b></header><div><div className="bub" style={{ fontSize: 14, lineHeight: "20px" }} lang={/^fr/.test(x.language) ? "fr" : lang}>{[x.header, x.body_text, x.footer].filter(Boolean).join("\n\n")}</div></div></div>}{x && B.filter((b) => b.template_id === x.id).map((b) => <div key={b.id} className="stack g8" style={{ marginTop: 12 }}><b className="b">{b.name}</b><ApprovalPanel base="/whatsapp/broadcasts" id={b.id} status={b.status} refresh={done} /><Delivery base="/whatsapp/broadcasts" id={b.id} /></div>)}</Panel>
      </div>}
      {typeof form === "object" && <Schedule title="Schedule broadcast" busy={act.isPending} error={act.error} onClose={() => setForm("")} onSave={(at) => act.mutate({ id: form.id, to: "schedule", body: { schedule_at: at } })} />}
      {form === "new" && <FormDrawer title="New broadcast" submit="Create broadcast" busy={add.isPending} error={add.error} onClose={() => setForm("")} onSubmit={(v) => add.mutate(v)}><Field label="Broadcast name"><Input name="name" required minLength={2} maxLength={200} /></Field><Field label="Template" hint="Only approved templates can be used."><Select name="template" raw required opts={[["", t(usable.length ? "Select a template" : "No approved template yet")], ...usable.map((k): [string, string] => [k.id, `${k.name} (${k.language})`])]} /></Field></FormDrawer>}
    </>
  );
}

/* ---------- Web chat ---------- */
export function WebChat() {
  const { t } = useApp(); const qc = useQueryClient(); const [fr, setFr] = useState(true); const origin = window.location.origin;
  const q = useQuery({ queryKey: ["settings"], queryFn: () => api("/settings") }), on = !!q.data?.values?.webchat_enabled;
  const set = useMutation({ mutationFn: (value: boolean) => api("/settings/webchat_enabled", { method: "PUT", body: { value } }), onSuccess: (_, v) => toast(v ? "Website chat is on" : "Website chat is off"), onError: failed, onSettled: () => qc.invalidateQueries({ queryKey: ["settings"] }) });
  const code = `<script src="${origin}/widget.js"\n  data-api="${origin}"\n  data-lang="${fr ? "fr" : "en"}" defer></script>`;
  const flip = async () => { if (await ask({ title: on ? "Turn off website chat?" : "Turn on website chat?", text: on ? "Visitors will not be able to start a chat." : "Visitors will be able to start a chat now.", yes: on ? "Turn off website chat" : "Turn on website chat", danger: on })) set.mutate(!on); };
  const copy = async () => { try { await navigator.clipboard.writeText(code); toast("Code copied"); } catch { toast("Copying is blocked. Select the code and copy it.", true); } };
  return (
    <div className="grid main-side">
      <div className="stack g16">
        <Panel title="Website chat" q={q} n={4} acts={q.data && <Badge tone={on ? "ok" : "bad"}>{on ? "On" : "Off"}</Badge>}><div className="stack g16"><p className="sec">{t(on ? "Visitors can write to you from the hospital website." : "Visitors see a message that chat is not available.")}</p><div><Button kind={on ? "danger" : "primary"} busy={set.isPending} onClick={flip}>{on ? "Turn off website chat" : "Turn on website chat"}</Button></div>
          <ul className="stack g8 small sec">{["Visitors accept the privacy notice before their first message.", "A chat can send 15 messages a minute. An address can start 10 chats an hour.", "Viewing, cancelling or moving an appointment is passed to staff."].map((x) => <li key={x} className="row top"><Check size={16} aria-hidden="true" /><span>{t(x)}</span></li>)}</ul></div></Panel>
        <Panel title="Add chat to the website" sub="Paste this before the closing body tag of each page."><div className="stack"><pre className="code" tabIndex={0} aria-label={t("Website code")}>{code}</pre><div className="row wrap"><Button icon={Copy} onClick={copy}>Copy code</Button><Tabs label="Chat language" value={fr ? "fr" : "en"} onChange={(v) => setFr(v === "fr")} items={[["fr", "French"], ["en", "English"]]} /><a className="btn quiet" href="/widget-demo.html" target="_blank" rel="noreferrer">{t("Open a test page")}</a></div><p className="small mut">{t("Use the public address of this platform, and add the website to the list of allowed origins.")}</p></div></Panel>
      </div>
      <Panel title="How it looks" sub="An example, not a real conversation"><div className="phone" lang={fr ? "fr" : "en"}><header><span className="mark" style={{ width: 30, height: 30 }}><Eye size={18} aria-hidden="true" /></span><div><b className="b" style={{ display: "block" }}>MICEI</b><span className="cap" style={{ color: "#C3D0DE" }}>{fr ? "Assistant IA" : "AI assistant"}</span></div></header><div>{on || !q.data ? <div className="msg ai"><div className="bub" style={{ fontSize: 14, lineHeight: "20px" }}>{fr ? "Bonjour. Comment puis-je vous aider ?" : "Hello. How can I help you?"}</div></div> : <p className="sec">{fr ? "Le chat n’est pas disponible." : "Chat is not available."}</p>}</div></div></Panel>
    </div>
  );
}

/* ---------- Automation ---------- */
export function Automation() {
  const { t } = useApp(); const qc = useQueryClient(); const q = useQuery({ queryKey: ["automation"], queryFn: () => api("/automation"), refetchInterval: 60000 }); const [rem, setRem] = useState<boolean | null>(null);
  const s = q.data?.settings, runs: any[] = q.data?.runs ?? [], live = q.data?.whatsapp_live, on = rem ?? !!s?.reminders_enabled, done = () => qc.invalidateQueries({ queryKey: ["automation"] });
  const save = useMutation({ mutationFn: (v: Values) => api("/automation/settings", { method: "PUT", body: { reminders_enabled: v.reminders, survey_enabled: v.survey, ticket_notifications_enabled: v.tickets, whatsapp_reminder_template: v.template.trim(), reminder_offsets_hours: v.offsets.trim() ? v.offsets.split(",").map(Number) : [] } }), onSuccess: () => toast("Settings saved"), onSettled: done });
  const run = useMutation({ mutationFn: () => api("/automation/run", { method: "POST" }), onSuccess: (r) => toast(t(live ? "{a} reminders sent, {b} skipped" : "{a} reminders simulated, {b} skipped", { a: r.reminders, b: r.skipped })), onError: failed, onSettled: done });
  return (
    <>
      <PageHead left={q.data && <p className="small">{t(q.data.scheduler_in_process ? "Reminders are checked every minute." : "Reminders are checked by a separate program on the server.")} {t(live ? "WhatsApp messages are really sent." : "WhatsApp is not connected, so messages are simulated.")}</p>}><Button icon={Play} busy={run.isPending} disabled={!q.data || save.isPending} onClick={async () => { if (await ask({ title: "Send the reminders that are due?", text: live ? "Patients will receive real WhatsApp messages." : "WhatsApp is not connected, so they will be simulated.", yes: "Send reminders now" })) run.mutate(); }}>Send reminders now</Button></PageHead>
      <div className="grid main-side">
        <Panel title="What was sent" sub={live ? "The latest 100." : "The latest 100. Messages are simulated."} flush q={q} empty={!!q.data && !runs.length && { icon: Workflow, title: "Nothing sent yet", text: "Reminders and surveys appear here." }}><Table caption="What was sent" rows={runs} rowKey={(r) => r.id} cols={[{ h: "Message", c: "main", s: (r) => r.kind, v: (r) => t(words(r.kind)) }, { h: "For", s: (r) => r.target_ref, v: (r) => <span className="mono">{r.target_ref}</span> }, { h: "Time", s: (r) => r.created_at, v: (r) => when(utc(r.created_at)) }, { h: "Result", c: "st", s: (r) => r.status, v: (r) => <Status value={r.status} /> }]} /></Panel>
        <Panel title="Automatic messages" q={q} n={8}>{s && <Form guard className="stack g20" error={save.error} onEdit={save.reset} onSubmit={(v) => save.mutate(v)}>
          <Toggle name="reminders" label="Appointment reminders" hint="Sent on WhatsApp before each appointment." defaultChecked={s.reminders_enabled} onChange={(e) => setRem(e.target.checked)} />
          <Field label="Hours before the appointment" hint="Up to five values from 1 to 168, separated by commas. Example: 24, 2"><Input name="offsets" required={on} pattern="[0-9]{1,3}( *, *[0-9]{1,3}){0,4}" defaultValue={(s.reminder_offsets_hours ?? []).join(", ")} /></Field>
          <Field label="WhatsApp template" hint="Needed when the patient has not written in the last 24 hours. Without it, those reminders are skipped."><Input name="template" maxLength={100} pattern="[a-z0-9_]*" defaultValue={s.whatsapp_reminder_template} /></Field>
          <Toggle name="survey" label="Satisfaction survey" hint="Asks for a rating from 1 to 5 when a conversation is resolved." defaultChecked={s.survey_enabled} /><Toggle name="tickets" label="Complaint updates" hint="Tells the patient when the status of a complaint changes." defaultChecked={s.ticket_notifications_enabled} />
          <div><Button type="submit" kind="primary" busy={save.isPending}>Save</Button></div></Form>}</Panel>
      </div>
    </>
  );
}

/* ---------- Reports ---------- */
const RCOLS: Record<string, string> = { conversations: "Conversations", ai_contained: "Handled by AI alone", escalated: "Escalated", human_resolved: "Resolved by staff", appointments_booked: "Appointments booked", appointments_cancelled: "Appointments cancelled", tickets_opened: "Tickets opened", tickets_resolved: "Tickets resolved", survey_responses: "Survey responses", avg_satisfaction: "Average rating", est_ai_cost_usd: "AI cost (USD)" };
const RCHANNEL: [string, string][] = [["", "All channels"], ...["whatsapp", "webchat", "voice", "sms"].map((c): [string, string] => [c, CHANNELS[c].label])];
export function Reports() {
  const { t, lang } = useApp(); const [per, setPer] = useState("weekly"); const [days, setDays] = useState(30); const [channel, setChannel] = useState(""); const [busy, setBusy] = useState("");
  const url = `/reports/operational?period=${per}&days=${days}${channel ? `&channel=${channel}` : ""}`, q = useQuery({ queryKey: ["report", per, days, channel], queryFn: () => api(url) }), fb = useQuery({ queryKey: ["feedback", "summary"], queryFn: () => api("/feedback?limit=1") });
  const name = (p: string) => { const w = /^(\d{4})-W(\d\d)$/.exec(p); if (w) return t("Week {a}, {b}", { a: Number(w[2]), b: w[1] }); if (/^\d{4}-\d\d$/.test(p)) return date(new Date(p + "-15T12:00:00"), { month: "long", year: "numeric" }); if (/^\d{4}-\d\d-\d\d$/.test(p)) return date(new Date(p + "T12:00:00")); return p; };
  const rows: any[] = [...(q.data?.rows ?? [])].sort((a, b) => String(a.period).localeCompare(String(b.period))), F = fb.data, last = rows.slice(-31);
  const get = async (f: string) => { setBusy(f); try { await download(`${url}&format=${f}`, `micei-${per}-report.${f}`); toast(t("{x} downloaded", { x: f.toUpperCase() })); } catch (e) { failed(e); } finally { setBusy(""); } };
  const nothing = !!q.data && !rows.length && { icon: BarChart3, title: "No activity in this period", text: "Choose a longer period." };
  return (
    <>
      <PageHead active={(channel ? 1 : 0) + (per !== "weekly" ? 1 : 0) + (days !== 30 ? 1 : 0)} sheet={<><Select fit label="Channel" opts={RCHANNEL} value={channel} onChange={(e) => setChannel(e.target.value)} /><Select fit label="Group by" opts={["daily", "weekly", "monthly", "annual"]} value={per} onChange={(e) => setPer(e.target.value)} /><Select fit label="Period" opts={[[7, "Last 7 days"], [30, "Last 30 days"], [90, "Last 90 days"], [365, "Last 12 months"], [1825, "Last 5 years"]]} value={days} onChange={(e) => setDays(Number(e.target.value))} /></>}>
        {["csv", "xlsx", "pdf"].map((f) => <Button key={f} icon={Download} busy={busy === f} disabled={!!busy || !rows.length} onClick={() => get(f)}><>{f.toUpperCase()}</></Button>)}</PageHead>
      <Panel title="Conversations" sub={rows.length > 31 ? "The latest 31 rows of the report below." : "Same rows as the report below."} q={q} empty={nothing}><Columns data={last.map((r) => ({ label: name(r.period), tip: name(r.period), v: r.conversations }))} height={180} label="Conversations" /></Panel>
      <Panel title="Activity report" sub={q.data?.app_mode === "demo" ? "Includes demonstration data. The files contain the same columns." : "The files contain the same columns."} flush q={q} empty={nothing}><Table caption="Activity report" key={lang} cards={false} filter={false} rows={[...rows].reverse()} rowKey={(r) => r.period} cols={[{ h: "Period", c: "main", s: (r) => r.period, v: (r) => name(r.period) }, ...(q.data?.columns ?? []).map((c: any) => ({ h: RCOLS[c.key] ?? c.label, c: "n" as const, s: (r: any) => r[c.key], v: (r: any) => (r[c.key] == null ? "–" : c.key === "avg_satisfaction" ? dec(r[c.key]) : num(r[c.key], { maximumFractionDigits: 4 })) }))]} /></Panel>
      <div className="grid c2 eq">
        <Panel title="Patient ratings" sub={F && t("All time, {n} responses", { n: num(F.responses) })} q={fb} empty={!!F && !F.responses && { icon: Star, title: "No ratings yet", text: "Ratings appear after the first survey." }}>{F && <div className="stack g16"><div className="row"><b style={{ fontSize: 32, lineHeight: "38px" }} className="b num">{dec(F.average)}</b><Stars n={F.average ?? 0} /></div><Bars rows={[5, 4, 3, 2, 1].map((k) => ({ label: t(k === 1 ? "1 star" : "{n} stars", { n: k }), v: F.distribution[k] ?? 0 }))} label="Ratings" width={70} /></div>}</Panel>
        <Panel title="Not in this report yet"><ul className="stack g8 sec">{["Work done by each member of staff", "Missed calls, handling time and waiting time", "Use of the knowledge base", "Reports sent by email"].map((x) => <li key={x} className="row"><Minus size={16} aria-hidden="true" />{t(x)}</li>)}</ul></Panel>
      </div>
    </>
  );
}

/* ---------- Backups ---------- */
export function Backups() {
  const { t } = useApp(); const qc = useQueryClient(); const q = useQuery({ queryKey: ["backups"], queryFn: () => api("/backups") }), list: any[] = q.data?.items ?? [], done = () => { qc.invalidateQueries({ queryKey: ["backups"] }); qc.invalidateQueries({ queryKey: ["health"] }); };
  const run = useMutation({ mutationFn: () => api("/backups/run", { method: "POST" }), onSuccess: () => toast("Backup created"), onError: failed, onSettled: done }), verify = useMutation({ mutationFn: (id: string) => api(`/backups/${id}/verify`, { method: "POST" }), onSuccess: (r) => (r.ok ? toast("Backup verified") : toast(r.detail ?? r.error ?? "The file did not pass the check", true)), onError: failed, onSettled: done });
  const rehearse = useMutation({ mutationFn: (id: string) => api(`/backups/${id}/rehearse-restore`, { method: "POST" }), onSuccess: (r) => (r.ok ? toast("Restore test passed. The backup matches.") : toast(r.error ?? "The restore test found differences", true)), onError: failed, onSettled: done }),
    restore = useMutation({ mutationFn: (id: string) => api(`/backups/${id}/restore`, { method: "POST", body: { confirm: "RESTORE" } }), onSuccess: (r) => { toast("Restore complete. Sign in again if asked."); window.setTimeout(() => window.location.reload(), 2500); }, onError: failed, onSettled: done }),
    makeKey = useMutation({ mutationFn: () => api("/backups/new-key", { method: "POST" }), onSuccess: (r) => { void ask({ title: "Your backup key", text: `Copy it now and keep a copy somewhere safe. It is not saved here. In Render, open Environment, add BACKUP_KEY with this value, save, and wait for the redeploy. Key: ${r.key}`, yes: "I have copied it" }); }, onError: failed }),
    getFile = async (b: any) => { try { await download(`/backups/${b.id}/download`, b.filename); } catch (e: any) { toast(e?.message ?? "Download failed", true); } },
    startRestore = async (b: any) => { if (!(await ask({ title: "Restore this backup?", text: "ALL current data (conversations, patients, settings) is replaced by the data in this backup. Anything newer than the backup is lost. A safety backup of the current data is made first, and the file is tested before anything changes.", yes: "Continue", danger: true }))) return; if (await ask({ title: "Last check", text: "Replace everything with this backup? This cannot be undone, except by restoring the safety backup.", yes: "Replace all data now", danger: true })) restore.mutate(b.id); },
    good = list.find((b) => b.status === "verified"), size = (n: number) => (n ? (n < 1048576 ? `${num(Math.round(n / 1024))} ${t("KB")}` : `${dec(n / 1048576)} ${t("MB")}`) : "–");
  return (
    <>
      {q.data && !q.data.key_configured && <Note tone="bad">Backups cannot be created, because BACKUP_KEY is not set. Set it on the server, restart the server, and keep a copy of the key in another place. <Button sm busy={makeKey.isPending} onClick={() => makeKey.mutate()}>Make a key</Button></Note>}
      <PageHead><Button kind="primary" icon={DatabaseBackup} busy={run.isPending} disabled={!q.data?.key_configured} onClick={async () => { if (await ask({ title: "Create a backup now?", text: "All data is exported and encrypted. This can take a minute.", yes: "Create backup" })) run.mutate(); }}>Create backup now</Button></PageHead>
      <Kpis small q={q} items={[{ label: "Last verified backup", value: good ? date(utc(good.created_at), { day: "numeric", month: "short" }) : "–", sub: good ? when(utc(good.created_at)) : t("No file has been verified") }, { label: "Backups kept", value: num(list.filter((b) => b.status !== "failed").length) }, { label: "Failed", value: num(list.filter((b) => b.status === "failed").length) }]} />
      <Panel title="Backup files" sub={q.data && <>{t("Encrypted. Verify a file to be sure it can be restored.")} <span className="mono" style={{ overflowWrap: "anywhere" }}>{q.data.directory}</span></>} flush q={q} empty={!!q.data && !list.length && { icon: DatabaseBackup, title: "No backups yet", text: "Create the first backup now." }}><Table caption="Backup files" rows={list} rowKey={(b) => b.id} cols={[{ h: "Created", c: "main", s: (b) => b.created_at, v: (b) => when(utc(b.created_at)) }, { h: "File", s: (b) => b.filename, v: (b) => <span className="mono">{b.filename}</span> }, { h: "Size", c: "n", s: (b) => b.size_bytes, v: (b) => size(b.size_bytes) }, { h: "Checksum", v: (b) => (b.sha256 ? <span className="mono" title={b.sha256}>{b.sha256.slice(0, 16)}…</span> : "–") }, { h: "Status", c: "st", s: (b) => b.status, v: (b) => <div>{b.status === "verified" || b.status === "failed" ? <Status value={b.status} /> : <Badge tone="warn">Not verified</Badge>}{b.status === "failed" && b.detail && <div className="cap mut">{b.detail}</div>}</div> }, { h: "", c: "ac", v: (b) => b.status !== "failed" && <div className="acts"><Button sm disabled={verify.isPending} onClick={() => verify.mutate(b.id)}>{b.status === "verified" ? "Verify again" : "Verify"}</Button><Button sm onClick={() => getFile(b)}>Download</Button><Button sm disabled={rehearse.isPending} onClick={() => rehearse.mutate(b.id)}>Test restore</Button><Button sm kind="danger" disabled={restore.isPending} onClick={() => startRestore(b)}>Restore</Button></div> }]} /></Panel>
      <Note>Backups are not yet made on a schedule or copied to another place. Test restore checks a backup in a scratch copy and changes nothing. Restore replaces all current data and makes a safety backup first. On the free Render plan the backup files are lost when the service restarts, so download or copy important ones.</Note>
    </>
  );
}

/* ---------- My account ---------- */
/** A short device name from the browser's own description, e.g. "Chrome on Windows". */
function deviceOf(ua: string): string {
  const browser = /Edg\//.test(ua) ? "Edge" : /OPR\/|Opera/.test(ua) ? "Opera" : /Firefox\//.test(ua) ? "Firefox" : /Chrome\//.test(ua) ? "Chrome" : /Safari\//.test(ua) ? "Safari" : "";
  const system = /Windows/.test(ua) ? "Windows" : /Android/.test(ua) ? "Android" : /iPhone|iPad/.test(ua) ? "iOS" : /Mac OS/.test(ua) ? "macOS" : /Linux/.test(ua) ? "Linux" : "";
  return browser && system ? `${browser} / ${system}` : browser || system || "";
}

function ActiveSessions() {
  const { t, logout } = useApp(); const qc = useQueryClient();
  const q = useQuery({ queryKey: ["my-sessions"], queryFn: () => api("/auth/sessions") }), rows: any[] = q.data?.items ?? [];
  const end = useMutation({ mutationFn: (id: string) => api(`/auth/sessions/${id}`, { method: "DELETE" }), onSuccess: () => { toast("Signed out"); qc.invalidateQueries({ queryKey: ["my-sessions"] }); }, onError: failed });
  const everywhere = useMutation({ mutationFn: () => api("/auth/logout-all", { method: "POST" }), onSuccess: () => logout(), onError: failed });
  return (
    <Panel title="Active sessions" sub="The devices where you are signed in. Sign out any you do not recognise." flush q={q}
      acts={<Button sm kind="danger" busy={everywhere.isPending} onClick={async () => { if (await ask({ title: "Sign out everywhere?", text: "Every device, including this one, is signed out at once.", yes: "Sign out everywhere", danger: true })) everywhere.mutate(); }}>Sign out everywhere</Button>}>
      <Table caption="Active sessions" rows={rows} rowKey={(x) => x.id} cols={[
        { h: "Device", s: (x) => deviceOf(x.user_agent), v: (x) => <span>{deviceOf(x.user_agent) || t("Unknown device")} {x.current && <Badge tone="ok">This device</Badge>}</span> },
        { h: "Address", s: (x) => x.ip, v: (x) => x.ip || "-" },
        { h: "Signed in", s: (x) => x.created_at, v: (x) => when(utc(x.created_at)) },
        { h: "Last active", s: (x) => x.last_seen_at, v: (x) => when(utc(x.last_seen_at)) },
        { h: "", c: "ac", v: (x) => (x.current ? null : <Button sm busy={end.isPending && end.variables === x.id} onClick={() => end.mutate(x.id)}>Sign out</Button>) },
      ]} />
    </Panel>
  );
}

export function Account() {
  const { t, user, refresh, logout } = useApp(); const [setup, setSetup] = useState<any>(null), again = () => refresh().catch(() => window.location.reload());
  const begin = useMutation({ mutationFn: () => api("/auth/mfa/setup", { method: "POST" }), onSuccess: setSetup, onError: failed });
  const enable = useMutation({ mutationFn: (v: Values) => api("/auth/mfa/enable", { body: { code: v.code } }), onSuccess: async () => { setSetup(null); toast("Two-step sign-in is on"); await again(); } }), disable = useMutation({ mutationFn: (v: Values) => api("/auth/mfa/disable", { body: { password: v.password } }), onSuccess: async () => { toast("Two-step sign-in is off"); await again(); } });
  if (!user) return null;
  return (
    <>
      <div className="grid c2">
        <Panel title="Your details"><div className="stack g16"><div className="row"><span className="avatar lg" aria-hidden="true">{user.full_name.slice(0, 1)}</span><div><h2>{user.full_name}</h2><p className="sec">{user.email}</p></div></div><KV rows={[["Role", t(user.role)]]} /><p className="small mut">{t("Ask an administrator to change your name, email or role.")}</p></div></Panel>
        <Panel title="Two-step sign-in" sub="Protects your account with a code from your phone." acts={<Badge tone={user.mfa_enabled ? "ok" : "warn"}>{user.mfa_enabled ? "On" : "Off"}</Badge>}>
          {user.mfa_enabled ? <Form error={disable.error} onSubmit={(v) => disable.mutate(v)}><p>{t("You enter a 6-digit code each time you sign in.")}</p><Field label="Password" hint="Needed to turn off two-step sign-in."><Input name="password" type="password" required autoComplete="current-password" /></Field><div><Button type="submit" kind="danger" busy={disable.isPending}>Turn off two-step sign-in</Button></div></Form>
            : !setup ? <div className="stack g16"><p className="sec">{t("You need an authenticator app, such as Google Authenticator or Microsoft Authenticator.")}</p><div><Button kind="primary" busy={begin.isPending} onClick={() => begin.mutate()}>Set up</Button></div></div>
            : <Form error={enable.error} onSubmit={(v) => enable.mutate(v)}><div><b className="b">{t("1. Add this key to your authenticator app")}</b><p className="small sec">{t("Choose to enter a setup key, then a time-based code.")}</p><pre className="code" style={{ marginTop: 8, textAlign: "center", letterSpacing: ".12em", userSelect: "all" }} tabIndex={0} aria-label={t("Setup key")}>{setup.secret.match(/.{1,4}/g).join(" ")}</pre></div><Field label="2. Enter the code the app shows"><Input name="code" required pattern="[0-9]{6}" inputMode="numeric" maxLength={6} autoComplete="one-time-code" /></Field><div className="row"><Button type="submit" kind="primary" busy={enable.isPending}>Turn on</Button><Button onClick={() => setSetup(null)}>Cancel</Button></div></Form>}
        </Panel>
      </div>
      <Panel title="Password" sub="Change it whenever you wish. Other devices are signed out."><ChangePasswordForm /></Panel>
      <ActiveSessions />
      <div><Button icon={LogOut} onClick={logout}>Sign out</Button></div>
    </>
  );
}
