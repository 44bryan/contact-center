/** Follow-up tasks: callbacks, chasing, optical orders, missed appointments. Lists, calendar and the supervisor's overview. */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, Check, ClipboardCheck, Plus } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Dialog, Field, FormDrawer, Input, Kpis, Note, PageHead, Pager, Panel, QueryState, Select, Tabs, Textarea, toast, Values } from "../components/ui";
import { useStaff } from "../components/records";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, time, utc, when, words } from "../lib/format";
import { useNavigate, useSearchParams } from "react-router-dom";

export const KINDS: [string, string][] = [["follow_up", "Follow-up"], ["callback", "Callback"], ["appointment", "Appointment"], ["missed_appointment", "Missed appointment"], ["optical_order", "Optical order to collect"], ["complaint", "Complaint"], ["other", "Other"]];
const PRIORITIES: [string, string][] = [["normal", "Normal"], ["low", "Low"], ["high", "High"], ["urgent", "Urgent"]];
const REMIND: [string, string][] = [["", "No reminder"], ["15", "15 minutes before"], ["60", "1 hour before"], ["240", "4 hours before"], ["1440", "1 day before"]];
const REPEAT: [string, string][] = [["none", "Does not repeat"], ["daily", "Every day"], ["weekly", "Every week"], ["monthly", "Every month"]];
/** What the person typed in their own time zone, as the server's UTC. */
export const toUtc = (local: string) => (local ? new Date(local).toISOString().slice(0, 19) : null);

/** Create a follow-up. Opened from the task list, a conversation or a patient record. */
export function TaskDrawer({ link, onClose }: { link?: { conversation_id?: string; contact_id?: string; title?: string }; onClose: () => void }) {
  const { can } = useApp(); const qc = useQueryClient(); const staff = useStaff(); const mayAssign = can("sla.supervise");
  const add = useMutation({
    mutationFn: (v: Values) => api("/tasks", { body: { title: v.title.trim(), detail: v.detail ?? "", kind: v.kind, priority: v.priority, due_at: toUtc(v.due), remind_minutes_before: v.remind ? Number(v.remind) : null, recurrence: v.repeat, recur_until: v.repeat !== "none" ? toUtc(v.until) : null, assigned_user_id: mayAssign && v.who ? v.who : null, ...link } }),
    onSuccess: () => { toast("Follow-up added"); qc.invalidateQueries({ queryKey: ["tasks"] }); qc.invalidateQueries({ queryKey: ["contact-profile"] }); onClose(); },
  });
  return (
    <FormDrawer title="Add a follow-up" submit="Add follow-up" busy={add.isPending} error={add.error} onClose={onClose} onSubmit={(v) => add.mutate(v)}>
      <Field label="What needs to be done"><Input name="title" required minLength={2} maxLength={160} defaultValue={link?.title ?? ""} autoFocus /></Field>
      <div className="grid c2"><Field label="Type"><Select name="kind" opts={KINDS} defaultValue="follow_up" /></Field><Field label="Priority"><Select name="priority" opts={PRIORITIES} defaultValue="normal" /></Field></div>
      <div className="grid c2"><Field label="Due"><Input name="due" type="datetime-local" /></Field><Field label="Reminder"><Select name="remind" opts={REMIND} defaultValue="" /></Field></div>
      <div className="grid c2"><Field label="Repeat"><Select name="repeat" opts={REPEAT} defaultValue="none" /></Field><Field label="Repeat until" hint="Optional. Needs a due date."><Input name="until" type="date" /></Field></div>
      {mayAssign && <Field label="Give to" hint="Leave empty to keep it yourself."><Select name="who" opts={[["", "Me"], ...staff.users.map((u): [string, string] => [u.id, u.full_name])]} defaultValue="" /></Field>}
      <Field label="Notes"><Textarea name="detail" rows={3} maxLength={2000} /></Field>
    </FormDrawer>
  );
}

function Finish({ t, onClose }: { t: any; onClose: () => void }) {
  const qc = useQueryClient();
  const done = useMutation({ mutationFn: (v: Values) => api(`/tasks/${t.id}/complete`, { body: { outcome: v.outcome ?? "" } }), onSuccess: (r: any) => { toast(r.next_id ? "Done. The next one is scheduled." : "Follow-up completed"); qc.invalidateQueries({ queryKey: ["tasks"] }); qc.invalidateQueries({ queryKey: ["contact-profile"] }); onClose(); } });
  return <FormDrawer title="Complete this follow-up" submit="Mark as done" busy={done.isPending} error={done.error} onClose={onClose} onSubmit={(v) => done.mutate(v)}><p className="b">{t.title}</p><Field label="What happened" hint="Optional. For example: patient told, glasses collected."><Textarea name="outcome" rows={3} maxLength={2000} autoFocus /></Field></FormDrawer>;
}

function Reassign({ t, onClose }: { t: any; onClose: () => void }) {
  const qc = useQueryClient(); const staff = useStaff();
  const move = useMutation({ mutationFn: (v: Values) => api(`/tasks/${t.id}/reassign`, { body: { user_id: v.who || null } }), onSuccess: () => { toast("Follow-up reassigned"); qc.invalidateQueries({ queryKey: ["tasks"] }); onClose(); } });
  return <FormDrawer title="Give this follow-up to someone" submit="Reassign" busy={move.isPending} error={move.error} onClose={onClose} onSubmit={(v) => move.mutate(v)}><p className="b">{t.title}</p><Field label="Give to"><Select name="who" opts={[["", "Nobody (anyone can take it)"], ...staff.users.map((u): [string, string] => [u.id, u.full_name])]} defaultValue={t.assigned_user_id ?? ""} /></Field></FormDrawer>;
}

function Detail({ t, onClose }: { t: any; onClose: () => void }) {
  const { t: tr } = useApp(); const staff = useStaff();
  return (
    <Dialog drawer title={t.title} onClose={onClose}><div className="db stack g16">
      <div className="row wrap">{t.overdue && <Badge tone="bad">Overdue</Badge>}{t.escalated && <Badge tone="warn">Passed to a supervisor</Badge>}<Badge>{tr(KINDS.find((k) => k[0] === t.kind)?.[1] ?? t.kind)}</Badge><Badge>{tr(words(t.priority))}</Badge></div>
      {t.detail && <p>{t.detail}</p>}
      <p className="small sec">{t.due_at ? `${tr("Due")} ${when(utc(t.due_at))}` : tr("No due date")}{t.recurrence !== "none" ? `, ${tr(REPEAT.find((r) => r[0] === t.recurrence)![1]).toLowerCase()}` : ""} · {tr("With")} {staff.name(t.assigned_user_id)}</p>
      {t.outcome && <Note><b className="b">{tr("Outcome")}:</b> {t.outcome}</Note>}
      <section className="sect"><h3>{tr("History")}</h3><ul className="stack g4">{[...t.history].reverse().map((h: any, i: number) => <li key={i} className="small"><span className="mut num">{when(utc(h.at))}</span> {h.by === "system" ? tr("System") : h.by}: {h.what}</li>)}</ul></section>
    </div></Dialog>
  );
}

type View = "mine" | "today" | "overdue" | "week" | "all" | "unassigned" | "done";
export function TaskList({ filter, compact }: { filter?: Record<string, string>; compact?: boolean }) {
  const { t, can, user } = useApp(); const nav = useNavigate(); const staff = useStaff(); const sup = can("sla.supervise");
  const [view, setView] = useState<View>(filter ? "all" : "mine"); const [page, setPage] = useState(0);
  const [pick, setPick] = useState<{ kind: "done" | "move" | "open"; t: any } | null>(null);
  const qs = new URLSearchParams({ view: filter ? "all" : view, limit: String(compact ? 10 : 30), offset: String(page * 30), ...filter }).toString();
  const q = useQuery<any>({ queryKey: ["tasks", qs], queryFn: ({ signal }) => api(`/tasks?${qs}`, { signal }), placeholderData: keepPreviousData, refetchInterval: 60000 });
  const items: any[] = q.data?.items ?? [];
  const row = (x: any) => (
    <li key={x.id} style={{ padding: "10px 16px" }} className="row wrap">
      {x.status === "open" && can("tasks.manage") && (x.assigned_user_id === user!.id || sup) ? <Button sm icon={Check} onClick={() => setPick({ kind: "done", t: x })} aria-label={t("Complete: {x}", { x: x.title })}>Done</Button> : <Badge tone={x.status === "done" ? "ok" : ""}>{t(words(x.status))}</Badge>}
      <button type="button" className="link grow" style={{ textAlign: "left", minWidth: 160 }} onClick={() => setPick({ kind: "open", t: x })}><b className="b">{x.title}</b><span className="small sec" style={{ display: "block" }}>{x.contact_name || ""}{x.contact_name ? " · " : ""}{t(KINDS.find((k) => k[0] === x.kind)?.[1] ?? x.kind)}</span></button>
      {x.overdue ? <Badge tone="bad">Overdue</Badge> : null}{x.escalated ? <Badge tone="warn">Escalated</Badge> : null}
      <span className="small num sec">{x.due_at ? when(utc(x.due_at)) : t("No due date")}</span>
      {!compact && <span className="small mut">{staff.name(x.assigned_user_id)}</span>}
      {x.status === "open" && (sup || (!x.assigned_user_id && can("tasks.manage"))) && <Button sm onClick={() => setPick({ kind: "move", t: x })}>{x.assigned_user_id ? "Reassign" : "Take it"}</Button>}
      {x.contact_id && !compact && <Button sm onClick={() => nav(`/contacts?id=${x.contact_id}`)}>Patient</Button>}
    </li>
  );
  return (
    <>
      {!filter && <div style={{ padding: "0 16px 8px" }}><Tabs label="Follow-ups" value={view} onChange={(v) => { setView(v); setPage(0); }} items={[["mine", "Mine"], ["today", "Due today"], ["overdue", "Overdue"], ["week", "This week"], ...(sup ? [["unassigned", "Unassigned"] as [View, string]] : []), ["all", "Everyone"], ["done", "Closed"]]} /></div>}
      <QueryState q={q} empty={!items.length && { icon: ClipboardCheck, title: "Nothing to do here", text: view === "overdue" ? "No follow-up is late." : "Follow-ups you add or are given appear here." }}>
        <ul className="divide">{items.map(row)}</ul>
        {(q.data?.total ?? 0) > 30 && !compact && <Pager page={page} pages={Math.ceil(q.data.total / 30)} onPage={setPage} busy={q.isFetching} />}
      </QueryState>
      {pick?.kind === "done" && <Finish t={pick.t} onClose={() => setPick(null)} />}
      {pick?.kind === "move" && (sup ? <Reassign t={pick.t} onClose={() => setPick(null)} /> : <TakeIt t={pick.t} id={user!.id} onClose={() => setPick(null)} />)}
      {pick?.kind === "open" && <Detail t={pick.t} onClose={() => setPick(null)} />}
    </>
  );
}

function TakeIt({ t, id, onClose }: { t: any; id: string; onClose: () => void }) {
  const qc = useQueryClient();
  const go = useMutation({ mutationFn: () => api(`/tasks/${t.id}/reassign`, { body: { user_id: id } }), onSuccess: () => { toast("It is yours now"); qc.invalidateQueries({ queryKey: ["tasks"] }); onClose(); } });
  return <FormDrawer title="Take this follow-up?" submit="Take it" busy={go.isPending} error={go.error} onClose={onClose} onSubmit={() => go.mutate()}><p className="b">{t.title}</p></FormDrawer>;
}

function Calendar() {
  const { t } = useApp(); const [mine, setMine] = useState(true); const [pick, setPick] = useState<any>(null);
  const start = new Date(); start.setHours(0, 0, 0, 0);
  const q = useQuery<any>({ queryKey: ["tasks", "calendar", mine], queryFn: () => api(`/tasks/calendar?start=${start.toISOString().slice(0, 19)}&days=28&mine=${mine}`) });
  const days: any[] = q.data?.days ?? [];
  return (
    <>
      <div style={{ padding: "0 16px 8px" }}><Tabs label="Whose" value={mine ? "me" : "all"} onChange={(v) => setMine(v === "me")} items={[["me", "Mine"], ["all", "Everyone"]]} /></div>
      <QueryState q={q} empty={!days.length && { icon: CalendarDays, title: "Nothing planned", text: "The next four weeks have no follow-ups with a due date." }}>
        <ol className="stack g16" style={{ padding: "0 16px 16px" }}>{days.map((d) => <li key={d.date}><h3 style={{ fontSize: 14 }}>{date(utc(d.date + "T00:00:00"), { weekday: "long", day: "numeric", month: "long" })}</h3>
          <ul className="stack g4">{d.tasks.map((x: any) => <li key={x.id}><button type="button" className="link" onClick={() => setPick(x)}><span className="num mut">{time(utc(x.due_at))}</span> {x.title}{x.contact_name ? ` · ${x.contact_name}` : ""}</button></li>)}</ul></li>)}</ol>
      </QueryState>
      {pick && <Detail t={pick} onClose={() => setPick(null)} />}
    </>
  );
}

export function Tasks() {
  const { t, can } = useApp(); const [mode, setMode] = useState<"list" | "calendar">("list"); const [add, setAdd] = useState(false); const [params] = useSearchParams();
  const sum = useQuery<any>({ queryKey: ["tasks", "summary"], queryFn: () => api("/tasks/summary"), refetchInterval: 60000 });
  const s = sum.data;
  return (
    <>
      <PageHead left={<p className="sec">{t("Calls to return, patients to chase, orders to collect.")}</p>}>{can("tasks.manage") && <Button kind="primary" icon={Plus} onClick={() => setAdd(true)}>Add a follow-up</Button>}</PageHead>
      {s && <Kpis hide={!s.open && !s.overdue && !s.unassigned && !s.escalated} items={s.open !== undefined ? [{ label: "Open", value: s.open }, { label: "Overdue", value: s.overdue }, { label: "Unassigned", value: s.unassigned }, { label: "Passed to a supervisor", value: s.escalated }]
        : [{ label: "Mine", value: s.mine_open }, { label: "Due today", value: s.mine_today }, { label: "Overdue", value: s.mine_overdue }]} />}
      {s?.by_person?.length > 0 && <Panel title="Workload" sub="Open follow-ups by person."><ul className="divide">{s.by_person.map((p: any) => <li key={p.user} className="row" style={{ padding: "8px 16px" }}><span className="grow">{p.user}</span><span className="num">{p.open}</span>{p.overdue > 0 && <Badge tone="bad">{p.overdue} {t("overdue")}</Badge>}</li>)}</ul></Panel>}
      <Panel flush title={mode === "list" ? "Follow-ups" : "Next four weeks"} acts={<Tabs label="Show as" value={mode} onChange={setMode} items={[["list", "List"], ["calendar", "Calendar"]]} />}>{mode === "list" ? <TaskList /> : <Calendar />}</Panel>
      {add && <TaskDrawer onClose={() => setAdd(false)} link={params.get("conversation") ? { conversation_id: params.get("conversation")! } : undefined} />}
    </>
  );
}
