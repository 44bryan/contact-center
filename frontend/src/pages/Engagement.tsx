/** Referrals, quality reviews, workforce, workflows, reply targets and integrations. */
import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRightLeft, Award, Bot, Briefcase, Check, DatabaseBackup, FileText, GitBranch, Hash, History, ListChecks, LucideIcon, Mail, MessageCircle, Minus, Pause, Pencil, Phone, Play, Plus, Smartphone, Timer, Zap } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bars } from "../components/charts";
import { ContactPicker, ConversationPicker, deptName, patientName, useDepartments, useOpenConversation, useStaff } from "../components/records";
import { ask, Badge, Button, Dialog, failed, Field, FormDrawer, Input, Kpis, LinkButton, Note, PageHead, Pager, Panel, QueryState, Select, Status, Table, Tabs, Textarea, toast, Toggle, Values } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, dec, num, pct, utc, when, words } from "../lib/format";

const DM: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" };

/* ---------- Referrals ---------- */
const STAGES = ["received", "contacted", "booked", "completed", "lost"];
const NEXT: Record<string, [string, string]> = { received: ["contacted", "Mark as contacted"], contacted: ["booked", "Mark as booked"], booked: ["completed", "Mark as completed"] };
const FROM: [string, string][] = [["physician", "Doctor"], ["partner", "Partner"], ["self", "The patient"], ["other", "Other"]];
/** The referral API returns only the contact ID, so read the names from the patient directory. */
function usePatients(ids: string[]) {
  const { t, can } = useApp(); const see = can("contacts.view");
  const all = useQuery({ queryKey: ["contacts", "names"], queryFn: () => api("/contacts?limit=200"), enabled: see && ids.length > 0, staleTime: 60000 });
  const names = new Map<string, string>((all.data?.items ?? []).map((c: any) => [c.id, patientName(c)]));
  const rest = [...new Set(ids)].filter((id) => all.data && !names.has(id)).slice(0, 60);
  useQueries({ queries: rest.map((id) => ({ queryKey: ["contact", id], queryFn: () => api(`/contacts/${id}`), staleTime: 60000 })) }).forEach((q, i) => { const c = q.data as any; if (c) names.set(rest[i], patientName(c)); });
  return (id: string) => names.get(id) ?? `${t("Patient")} ${id.slice(-4)}`;
}
export function Referrals() {
  const { t, can, lang } = useApp(); const qc = useQueryClient(); const man = can("appointments.manage"); const deps = useDepartments();
  const [view, setView] = useState<"board" | "list">("board"); const [form, setForm] = useState(false); const [page, setPage] = useState(0);
  const q = useQuery({ queryKey: ["referrals", page], queryFn: () => api(`/referrals?limit=200&offset=${page * 200}`) });
  const stats = useQuery({ queryKey: ["referrals", "stats"], queryFn: () => api("/referrals/stats") });
  const done = () => qc.invalidateQueries({ queryKey: ["referrals"] });
  const list: any[] = q.data?.items ?? [], s = stats.data, name = usePatients(list.map((r) => r.contact_id));
  const move = useMutation({ mutationFn: (x: { id: string; status: string }) => api(`/referrals/${x.id}/status`, { method: "PUT", body: { status: x.status } }), onSuccess: () => toast("Referral updated"), onError: failed, onSettled: done });
  const add = useMutation({ mutationFn: (v: Values) => api("/referrals", { body: { contact_id: v.contact, referrer_name: v.by.trim(), referrer_type: v.type, referrer_organization: v.org.trim(), referrer_phone: v.phone.trim(), referrer_email: v.email.trim(), department_id: v.dep || null, reason: v.why.trim() } }), onSuccess: () => { toast("Referral added"); setForm(false); }, onSettled: done });
  const lose = async (r: any) => { if (await ask({ title: "Mark this referral as lost?", text: "Use this when the patient cannot be reached or chose another hospital.", yes: "Mark as lost", danger: true })) move.mutate({ id: r.id, status: "lost" }); };
  const next = (r: any) => man && NEXT[r.status] && <Button sm disabled={move.isPending} onClick={() => move.mutate({ id: r.id, status: NEXT[r.status][0] })}>{NEXT[r.status][1]}</Button>;
  const lost = (r: any) => man && NEXT[r.status] && <Button sm kind="quiet" disabled={move.isPending} onClick={() => lose(r)}>Mark as lost</Button>;
  const dep = (r: any) => { const d = deps.data?.items.find((x: any) => x.id === r.department_id); return d ? deptName(d, lang) : r.department_name ?? ""; };
  const from = (r: any) => t(FROM.find((x) => x[0] === r.referrer_type)?.[1] ?? "Other");
  const more = (page > 0 || list.length === 200) && <Pager page={page} more={list.length === 200} busy={q.isFetching} onPage={setPage} />;
  const addButton = man && can("contacts.view") && <Button kind="primary" icon={Plus} onClick={() => { add.reset(); setForm(true); }}>New referral</Button>;
  return (
    <>
      <PageHead left={<Tabs label="View" value={view} onChange={setView} items={[["board", "By stage"], ["list", "List"]]} />}>{addButton}</PageHead>
      <Kpis small q={stats} items={[{ label: "Total referrals", value: num(s?.total) }, { label: "Waiting for first contact", value: num(s?.by_status.received) }, { label: "Booked", value: num(s?.by_status.booked) }, { label: "Completed", value: s?.conversion_rate != null ? pct(s.conversion_rate) : "–", sub: t("Of referrals completed or lost") }]} />
      {view === "board" && list.length ? <><div className="board" tabIndex={0} role="region" aria-label={t("Referrals by stage")}>{STAGES.map((st) => { const own = list.filter((r) => r.status === st); return (
        <section key={st} className="lane"><h3><span>{t(words(st))}</span><span className="mut num">{num(s?.by_status[st] ?? own.length)}</span></h3>
          {own.map((r) => <article key={r.id} className="tile stack g8"><div><b className="b">{name(r.contact_id)}</b>{r.reason && <p className="small sec">{r.reason}</p>}</div><p className="cap mut">{t("From {x}", { x: r.referrer_type === "self" ? t("The patient").toLowerCase() : r.referrer_name })}{r.referrer_organization && `, ${r.referrer_organization}`}</p><p className="cap mut">{[dep(r), date(utc(r.created_at), DM)].filter(Boolean).join(", ")}</p>{man && NEXT[r.status] && <div className="stack g4">{next(r)}{lost(r)}</div>}</article>)}
          {!own.length && <p className="small mut">{t("None")}</p>}</section>); })}</div>{more}</>
        : <Panel title="Referrals" flush q={q} empty={!!q.data && !list.length && { icon: ArrowRightLeft, title: "No referrals yet", text: "Add a referral when a doctor or partner sends a patient." }}>
          <Table caption="Referrals" rows={list} rowKey={(r) => r.id} cols={[{ h: "Patient", c: "main", s: (r) => name(r.contact_id), v: (r) => <div>{name(r.contact_id)}<div className="cap mut mono" style={{ fontWeight: 400 }}>{r.ref}</div></div> }, { h: "Reason", s: (r) => r.reason, v: (r) => r.reason || "–" }, { h: "Referred by", s: (r) => `${r.referrer_name} ${r.referrer_organization}`, v: (r) => <div>{r.referrer_name}<div className="cap mut">{[from(r), r.referrer_organization, r.referrer_phone, r.referrer_email].filter(Boolean).join(", ")}</div></div> },
            { h: "Department", s: dep, v: (r) => dep(r) || "–" }, { h: "Received", s: (r) => r.created_at, v: (r) => date(utc(r.created_at)) }, { h: "Status", c: "st", s: (r) => r.status, v: (r) => <Status value={r.status} /> }, { h: "", c: "ac", v: (r) => man && NEXT[r.status] && <div className="acts">{next(r)}{lost(r)}</div> }]} />{more}</Panel>}
      {form && <FormDrawer title="New referral" submit="Add referral" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => add.mutate(v)}><div className="form">
        <Field label="Patient" wide hint="Search the patients who have already contacted the hospital."><ContactPicker name="contact" required /></Field>
        <Field label="Referred by"><Input name="by" required minLength={2} maxLength={160} /></Field><Field label="Type"><Select name="type" opts={FROM} /></Field><Field label="Organisation"><Input name="org" maxLength={200} /></Field>
        <Field label="Department"><Select name="dep" raw opts={[["", t("Not decided")], ...(deps.data?.items ?? []).map((d: any): [string, string] => [d.id, deptName(d, lang)])]} /></Field><Field label="Phone"><Input name="phone" type="tel" maxLength={40} /></Field><Field label="Email"><Input name="email" type="email" maxLength={200} /></Field>
        <Field label="Reason for referral" wide><Textarea name="why" required maxLength={4000} /></Field></div></FormDrawer>}
    </>
  );
}

/* ---------- Quality reviews ---------- */
const DIMS: [string, string][] = [["professionalism", "Professional manner"], ["accuracy", "Correct information"], ["communication", "Clear writing"], ["empathy", "Empathy"], ["timeliness", "Speed"], ["privacy", "Privacy"], ["escalation", "Passing to others"], ["resolution", "Solving the problem"], ["language", "Language"]];
function Evaluate({ onClose, onDone }: { onClose: () => void; onDone: (id: string) => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const staff = useStaff(); const [conv, setConv] = useState("");
  const c = useQuery({ queryKey: ["conversation", conv], queryFn: () => api(`/conversations/${conv}`), enabled: !!conv });
  // Only staff who took part in the conversation can be scored on it.
  const people = [...new Set<string>([...(c.data?.messages ?? []).filter((m: any) => m.sender_type === "agent").map((m: any) => m.sender_user_id), c.data?.assigned_user_id].filter(Boolean))];
  const save = useMutation({ mutationFn: (v: Values) => api("/qa/scorecards", { body: { conversation_id: v.conv, agent_id: v.staff, scores: Object.fromEntries(DIMS.map(([k]) => [k, Number(v[k])])), coaching_notes: v.note.trim() } }), onSuccess: (r) => { toast("Evaluation submitted"); qc.invalidateQueries({ queryKey: ["qa"] }); onDone(r.id); } });
  return (
    <FormDrawer title="New evaluation" submit="Submit evaluation" busy={save.isPending} error={save.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}>
      <Field label="Conversation" hint="Search by the name or phone number of the patient."><ConversationPicker name="conv" required onPick={(x) => setConv(x?.id ?? "")} /></Field>
      <Field label="Staff" hint="The staff who took part in this conversation."><Select name="staff" raw required disabled={!conv || c.isLoading || !people.length} key={people.join()} opts={[...(people.length === 1 ? [] : [["", t(!conv ? "Choose a conversation first" : c.isLoading ? "Loading" : people.length ? "Select a person" : "No staff in this conversation")] as [string, string]]), ...people.map((id): [string, string] => [id, staff.name(id)])]} /></Field>
      {!!conv && c.data && !people.length && <Note tone="warn">No member of staff answered this conversation, so there is nobody to score.</Note>}
      {DIMS.map(([k, l]) => <fieldset key={k} style={{ border: 0, padding: 0, margin: 0 }}><legend className="lab" style={{ marginBottom: 6 }}>{t(l)}</legend><div className="score">{[1, 2, 3, 4, 5].map((n) => <label key={n}><input type="radio" name={k} value={n} required /><span>{n}</span></label>)}</div></fieldset>)}
      <Field label="Advice for this person"><Textarea name="note" maxLength={2000} /></Field>
    </FormDrawer>
  );
}
export function QAScorecardsPage() {
  const { t, can } = useApp(); const open = useOpenConversation(); const staff = useStaff(); const [sel, setSel] = useState<string | null>(null); const [form, setForm] = useState(false); const [page, setPage] = useState(0);
  // Roles that the permission list marks as "QA: view" stay read-only here. The server does not check this yet. See docs/redesign/RBAC_REVIEW.md.
  const score = can("qa.manage") || (can("conversations.view") && !can("qa.view"));
  const q = useQuery({ queryKey: ["qa", "list", page], queryFn: () => api(`/qa/scorecards?limit=100&offset=${page * 100}`) });
  const sum = useQuery({ queryKey: ["qa", "summary"], queryFn: () => api("/qa/summary?days=90") });
  const list: any[] = q.data?.items ?? [], x = list.find((s) => s.id === sel) ?? list[0], S = sum.data, n = S?.total_evaluations;
  const convs = [...new Set(list.map((s) => s.conversation_id).filter(Boolean))].slice(0, 40) as string[], who = new Map<string, string>();
  useQueries({ queries: convs.map((id) => ({ queryKey: ["conversation", id], queryFn: () => api(`/conversations/${id}`), staleTime: 60000 })) }).forEach((c, i) => { const d = c.data as any; if (d) who.set(convs[i], patientName(d.contact)); });
  const patient = (s: any) => (s.conversation_id ? who.get(s.conversation_id) ?? `${t("Conversation")} ${s.conversation_id.slice(-6)}` : "–");
  const low = S?.by_dimension && n ? DIMS.map(([k, l]) => [l, S.by_dimension[k]] as [string, number]).sort((a, b) => a[1] - b[1])[0] : null;
  const add = score && <Button kind="primary" icon={Plus} onClick={() => setForm(true)}>New evaluation</Button>;
  return (
    <>
      <PageHead left={<p className="small">{t("The figures cover the last 90 days. The list shows every evaluation.")}</p>}>{add}</PageHead>
      <Kpis small q={sum} items={[{ label: "Average score", value: n ? pct(S.avg_pct) : "–", sub: n ? t("{a} of {b} points", { a: dec(S.avg_score), b: 45 }) : undefined }, { label: "Evaluations", value: num(n) }, { label: "Staff evaluated", value: num(S?.by_agent.length) }, { label: "Lowest area", value: low ? `${dec(low[1])} / 5` : "–", sub: low && t(low[0]) }]} />
      <div className="grid wide-side">
        <Panel title="Evaluations" flush q={q} empty={!!q.data && !list.length && { icon: Award, title: "No evaluations yet", text: score ? "Score a conversation to start." : "Evaluations appear here." }}>
          <Table caption="Evaluations" rows={list} rowKey={(s) => s.id} onRow={(s) => setSel(s.id)} isOn={(s) => s.id === x?.id} cols={[{ h: "Staff", c: "main", s: (s) => staff.name(s.agent_id), v: (s) => <LinkButton onClick={() => setSel(s.id)}>{staff.name(s.agent_id)}</LinkButton> }, { h: "Conversation", s: patient, v: patient }, { h: "Score", c: "n", s: (s) => s.overall_score, v: (s) => `${s.overall_score} / ${s.max_score}` }, { h: "AI helped", s: (s) => Number(s.ai_assisted), v: (s) => t(s.ai_assisted ? "Yes" : "No") }, { h: "Date", s: (s) => s.created_at, v: (s) => date(utc(s.created_at)) }, { h: "Status", c: "st", s: (s) => s.status, v: (s) => <Status value={s.status} /> }]} />
          {(q.data?.total ?? 0) > 100 && <Pager page={page} pages={Math.ceil(q.data.total / 100)} busy={q.isFetching} onPage={setPage} />}
        </Panel>
        <Panel title={x ? <>{staff.name(x.agent_id)}</> : "Scores"} sub={x && t("{a} of {b} points", { a: x.overall_score, b: x.max_score })} q={q} empty={!!q.data && !x && { icon: Award, title: "No evaluation selected", text: "Choose an evaluation to see each score." }}>{x && <div className="stack g16">
          <Bars rows={DIMS.map(([k, l]) => ({ label: l, v: x.scores?.[k] ?? 0 }))} max={5} label="Scores" />
          {x.coaching_notes && <div><h3 style={{ marginBottom: 4 }}>{t("Advice for this person")}</h3><p className="sec">{x.coaching_notes}</p></div>}
          <p className="small mut">{t("Scored by {x}, {d}", { x: staff.name(x.reviewer_id), d: when(utc(x.created_at)) })}</p>
          {x.conversation_id && <div><Button onClick={() => open(x.conversation_id)}>Read the conversation</Button></div>}</div>}</Panel>
      </div>
      {!staff.all && <p className="small mut">{t("Only administrators can see the names of all staff. Other roles see a short code.")}</p>}
      {form && <Evaluate onClose={() => setForm(false)} onDone={(id) => { setForm(false); setPage(0); setSel(id); }} />}
    </>
  );
}

/* ---------- Workforce ---------- */
const AVAIL: Record<string, [string, "" | "ok" | "warn"]> = { available: ["Available", "ok"], busy: ["Busy", "warn"], in_call: ["On a call", "warn"], away: ["Away", ""], offline: ["Offline", ""] };
export function WorkforceManagement() {
  const { t, lang } = useApp(); const deps = useDepartments(); const q = useQuery({ queryKey: ["users"], queryFn: () => api("/users?limit=200"), refetchInterval: 30000 });
  const order = Object.keys(AVAIL), list: any[] = (q.data?.items ?? []).filter((u: any) => u.is_active).sort((a: any, b: any) => order.indexOf(a.availability) - order.indexOf(b.availability)), n = (...k: string[]) => num(list.filter((u) => k.includes(u.availability)).length);
  const dep = (id?: string) => { const d = deps.data?.items.find((x: any) => x.id === id); return d ? deptName(d, lang) : ""; }, cover = (deps.data?.items ?? []).map((d: any) => ({ d, own: list.filter((u) => u.department_id === d.id) })).filter((x: any) => x.own.length);
  return (
    <>
      <Kpis q={q} items={[{ label: "Available now", value: n("available"), sub: t("of {n} staff", { n: num(list.length) }) }, { label: "Busy or on a call", value: n("busy", "in_call") }, { label: "Away", value: n("away") }, { label: "Offline", value: n("offline") }]} />
      <div className="grid wide-side">
        <Panel title="Staff" sub="Available staff first" flush q={q} empty={!!q.data && !list.length && { icon: Briefcase, title: "No staff accounts", text: "Create accounts in Users & Roles." }}>
          <Table caption="Staff" rows={list} rowKey={(u) => u.id} cols={[{ h: "Name", c: "main", s: (u) => `${u.full_name} ${u.email}`, v: (u) => <span className="row"><span className="avatar" aria-hidden="true">{u.full_name.slice(0, 1)}</span><span>{u.full_name}<span className="cap mut" style={{ display: "block", fontWeight: 400 }}>{u.email}</span></span></span> }, { h: "Role", s: (u) => t(u.role), v: (u) => t(u.role) }, { h: "Department", s: (u) => dep(u.department_id), v: (u) => dep(u.department_id) || "–" }, { h: "Last sign-in", s: (u) => u.last_login_at, v: (u) => (u.last_login_at ? when(utc(u.last_login_at)) : t("Never")) },
            { h: "Status", c: "st", s: (u) => order.indexOf(u.availability), v: (u) => { const [l, tone] = AVAIL[u.availability] ?? [words(u.availability), ""]; return <Badge tone={tone}>{l}</Badge>; } }]} />
        </Panel>
        <Panel title="Cover by department" sub="Who can take a conversation now" q={q} empty={!!q.data && !cover.length && { icon: Briefcase, title: "Nothing to show yet", text: "No staff account is linked to a department." }}><ul className="stack">{cover.map(({ d, own }: any) => { const a = own.filter((u: any) => u.availability === "available").length; return <li key={d.id} className="row"><span className="grow">{deptName(d, lang)}</span>{a ? <Badge tone="ok">{t("{n} available", { n: a })}</Badge> : <Badge tone="warn">No one available</Badge>}</li>; })}</ul></Panel>
      </div>
      <p className="small mut">{t("Each person sets their own status in the top bar. Shifts and working hours are not recorded yet.")}</p>
    </>
  );
}

/* ---------- Workflows ---------- */
const TRIGGER: [string, string][] = [["event", "When something happens"], ["schedule", "On a schedule"], ["webhook", "From another system"], ["manual", "Started by staff"]];
const stepName = (s: any) => String(typeof s === "string" ? s : s?.label ?? s?.name ?? s?.data?.label ?? s?.type ?? "");
function Runs({ w, onClose }: { w: any; onClose: () => void }) {
  const { t } = useApp(); const q = useQuery({ queryKey: ["workflows", "runs", w.id], queryFn: () => api(`/workflows/${w.id}/runs?limit=50`) }); const list: any[] = q.data?.items ?? [];
  return <Dialog drawer title="Run history" onClose={onClose}><div className="db"><QueryState q={q} empty={!!q.data && !list.length && { icon: History, title: "No runs yet", text: "Each run appears here." }}><ol className="timeline">{list.map((r) => <li key={r.id}><History size={17} aria-hidden="true" /><div className="row"><span className="grow num">{when(utc(r.started_at))}</span><Status value={r.status} /></div>{(r.execution_log ?? []).some((x: any) => /simulat/i.test(x.note ?? "")) && <p className="cap mut">{t("Simulated. No step was carried out.")}</p>}{r.error && <p className="cap" style={{ color: "var(--urgent-ink)" }}>{r.error}</p>}</li>)}</ol></QueryState></div></Dialog>;
}
export function WorkflowBuilder() {
  const { t } = useApp(); const qc = useQueryClient(); const [sel, setSel] = useState<string | null>(null); const [form, setForm] = useState(false); const [runs, setRuns] = useState(false);
  const q = useQuery({ queryKey: ["workflows"], queryFn: () => api("/workflows") }); const list: any[] = q.data?.items ?? [], w = list.find((x) => x.id === sel) ?? list[0], done = () => qc.invalidateQueries({ queryKey: ["workflows"] });
  const act = useMutation({ mutationFn: (to: string) => api(`/workflows/${w.id}/${to}`, { method: "POST" }), onSuccess: (_, to) => toast(to === "run" ? "Run recorded. No step was carried out." : "Workflow updated"), onError: failed, onSettled: done });
  const add = useMutation({ mutationFn: (v: Values) => api("/workflows", { body: { name: v.name.trim(), trigger_type: v.trigger, description: v.text.trim() } }), onSuccess: (r) => { toast("Workflow created"); setForm(false); setSel(r.id); }, onSettled: done });
  const addButton = <Button kind="primary" icon={Plus} onClick={() => { add.reset(); setForm(true); }}>New workflow</Button>, start = (x: any) => t(TRIGGER.find((k) => k[0] === x.trigger_type)?.[1] ?? words(x.trigger_type));
  return (
    <>
      <Note tone="warn">Workflows can be recorded and published, but the steps are not carried out yet. Every run is simulated.</Note>
      <PageHead>{addButton}</PageHead>
      <div className="grid wide-side">
        <Panel title="Workflows" flush q={q} empty={!!q.data && !list.length && { icon: GitBranch, title: "No workflows yet", text: "Create one to describe a repeated task." }}><Table caption="Workflows" rows={list} rowKey={(x) => x.id} onRow={(x) => setSel(x.id)} isOn={(x) => x.id === w?.id} cols={[{ h: "Name", c: "main", s: (x) => x.name, v: (x) => <div><LinkButton onClick={() => setSel(x.id)}>{x.name}</LinkButton><div className="cap mut" style={{ fontWeight: 400 }}>{t("Version {n}", { n: x.version })}</div></div> }, { h: "Starts", s: start, v: start }, { h: "Runs", c: "n", s: (x) => x.total_runs, v: (x) => num(x.total_runs) }, { h: "Last run", s: (x) => x.last_run_at, v: (x) => (x.last_run_at ? when(utc(x.last_run_at)) : t("Never")) }, { h: "Status", c: "st", s: (x) => x.status, v: (x) => <Status value={x.status} /> }]} /></Panel>
        {w && <Panel title={<>{w.name}</>} sub={w.description && <>{w.description}</>}><div className="stack g16">
          {w.nodes?.length ? <ol className="flow">{w.nodes.map((s: any, i: number) => { const I = i === 0 ? Zap : ListChecks; return <li key={i}><I size={18} aria-hidden="true" /><div><span className="cap mut">{i === 0 ? t("Starts") : t("Step {n}", { n: i })}</span><p>{words(stepName(s))}</p></div></li>; })}</ol> : <p className="sec">{t("No steps are recorded for this workflow.")}</p>}
          <div className="row wrap">
            {w.status === "draft" && <Button kind="primary" busy={act.isPending} onClick={() => act.mutate("publish")}>Publish</Button>}{w.status === "paused" && <Button kind="primary" icon={Play} busy={act.isPending} onClick={() => act.mutate("publish")}>Resume</Button>}
            {w.status === "published" && <><Button icon={Pause} disabled={act.isPending} onClick={() => act.mutate("pause")}>Pause</Button><Button icon={Play} disabled={act.isPending} onClick={() => act.mutate("run")}>Simulate a run</Button></>}
            <Button kind="quiet" icon={History} onClick={() => setRuns(true)}>Run history</Button>
            {w.status !== "archived" && <Button kind="quiet" disabled={act.isPending} onClick={async () => { if (await ask({ title: "Archive this workflow?", text: "An archived workflow cannot be published again.", yes: "Archive", danger: true })) act.mutate("archive"); }}>Archive</Button>}
          </div></div></Panel>}
      </div>
      {runs && w && <Runs w={w} onClose={() => setRuns(false)} />}
      {form && <FormDrawer title="New workflow" submit="Create workflow" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => add.mutate(v)}><Field label="Workflow name"><Input name="name" required maxLength={200} /></Field><Field label="Starts"><Select name="trigger" opts={TRIGGER} /></Field><Field label="Description"><Textarea name="text" maxLength={1000} /></Field></FormDrawer>}
    </>
  );
}

/* ---------- Reply targets ---------- */
export function SLAPolicies() {
  const { t } = useApp(); const qc = useQueryClient(); const [edit, setEdit] = useState<any | null>(null); const e = edit?.id ? edit : null;
  const mins = (m: number) => (m < 60 ? `${m} min` : m < 1440 ? `${dec(m / 60, m % 60 ? 1 : 0)} h` : t(m === 1440 ? "{n} day" : "{n} days", { n: dec(m / 1440, m % 1440 ? 1 : 0) }));
  const q = useQuery({ queryKey: ["sla"], queryFn: () => api("/sla/policies") }), list: any[] = q.data?.items ?? [], done = () => qc.invalidateQueries({ queryKey: ["sla"] });
  const save = useMutation({ mutationFn: (v: Values) => api(e ? `/sla/policies/${e.id}` : "/sla/policies", { method: e ? "PUT" : "POST", body: { name: v.name.trim(), description: v.text.trim(), priority: v.priority, department_id: e?.department_id ?? null, first_response_minutes: Number(v.first), resolution_minutes: Number(v.res), business_hours_only: v.hours, is_active: v.on } }), onSuccess: () => { toast("Policy saved"); setEdit(null); }, onSettled: done });
  const remove = useMutation({ mutationFn: (id: string) => api(`/sla/policies/${id}`, { method: "DELETE" }), onSuccess: () => toast("Policy deleted"), onError: failed, onSettled: done });
  const show = (x: any) => { save.reset(); setEdit(x); }, add = <Button kind="primary" icon={Plus} onClick={() => show({})}>New policy</Button>;
  return (
    <>
      <PageHead left={<p className="small">{t("Reply targets for each priority. They are recorded here. Alerts for late replies are not available yet.")}</p>}>{add}</PageHead>
      {!list.length ? <Panel q={q} empty={{ icon: Timer, title: "No reply targets yet", text: "Set how fast staff should answer." }} />
        : <div className="grid c2">{list.map((x) => <article key={x.id} className="panel"><div className="pbody stack g16">
          <div className="row top"><div className="grow"><h2>{x.name}</h2><p className="small sec">{x.business_hours_only ? t("Working hours only, {a} to {b}", { a: x.business_start, b: x.business_end }) : t("Day and night")}</p>{x.description && <p className="small mut">{x.description}</p>}</div><Status value={x.priority} /><Badge tone={x.is_active ? "ok" : ""}>{x.is_active ? "Active" : "Inactive"}</Badge></div>
          <div className="grid c2" style={{ gridTemplateColumns: "1fr 1fr" }}>{([["First reply", x.first_response_target_min], ["Resolution", x.resolution_target_min]] as [string, number][]).map(([l, m]) => <div key={l}><span className="small mut">{t(l)}</span><b className="num" style={{ display: "block", fontSize: 28, lineHeight: "34px", fontWeight: 600 }}>{mins(m)}</b></div>)}</div>
          <div className="row"><Button sm icon={Pencil} onClick={() => show(x)}>Edit</Button><Button sm kind="quiet" disabled={remove.isPending} onClick={async () => { if (await ask({ title: "Delete this policy?", text: "Conversations with this priority will have no reply target.", yes: "Delete", danger: true })) remove.mutate(x.id); }}>Delete</Button></div>
        </div></article>)}</div>}
      {edit && <FormDrawer title={e ? "Edit policy" : "New policy"} submit={e ? "Save" : "Create policy"} busy={save.isPending} error={save.error} onClose={() => setEdit(null)} onSubmit={(v) => save.mutate(v)}><div className="form">
        <Field label="Policy name" wide><Input name="name" required maxLength={160} defaultValue={e?.name} /></Field><Field label="Priority" wide><Select name="priority" opts={["low", "normal", "high", "urgent"]} defaultValue={e?.priority ?? "normal"} /></Field>
        <Field label="First reply (minutes)"><Input name="first" type="number" min={1} max={43200} required defaultValue={e?.first_response_target_min ?? 30} /></Field><Field label="Resolution (minutes)"><Input name="res" type="number" min={1} max={43200} required defaultValue={e?.resolution_target_min ?? 1440} /></Field>
        <Field label="Description" wide><Textarea name="text" maxLength={400} defaultValue={e?.description} /></Field>
        <div className="w2 stack g16"><Toggle name="hours" label="Count working hours only" hint="Turn off to count all day and night." defaultChecked={e?.business_hours_only ?? true} /><Toggle name="on" label="Active" defaultChecked={e?.is_active ?? true} /></div></div></FormDrawer>}
    </>
  );
}

/* ---------- Integrations. The state of each one comes from the server's own checks. ---------- */
const LINKS: { icon: LucideIcon; name: string; what: string; check: RegExp; needs?: string }[] = [
  { icon: MessageCircle, name: "WhatsApp Business", what: "Messages with patients", check: /^WhatsApp/, needs: "WHATSAPP_ACCESS_TOKEN WHATSAPP_PHONE_NUMBER_ID WHATSAPP_APP_SECRET WHATSAPP_VERIFY_TOKEN" }, { icon: Phone, name: "Issabel telephone system", what: "Voice calls", check: /^Voice/, needs: "AMI_HOST AMI_USER AMI_SECRET" },
  { icon: Mail, name: "Email", what: "Newsletters and messages", check: /^Email/, needs: "SMTP_HOST SMTP_PORT SMTP_USER SMTP_PASSWORD SMTP_FROM" }, { icon: Smartphone, name: "SMS gateway", what: "Codes and reminders", check: /^SMS/, needs: "SMS_API_URL SMS_API_TOKEN" },
  { icon: FileText, name: "Patient records (EHR)", what: "Medical records", check: /^EHR/, needs: "EHR_API_URL EHR_API_KEY" }, { icon: Bot, name: "AI provider", what: "Automatic replies", check: /^AI provider/, needs: "OPENAI_API_KEY ANTHROPIC_API_KEY" },
  { icon: DatabaseBackup, name: "Backup", what: "Encrypted copies of the data", check: /^Backups/, needs: "BACKUP_KEY BACKUP_DIR" }, { icon: Hash, name: "Database", what: "All records", check: /^Database/, needs: "DATABASE_URL" },
];
export function Integrations() {
  const { t, can } = useApp(); const go = useNavigate(); const see = can("health.view");
  const q = useQuery({ queryKey: ["health"], queryFn: () => api("/health/status"), enabled: see });
  const all = LINKS.map((x) => { const c = q.data?.checks.find((k: any) => x.check.test(k.name)); return { ...x, status: (c?.status === "live" ? "ok" : c?.status) as string | undefined }; }), on = all.filter((x) => x.status === "ok"), off = all.filter((x) => x.status !== "ok");
  const row = (x: (typeof all)[number]) => <li key={x.name} className="row top" style={{ padding: "16px 20px", gap: 14 }}><span className="chan"><x.icon size={16} aria-hidden="true" /></span><div className="grow stack g4"><b className="b">{t(x.name)}</b><p className="small sec">{t(x.what)}. {t(x.status === "simulated" ? "Simulated for now." : x.status === "not_implemented" ? "The connection is not built yet." : "")}</p>
    {x.status !== "ok" && x.needs && <details className="small"><summary className="link" style={{ cursor: "pointer" }}>{t("What is needed")}</summary><ul className="mono" style={{ marginTop: 6, overflowWrap: "anywhere" }}>{x.needs.split(" ").map((k) => <li key={k}>{k}</li>)}</ul></details>}</div>
    <Badge tone={x.status === "ok" ? "ok" : x.status === "simulated" || x.status === "unknown" ? "warn" : ""} icon={x.status === "ok" ? Check : x.status ? undefined : Minus}>{x.status === "ok" ? "Connected" : x.status === "simulated" ? "Simulated" : x.status === "unknown" ? "Needs attention" : "Not connected"}</Badge></li>;
  if (!see) return <Note tone="warn">Your role can open this page but cannot read the state of the system. Ask an administrator for the permission to view system health.</Note>;
  return (
    <div className="grid c2">
      <Panel title="Not connected" sub="An IT administrator sets these on the server, then restarts it." flush q={q} n={8} empty={!!q.data && !off.length && { icon: Check, title: "Everything is connected", text: "There is nothing left to set up." }}><ul className="divide" style={{ borderTop: "1px solid var(--line)" }}>{off.map(row)}</ul></Panel>
      <Panel title="In use" flush q={q} n={5} acts={<Button sm kind="quiet" onClick={() => go("/health")}>System health</Button>} empty={!!q.data && !on.length && { icon: Minus, title: "Nothing is connected", text: "Open System Health for details." }}><ul className="divide" style={{ borderTop: "1px solid var(--line)" }}>{on.map(row)}</ul></Panel>
    </div>
  );
}
