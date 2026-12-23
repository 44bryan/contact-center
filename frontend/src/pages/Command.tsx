/** Operations command centre: what needs attention now. Every figure comes from an existing endpoint. */
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CircleCheck, Lock } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bars, Donut, Row } from "../components/charts";
import { deptName, patientName, SlaChip, useDepartments, useOpenConversation, useStaff } from "../components/records";
import { Badge, Button, Channel, channelLabel, CHANNELS, Kpis, PageHead, Panel, Select, State, Status, Table } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { minutesSince, num, pct, span, time, utc, words } from "../lib/format";

const LIVE = 15000;
const NO_ACCESS = { icon: Lock, title: "Your role cannot see this", text: "Ask an administrator if you need access." };
const BANDS: [string, number][] = [["Under 5 min", 5], ["5 to 15 min", 15], ["15 to 60 min", 60], ["1 to 4 hours", 240], ["Over 4 hours", Infinity]];
const AVAIL: [string, string, string][] = [["available", "Available", "var(--staff)"], ["busy", "Busy", "var(--wait)"], ["in_call", "In a call", "var(--ai)"], ["away", "Away", "var(--h3)"], ["offline", "Offline", "var(--h2)"]];
const LINK_STATE: Record<string, [string, "" | "ok" | "warn"]> = { live: ["In use", "ok"], ready: ["Ready", "warn"], simulated: ["Simulated", "warn"], not_configured: ["Not connected", ""], not_built: ["Not built yet", ""] };
const count = <T,>(list: T[], key: (x: T) => string) => list.reduce<Record<string, number>>((a, x) => { const k = key(x); a[k] = (a[k] ?? 0) + 1; return a; }, {});

export function CommandCentre() {
  const { t, can, lang, live } = useApp(); const open = useOpenConversation(); const go = useNavigate(); const staff = useStaff();
  const [channel, setChannel] = useState("");
  const see = can("conversations.view"), slaOk = can("dashboard.view", "sla.supervise"), links = can("settings.manage", "health.view"), people = can("users.manage"), tickets = can("tickets.view");
  const ch = channel ? `&channel=${channel}` : "";
  const openQ = useQuery({ queryKey: ["conversations", "command", "open", channel], queryFn: () => api(`/conversations?status=open&limit=200${ch}`), enabled: see, refetchInterval: LIVE });
  const escQ = useQuery({ queryKey: ["waiting", "escalations"], queryFn: () => api("/escalations?status=open&limit=200"), enabled: see, refetchInterval: LIVE });
  const slaQ = useQuery({ queryKey: ["dashboard", "sla", channel], queryFn: () => api(`/sla/performance?days=7${ch}`), enabled: slaOk, refetchInterval: LIVE });
  const linkQ = useQuery({ queryKey: ["integrations"], queryFn: () => api("/integrations/status"), enabled: links, refetchInterval: 60000 });
  const userQ = useQuery({ queryKey: ["users"], queryFn: () => api("/users?limit=200"), enabled: people, refetchInterval: 30000 });
  const tickQ = useQuery({ queryKey: ["tickets"], queryFn: () => api("/tickets?limit=200"), enabled: tickets, refetchInterval: 30000 });
  const deps = useDepartments(tickets);
  const lead = can("sla.supervise");
  const teamQ = useQuery({ queryKey: ["waiting", "workload"], queryFn: () => api("/supervision/workload"), enabled: lead, refetchInterval: LIVE });

  const all: any[] = openQ.data?.items ?? [], escalations: any[] = escQ.data?.items ?? [];
  const since: Record<string, string> = {}; for (const e of escalations) since[e.conversation_id] = e.created_at; // newest first, so the oldest stays
  const waiting = all.filter((c) => c.status === "awaiting_human" || c.status === "escalated")
    .map((c) => ({ ...c, wait: minutesSince(utc(since[c.id] ?? c.updated_at)) })).sort((a, b) => b.wait - a.wait);
  const unassigned = waiting.filter((c) => !c.assigned_user_id);
  const withAi = all.filter((c) => c.control !== "human" && c.status !== "awaiting_human" && c.status !== "escalated");
  const withStaff = all.filter((c) => c.control === "human" && c.assigned_user_id);
  const byId = Object.fromEntries(all.map((c) => [c.id, c]));
  const alerts = escalations.filter((e) => (e.priority === "urgent" || e.priority === "high") && (!channel || byId[e.conversation_id]));
  const bands: Row[] = BANDS.map(([label, max], i) => ({ label, v: waiting.filter((c) => c.wait < max && c.wait >= (BANDS[i - 1]?.[1] ?? 0)).length }));
  const byChannel = count(all, (c: any) => c.channel);
  const openTickets = (tickQ.data?.items ?? []).filter((x: any) => x.status === "open" || x.status === "in_progress");
  const byDept = count(openTickets, (x: any) => x.department_id ?? "");
  const deptRows: Row[] = Object.entries(byDept).sort((a, b) => b[1] - a[1]).map(([id, v]) => ({ label: id ? deptName((deps.data?.items ?? []).find((d: any) => d.id === id) ?? { name_en: "Not known" }, lang) : "No department", v }));
  const users: any[] = (userQ.data?.items ?? []).filter((u: any) => u.is_active);
  const avail = count(users, (u: any) => u.availability);
  const S = slaQ.data, total = openQ.data?.total ?? 0;

  return (
    <>
      <PageHead left={<p className="small">{t(live ? "Updating as messages arrive." : "Updating every 15 seconds.")} {!!openQ.dataUpdatedAt && t("Updated at {x}.", { x: time(new Date(openQ.dataUpdatedAt)) })} {total > 200 && t("Figures cover the 200 most recent open conversations.")}</p>}>
        <Select fit label="Channel" opts={[["", "All channels"], ...["whatsapp", "webchat", "voice", "sms"].map((c): [string, string] => [c, CHANNELS[c].label])]} value={channel} onChange={(e) => setChannel(e.target.value)} />
        {can("sla.supervise", "dashboard.view") && <Button onClick={() => go("/wallboard")}>Wall display</Button>}
        {see && <Button kind="primary" onClick={() => go("/inbox?view=waiting")}>Open the inbox</Button>}
      </PageHead>
      {see && <Kpis q={openQ} items={[
        { label: "Active conversations", value: num(total), sub: t("{a} with AI, {b} with staff", { a: num(withAi.length), b: num(withStaff.length) }) },
        { label: "Waiting for staff", value: num(waiting.length), sub: waiting.length ? t("Longest wait {x}", { x: span(waiting[0].wait) }) : t("No one is waiting") },
        { label: "Unassigned", value: num(unassigned.length), sub: t("Waiting with no staff member") },
        { label: "Urgent alerts", value: num(alerts.length), sub: t("Open escalations, high or urgent") },
        ...(slaOk ? [{ label: "Late against targets", value: S ? num(S.late_now) : "–", sub: S?.first_response?.met_percent != null ? t("{p} first replies on time, 7 days", { p: pct(S.first_response.met_percent) }) : t("No target was measured") }] : []),
      ]} />}
      {see && <div className="grid wide-side">
        <Panel title="Queue" sub="Longest wait first." flush q={openQ} empty={!!openQ.data && !waiting.length && { icon: CircleCheck, title: "No one is waiting", text: "New conversations that need staff will appear here." }}>
          <Table caption="Queue" size={10} rows={waiting} rowKey={(c) => c.id} cols={[
            { h: "Patient", c: "main", v: (c) => patientName(c.contact), s: (c) => patientName(c.contact) },
            { h: "Channel", v: (c) => <Channel value={c.channel} />, s: (c) => c.channel },
            { h: "Waiting", v: (c) => <b className="b num">{span(c.wait)}</b>, s: (c) => c.wait },
            { h: "Holder", v: (c) => (c.assigned_user_id ? staff.name(c.assigned_user_id) : <Badge tone="warn">Unassigned</Badge>) },
            { h: "Target", v: (c) => <SlaChip sla={c.sla} /> },
            { h: "Priority", c: "st", v: (c) => <Status value={c.priority} />, s: (c) => c.priority },
            { h: "", c: "ac", v: (c) => <div className="acts"><Button sm onClick={() => open(c.id)}>Open#verb</Button></div> },
          ]} />
        </Panel>
        <Panel title="Urgent alerts" flush q={escQ} empty={!!escQ.data && !alerts.length && { icon: CircleCheck, title: "No urgent alerts", text: "High and urgent escalations appear here." }}>
          <ul className="divide alerts">{alerts.slice(0, 6).map((e) => <li key={e.id} className="row top"><AlertTriangle size={18} aria-hidden="true" color="var(--urgent-ink)" /><div className="grow"><b className="b">{byId[e.conversation_id] ? patientName(byId[e.conversation_id].contact) : t("Conversation")}</b><div className="small sec">{t(words(e.reason))} · {span(minutesSince(utc(e.created_at)))}</div></div><Button sm onClick={() => open(e.conversation_id)}>Open#verb</Button></li>)}</ul>
        </Panel>
      </div>}
      {see && <div className="grid c3 eq">
        <Panel title="How long people have waited" q={openQ} empty={!!openQ.data && !waiting.length && { icon: CircleCheck, title: "No one is waiting", text: "New conversations that need staff will appear here." }}><Bars rows={bands} label="How long people have waited" /></Panel>
        <Panel title="Who is handling open conversations" q={openQ} empty={!!openQ.data && !all.length && { icon: CircleCheck, title: "No open conversations", text: "Open conversations appear here." }}><Donut centre="open#count" label="Who is handling open conversations" rows={[{ label: "AI assistant", v: withAi.length, color: "var(--c-ai)" }, { label: "With staff", v: withStaff.length, color: "var(--c-staff)" }, { label: "Waiting for staff", v: all.length - withAi.length - withStaff.length, color: "var(--c-wait)" }]} /></Panel>
        <Panel title="Open conversations by channel" q={openQ} empty={!!openQ.data && !all.length && { icon: CircleCheck, title: "No open conversations", text: "Open conversations appear here." }}><Bars width={84} label="Open conversations by channel" rows={Object.entries(byChannel).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ label: channelLabel(k), v, color: `var(--ch-${k}, var(--h5))` }))} /></Panel>
      </div>}
      {lead && <Panel title="Team workload" sub={teamQ.data ? t(teamQ.data.routing?.auto_assign ? "Automatic assignment is on." : "Automatic assignment is off: staff pick from the queue.") : undefined} flush q={teamQ}>
        <Table<any> caption="Team workload" size={10} rows={teamQ.data?.items ?? []} rowKey={(u) => u.id} cols={[
          { h: "Staff member", c: "main", v: (u) => u.full_name, s: (u) => u.full_name },
          { h: "Availability", v: (u) => t(AVAIL.find((a) => a[0] === u.availability)?.[1] ?? "Offline"), s: (u) => u.availability },
          { h: "Open conversations", c: "n", v: (u) => num(u.open), s: (u) => u.open },
        ]} />
      </Panel>}
      {(people || tickets || links) && <div className="grid c3 eq">
        {people && <Panel title="Staff availability" sub="Active accounts, as each person set it." q={userQ}><Bars width={96} label="Staff availability" rows={AVAIL.map(([k, label, color]) => ({ label, color, v: avail[k] ?? 0 }))} /></Panel>}
        {tickets && <Panel title="Open tickets by department" q={tickQ} empty={!!tickQ.data && !openTickets.length && { icon: CircleCheck, title: "No open tickets", text: "Complaints and enquiries appear here." }}><Bars rows={deptRows} label="Open tickets by department" /></Panel>}
        {links && <Panel title="Channel connections" sub="Configuration, not a live test." flush q={linkQ}>
          <ul className="divide alerts">{(linkQ.data?.items ?? []).filter((x: any) => ["whatsapp", "webchat", "sms", "email", "voice", "ai"].includes(x.key)).map((x: any) => { const [label, tone] = LINK_STATE[x.status] ?? [words(x.status), ""]; return <li key={x.key} className="row"><span className="grow">{t(x.name)}</span><Badge tone={tone as any}>{label}</Badge></li>; })}</ul>
        </Panel>}
      </div>}
      {!see && !people && !tickets && !links && <section className="panel"><State {...NO_ACCESS} /></section>}
    </>
  );
}
