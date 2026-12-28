import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CalendarDays, ChevronLeft, ChevronRight, CircleCheck, Globe, History, Plus, Star, Stethoscope, Ticket, User, Users, X } from "lucide-react";
import { useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Bars, share } from "../components/charts";
import { ContactPicker, deptName, useDepartments, useOpenConversation, useStaff } from "../components/records";
import { ask, Badge, Button, Dialog, failed, Field, Form, FormDrawer, IconButton, Input, Kpis, KV, LinkButton, Note, PageHead, Pager, Panel, SearchBox, Select, Stars, State, Status, Table, Tabs, Textarea, toast, Values } from "../components/ui";
import { useAttendanceLine, WaitingList } from "../components/waiting";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, dec, hospitalNow, hospitalToday, isoDay, local, newKey, num, time, utc, when, words, xaf } from "../lib/format";

const DM: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" };
const addDays = (day: string, n: number) => { const d = new Date(day + "T12:00:00"); d.setDate(d.getDate() + n); return isoDay(d); };
const slotTime = (iso: string) => `${date(local(iso), { weekday: "short", ...DM })}, ${time(local(iso))}`;
const PHONE = { type: "tel", required: true, pattern: "\\+?[\\d ]{8,20}" } as const;

/* ---------- Appointments ---------- */
function useSlots(from: string, days: number, dep: string) {
  return useQuery({ queryKey: ["slots", from, days, dep], queryFn: () => api(`/appointments/slots?days=${days}&date_from=${from}${dep ? `&department=${dep}` : ""}`), refetchInterval: 60000 });
}
export function Appointments() {
  const attendanceLine = useAttendanceLine();
  const { t, can, lang } = useApp(); const qc = useQueryClient(); const man = can("appointments.manage"); const deps = useDepartments();
  const [tab, setTab] = useState<"slots" | "list" | "waiting">("slots"); const [dep, setDep] = useState(""); const [week, setWeek] = useState(0);
  const [status, setStatus] = useState("booked"); const [from, setFrom] = useState(hospitalToday()); const [page, setPage] = useState(0);
  const [form, setForm] = useState<null | { kind: "book"; slot: any } | { kind: "move"; appt: any } | { kind: "add" }>(null);
  const today = hospitalToday(), now = hospitalNow(), start = addDays(today, week * 7), days = Array.from({ length: 7 }, (_, i) => addDays(start, i));
  const slots = useSlots(start, 7, dep), list: any[] = slots.data?.items ?? [];
  const appts = useQuery({ queryKey: ["appointments", status, from, page], enabled: tab === "list", queryFn: () => api(`/appointments?limit=200&offset=${page * 200}${status ? `&status=${status}` : ""}${from ? `&date_from=${from}` : ""}`) });
  const rows: any[] = [...(appts.data?.items ?? [])].reverse(); // the API sends the latest first
  const done = () => { for (const k of ["slots", "appointments", "dashboard", "contact"]) qc.invalidateQueries({ queryKey: [k] }); };
  const cancel = useMutation({ mutationFn: (ref: string) => api(`/appointments/${ref}/cancel`, { method: "POST" }), onSuccess: () => toast("Appointment cancelled"), onError: failed, onSettled: done });
  const attend = useMutation({ mutationFn: (x: { ref: string; status: string }) => api(`/appointments/${x.ref}/attendance`, { body: { status: x.status } }), onSuccess: () => toast("Attendance recorded"), onError: failed, onSettled: done });
  const free = list.reduce((n, s) => n + (s.start_at > now ? Math.max(0, s.capacity - s.booked_count) : 0), 0);
  const depName = (s: any) => { const d = deps.data?.items.find((x: any) => x.code === s.department || x.name_en === s.department); return d ? deptName(d, lang) : words(s.department); };
  return (
    <>
      <PageHead left={<Tabs label="Appointments" value={tab} onChange={setTab} items={[["slots", "Available times"], ["list", "Appointments"], ["waiting", "Waiting list"]]} />}>{man && <Button icon={Plus} onClick={() => setForm({ kind: "add" })}>Add times</Button>}</PageHead>
      {tab === "waiting" ? <WaitingList /> : tab === "slots" ? (
        <Panel title="Available times" sub={t("{n} places free this week. Times are in Cameroon local time.", { n: num(free) })} flush q={slots}
          acts={<><Select fit raw label="Department" value={dep} opts={[["", t("All departments")], ...(deps.data?.items ?? []).map((d: any): [string, string] => [d.code, deptName(d, lang)])]} onChange={(e) => setDep(e.target.value)} />
            <span className="row g4"><IconButton icon={ChevronLeft} label="Previous week" disabled={!week} onClick={() => setWeek(week - 1)} /><span className="small b">{date(local(days[0] + "T12:00"), DM)} – {date(local(days[6] + "T12:00"), DM)}</span><IconButton icon={ChevronRight} label="Next week" disabled={week > 25} onClick={() => setWeek(week + 1)} /></span></>}
          empty={!!slots.data && !list.length && { icon: CalendarDays, title: "No times available", text: "Add times, or choose another week.", action: man && <Button onClick={() => setForm({ kind: "add" })}>Add times</Button> }}>
          <div className="week" tabIndex={0} role="region" aria-label={t("Available times")} style={{ borderTop: "1px solid var(--line)" }}>{days.map((d) => {
            const own = list.filter((s) => s.start_at.startsWith(d)), noon = local(d + "T12:00");
            return <div key={d} className={`day ${d === today ? "today" : ""}`}><header>{date(noon, { weekday: "short" })}<b className="num">{Number(d.slice(8))}</b></header>
              {own.map((s) => { const past = s.start_at <= now, left = s.capacity - s.booked_count; return <button key={s.id} type="button" className="slot" title={`${depName(s)}: ${left} of ${s.capacity}`} disabled={past || left < 1 || !man} onClick={() => setForm({ kind: "book", slot: s })}><span className="num">{time(local(s.start_at))}</span><small>{depName(s)}</small>{(past || left < s.capacity) && <small>{past ? t("Passed") : left < 1 ? t("Full") : t("{n} of {m} free", { n: left, m: s.capacity })}</small>}</button>; })}
              {!own.length && <p className="cap mut" style={{ padding: "4px 2px" }}>{t("No times")}</p>}</div>;
          })}</div>
          {list.length >= 500 && <p className="small sec" style={{ padding: "10px 20px" }}>{t("Only the first 500 times are shown. Choose a department to see the rest.")}</p>}
        </Panel>
      ) : (
        <Panel title="Appointments" sub={attendanceLine} flush q={appts}
          acts={<><Input type="date" className="sel" aria-label={t("From day")} title={t("From day")} value={from} onChange={(e) => { setFrom(e.target.value); setPage(0); }} /><Select fit label="Status" value={status} opts={["booked", "cancelled", "completed", "no_show", ["", "All statuses"]]} onChange={(e) => { setStatus(e.target.value); setPage(0); }} /></>}
          empty={!!appts.data && !rows.length && { icon: CalendarDays, title: "No appointments", text: from || status ? "No appointment matches this day and status." : "Booked appointments appear here.", action: (!!from || !!status) && <Button onClick={() => { setFrom(""); setStatus(""); }}>Clear filters</Button> }}>
          <Table caption="Appointments" rows={rows} rowKey={(a) => a.ref} cols={[
            { h: "Patient", c: "main", s: (a) => `${a.patient_name} ${a.contact_phone}`, v: (a) => <div>{a.patient_name}<div className="cap mut num" style={{ fontWeight: 400 }}>{a.contact_phone}</div></div> }, { h: "When", s: (a) => a.start_at, v: (a) => <span className="num">{slotTime(a.start_at)}</span> }, { h: "Department", s: depName, v: depName },
            { h: "Reference", s: (a) => a.ref, v: (a) => <span className="mono">{a.ref}</span> }, { h: "Booked by", s: (a) => a.source, v: (a) => (a.source === "ai" ? <Badge tone="ai">AI assistant</Badge> : <Badge tone="ok" icon={User}>Staff</Badge>) }, { h: "Status", c: "st", s: (a) => a.status, v: (a) => <Status value={a.status} /> },
            { h: "", c: "ac", v: (a) => man && a.status !== "cancelled" && a.start_at <= now ? <div className="acts">{a.status !== "completed" && <Button sm disabled={attend.isPending} onClick={() => attend.mutate({ ref: a.ref, status: "completed" })}>Attended</Button>}{a.status !== "no_show" && <Button sm kind="quiet" disabled={attend.isPending} onClick={() => attend.mutate({ ref: a.ref, status: "no_show" })}>Did not attend</Button>}</div> : man && a.status === "booked" && a.start_at > now && <div className="acts"><Button sm onClick={() => setForm({ kind: "move", appt: a })}>Reschedule</Button><Button sm kind="quiet" disabled={cancel.isPending} onClick={async () => { if (await ask({ title: "Cancel this appointment?", text: "The time becomes free for another patient.", yes: "Cancel appointment", danger: true })) cancel.mutate(a.ref); }}>Cancel appointment</Button></div> }]} />
          {(page > 0 || rows.length === 200) && <Pager page={page} more={rows.length === 200} busy={appts.isFetching} onPage={setPage} />}
        </Panel>
      )}
      {form?.kind === "book" && <Book slot={form.slot} dep={depName(form.slot)} done={done} onClose={() => setForm(null)} />}
      {form?.kind === "move" && <Move appt={form.appt} dep={depName(form.appt)} depName={depName} done={done} onClose={() => setForm(null)} />}
      {form?.kind === "add" && <AddTimes done={done} onClose={() => setForm(null)} />}
    </>
  );
}
function Book({ slot, dep, done, onClose }: { slot: any; dep: string; done: () => void; onClose: () => void }) {
  const { t } = useApp(); const key = useRef(newKey());
  const save = useMutation({ mutationFn: (v: Values) => api("/appointments", { body: { slot_id: slot.id, patient_name: v.name.trim(), phone: v.phone.replace(/\s/g, ""), idempotency_key: key.current } }), onSuccess: (r) => { toast(t("Appointment {x} booked", { x: r.ref })); onClose(); }, onSettled: done });
  return (
    <FormDrawer title="Book an appointment" submit="Confirm booking" busy={save.isPending} error={save.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}>
      <KV rows={[["When", <b className="b">{date(local(slot.start_at), { weekday: "long", day: "numeric", month: "long" })}, {time(local(slot.start_at))}</b>], ["Department", dep], ["Specialist", slot.specialist], ["Patient category", t(slot.category)]]} />
      <Field label="Patient full name"><Input name="name" required minLength={2} maxLength={80} autoComplete="off" autoFocus /></Field>
      <Field label="Phone" hint="Start with the country code."><Input name="phone" {...PHONE} defaultValue="+237 " /></Field>
    </FormDrawer>
  );
}
function Move({ appt, dep, depName, done, onClose }: { appt: any; dep: string; depName: (s: any) => string; done: () => void; onClose: () => void }) {
  const { t } = useApp(); const q = useSlots(hospitalToday(), 31, ""); const now = hospitalNow();
  const save = useMutation({ mutationFn: (v: Values) => api(`/appointments/${appt.ref}/reschedule`, { body: { new_slot_id: v.slot } }), onSuccess: () => { toast("Appointment moved"); onClose(); }, onSettled: done });
  const free = (q.data?.items ?? []).filter((s: any) => s.start_at > now && s.booked_count < s.capacity);
  return (
    <FormDrawer title="Reschedule" submit="Confirm new time" busy={save.isPending || q.isLoading} error={save.error ?? q.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}>
      <KV rows={[["Patient", appt.patient_name], ["Now", `${slotTime(appt.start_at)}, ${dep}`]]} />
      <Field label="New appointment" hint="Free times in the next 31 days."><Select name="slot" raw required opts={[["", t(q.isLoading ? "Loading" : "Select a time")], ...free.map((s: any): [string, string] => [s.id, `${slotTime(s.start_at)}, ${depName(s)}`])]} /></Field>
    </FormDrawer>
  );
}
function AddTimes({ done, onClose }: { done: () => void; onClose: () => void }) {
  const { t, lang } = useApp(); const deps = useDepartments();
  const save = useMutation({
    mutationFn: (v: Values) => api("/appointments/slots", { body: { department_id: v.dep, specialist: v.doc.trim(), day: v.day, times: v.times.split(",").map((x: string) => x.trim()), capacity: Number(v.cap), category: v.cat } }),
    onSuccess: (r) => { toast(r.created ? t("{n} times added", { n: r.created }) : "These times already exist"); onClose(); }, onSettled: done,
  });
  return (
    <FormDrawer title="Add times" submit="Add times" busy={save.isPending} error={save.error ?? deps.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}>
      <div className="form">
        <Field label="Department"><Select name="dep" raw required opts={(deps.data?.items ?? []).map((d: any): [string, string] => [d.id, deptName(d, lang)])} /></Field>
        <Field label="Specialist"><Input name="doc" maxLength={120} placeholder="Optional" /></Field>
        <Field label="Day"><Input name="day" type="date" required min={hospitalToday()} defaultValue={addDays(hospitalToday(), 1)} /></Field>
        <Field label="Places at each time"><Input name="cap" type="number" min={1} max={50} required defaultValue={1} /></Field>
        <Field label="Patient category" wide><Input name="cat" required maxLength={40} defaultValue="Standard" /></Field>
        <Field label="Times" wide hint="Separate times with commas."><Input name="times" required pattern="\d{2}:\d{2}( *, *\d{2}:\d{2})*" defaultValue="09:00, 10:30, 14:00" /></Field>
      </div>
    </FormDrawer>
  );
}

/* ---------- Services and prices ---------- */
const PTYPE: [string, string][] = [["fixed", "Fixed"], ["estimate", "Estimate"], ["assessment", "After an examination"]];
const KINDS = ["consultation", "diagnostic", "surgery", "optical", "pharmacy", "laboratory", "other"];
export function Services() {
  const { t, can, lang } = useApp(); const qc = useQueryClient(); const man = can("services.manage"), ok = can("pricing.approve"); const deps = useDepartments();
  const q = useQuery({ queryKey: ["services"], queryFn: () => api("/services") });
  const [find, setFind] = useState(""); const [dep, setDep] = useState(""); const [form, setForm] = useState<null | "service" | any>(null); const [type, setType] = useState("fixed");
  const done = () => qc.invalidateQueries({ queryKey: ["services"] });
  const act = useMutation({ mutationFn: (x: { id: string; to: "approve" | "retire" }) => api(`/prices/${x.id}/${x.to}`, { method: "POST" }), onSuccess: (_, x) => toast(x.to === "approve" ? "Price approved" : "Price retired"), onError: failed, onSettled: done });
  const add = useMutation({ mutationFn: (v: Values) => api("/services", { body: { department_id: v.dep, name_en: v.en.trim(), name_fr: v.fr.trim(), kind: v.kind } }), onSuccess: () => { toast("Service added"); setForm(null); }, onSettled: done });
  const price = useMutation({ mutationFn: (v: Values) => api(`/services/${form.id}/prices`, { body: { category: v.cat.trim(), price_type: v.type, amount_xaf: v.type === "assessment" ? null : Number(v.amt), effective_from: v.from } }), onSuccess: () => { toast("Draft price saved"); setForm(null); }, onSettled: done });
  const all: any[] = q.data?.items ?? [], name = (s: any) => (lang === "fr" ? s.name_fr : s.name_en), dname = (s: any) => { const d = deps.data?.items.find((x: any) => x.code === s.department); return d ? deptName(d, lang) : s.department_name; };
  const list = all.filter((s) => (!dep || s.department === dep) && `${s.name_en} ${s.name_fr}`.toLowerCase().includes(find.trim().toLowerCase())), wait = all.flatMap((s) => s.prices.filter((p: any) => p.status === "draft").map((p: any) => ({ s, p })));
  const amount = (p: any) => (p.price_type === "assessment" ? t("After an examination") : xaf(p.amount_xaf) + (p.price_type === "estimate" ? ` (${t("Estimate").toLowerCase()})` : ""));
  const approve = async (p: any) => { if (await ask({ title: "Approve this price?", text: "The AI assistant will quote it to patients from its start date.", yes: "Approve" })) act.mutate({ id: p.id, to: "approve" }); };
  const retire = async (p: any) => { if (await ask({ title: "Retire this price?", text: "The AI assistant will stop quoting it.", yes: "Retire", danger: true })) act.mutate({ id: p.id, to: "retire" }); };
  const addButton = man && <Button icon={Plus} onClick={() => { add.reset(); setForm("service"); }}>Add service</Button>;
  return (
    <>
      {all.some((s) => s.prices.some((p: any) => p.is_illustrative)) && <Note tone="warn">Some prices are examples, not official MICEI prices.</Note>}
      <div className="grid main-side">
        <Panel title="Services" sub="The AI assistant quotes approved prices only." flush q={q} acts={addButton} empty={!!q.data && !all.length && { icon: Stethoscope, title: "No services yet", text: "Add the first service and its price.", action: addButton }}>
          <div className="row wrap" style={{ padding: "2px 20px 12px" }}><SearchBox label="Search services" value={find} onChange={setFind} /><Select fit raw label="Department" value={dep} opts={[["", t("All departments")], ...(deps.data?.items ?? []).map((d: any): [string, string] => [d.code, deptName(d, lang)])]} onChange={(e) => setDep(e.target.value)} /></div>
          <Table caption="Services" filter={false} rows={list} rowKey={(s) => s.id} cols={[
            { h: "Service", c: "main", s: name, v: (s) => <div>{name(s)}<div className="cap mut" style={{ fontWeight: 400 }}>{lang === "fr" ? s.name_en : s.name_fr}</div>{!s.is_available && <Badge>Not available</Badge>}</div> }, { h: "Department", s: dname, v: (s) => <div>{dname(s)}<div className="cap mut">{t(words(s.kind))}</div></div> },
            { h: "Prices", v: (s) => <div className="stack g8">{s.prices.length ? <ul className="stack g4">{s.prices.map((p: any) => <li key={p.id} className="price"><span className="sec">{t(p.category)}</span><b className="b num">{amount(p)}</b><Status value={p.status} />{ok && p.status === "approved" && <Button sm kind="quiet" disabled={act.isPending} onClick={() => retire(p)}>Retire</Button>}</li>)}</ul> : <span className="mut">{t("No price yet")}</span>}{man && <div><Button sm onClick={() => { price.reset(); setType("fixed"); setForm(s); }}>Add price</Button></div>}</div> }]} />
        </Panel>
        <Panel title="Prices waiting for approval" q={q} empty={!!q.data && !wait.length && { icon: CircleCheck, title: "Nothing to approve", text: "New prices appear here." }}>
          <ul className="stack">{wait.map(({ s, p }) => <li key={p.id} className="tile stack g8" style={{ margin: 0 }}><div><b className="b">{name(s)}</b><p className="small sec">{t(p.category)}, {t("from {x}", { x: date(local(p.effective_from + "T12:00")) })}</p></div><b className="num" style={{ fontSize: 20, fontWeight: 600 }}>{amount(p)}</b>{ok ? <div><Button sm kind="primary" disabled={act.isPending} onClick={() => approve(p)}>Approve</Button></div> : <p className="cap mut">{t("A person who can approve prices must check this.")}</p>}</li>)}</ul>
        </Panel>
      </div>
      {form === "service" && <FormDrawer title="Add service" submit="Add service" busy={add.isPending} error={add.error} onClose={() => setForm(null)} onSubmit={(v) => add.mutate(v)}><div className="form">
        <Field label="Department"><Select name="dep" raw required opts={(deps.data?.items ?? []).map((d: any): [string, string] => [d.id, deptName(d, lang)])} /></Field><Field label="Type"><Select name="kind" opts={KINDS} /></Field>
        <Field label="Name in English" wide><Input name="en" required minLength={2} maxLength={160} /></Field><Field label="Name in French" wide><Input name="fr" required minLength={2} maxLength={160} /></Field></div></FormDrawer>}
      {form && form !== "service" && <FormDrawer title={<>{t("Add price")}: {name(form)}</>} submit="Save as draft" busy={price.isPending} error={price.error} onClose={() => setForm(null)} onSubmit={(v) => price.mutate(v)}><div className="form">
        <Field label="Patient category"><Select name="cat" opts={(q.data?.price_categories ?? ["Standard"]).map((c: string): [string, string] => [c, c])} /></Field><Field label="Price type"><Select name="type" value={type} opts={PTYPE} onChange={(e) => setType(e.target.value)} /></Field>
        <Field label="Amount (FCFA)"><Input name="amt" type="number" min={0} max={100000000} step={1} required={type !== "assessment"} disabled={type === "assessment"} /></Field><Field label="Valid from"><Input name="from" type="date" required defaultValue={hospitalToday()} /></Field></div>
        <p className="small mut">{t("The price must be approved before the AI assistant can use it.")}</p></FormDrawer>}
    </>
  );
}

/* ---------- Feedback ---------- */
export function PatientFeedback() {
  const { t, can } = useApp(); const open = useOpenConversation(); const [page, setPage] = useState(0);
  const q = useQuery<any>({ queryKey: ["feedback", page], queryFn: () => api(`/feedback?limit=25&offset=${page * 25}`), placeholderData: (old: any) => old });
  const d = q.data as any, n = d?.responses ?? 0, v = (k: number) => d?.distribution?.[k] ?? 0, hi = v(5) + v(4), lo = v(1) + v(2);
  return (
    <>
      <Kpis hide={!!d && !n} q={q} items={[{ label: "Average rating", value: dec(d?.average), change: n ? <Stars n={d.average} /> : null, sub: t("Out of 5") }, { label: "Responses", value: num(n), sub: t("All time") }, { label: "Rated 4 or 5", value: n ? share(hi, n) : "–", sub: t("{n} patients", { n: num(hi) }) }, { label: "Rated 1 or 2", value: n ? share(lo, n) : "–", sub: t("{n} patients", { n: num(lo) }) }]} />
      {!!d && !n ? <Panel title="Ratings" sub="The survey asks for a number from 1 to 5. It does not collect comments." empty={{ icon: Star, title: "No ratings yet", text: "Ratings appear after the first survey." }}><span /></Panel> : <div className="grid side-main">
        <Panel title="Ratings" sub="After a conversation is resolved" q={q} empty={!!d && !n && { icon: Star, title: "No ratings yet", text: "Ratings appear after the first survey." }}><Bars rows={[5, 4, 3, 2, 1].map((k) => ({ label: t(k === 1 ? "1 star" : "{n} stars", { n: k }), v: v(k) }))} label="Ratings" width={70} /></Panel>
        <Panel title="Latest ratings" sub="The survey asks for a number from 1 to 5. It does not collect comments." flush q={q} empty={!!d && !d.items.length && { icon: Star, title: "No ratings yet", text: "Ratings appear after the first survey." }}>
          <ul className="divide">{d?.items.map((f: any) => <li key={f.id} className="row wrap" style={{ padding: "13px 20px" }}><Stars n={f.rating} /><span className="small mut">{when(utc(f.created_at))}</span>{f.is_synthetic && <Badge>Demo</Badge>}{f.conversation_id && can("conversations.view") && <span className="end"><LinkButton onClick={() => open(f.conversation_id)}>{t("Open conversation")}</LinkButton></span>}</li>)}</ul>
          {n > 25 && <Pager page={page} pages={Math.ceil(n / 25)} busy={q.isFetching} onPage={setPage} />}
        </Panel>
      </div>}
    </>
  );
}

/* ---------- Outreach ---------- */
const EVENT_TYPES = ["screening", "vaccination", "education", "follow_up", "other"], EVENT_STATES = ["planned", "active", "completed", "cancelled"];
const VIA: Record<string, string> = { staff: "Staff", self: "The patient", campaign: "Campaign" };
const day = (iso?: string | null) => (iso ? iso.slice(0, 10) : "");
const range = (e: any) => { const a = local(e.start_date), b = local(e.end_date); return !a ? "" : !b || day(e.start_date) === day(e.end_date) ? date(a) : `${date(a, DM)} – ${date(b)}`; };
function Participants({ event, man, done, onClose }: { event: any; man: boolean; done: () => void; onClose: () => void }) {
  const { t } = useApp(); const qc = useQueryClient();
  const q = useQuery({ queryKey: ["participants", event.id], queryFn: () => api(`/outreach/events/${event.id}/participants?limit=200`) });
  const set = useMutation({ mutationFn: (x: { id: string; body: object }) => api(`/outreach/events/${event.id}/participants/${x.id}`, { method: "PUT", body: x.body }), onSuccess: () => toast("Participant updated"), onError: failed, onSettled: () => { qc.invalidateQueries({ queryKey: ["participants"] }); done(); } });
  const list: any[] = q.data?.items ?? [];
  return (
    <Dialog drawer title="Participants" onClose={onClose}><div className="db">
      <p className="sec" style={{ marginBottom: 12 }}><b className="b">{event.name}</b>. {t("{n} registered", { n: num(event.participant_count) })}{event.max_participants > 0 && `, ${t("{n} places", { n: num(event.max_participants) })}`}.</p>
      <Panel flush q={q} empty={!!q.data && !list.length && { icon: Users, title: "No participants yet", text: "Registered patients appear here." }}><ul className="divide">{list.map((p) => <li key={p.id} className="row wrap" style={{ padding: "12px 14px" }}>
        <span className="avatar" aria-hidden="true">{(p.contact_name || p.contact_phone || "?").slice(0, 1)}</span><div className="grow" style={{ minWidth: 150 }}><b className="b">{p.contact_name || p.contact_phone}</b><p className="cap mut">{t("Registered through {x}", { x: t(VIA[p.registered_via] ?? words(p.registered_via)).toLowerCase() })}, {date(utc(p.registered_at))}</p>{p.referred && <Badge tone="ok">Referred to the hospital</Badge>}</div>
        {man ? <div className="stack g4"><Select fit label="Status" value={p.status} disabled={set.isPending} opts={["registered", "confirmed", "attended", "no_show", "cancelled"]} onChange={(e) => set.mutate({ id: p.id, body: { status: e.target.value } })} /><Button sm kind="quiet" disabled={set.isPending} onClick={() => set.mutate({ id: p.id, body: { referred: !p.referred } })}>{p.referred ? "Remove referral" : "Mark as referred"}</Button></div> : <Status value={p.status} />}</li>)}</ul></Panel>
      {list.length === 200 && <p className="small sec" style={{ marginTop: 10 }}>{t("The latest 200 are shown.")}</p>}
    </div></Dialog>
  );
}
export function Outreach() {
  const { t, can } = useApp(); const qc = useQueryClient(); const man = can("settings.manage");
  const [status, setStatus] = useState(""); const [open, setOpen] = useState<null | { kind: "event" | "people" | "register"; e?: any }>(null);
  const q = useQuery({ queryKey: ["outreach", status], queryFn: () => api(`/outreach/events?limit=100${status ? `&status=${status}` : ""}`) });
  const done = () => { qc.invalidateQueries({ queryKey: ["outreach"] }); qc.invalidateQueries({ queryKey: ["participants"] }); }, close = () => setOpen(null);
  const save = useMutation({
    mutationFn: (v: Values) => { const body = { name: v.name.trim(), event_type: v.type, max_participants: Number(v.max), location: v.place.trim(), region: v.region.trim(), start_date: `${v.from}T00:00:00`, end_date: `${v.to}T00:00:00`, organizer: v.org.trim(), description: v.text, ...(open?.e ? { status: v.status } : {}) }; return open?.e ? api(`/outreach/events/${open.e.id}`, { method: "PUT", body }) : api("/outreach/events", { body }); },
    onSuccess: () => { toast(open?.e ? "Event saved" : "Event created"); close(); }, onSettled: done,
  });
  const register = useMutation({ mutationFn: (v: Values) => api(`/outreach/events/${open!.e.id}/participants`, { body: { contact_id: v.contact, registered_via: "staff" } }), onSuccess: () => { toast("Patient registered"); close(); }, onSettled: done });
  const list: any[] = q.data?.items ?? [], add = man && <Button kind="primary" icon={Plus} onClick={() => { save.reset(); setOpen({ kind: "event" }); }}>New event</Button>, e = open?.e;
  return (
    <>
      <PageHead left={<Tabs label="Status" value={status} onChange={setStatus} items={[["", "All"], ...EVENT_STATES.map((s): [string, string] => [s, words(s)])]} />}>{add}</PageHead>
      {!list.length ? <Panel q={q} n={8} empty={{ icon: Globe, title: status ? "No events with this status" : "No events yet", text: man ? "Plan a screening or education event." : "Planned events appear here.", action: !status && add }} />
        : <div className="grid c2">{list.map((x) => { const full = x.max_participants > 0 && x.participant_count >= x.max_participants, at = local(x.start_date); return (
          <article key={x.id} className="panel"><div className="pbody stack">
            <div className="row top">{at && <div style={{ width: 58, flex: "none", textAlign: "center", background: "var(--sunken)", border: "1px solid var(--line)", borderRadius: 8, padding: "7px 0" }}><b className="b num" style={{ fontSize: 22, lineHeight: "26px", display: "block" }}>{at.getDate()}</b><span className="cap mut">{date(at, { month: "short" })}</span></div>}
              <div className="grow"><h2>{x.name}</h2><p className="small sec">{[x.location, x.region].filter(Boolean).join(", ")}</p><p className="small mut">{[range(x), t(words(x.event_type)).toLowerCase()].filter(Boolean).join(", ")}</p></div><Status value={x.status} /></div>
            <div><div className="row small" style={{ marginBottom: 5 }}><span className="sec">{t("Participants")}</span><b className="b end num">{x.max_participants > 0 ? t("{a} of {b}", { a: num(x.participant_count), b: num(x.max_participants) }) : num(x.participant_count)}</b></div>{x.max_participants > 0 && <div className="prog"><i style={{ width: `${Math.min(100, (x.participant_count / x.max_participants) * 100)}%` }} /></div>}</div>
            <div className="row wrap"><Button sm icon={Users} onClick={() => setOpen({ kind: "people", e: x })}>Participants</Button>{man && !/completed|cancelled/.test(x.status) && !full && can("contacts.view") && <Button sm kind="quiet" onClick={() => { register.reset(); setOpen({ kind: "register", e: x }); }}>Register a patient</Button>}{man && x.status !== "cancelled" && <Button sm kind="quiet" onClick={() => { save.reset(); setOpen({ kind: "event", e: x }); }}>Edit</Button>}</div>
          </div></article>); })}</div>}
      {open?.kind === "people" && <Participants event={e} man={man && e.status !== "cancelled"} done={done} onClose={close} />}
      {open?.kind === "register" && <FormDrawer title="Register a patient" submit="Register" busy={register.isPending} error={register.error} onClose={close} onSubmit={(v) => register.mutate(v)}><p className="sec">{e.name}</p><Field label="Patient" hint="Search the patients who have already contacted the hospital."><ContactPicker name="contact" required /></Field></FormDrawer>}
      {open?.kind === "event" && <FormDrawer title={e ? "Edit event" : "New event"} submit={e ? "Save" : "Create event"} busy={save.isPending} error={save.error} onClose={close} onSubmit={(v) => save.mutate(v)}><div className="form">
        <Field label="Event name" wide><Input name="name" required minLength={2} maxLength={200} defaultValue={e?.name} /></Field>
        <Field label="Type"><Select name="type" opts={EVENT_TYPES} defaultValue={e?.event_type} /></Field><Field label="Places" hint="0 means no limit."><Input name="max" type="number" min={0} max={100000} required defaultValue={e?.max_participants ?? 50} /></Field>
        <Field label="Location"><Input name="place" required maxLength={200} defaultValue={e?.location} /></Field><Field label="Region"><Input name="region" maxLength={100} defaultValue={e?.region} /></Field>
        <Field label="Start date"><Input name="from" type="date" required defaultValue={day(e?.start_date)} /></Field><Field label="End date"><Input name="to" type="date" required defaultValue={day(e?.end_date)} /></Field>
        <Field label="Organiser" wide={!e}><Input name="org" maxLength={160} defaultValue={e?.organizer} /></Field>{e && <Field label="Status"><Select name="status" opts={EVENT_STATES} defaultValue={e.status} /></Field>}
        <Field label="Description" wide><Textarea name="text" maxLength={4000} defaultValue={e?.description} /></Field></div></FormDrawer>}
    </>
  );
}

/* ---------- Tickets ---------- */
const ended = (x: any) => x.status === "resolved" || x.status === "closed";
function Due({ x }: { x: any }) {
  const { t } = useApp(); const d = utc(x.due_at);
  if (!d) return <span className="mut">–</span>;
  return x.overdue ? <span className="row g4" style={{ color: "var(--urgent-ink)", fontWeight: 600 }}><AlertTriangle size={14} aria-hidden="true" />{t("Overdue")}, {date(d, DM)}</span> : <span className={ended(x) ? "mut" : ""}>{when(d)}</span>;
}
function TicketView({ x, onClose }: { x: any; onClose: () => void }) {
  const { t, can, user } = useApp(); const qc = useQueryClient(); const staff = useStaff(); const open = useOpenConversation(); const man = can("tickets.manage"); const [status, setStatus] = useState(x.status);
  const save = useMutation({
    mutationFn: (body: object) => api(`/tickets/${x.id}`, { method: "PATCH", body }),
    onSuccess: (r) => toast(r.patient_notification && !/^(none|skipped)/.test(String(r.patient_notification)) ? "Ticket saved. The patient was told." : "Ticket saved"), onSettled: () => { qc.invalidateQueries({ queryKey: ["tickets"] }); qc.invalidateQueries({ queryKey: ["dashboard"] }); },
  });
  const end = /resolved|closed/.test(status);
  const step = (h: any) => [h.status && t("Status: {x}", { x: t(words(h.status)).toLowerCase() }), h.priority && t("Priority: {x}", { x: t(words(h.priority)).toLowerCase() }), h.assigned && t("Assigned"), h.comment].filter(Boolean).join(". ") || t("Updated");
  return (
    <Panel title={<>{x.ref}</>} sub={words(x.kind)} acts={<Button sm kind="quiet" icon={X} onClick={onClose}>Close</Button>}><div className="stack g16">
      <p style={{ whiteSpace: "pre-wrap" }}>{x.description}</p>
      <KV rows={[["Status", <Status value={x.status} />], ["Priority", <Status value={x.priority} />], ["Due", <Due x={x} />], ["Created", when(utc(x.created_at))], ["Assigned to", x.assigned_user_id ? staff.name(x.assigned_user_id) : t("Nobody yet")], !!x.resolution && ["Resolution", x.resolution]]} />
      {x.conversation_id && can("conversations.view") && <div><Button sm onClick={() => open(x.conversation_id)}>Open conversation</Button></div>}
      {!!x.history?.length && <div><h3 style={{ marginBottom: 8 }}>{t("History")}</h3><ol className="timeline small">{[...x.history].reverse().map((h: any, i: number) => <li key={i}><History size={16} aria-hidden="true" /><div>{step(h)}</div><div className="cap mut">{when(utc(h.at))}{h.by && `, ${h.by}`}</div></li>)}</ol></div>}
      {man && <Form guard className="stack" error={save.error} onEdit={save.reset} key={`${x.id}${x.status}${x.history?.length}`} onSubmit={(v) => save.mutate({ ...(v.status !== x.status ? { status: v.status } : {}), ...(v.priority !== x.priority ? { priority: v.priority } : {}), ...(v.resolution !== (x.resolution ?? "") ? { resolution: v.resolution } : {}), ...(v.comment.trim() ? { comment: v.comment.trim() } : {}) })}>
        <div className="form"><Field label="Change status"><Select name="status" value={status} opts={["open", "in_progress", "resolved", "closed"]} onChange={(e) => setStatus(e.target.value)} /></Field><Field label="Priority"><Select name="priority" defaultValue={x.priority} opts={["low", "normal", "high", "urgent"]} /></Field></div>
        <Field label="Resolution" hint="Required to resolve or close."><Textarea name="resolution" maxLength={4000} required={end} defaultValue={x.resolution ?? ""} /></Field><Field label="Internal comment"><Input name="comment" maxLength={2000} /></Field>
        <div className="row wrap"><Button type="submit" kind="primary" busy={save.isPending}>Save</Button>{x.assigned_user_id !== user!.id && <Button disabled={save.isPending} onClick={() => save.mutate({ assign_to_me: true })}>Assign to me</Button>}</div>
      </Form>}
    </div></Panel>
  );
}
export function Tickets() {
  const { t, can, lang } = useApp(); const qc = useQueryClient(); const man = can("tickets.manage"); const [params, setParams] = useSearchParams(); const id = params.get("id"); const deps = useDepartments();
  const [status, setStatus] = useState(""); const [form, setForm] = useState(false);
  const q = useQuery({ queryKey: ["tickets"], queryFn: () => api("/tickets?limit=200"), refetchInterval: 30000 });
  const add = useMutation({ mutationFn: (v: Values) => api("/tickets", { body: { kind: v.kind, priority: v.priority, description: v.text.trim(), department_id: v.dep || null } }), onSuccess: (r) => { toast("Ticket created"); setForm(false); setStatus(""); setParams({ id: r.id }); }, onSettled: () => { qc.invalidateQueries({ queryKey: ["tickets"] }); qc.invalidateQueries({ queryKey: ["dashboard"] }); } });
  const all: any[] = q.data?.items ?? [], n = (s: string) => (q.data ? all.filter((x) => x.status === s).length : null), sel = all.find((x) => x.id === id);
  const list = all.filter((x) => !status || x.status === status).sort((a, b) => Number(ended(a)) - Number(ended(b)) || String(a.due_at ?? "9").localeCompare(String(b.due_at ?? "9")));
  const pick = (x: any) => setParams({ id: x.id });
  return (
    <>
      <PageHead left={<Tabs label="Status" value={status} onChange={setStatus} items={[["", "All", q.data ? all.length : null], ["open", "Open", n("open")], ["in_progress", "In progress", n("in_progress")], ["resolved", "Resolved", n("resolved")], ["closed", "Closed", n("closed")]]} />}>{man && <Button kind="primary" icon={Plus} onClick={() => { add.reset(); setForm(true); }}>New ticket</Button>}</PageHead>
      <div className="grid main-side split frame2 wide" data-open={!!sel}>
        <Panel title="Tickets" sub="Next due first." flush q={q} empty={!!q.data && !list.length && { icon: Ticket, title: status ? "No tickets with this status" : "No tickets", text: "Complaints and enquiries appear here." }}>
          <Table caption="Tickets" rows={list} rowKey={(x) => x.id} onRow={pick} isOn={(x) => x.id === id} cols={[
            { h: "Ticket", c: "main", s: (x) => x.ref, v: (x) => <div className="nb"><LinkButton onClick={() => pick(x)}>{x.ref}</LinkButton><div className="cap mut" style={{ fontWeight: 400 }}>{t(words(x.kind))}</div></div> }, { h: "Description", s: (x) => x.description, v: (x) => <div className="trunc" style={{ maxWidth: 290 }}>{x.description}</div> },
            { h: "Priority", s: (x) => ["low", "normal", "high", "urgent"].indexOf(x.priority), v: (x) => <Status value={x.priority} /> }, { h: "Due", s: (x) => x.due_at, v: (x) => <span className="nb"><Due x={x} /></span> }, { h: "Status", c: "st", s: (x) => x.status, v: (x) => <Status value={x.status} /> }]} />
          {all.length === 200 && <p className="small sec" style={{ padding: "10px 20px" }}>{t("The latest 200 tickets are shown.")}</p>}
        </Panel>
        {sel ? <TicketView key={sel.id + sel.status} x={sel} onClose={() => setParams({})} /> : <Panel><State icon={Ticket} title={id && q.data ? "This ticket was not found" : "No ticket selected"} text="Select a ticket to read its history and change its status." /></Panel>}
      </div>
      {form && <FormDrawer title="New ticket" submit="Create ticket" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => add.mutate(v)}><div className="form">
        <Field label="Type"><Select name="kind" opts={["complaint", "enquiry"]} /></Field><Field label="Priority"><Select name="priority" defaultValue="normal" opts={["low", "normal", "high", "urgent"]} /></Field>
        <Field label="Department" wide><Select name="dep" raw opts={[["", t("Not decided")], ...(deps.data?.items ?? []).map((d: any): [string, string] => [d.id, deptName(d, lang)])]} /></Field>
        <Field label="Description" wide hint="Do not write clinical details here."><Textarea name="text" required minLength={5} maxLength={4000} rows={5} /></Field></div></FormDrawer>}
    </>
  );
}
