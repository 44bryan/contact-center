/** Referrals, workforce, workflows and integrations. */
import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRightLeft, Bot, Briefcase, Check, DatabaseBackup, FileText, GitBranch, Globe, History, Link2, ListChecks, LucideIcon, Mail, MessageCircle, Minus, Pause, Phone, Play, Plus, Smartphone, Timer, X, Zap } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ContactPicker, deptName, patientName, useDepartments } from "../components/records";
import { ask, Badge, Button, Dialog, failed, Field, FormDrawer, Input, Kpis, LinkButton, Note, PageHead, Pager, Panel, QueryState, Select, Status, Table, Tabs, Textarea, toast, Values } from "../components/ui";
import { api } from "../lib/api";
import { WhatsAppSetup } from "../components/waSetup";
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
      <Kpis hide={!!s && !s.total} small q={stats} items={[{ label: "Total referrals", value: num(s?.total) }, { label: "Waiting for first contact", value: num(s?.by_status.received) }, { label: "Booked", value: num(s?.by_status.booked) }, { label: "Completed", value: s?.conversion_rate != null ? pct(s.conversion_rate) : "–", sub: t("Of referrals completed or lost") }]} />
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

/* ---------- Integrations. The server says what each one still needs. It gives the names of settings, never their values. ---------- */
const LINKS: Record<string, [LucideIcon, string]> = {
  ai: [Bot, "Automatic replies"], whatsapp: [MessageCircle, "Messages with patients"], email: [Mail, "Newsletters and messages"], sms: [Smartphone, "Codes and reminders"],
  voice: [Phone, "Voice calls"], webchat: [Globe, "Messages from the website"], ehr: [FileText, "Medical records"], backup: [DatabaseBackup, "Encrypted copies of the data"],
  worker: [Timer, "Reminders, campaigns, workflows"], database: [DatabaseBackup, "Where everything is stored"], webhooks: [Link2, "Messages arriving from outside"], speech: [Phone, "Transcripts and spoken replies"],
};
const HEALTH: Record<string, [string, "" | "ok" | "warn" | "bad"]> = { healthy: ["Test passed", "ok"], failing: ["Test failed", "bad"], untested: ["Not tested", ""] };
const STATE: Record<string, [string, "" | "ok" | "warn", string]> = {
  live: ["In use", "ok", ""], ready: ["Ready", "warn", "Everything is set, but it is not in use yet."], simulated: ["Simulated", "warn", "Simulated for now. Nothing leaves this system."],
  not_configured: ["Not connected", "", ""], not_built: ["Not built yet", "", "The connection is not built yet."],
};
export function Integrations() {
  const { t, can } = useApp(); const go = useNavigate(); const qc = useQueryClient(); const [testing, setTesting] = useState("");
  const run = useMutation({ mutationFn: (k: string) => { setTesting(k); return api(`/integrations/${k}/test`, { method: "POST" }); }, onSettled: () => { setTesting(""); qc.invalidateQueries({ queryKey: ["integrations"] }); }, onError: failed });
  const q = useQuery({ queryKey: ["integrations"], queryFn: () => api("/integrations/status") }), all: any[] = q.data?.items ?? [], on = all.filter((x) => x.status === "live"), off = all.filter((x) => x.status !== "live");
  const row = (x: any) => {
    const [Icon, what] = LINKS[x.key] ?? [Link2, ""], [label, tone, note] = STATE[x.status] ?? [words(x.status), "", ""], other = x.missing.filter((m: string) => !x.needs.some((n: any) => n.name === m));
    return <li key={x.key} className="row top" style={{ padding: "16px 20px", gap: 14 }}><span className="chan"><Icon size={16} aria-hidden="true" /></span><div className="grow stack g4"><b className="b">{t(x.name)}</b><p className="small sec">{t(what)}. {t(note)}</p>
      <div className="row wrap g8">{x.can_test && can("settings.manage") && <Button sm busy={testing === x.key} onClick={() => run.mutate(x.key)}>Test the connection</Button>}
        <Badge tone={(HEALTH[x.health] ?? HEALTH.untested)[1]}>{t((HEALTH[x.health] ?? HEALTH.untested)[0])}</Badge>
        {x.last_test?.at && <span className="cap mut">{t("Tested {x}", { x: when(utc(x.last_test.at)) })}</span>}
        {x.last_ok_at && <span className="cap mut">{t("Last worked {x}", { x: when(utc(x.last_ok_at)) })}</span>}</div>
      {x.last_test?.steps?.length > 0 && <ul className="small stack g4" aria-label={t("Test result")}>{x.last_test.steps.map((st: any, i: number) => <li key={i} className="row top">{st.ok === true ? <Check size={14} aria-hidden="true" /> : st.ok === false ? <X size={14} aria-hidden="true" /> : <Minus size={14} aria-hidden="true" />}<span><b className="b">{t(st.name)}</b>{st.detail ? <span className="sec"> · {st.detail}</span> : null}</span></li>)}</ul>}
      {!!x.setup_steps?.length && <details className="small"><summary className="link" style={{ cursor: "pointer" }}>{t("How to set this up")}</summary><ol className="stack g4" style={{ margin: "6px 0 0 18px" }}>{x.setup_steps.map((st: string, i: number) => <li key={i} style={{ overflowWrap: "anywhere", minWidth: 0 }}>{t(st)}</li>)}</ol></details>}
      {(!!x.needs.length || !!other.length || !!x.remaining.length) && <details className="small"><summary className="link" style={{ cursor: "pointer" }}>{t("What is needed")}</summary><ul className="stack g4" style={{ marginTop: 6, overflowWrap: "anywhere" }}>
        {x.needs.map((n: any) => <li key={n.name} className="row">{n.set ? <Check size={14} aria-hidden="true" /> : <Minus size={14} aria-hidden="true" />}<span className="mono">{n.name}</span><span className="mut">{t(n.set ? "Set" : "Not set")}</span></li>)}
        {other.map((m: string) => <li key={m} className="row"><Minus size={14} aria-hidden="true" />{t(m)}</li>)}{x.remaining.map((m: string) => <li key={m} className="sec">{t(m)}</li>)}
        {!!x.optional.length && <li className="mut">{t("Optional")}: <span className="mono">{x.optional.join(", ")}</span></li>}</ul></details>}</div>
      <Badge tone={tone} icon={x.status === "live" ? Check : tone ? undefined : Minus}>{label}</Badge></li>;
  };
  const wa = all.find((x) => x.key === "whatsapp");
  return (
    <div className="stack g16">
    {can("settings.manage") && <WhatsAppSetup item={wa} testing={testing === "whatsapp"} canTest={!!wa?.can_test} onTest={() => run.mutate("whatsapp")} />}
    <div className="grid c2">
      <Panel title="Not in use" sub="An IT administrator sets these on the server, then restarts it." flush q={q} n={8} empty={!!q.data && !off.length && { icon: Check, title: "Everything is connected", text: "There is nothing left to set up." }}><ul className="divide" style={{ borderTop: "1px solid var(--line)" }}>{off.map(row)}</ul></Panel>
      <Panel title="In use" flush q={q} n={5} acts={can("health.view") && <Button sm kind="quiet" onClick={() => go("/health")}>System health</Button>} empty={!!q.data && !on.length && { icon: Minus, title: "Nothing is connected", text: "Open System Health for details." }}><ul className="divide" style={{ borderTop: "1px solid var(--line)" }}>{on.map(row)}</ul></Panel>
    </div>
    </div>
  );
}
