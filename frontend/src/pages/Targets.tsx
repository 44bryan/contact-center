/** Reply targets: the policies, and how well staff meet them. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Download, Pencil, Plus, Timer } from "lucide-react";
import { useState } from "react";
import { Bars, Columns, Legend, Part } from "../components/charts";
import { deptName, SlaChip, useDepartments, useOpenConversation, useStaff } from "../components/records";
import { ask, Badge, Button, channelLabel, CHANNELS, failed, Field, FormDrawer, Input, Kpis, Note, PageHead, Panel, Select, Status, Table, Tabs, Textarea, toast, Toggle, Values } from "../components/ui";
import { api, download } from "../lib/api";
import { useApp } from "../lib/app";
import { date, dec, num, pct, utc, words } from "../lib/format";

const useMins = () => { const { t } = useApp(); return (m: number) => (m < 60 ? `${num(m, { maximumFractionDigits: 1 })} min` : m < 1440 ? `${dec(m / 60, m % 60 ? 1 : 0)} h` : t(m === 1440 ? "{n} day" : "{n} days", { n: dec(m / 1440, m % 1440 ? 1 : 0) })); };
const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

function PolicyForm({ e, onClose }: { e: any | null; onClose: () => void }) {
  const { t, lang } = useApp(); const qc = useQueryClient(); const deps = useDepartments(); const [hours, setHours] = useState<boolean>(e?.business_hours_only ?? true);
  const save = useMutation({
    mutationFn: (v: Values) => {
      const days = DAYS.map((_, i) => i + 1).filter((d) => v[`day${d}`]);
      if (hours && !days.length) throw new Error("Choose at least one working day");
      if (hours && v.from >= v.to) throw new Error("Working hours must end after they start");
      return api(e ? `/sla/policies/${e.id}` : "/sla/policies", { method: e ? "PUT" : "POST", body: { name: v.name.trim(), description: v.text.trim(), priority: v.priority, department_id: v.dep || null, first_response_minutes: Number(v.first), resolution_minutes: Number(v.res), business_hours_only: hours, ...(hours ? { business_start: v.from, business_end: v.to, business_days: days } : {}), is_active: v.on } });
    },
    onSuccess: () => { toast("Policy saved"); onClose(); }, onSettled: () => { for (const k of ["sla", "conversations", "conversation"]) qc.invalidateQueries({ queryKey: [k] }); },
  });
  return (
    <FormDrawer title={e ? "Edit policy" : "New policy"} submit={e ? "Save" : "Create policy"} busy={save.isPending} error={save.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}><div className="form">
      <Field label="Policy name" wide><Input name="name" required maxLength={120} defaultValue={e?.name} /></Field>
      <Field label="Priority"><Select name="priority" opts={["low", "normal", "high", "urgent"]} defaultValue={e?.priority ?? "normal"} /></Field>
      <Field label="Department" hint="A policy for one department wins over a general one."><Select name="dep" raw key={deps.data ? "ready" : "wait"} defaultValue={e?.department_id ?? ""} opts={[["", t("All departments")], ...(deps.data?.items ?? []).map((d: any): [string, string] => [d.id, deptName(d, lang)])]} /></Field>
      <Field label="First reply (minutes)"><Input name="first" type="number" min={1} max={43200} required defaultValue={e?.first_response_target_min ?? 30} /></Field><Field label="Resolution (minutes)"><Input name="res" type="number" min={1} max={43200} required defaultValue={e?.resolution_target_min ?? 1440} /></Field>
      <div className="w2"><Toggle label="Count working hours only" hint="Turn off to count all day and night." checked={hours} onChange={(x) => setHours(x.target.checked)} /></div>
      {hours && <><Field label="Working hours start"><Input name="from" type="time" required defaultValue={e?.business_start ?? "07:00"} /></Field><Field label="Working hours end"><Input name="to" type="time" required defaultValue={e?.business_end ?? "18:00"} /></Field>
        <fieldset className="w2" style={{ border: 0, padding: 0, margin: 0 }}><legend className="lab" style={{ marginBottom: 8 }}>{t("Working days")}</legend><div className="row wrap" style={{ gap: "10px 18px" }}>{DAYS.map((d, i) => <label key={d} className="row" style={{ minHeight: 28 }}><input type="checkbox" name={`day${i + 1}`} defaultChecked={(e?.business_days ?? [1, 2, 3, 4, 5]).includes(i + 1)} />{t(d)}</label>)}</div></fieldset></>}
      <Field label="Description" wide><Textarea name="text" maxLength={300} defaultValue={e?.description} /></Field>
      <div className="w2"><Toggle name="on" label="Active" defaultChecked={e?.is_active ?? true} /></div></div></FormDrawer>
  );
}

function Policies() {
  const { t, can, lang } = useApp(); const qc = useQueryClient(); const [edit, setEdit] = useState<any | null>(null); const mins = useMins(); const man = can("settings.manage"); const deps = useDepartments();
  const q = useQuery({ queryKey: ["sla", "policies"], queryFn: () => api("/sla/policies") }), list: any[] = q.data?.items ?? [];
  const remove = useMutation({ mutationFn: (id: string) => api(`/sla/policies/${id}`, { method: "DELETE" }), onSuccess: () => toast("Policy deleted"), onError: failed, onSettled: () => qc.invalidateQueries({ queryKey: ["sla"] }) });
  const dep = (id: string) => { const d = deps.data?.items.find((x: any) => x.id === id); return d ? deptName(d, lang) : "–"; };
  const days = (d: number[]) => ((d ?? []).length === 7 ? t("every day") : (d ?? []).map((k) => t(DAYS[k - 1]).slice(0, 3)).join(", "));
  return (
    <>
      <PageHead left={<p className="small">{t("Staff are warned when 80% of the time has passed. Supervisors are told when a reply is late.")}</p>}>{man && <Button kind="primary" icon={Plus} onClick={() => setEdit({})}>New policy</Button>}</PageHead>
      {!list.length ? <Panel q={q} empty={{ icon: Timer, title: "No reply targets yet", text: man ? "Set how fast staff should answer." : "An administrator can set how fast staff should answer." }} />
        : <div className="grid c2">{list.map((x) => <article key={x.id} className="panel"><div className="pbody stack g16">
          <div className="row top"><div className="grow"><h2>{x.name}</h2><p className="small sec">{x.business_hours_only ? `${t("Working hours only, {a} to {b}", { a: x.business_start, b: x.business_end })} (${days(x.business_days)})` : t("Day and night")}</p>{x.department_id && <p className="small sec">{t("Department")}: {dep(x.department_id)}</p>}{x.description && <p className="small mut">{x.description}</p>}</div><Status value={x.priority} /><Badge tone={x.is_active ? "ok" : ""}>{x.is_active ? "Active" : "Inactive"}</Badge></div>
          <div className="grid c2" style={{ gridTemplateColumns: "1fr 1fr" }}>{([["First reply", x.first_response_target_min], ["Resolution", x.resolution_target_min]] as [string, number][]).map(([l, m]) => <div key={l}><span className="small mut">{t(l)}</span><b className="num" style={{ display: "block", fontSize: 28, lineHeight: "34px", fontWeight: 600 }}>{mins(m)}</b></div>)}</div>
          {man && <div className="row"><Button sm icon={Pencil} onClick={() => setEdit(x)}>Edit</Button><Button sm kind="quiet" disabled={remove.isPending} onClick={async () => { if (await ask({ title: "Delete this policy?", text: "Conversations with this priority will have no reply target.", yes: "Delete", danger: true })) remove.mutate(x.id); }}>Delete</Button></div>}
        </div></article>)}</div>}
      {edit && <PolicyForm e={edit.id ? edit : null} onClose={() => setEdit(null)} />}
    </>
  );
}

const PARTS: Part[] = [{ key: "met", label: "On time", color: "var(--h5)" }, { key: "missed", label: "Late", color: "var(--urgent)" }];
function Performance() {
  const { t } = useApp(); const open = useOpenConversation(); const staff = useStaff(); const mins = useMins(); const [days, setDays] = useState(30); const [channel, setChannel] = useState(""); const [busy, setBusy] = useState(false);
  const url = `/sla/performance?days=${days}${channel ? `&channel=${channel}` : ""}`, q = useQuery({ queryKey: ["sla", "performance", url], queryFn: () => api(url), refetchInterval: 60000 });
  const d = q.data, F = d?.first_response, R = d?.resolution, ended = (x: any) => (x ? x.met + x.missed : 0);
  const none = !!d && !d.with_target && { icon: Timer, title: "Nothing to measure", text: "No conversation in this period matches an active reply target." };
  const day = (k: string) => date(new Date(`${k}T12:00:00`), { day: "numeric", month: "short" }), rate = (x: any) => (x.met_percent == null ? "–" : pct(x.met_percent)), took = (x: any) => (x.average_min == null ? "–" : mins(x.average_min));
  const rows: any[] = (d?.by_day ?? []).filter((x: any) => ended(x.first_response));
  const save = async () => { setBusy(true); try { await download(`${url}&format=csv`, `micei-sla-${days}d.csv`); toast("CSV downloaded"); } catch (e) { failed(e); } finally { setBusy(false); } };
  return (
    <>
      <PageHead left={<p className="small">{t("Every conversation that started in this period, measured against the targets that are active now.")}</p>}>
        <Select fit label="Channel" value={channel} opts={[["", "All channels"], ...["whatsapp", "webchat", "voice", "sms"].map((c): [string, string] => [c, CHANNELS[c].label])]} onChange={(e) => setChannel(e.target.value)} />
        <Select fit label="Period" value={days} opts={[[7, "Last 7 days"], [30, "Last 30 days"], [90, "Last 90 days"], [365, "Last 12 months"]]} onChange={(e) => setDays(Number(e.target.value))} />
        <Button icon={Download} busy={busy} disabled={!d?.with_target} onClick={save}>Export CSV</Button></PageHead>
      <Kpis q={q} items={[
        { label: "First replies on time", value: F ? rate(F) : "–", sub: F && t("{a} of {b} replies", { a: num(F.met), b: num(ended(F)) }) }, { label: "Average first reply", value: F ? took(F) : "–", sub: t("Counted time") },
        { label: "Resolved on time", value: R ? rate(R) : "–", sub: R && t("{a} of {b} cases held by staff", { a: num(R.met), b: num(ended(R)) }) }, { label: "Late now", value: num(d?.late_now), sub: t("Still waiting for staff") }]} />
      <div className="grid wide-side">
        <Panel title="First replies by day" sub="On time and late" q={q} empty={none || (!!d && !rows.length && { icon: Timer, title: "No replies yet", text: "Conversations in this period are still waiting." })}><div className="stack g16"><Columns unit="replies" label="First replies by day" parts={PARTS} data={rows.map((x) => ({ label: day(x.key), tip: day(x.key), v: ended(x.first_response), parts: { met: x.first_response.met, missed: x.first_response.missed } }))} /><Legend rows={PARTS} /></div></Panel>
        <Panel title="First replies on time by channel" q={q} empty={none}><Bars max={100} fmt={(n) => pct(n)} label="First replies on time by channel" rows={(d?.by_channel ?? []).filter((x: any) => x.first_response.met_percent != null).map((x: any) => ({ label: channelLabel(x.key), v: x.first_response.met_percent }))} /></Panel>
      </div>
      <Panel title="By priority" flush q={q} empty={none}><Table caption="By priority" filter={false} rows={(d?.by_priority ?? []) as any[]} rowKey={(x) => x.key} cols={[{ h: "Priority", c: "main", v: (x) => t(words(x.key)) }, { h: "Conversations", c: "n", v: (x) => num(x.conversations) }, { h: "First replies on time", c: "n", v: (x) => rate(x.first_response) }, { h: "Average first reply", c: "n", v: (x) => took(x.first_response) }, { h: "Resolved on time", c: "n", v: (x) => rate(x.resolution) }, { h: "Average resolution", c: "n", v: (x) => took(x.resolution) }]} /></Panel>
      <Panel title="Late now" flush q={q} empty={!!d && !d.late_now && { icon: Check, title: "No one is waiting too long", text: "Late conversations appear here." }}>{!!d?.late_now && (d.late.length ? <Table caption="Late now" filter={false} rows={d.late as any[]} rowKey={(x) => x.id} cols={[{ h: "Patient", c: "main", v: (x) => x.name || t("Unknown patient") }, { h: "Priority", v: (x) => <Status value={x.priority} /> }, { h: "Channel", v: (x) => t(channelLabel(x.channel)) }, { h: "With", v: (x) => (x.assigned_user_id ? staff.name(x.assigned_user_id) : t("Nobody yet")) }, { h: "Target", v: (x) => <SlaChip sla={x.sla} /> }, { h: "", c: "ac", v: (x) => <div className="acts"><Button sm onClick={() => open(x.id)}>Open#verb</Button></div> }]} /> : <div className="pbody"><Note>Your role can see how many conversations are late, but not which patients.</Note></div>)}</Panel>
      <p className="small mut">{t("If the AI assistant keeps a conversation, its own answer counts as the first reply. If staff receive it, only a staff reply counts. Public holidays are counted as working days.")}</p>
    </>
  );
}

export function SLAPolicies() {
  const { can } = useApp(); const read = can("dashboard.view", "sla.supervise"), policies = can("settings.manage", "sla.supervise", "conversations.reply"); const [tab, setTab] = useState<"targets" | "results">(policies ? "targets" : "results");
  return <>{read && policies && <Tabs label="Reply targets" value={tab} onChange={setTab} items={[["targets", "Targets"], ["results", "Results"]]} />}{tab === "targets" ? <Policies /> : <Performance />}</>;
}
