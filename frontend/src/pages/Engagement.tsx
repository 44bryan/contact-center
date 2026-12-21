/** Referrals, workforce, workflows and integrations. */
import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRightLeft, Bot, Briefcase, Check, DatabaseBackup, FileText, GitBranch, Globe, History, Link2, ListChecks, LucideIcon, Mail, MessageCircle, Minus, Pause, Phone, Play, Plus, Smartphone, Zap } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ContactPicker, deptName, patientName, useDepartments } from "../components/records";
import { ask, Badge, Button, Dialog, failed, Field, FormDrawer, Input, Kpis, LinkButton, Note, PageHead, Pager, Panel, QueryState, Select, Status, Table, Tabs, Textarea, toast, Values } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, num, pct, utc, when, words } from "../lib/format";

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

/* ---------- Integrations. The server says what each one still needs. It gives the names of settings, never their values. ---------- */
const LINKS: Record<string, [LucideIcon, string]> = {
  ai: [Bot, "Automatic replies"], whatsapp: [MessageCircle, "Messages with patients"], email: [Mail, "Newsletters and messages"], sms: [Smartphone, "Codes and reminders"],
  voice: [Phone, "Voice calls"], webchat: [Globe, "Messages from the website"], ehr: [FileText, "Medical records"], backup: [DatabaseBackup, "Encrypted copies of the data"],
};
const STATE: Record<string, [string, "" | "ok" | "warn", string]> = {
  live: ["In use", "ok", ""], ready: ["Ready", "warn", "Everything is set, but it is not in use yet."], simulated: ["Simulated", "warn", "Simulated for now. Nothing leaves this system."],
  not_configured: ["Not connected", "", ""], not_built: ["Not built yet", "", "The connection is not built yet."],
};
export function Integrations() {
  const { t, can } = useApp(); const go = useNavigate();
  const q = useQuery({ queryKey: ["integrations"], queryFn: () => api("/integrations/status") }), all: any[] = q.data?.items ?? [], on = all.filter((x) => x.status === "live"), off = all.filter((x) => x.status !== "live");
  const row = (x: any) => {
    const [Icon, what] = LINKS[x.key] ?? [Link2, ""], [label, tone, note] = STATE[x.status] ?? [words(x.status), "", ""], other = x.missing.filter((m: string) => !x.needs.some((n: any) => n.name === m));
    return <li key={x.key} className="row top" style={{ padding: "16px 20px", gap: 14 }}><span className="chan"><Icon size={16} aria-hidden="true" /></span><div className="grow stack g4"><b className="b">{t(x.name)}</b><p className="small sec">{t(what)}. {t(note)}</p>
      {(!!x.needs.length || !!other.length || !!x.remaining.length) && <details className="small"><summary className="link" style={{ cursor: "pointer" }}>{t("What is needed")}</summary><ul className="stack g4" style={{ marginTop: 6, overflowWrap: "anywhere" }}>
        {x.needs.map((n: any) => <li key={n.name} className="row">{n.set ? <Check size={14} aria-hidden="true" /> : <Minus size={14} aria-hidden="true" />}<span className="mono">{n.name}</span><span className="mut">{t(n.set ? "Set" : "Not set")}</span></li>)}
        {other.map((m: string) => <li key={m} className="row"><Minus size={14} aria-hidden="true" />{t(m)}</li>)}{x.remaining.map((m: string) => <li key={m} className="sec">{t(m)}</li>)}
        {!!x.optional.length && <li className="mut">{t("Optional")}: <span className="mono">{x.optional.join(", ")}</span></li>}</ul></details>}</div>
      <Badge tone={tone} icon={x.status === "live" ? Check : tone ? undefined : Minus}>{label}</Badge></li>;
  };
  return (
    <div className="grid c2">
      <Panel title="Not in use" sub="An IT administrator sets these on the server, then restarts it." flush q={q} n={8} empty={!!q.data && !off.length && { icon: Check, title: "Everything is connected", text: "There is nothing left to set up." }}><ul className="divide" style={{ borderTop: "1px solid var(--line)" }}>{off.map(row)}</ul></Panel>
      <Panel title="In use" flush q={q} n={5} acts={can("health.view") && <Button sm kind="quiet" onClick={() => go("/health")}>System health</Button>} empty={!!q.data && !on.length && { icon: Minus, title: "Nothing is connected", text: "Open System Health for details." }}><ul className="divide" style={{ borderTop: "1px solid var(--line)" }}>{on.map(row)}</ul></Panel>
    </div>
  );
}
