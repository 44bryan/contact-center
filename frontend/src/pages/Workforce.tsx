/** Workforce: who is meant to be working, shifts and breaks, leave, holidays, cover, and each person's own schedule. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Briefcase, CalendarDays, ChevronLeft, ChevronRight, Plus } from "lucide-react";
import { useState } from "react";
import { deptName, useDepartments } from "../components/records";
import { ask, Badge, Button, ErrorNote, failed, Field, FormDrawer, Input, Kpis, Note, PageHead, Panel, Select, Table, Tabs, toast, Values } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, num, utc, when, words } from "../lib/format";

const AVAIL: Record<string, [string, "" | "ok" | "warn"]> = { available: ["Available", "ok"], busy: ["Busy", "warn"], in_call: ["On a call", "warn"], away: ["Away", ""], offline: ["Offline", ""] };
const LEAVE: [string, string][] = [["annual", "Annual leave"], ["sick", "Sick leave"], ["training", "Training"], ["other", "Other"]];
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const monday = (d: Date) => { const x = new Date(d); x.setHours(0, 0, 0, 0); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; };
const addDays = (d: Date, n: number) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
const hm = (s: string) => s.slice(11, 16);

function Where({ s }: { s: any }) {
  const { t } = useApp();
  if (s.on_leave) return <Badge>{t("On leave")}</Badge>;
  if (s.on_break) return <Badge tone="warn">{t("On a break")}</Badge>;
  if (s.on_shift) return <Badge tone="ok">{t("On shift")}</Badge>;
  return <Badge>{t("Not scheduled")}</Badge>;
}

function Board({ q, depts, lang }: { q: any; depts: any; lang: string }) {
  const { t } = useApp(); const list: any[] = q.data?.items ?? [];
  const dep = (id?: string) => { const d = depts.data?.items.find((x: any) => x.id === id); return d ? deptName(d, lang) : ""; };
  const k = (f: (u: any) => boolean) => num(list.filter(f).length);
  return <>
    <Kpis q={q} items={[{ label: "On shift now", value: k((u) => u.on_shift) }, { label: "Scheduled but not online", value: k((u) => u.late), sub: t("Check on them") }, { label: "Online without a shift", value: k((u) => u.unscheduled) }, { label: "On leave", value: k((u) => u.on_leave) }]} />
    {q.data?.closed_today && <Note tone="warn">{t("Today is a closed holiday: {name}. Only urgent cases are handed out.", { name: q.data.closed_today })}</Note>}
    <Panel title="Staff now" flush q={q} empty={!!q.data && !list.length && { icon: Briefcase, title: "No staff to show", text: "Staff who answer patients appear here." }}>
      <Table caption="Staff now" rows={list} rowKey={(u) => u.id} cols={[
        { h: "Name", c: "main", s: (u) => u.full_name, v: (u) => <span>{u.full_name}<span className="cap mut" style={{ display: "block", fontWeight: 400 }}>{t(u.role)}</span></span> },
        { h: "Department", s: (u) => dep(u.department_id), v: (u) => dep(u.department_id) || "–" },
        { h: "Rota", s: (u) => (u.on_shift ? 0 : u.on_break ? 1 : u.on_leave ? 2 : 3), v: (u) => <Where s={u} /> },
        { h: "Status", c: "st", s: (u) => u.availability, v: (u) => { const [l, tone] = AVAIL[u.availability] ?? [words(u.availability), ""]; return <Badge tone={tone}>{t(l)}</Badge>; } },
        { h: "Open conversations", c: "n", s: (u) => u.open_conversations, v: (u) => num(u.open_conversations) }, { h: "Open follow-ups", c: "n", s: (u) => u.open_tasks, v: (u) => num(u.open_tasks) },
        { h: "Hours this week", c: "n", s: (u) => u.hours_this_week, v: (u) => num(u.hours_this_week) },
        { h: "Attention", s: (u) => (u.late ? 1 : u.unscheduled ? 2 : 0), v: (u) => (u.late ? <Badge tone="warn">{t("Not online")}</Badge> : u.unscheduled ? <Badge>{t("No shift")}</Badge> : "") }]} />
    </Panel></>;
}

function ShiftForm({ x, who, depts, lang, day, onClose }: { x?: any; who: any[]; depts: any; lang: string; day?: string; onClose: () => void }) {
  const qc = useQueryClient(); const { t } = useApp();
  const [accept, setAccept] = useState(false);
  const save = useMutation({
    mutationFn: (v: Values) => { const d = v.day, body = { user_id: v.user, start_at: `${d}T${v.start}:00`, end_at: `${v.end <= v.start ? iso(addDays(new Date(d), 1)) : d}T${v.end}:00`, department_id: v.dept || null, note: v.note.trim(), accept_warnings: accept,
      breaks: v.bs && v.be ? [{ start_at: `${d}T${v.bs}:00`, end_at: `${d}T${v.be}:00` }] : [] }; return api(x ? `/workforce/shifts/${x.id}` : "/workforce/shifts", { method: x ? "PUT" : "POST", body }); },
    onSuccess: () => { toast("Shift saved"); qc.invalidateQueries({ queryKey: ["workforce"] }); onClose(); } });
  const del = useMutation({ mutationFn: () => api(`/workforce/shifts/${x.id}`, { method: "DELETE" }), onSuccess: () => { toast("Shift removed"); qc.invalidateQueries({ queryKey: ["workforce"] }); onClose(); }, onError: failed });
  const b = x?.breaks?.[0];
  return <FormDrawer title={x ? "Edit shift" : "Plan a shift"} submit="Save shift" busy={save.isPending} error={save.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}>
    <Field label="Person"><Select name="user" required defaultValue={x?.user_id ?? ""} opts={[["", "Choose…"], ...who.map((u): [string, string] => [u.id, u.full_name])]} /></Field>
    <Field label="Day"><Input name="day" type="date" required defaultValue={x ? x.start_at.slice(0, 10) : day} /></Field>
    <div className="grid c2"><Field label="From"><Input name="start" type="time" required defaultValue={x ? hm(x.start_at) : "08:00"} /></Field><Field label="To" hint="Earlier than 'From' means the next morning."><Input name="end" type="time" required defaultValue={x ? hm(x.end_at) : "16:00"} /></Field></div>
    <div className="grid c2"><Field label="Break from"><Input name="bs" type="time" defaultValue={b ? hm(b.start_at) : ""} /></Field><Field label="Break to"><Input name="be" type="time" defaultValue={b ? hm(b.end_at) : ""} /></Field></div>
    <Field label="Queue" hint="The department they answer for. Empty means any."><Select name="dept" defaultValue={x?.department_id ?? ""} opts={[["", "Any"], ...((depts.data?.items ?? []).map((d: any): [string, string] => [d.id, deptName(d, lang)]))]} /></Field>
    <Field label="Note"><Input name="note" maxLength={200} defaultValue={x?.note ?? ""} /></Field>
    <label className="row"><input type="checkbox" checked={accept} onChange={(e) => setAccept(e.target.checked)} /> {t("I accept the warnings, if any")}</label>
    {x && <div><Button kind="quiet" busy={del.isPending} onClick={async () => { if (await ask({ title: "Remove this shift?", text: "The person is told.", yes: "Remove", danger: true })) del.mutate(); }}>Remove the shift</Button></div>}
  </FormDrawer>;
}

function Schedule({ who, depts, lang, manage }: { who: any[]; depts: any; lang: string; manage: boolean }) {
  const { t } = useApp(); const qc = useQueryClient(); const [start, setStart] = useState(monday(new Date())), [form, setForm] = useState<{ x?: any; day?: string } | null>(null);
  const days = Array.from({ length: 7 }, (_, i) => addDays(start, i));
  const q = useQuery<any>({ queryKey: ["workforce", "shifts", iso(start)], queryFn: () => api(`/workforce/shifts?start=${iso(start)}&days=7`) });
  const rep = useMutation({ mutationFn: (weeks: number) => api("/workforce/shifts/repeat", { body: { week_start: iso(start), weeks } }), onSuccess: (r: any) => { toast(`${r.created} ${t("shifts copied")}${r.skipped.length ? `, ${r.skipped.length} ${t("skipped because of a clash")}` : ""}`); qc.invalidateQueries({ queryKey: ["workforce"] }); }, onError: failed });
  const shifts: any[] = q.data?.items ?? [];
  return <Panel title="Week" sub={`${date(start)} – ${date(addDays(start, 6))}`} acts={<span className="row"><Button sm icon={ChevronLeft} aria-label={t("Previous week")} onClick={() => setStart(addDays(start, -7))} /><Button sm onClick={() => setStart(monday(new Date()))}>This week</Button><Button sm icon={ChevronRight} aria-label={t("Next week")} onClick={() => setStart(addDays(start, 7))} />
    {manage && <><Button sm icon={Plus} kind="primary" onClick={() => setForm({ day: iso(new Date()) })}>Plan a shift</Button><Button sm onClick={async () => { if (await ask({ title: "Copy this week to the next 4 weeks?", text: "Shifts that clash with leave or other shifts are skipped.", yes: "Copy" })) rep.mutate(4); }}>Repeat for 4 weeks</Button></>}</span>} q={q} flush>
    <div style={{ overflowX: "auto" }}><table className="tbl"><caption className="sr">{t("Shifts this week")}</caption><thead><tr><th scope="col">{t("Name")}</th>{days.map((d) => <th scope="col" key={iso(d)}>{d.toLocaleDateString(undefined, { weekday: "short", day: "numeric" })}</th>)}</tr></thead>
      <tbody>{who.map((u) => <tr key={u.id}><th scope="row">{u.full_name}</th>{days.map((d) => <td key={iso(d)}>{shifts.filter((s) => s.user_id === u.id && s.start_at.slice(0, 10) === iso(d)).map((s) => manage ? <button key={s.id} type="button" className="chip" onClick={() => setForm({ x: s })}>{hm(s.start_at)}–{hm(s.end_at)}{s.breaks?.length ? " ☕" : ""}</button> : <span key={s.id} className="chip">{hm(s.start_at)}–{hm(s.end_at)}</span>)}</td>)}</tr>)}</tbody></table></div>
    {form && <ShiftForm x={form.x} who={who} depts={depts} lang={lang} day={form.day} onClose={() => setForm(null)} />}
  </Panel>;
}

function Cover({ canEdit, cfg }: { canEdit: boolean; cfg: any }) {
  const { t } = useApp(); const qc = useQueryClient();
  const q = useQuery<any>({ queryKey: ["workforce", "cover"], queryFn: () => api("/workforce/coverage?days=7") });
  const set = useMutation({ mutationFn: (b: any) => api("/workforce/settings", { method: "PUT", body: b }), onSuccess: () => { toast("Saved"); qc.invalidateQueries({ queryKey: ["workforce"] }); }, onError: failed });
  const d = q.data;
  return <div className="stack g16">
    <Panel title="Routing and the schedule">
      <div className="stack g8"><Note>{t("When this is on, a waiting conversation goes only to someone who is on a shift right now, not on a break and not on leave. Urgent cases still go to anyone who is free. It is off until a rota has been entered.")}</Note>
        <label className="row"><input type="checkbox" disabled={!canEdit} checked={!!cfg?.enforce} onChange={(e) => set.mutate({ enforce: e.target.checked, min_coverage: cfg?.min_coverage ?? 1 })} /> {t("Follow the schedule when handing out conversations")}</label>
        <Field label="People needed while the hospital is open"><Input type="number" min={0} max={50} disabled={!canEdit} defaultValue={cfg?.min_coverage ?? 1} onBlur={(e) => { const n = Number(e.target.value); if (n !== cfg?.min_coverage) set.mutate({ enforce: !!cfg?.enforce, min_coverage: n }); }} /></Field></div></Panel>
    <Panel title="Cover for the next 7 days" sub={d ? (d.gap_hours ? t("{n} hours are below the number needed", { n: d.gap_hours }) : t("Every open hour has enough people")) : undefined} q={q} flush>
      <div style={{ overflowX: "auto" }}><table className="tbl"><caption className="sr">{t("People on duty each hour")}</caption><thead><tr><th scope="col">{t("Day")}</th>{Array.from({ length: 24 }, (_, h) => <th scope="col" key={h} className="num">{h}</th>)}</tr></thead>
        <tbody>{(d?.days ?? []).map((day: any) => <tr key={day.day}><th scope="row">{day.day.slice(5)}{day.closed_holiday ? " 🔒" : ""}</th>{day.hours.map((h: any) => { const gap = h.open && h.staff < d.required; return <td key={h.hour} className="num" style={{ background: gap ? "var(--danger-bg, #fde8e8)" : undefined, opacity: h.open ? 1 : 0.5 }} title={`${h.hour}:00 – ${h.staff}`}>{h.staff || (h.open ? "0" : "")}{gap && <span className="sr"> {t("below the number needed")}</span>}</td>; })}</tr>)}</tbody></table></div>
      <p className="small mut" style={{ padding: "8px 16px" }}>{t("Shaded: open hours with fewer people than needed. Faded: the hospital is closed.")}</p></Panel></div>;
}

function LeaveTab({ manage, me }: { manage: boolean; me: string }) {
  const { t } = useApp(); const qc = useQueryClient(); const [form, setForm] = useState(false);
  const q = useQuery<any>({ queryKey: ["workforce", "leave"], queryFn: () => api("/workforce/leave") });
  const ask1 = useMutation({ mutationFn: (v: Values) => api("/workforce/leave", { body: { start_date: v.from, end_date: v.to, kind: v.kind, note: v.note.trim() } }), onSuccess: () => { toast("Request sent"); setForm(false); qc.invalidateQueries({ queryKey: ["workforce"] }); } });
  const go = useMutation({ mutationFn: (x: { id: string; to: string; approve?: boolean }) => api(`/workforce/leave/${x.id}/${x.to}`, { body: x.to === "decide" ? { approve: x.approve } : {} }), onSuccess: (r: any) => { toast(r.shifts_affected?.length ? `${t("Decided. Shifts to rearrange:")} ${r.shifts_affected.length}` : "Done"); qc.invalidateQueries({ queryKey: ["workforce"] }); }, onError: failed });
  const list: any[] = q.data?.items ?? [];
  return <><Panel title="Leave" acts={<Button sm kind="primary" icon={Plus} onClick={() => { ask1.reset(); setForm(true); }}>Ask for leave</Button>} q={q} flush empty={!!q.data && !list.length && { icon: CalendarDays, title: "No leave recorded", text: "Requests appear here." }}>
    <Table caption="Leave" rows={list} rowKey={(x) => x.id} cols={[{ h: "Name", c: "main", s: (x) => x.user, v: (x) => x.user }, { h: "Kind", s: (x) => x.kind, v: (x) => t(LEAVE.find((k) => k[0] === x.kind)?.[1] ?? x.kind) },
      { h: "From", s: (x) => x.start_date, v: (x) => date(new Date(x.start_date)) }, { h: "To", s: (x) => x.end_date, v: (x) => date(new Date(x.end_date)) }, { h: "Days", c: "n", s: (x) => x.days, v: (x) => num(x.days) },
      { h: "Status", s: (x) => x.status, v: (x) => <Badge tone={x.status === "approved" ? "ok" : x.status === "requested" ? "warn" : ""}>{t(words(x.status))}</Badge> },
      { h: "", s: () => "", v: (x) => <span className="row">{manage && x.status === "requested" && x.user_id !== me && <><Button sm kind="primary" onClick={() => go.mutate({ id: x.id, to: "decide", approve: true })}>Approve</Button><Button sm onClick={() => go.mutate({ id: x.id, to: "decide", approve: false })}>Refuse</Button></>}{["requested", "approved"].includes(x.status) && (x.user_id === me || manage) && <Button sm kind="quiet" onClick={() => go.mutate({ id: x.id, to: "cancel" })}>Cancel</Button>}</span> }]} />
  </Panel>
    {form && <FormDrawer title="Ask for leave" submit="Send request" busy={ask1.isPending} error={ask1.error} onClose={() => setForm(false)} onSubmit={(v) => ask1.mutate(v)}><Field label="Kind"><Select name="kind" opts={LEAVE} /></Field><div className="grid c2"><Field label="From"><Input name="from" type="date" required /></Field><Field label="To"><Input name="to" type="date" required /></Field></div><Field label="Note"><Input name="note" maxLength={300} /></Field></FormDrawer>}</>;
}

function Holidays({ manage }: { manage: boolean }) {
  const { t } = useApp(); const qc = useQueryClient(); const [form, setForm] = useState(false);
  const q = useQuery<any>({ queryKey: ["workforce", "holidays"], queryFn: () => api("/workforce/holidays") });
  const add = useMutation({ mutationFn: (v: Values) => api("/workforce/holidays", { body: { day: v.day, name: v.name.trim(), closed: v.closed === "yes" } }), onSuccess: () => { toast("Holiday added"); setForm(false); qc.invalidateQueries({ queryKey: ["workforce"] }); } });
  const del = useMutation({ mutationFn: (id: string) => api(`/workforce/holidays/${id}`, { method: "DELETE" }), onSuccess: () => qc.invalidateQueries({ queryKey: ["workforce"] }), onError: failed });
  const list: any[] = q.data?.items ?? [];
  return <><Panel title="Hospital holidays" sub="On a closed holiday only urgent cases are handed out" acts={manage ? <Button sm kind="primary" icon={Plus} onClick={() => { add.reset(); setForm(true); }}>Add a holiday</Button> : undefined} q={q} flush empty={!!q.data && !list.length && { icon: CalendarDays, title: "No holidays listed", text: "Add the days the hospital is closed." }}>
    <Table caption="Holidays" rows={list} rowKey={(x) => x.id} cols={[{ h: "Day", c: "main", s: (x) => x.day, v: (x) => date(new Date(x.day)) }, { h: "Name", s: (x) => x.name, v: (x) => x.name }, { h: "Hospital", s: (x) => x.closed, v: (x) => <Badge tone={x.closed ? "warn" : ""}>{t(x.closed ? "Closed" : "Open")}</Badge> },
      { h: "", s: () => "", v: (x) => manage ? <Button sm kind="quiet" onClick={() => del.mutate(x.id)}>Remove</Button> : "" }]} />
  </Panel>
    {form && <FormDrawer title="Add a holiday" submit="Add" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => add.mutate(v)}><Field label="Day"><Input name="day" type="date" required /></Field><Field label="Name"><Input name="name" required minLength={2} maxLength={120} /></Field><Field label="Hospital"><Select name="closed" opts={[["yes", "Closed"], ["no", "Open as usual"]]} /></Field></FormDrawer>}</>;
}

export function WorkforceManagement() {
  const { t, lang, can, user } = useApp(); const depts = useDepartments(); const manage = can("workforce.manage"); const [tab, setTab] = useState("board");
  const q = useQuery<any>({ queryKey: ["workforce", "board"], queryFn: () => api("/workforce/board"), refetchInterval: 30000 });
  return (
    <>
      <PageHead><Tabs label="Workforce" value={tab} onChange={setTab} items={[["board", "Now"], ["schedule", "Schedule"], ["cover", "Cover"], ["leave", "Leave"], ["holidays", "Holidays"]]} /></PageHead>
      {tab === "board" && <Board q={q} depts={depts} lang={lang} />}
      {tab === "schedule" && <Schedule who={q.data?.items ?? []} depts={depts} lang={lang} manage={manage} />}
      {tab === "cover" && <Cover canEdit={manage} cfg={q.data?.settings} />}
      {tab === "leave" && <LeaveTab manage={manage} me={(user as any)?.id ?? ""} />}
      {tab === "holidays" && <Holidays manage={manage} />}
      <p className="small mut">{t("Each person still sets their own status in the top bar. The schedule says who is meant to be working; the status says who is.")}</p>
    </>
  );
}

export function MySchedule() {
  const { t } = useApp(); const qc = useQueryClient(); const [form, setForm] = useState(false);
  const q = useQuery<any>({ queryKey: ["workforce", "me"], queryFn: () => api("/workforce/me") }); const d = q.data;
  const ask1 = useMutation({ mutationFn: (v: Values) => api("/workforce/leave", { body: { start_date: v.from, end_date: v.to, kind: v.kind, note: v.note.trim() } }), onSuccess: () => { toast("Request sent"); setForm(false); qc.invalidateQueries({ queryKey: ["workforce"] }); } });
  return (
    <>
      <PageHead><Button kind="primary" icon={Plus} onClick={() => { ask1.reset(); setForm(true); }}>Ask for leave</Button></PageHead>
      {d && <Note>{d.status.on_leave ? t("You are on leave today.") : d.status.on_break ? t("You are on a break.") : d.status.on_shift ? t("You are on shift until {time}.", { time: when(utc(d.status.shift_end)) }) : t("You have no shift right now.")}</Note>}
      <div className="grid c2">
        <Panel title="My shifts" q={q} empty={!!d && !d.shifts.length && { icon: CalendarDays, title: "No shifts planned", text: "Your supervisor plans shifts. You are told when one is added." }}>
          <ul className="stack g8">{(d?.shifts ?? []).map((s: any) => <li key={s.id} className="row wrap"><b className="b">{new Date(s.start_at).toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "short" })}</b><span>{hm(s.start_at)} – {hm(s.end_at)}</span>{s.breaks?.map((b: any, i: number) => <Badge key={i}>{t("Break")} {hm(b.start_at)}–{hm(b.end_at)}</Badge>)}{s.note && <span className="sec">{s.note}</span>}</li>)}</ul></Panel>
        <Panel title="My leave" q={q} empty={!!d && !d.leave.length && { icon: CalendarDays, title: "No leave planned", text: "Ask for leave and a supervisor decides." }}>
          <ul className="stack g8">{(d?.leave ?? []).map((x: any) => <li key={x.id} className="row wrap"><span>{date(new Date(x.start_date))} – {date(new Date(x.end_date))}</span><Badge tone={x.status === "approved" ? "ok" : "warn"}>{t(words(x.status))}</Badge></li>)}</ul></Panel>
      </div>
      {!!d?.holidays?.length && <Panel title="Coming holidays"><ul className="stack g4">{d.holidays.map((h: any) => <li key={h.day}>{date(new Date(h.day))}: {h.name} {h.closed ? `(${t("closed")})` : ""}</li>)}</ul></Panel>}
      {form && <FormDrawer title="Ask for leave" submit="Send request" busy={ask1.isPending} error={ask1.error} onClose={() => setForm(false)} onSubmit={(v) => ask1.mutate(v)}><Field label="Kind"><Select name="kind" opts={LEAVE} /></Field><div className="grid c2"><Field label="From"><Input name="from" type="date" required /></Field><Field label="To"><Input name="to" type="date" required /></Field></div><Field label="Note"><Input name="note" maxLength={300} /></Field></FormDrawer>}
    </>
  );
}
