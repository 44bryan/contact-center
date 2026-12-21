import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import React, { useEffect, useState } from "react";
import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
  PieChart, Pie, Cell, Legend,
  BarChart, Bar, LabelList,
} from "recharts";
import { MessageSquare, Clock, Bot, TrendingUp, AlertTriangle, ArrowUpDown, CalendarCheck, Ticket, DollarSign, Users, Send, Sparkles } from "lucide-react";
import { Badge, Button, Card, ErrorText, Field, Input, Notice, PageHeader, QueryState, Select, Stat, Table } from "../components/ui";
import { api, fmtUtc } from "../lib/api";
import { useApp } from "../lib/app";
import { Link } from "react-router-dom";
import { french } from "./analyticsFrench";

/* ── Chart colour palette ── */
const PALETTE = ["#3b82f6","#14b8a6","#8b5cf6","#f59e0b","#f43f5e","#10b981","#0ea5e9","#f97316"];
const CH_COLOR: Record<string,string>  = { whatsapp:"#25d366", webchat:"#3b82f6", sms:"#8b5cf6", voice:"#f59e0b" };
const STS_COLOR: Record<string,string> = { open:"#3b82f6", needs_human:"#f59e0b", resolved:"#10b981", escalated:"#f43f5e", closed:"#94a3b8", ai:"#8b5cf6", awaiting_human:"#f59e0b" };

const toRows = (obj: Record<string, number> | undefined) =>
  Object.entries(obj ?? {}).map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value);

const friendlyName = (s: string) =>
  s === "whatsapp" ? "WhatsApp" : s === "sms" ? "SMS" :
  s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, " ");

function download(name: string, rows: (string | number)[][]) {
  const csv = rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(",")).join("\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}

/* ── Shared tooltip ── */
function ChartTip({ active, payload, label, total }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background:"var(--surface)", border:"1px solid var(--line)", borderRadius:6,
      padding:"8px 12px", boxShadow:"var(--shadow-sm)", fontSize:12, minWidth:130 }}>
      {label && <div style={{ fontWeight:600, marginBottom:4, color:"var(--ink)", fontSize:11 }}>{label}</div>}
      {payload.map((p: any, i: number) => (
        <div key={i} style={{ display:"flex", alignItems:"center", gap:6, color:"var(--ink-3)", marginBottom:1 }}>
          <span style={{ width:8, height:8, borderRadius:2, background:p.fill||p.stroke||p.color, flexShrink:0 }}/>
          <span style={{ flex:1 }}>{p.name || p.dataKey}</span>
          <span style={{ fontWeight:600, fontVariantNumeric:"tabular-nums", color:"var(--ink)" }}>
            {Number(p.value).toLocaleString()}{total ? ` (${Math.round(Number(p.value)/total*100)}%)` : ""}
          </span>
        </div>
      ))}
    </div>
  );
}

/* ── Area / volume chart with gradient ── */
type Point = { date: string; conversations: number };
const shortDate = (date: string) => new Date(date).toLocaleDateString("en-GB", { day:"numeric", month:"short", timeZone:"UTC" });

function Volume({ points }: { points: Point[] }) {
  const { lang, dark } = useApp();
  const tr = (k: string) => lang === "fr" ? french[k] ?? k : k;
  const [table, setTable] = useState(false);
  const ax = dark ? "#7a9ab8" : "#94a3b8";
  const grid = dark ? "rgba(255,255,255,.05)" : "rgba(0,0,0,.05)";
  return (
    <Card className="min-w-0" title={tr("Daily conversations")}
      actions={<Button size="sm" disabled={!points.length} onClick={() => setTable(!table)}>{table ? tr("Chart") : tr("Table")}</Button>}>
      {!points.length
        ? <p style={{ padding:"32px 0", textAlign:"center", fontSize:13, color:"var(--muted)" }}>{tr("No conversations for these filters.")}</p>
        : table
        ? <div className="max-h-60 overflow-auto" tabIndex={0} role="region" aria-label={tr("Daily volume")}>
            <Table head={["Date (UTC)","Conversations"]}>{points.map(p => <tr key={p.date}><td>{p.date}</td><td>{p.conversations}</td></tr>)}</Table>
          </div>
        : <div style={{ height:230 }}>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={points} margin={{ top:8, right:12, left:-12, bottom:0 }}>
                <defs>
                  <linearGradient id="volGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%"   stopColor="#0d9488" stopOpacity={0.2}/>
                    <stop offset="100%" stopColor="#0d9488" stopOpacity={0.01}/>
                  </linearGradient>
                </defs>
                <CartesianGrid vertical={false} stroke={grid} strokeDasharray="3 3"/>
                <XAxis dataKey="date" tickFormatter={shortDate} minTickGap={28}
                  tick={{ fontSize:10, fill:ax }} tickLine={false} axisLine={false}/>
                <YAxis allowDecimals={false} width={30}
                  tick={{ fontSize:10, fill:ax }} axisLine={false} tickLine={false}/>
                <Tooltip content={<ChartTip />} cursor={{ stroke:"#0d9488", strokeWidth:1, strokeDasharray:"4 2" }}/>
                <Area type="monotone" dataKey="conversations" name={tr("Conversations")}
                  stroke="#0d9488" strokeWidth={1.5} fill="url(#volGrad)"
                  dot={false} activeDot={{ r:4, fill:"#0d9488", strokeWidth:0 }}
                  isAnimationActive animationDuration={600} animationEasing="ease-out"/>
              </AreaChart>
            </ResponsiveContainer>
          </div>}
      <p style={{ fontSize:11, color:"var(--muted)", marginTop:8 }}>{tr("By start date in UTC. First and last days may be partial.")}</p>
    </Card>
  );
}

/* ── Donut chart ── */
function DonutChart({ title, values, colorMap }: { title: string; values: Record<string,number>; colorMap?: Record<string,string> }) {
  const { lang } = useApp();
  const tr = (k: string) => lang === "fr" ? french[k] ?? k : k;
  const rows = toRows(values);
  const total = rows.reduce((s, r) => s + r.value, 0);
  if (!total) return (
    <Card title={tr(title)}>
      <p style={{ padding:"32px 0", textAlign:"center", fontSize:13, color:"var(--muted)" }}>{tr("No activity in this period.")}</p>
    </Card>
  );
  const data = rows.map((r, i) => ({
    name: friendlyName(r.name), value: r.value,
    color: colorMap?.[r.name] || PALETTE[i % PALETTE.length],
  }));
  return (
    <Card title={tr(title)}>
      <div style={{ height:210 }}>
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={data} cx="42%" cy="50%" innerRadius="52%" outerRadius="78%"
              paddingAngle={2} dataKey="value"
              isAnimationActive animationDuration={700} animationEasing="ease-out">
              {data.map((e, i) => <Cell key={i} fill={e.color} stroke="none"/>)}
            </Pie>
            <Tooltip content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload;
              return (
                <div style={{ background:"var(--surface)", border:"1px solid var(--line)", borderRadius:6,
                  padding:"8px 12px", boxShadow:"var(--shadow-sm)", fontSize:12 }}>
                  <div style={{ display:"flex", alignItems:"center", gap:6, marginBottom:3 }}>
                    <span style={{ width:8, height:8, borderRadius:2, background:p.color }}/>
                    <span style={{ fontWeight:600, color:"var(--ink)" }}>{p.name}</span>
                  </div>
                  <div style={{ color:"var(--muted)", fontVariantNumeric:"tabular-nums" }}>
                    {p.value.toLocaleString()} ({Math.round(p.value/total*100)}%)
                  </div>
                </div>
              );
            }}/>
            <Legend layout="vertical" align="right" verticalAlign="middle"
              iconType="circle" iconSize={8}
              formatter={(value, entry: any) => (
                <span style={{ fontSize:11, color:"var(--ink-3)" }}>
                  {value}<span style={{ color:"var(--muted)", marginLeft:4, fontVariantNumeric:"tabular-nums" }}>
                    {Math.round(entry.payload.value/total*100)}%
                  </span>
                </span>
              )}/>
          </PieChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}

/* ── Horizontal bar chart ── */
function HBarChart({ title, values }: { title: string; values: Record<string,number> }) {
  const { lang, dark } = useApp();
  const tr = (k: string) => lang === "fr" ? french[k] ?? k : k;
  const rows = toRows(values).slice(0, 7);
  const ax  = dark ? "#7a9ab8" : "#94a3b8";
  const lbl = dark ? "#b0c4d8" : "#334155";
  if (!rows.length) return (
    <Card title={tr(title)}>
      <p style={{ padding:"32px 0", textAlign:"center", fontSize:13, color:"var(--muted)" }}>{tr("No activity in this period.")}</p>
    </Card>
  );
  const data = rows.map((r) => ({ name: friendlyName(r.name), value: r.value }));
  const h = Math.max(190, data.length * 36 + 24);
  return (
    <Card title={tr(title)}>
      <div style={{ height: h }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ left:0, right:52, top:4, bottom:0 }}>
            <CartesianGrid horizontal={false} stroke={dark ? "rgba(255,255,255,.05)" : "rgba(0,0,0,.04)"} strokeDasharray="3 3"/>
            <XAxis type="number" tick={{ fontSize:10, fill:ax }} axisLine={false} tickLine={false}/>
            <YAxis type="category" dataKey="name" width={118}
              tick={{ fontSize:11, fill:lbl }} axisLine={false} tickLine={false}/>
            <Tooltip content={<ChartTip />}
              cursor={{ fill: dark ? "rgba(255,255,255,.04)" : "rgba(0,0,0,.02)" }}/>
            <Bar dataKey="value" radius={[0,3,3,0]} maxBarSize={18}
              isAnimationActive animationDuration={600} animationEasing="ease-out">
              {data.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]}/>)}
              <LabelList dataKey="value" position="right"
                style={{ fontSize:10, fill:ax, fontVariantNumeric:"tabular-nums" }}/>
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}

/* ── Period-over-period delta badge ── */
function Delta({ curr, prev, inverse = false }: { curr?: number | null; prev?: number | null; inverse?: boolean }) {
  if (curr == null || prev == null || prev === 0) return null;
  const pct = Math.round(((curr - prev) / prev) * 100);
  if (Math.abs(pct) < 1) return <span style={{ fontSize:11, color:"var(--muted)", marginLeft:4 }}>→</span>;
  const up = pct > 0;
  const good = inverse ? !up : up;
  return (
    <span style={{ fontSize:11, fontWeight:600, marginLeft:4,
      color: good ? "#10b981" : "#f43f5e",
      background: good ? "rgba(16,185,129,.1)" : "rgba(244,63,94,.1)",
      borderRadius:4, padding:"1px 5px",
    }}>
      {up ? "↑" : "↓"}{Math.abs(pct)}%
    </span>
  );
}

export function Dashboard() {
  const {lang} = useApp();
  const tr = (key: string) => lang === "fr" ? french[key] ?? key : key;
  const {user, can} = useApp();
  const [days, setDays] = useState(30);
  const [channel, setChannel] = useState("");
  const q   = useQuery({ queryKey: ["dashboard", days, channel], queryFn: () => api(`/analytics/dashboard?days=${days}${channel ? `&channel=${channel}` : ""}`), refetchInterval: 60000 });
  const cmp = useQuery({ queryKey: ["dashboard-cmp", days, channel], queryFn: () => api(`/analytics/compare?days=${days}${channel ? `&channel=${channel}` : ""}`), refetchInterval: 60000 });
  const d = q.data;
  const t = d?.totals;
  const p = cmp.data?.previous; // previous period totals
  return <>
    <PageHeader title={tr("Overview")}
      actions={<>
        <Select aria-label={tr("Channel")} value={channel} onChange={e => setChannel(e.target.value)}>
          <option value="">{tr("All channels")}</option><option value="whatsapp">WhatsApp</option><option value="webchat">{tr("Web chat")}</option><option value="sms">SMS</option><option value="voice">{tr("Voice")}</option>
        </Select>
        <Select aria-label={tr("Period")} value={days} onChange={e => setDays(Number(e.target.value))}>{[1,7,30,90,365].map(n => <option key={n} value={n}>{lang === "fr" ? (n === 1 ? "Dernières 24 h" : `${n} derniers jours`) : `Last ${n} day${n > 1 ? "s" : ""}`}</option>)}</Select>
        <Button disabled={!t} onClick={() => t && download(`micei-dashboard-${channel || "all"}-${days}d.csv`, [["metric","value","channel"], ...Object.entries(t).map(([k,v]) => [k, v == null ? "" : Number(v), /^(appointments_|tickets_|estimated_ai_cost)/.test(k) ? "all" : channel || "all"])])}>{tr("Export CSV")}</Button>
      </>} />
    <QueryState q={q}>
      {d && t && <div className="space-y-4">
        <div style={{ display:"flex", justifyContent:"flex-end", fontSize:12, color:"var(--muted)" }}>
          {d.contains_synthetic_data || user?.app_mode === "demo" ? tr("Synthetic data") + " · " : ""}{tr("Updated")} {new Date(q.dataUpdatedAt).toLocaleTimeString()}{p != null && <> · vs prev {days}d</>}
        </div>
        <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <Stat icon={MessageSquare} tone="brand"  label={tr("Conversations")}
            value={<>{t.conversations.toLocaleString()}<Delta curr={t.conversations} prev={p?.conversations}/></>}
            hint={t.active_conversations+tr(" active")} />
          <Stat icon={AlertTriangle} tone="amber"  label={tr("Awaiting staff")}
            value={<>{t.needs_human}<Delta curr={t.needs_human} prev={p?.needs_human} inverse/></>}
            hint={t.escalated_conversations+tr(" escalated in period")} />
          <Stat icon={Clock}         tone="teal"   label={tr("First response")} value={t.avg_first_response_seconds == null ? "—" : t.avg_first_response_seconds+"s"} hint={tr("Mean time to first reply")} />
          <Stat icon={Bot}           tone="purple" label={tr("AI containment")}
            value={<>{t.ai_handled_conversations ? t.ai_containment_rate+"%" : "—"}<Delta curr={t.ai_containment_rate} prev={p?.ai_containment_rate}/></>}
            hint={t.ai_handled_conversations+tr(" answered by AI")} />
        </div>
        <div className="grid gap-4 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
          <Volume points={t.conversations ? d.daily_conversations : []}/>
          <DonutChart title={tr("Channel mix")} values={d.by_channel} colorMap={CH_COLOR}/>
        </div>
        <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <Stat icon={TrendingUp}     tone="red"   label={tr("Escalation rate")}
            value={<>{t.conversations ? t.escalation_rate+"%" : "—"}<Delta curr={t.escalation_rate} prev={p?.escalation_rate} inverse/></>}
            hint={tr("At least one escalation")} />
          <Stat icon={ArrowUpDown}    tone="teal"  label={tr("Messages in / out")}      value={t.messages_in+" / "+t.messages_out} hint={t.ai_replies+tr(" AI replies")} />
          <Stat icon={CalendarCheck}  tone="green" label={tr("Appointments booked")}
            value={<>{t.appointments_booked}<Delta curr={t.appointments_booked} prev={p?.appointments_booked}/></>}
            hint={t.appointments_booked_by_ai+tr(" by AI · ")+t.appointments_cancelled+tr(" cancelled")} />
          <Stat icon={Ticket}         tone="brand" label={tr("Open tickets")}
            value={<>{t.tickets_open}<Delta curr={t.tickets_open} prev={p?.tickets_open} inverse/></>}
            hint={t.tickets_resolved+tr(" resolved")} />
        </div>
        <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <Stat icon={DollarSign} tone="teal"  label={tr("Est. AI cost")}
            value={t.estimated_ai_cost_usd ? `$${t.estimated_ai_cost_usd}` : "—"}
            hint={tr("Token-based estimate")} />
          <Stat icon={Users}       tone="brand" label={tr("Resolved by human")}
            value={t.resolved_by_human} hint={tr("Agent-resolved conversations")} />
        </div>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <DonutChart title={tr("Conversation status")} values={d.by_status} colorMap={STS_COLOR}/>
          <DonutChart title={tr("Language mix")} values={d.by_language} colorMap={{ en:"#3b82f6", fr:"#8b5cf6", unknown:"#94a3b8" }}/>
          <HBarChart  title={tr("Top intents")}         values={d.by_intent}/>
          <HBarChart  title={tr("Escalation reasons")}  values={d.escalation_reasons}/>
        </div>
        <details style={{ border:"1px solid var(--line)", borderRadius:"var(--radius-sm)", background:"var(--surface)", padding:"12px 16px", fontSize:13 }}><summary style={{ cursor:"pointer", fontWeight:500 }}>{tr("How metrics are calculated")}</summary>
          <p className="my-3">{tr("Bookings and tickets reflect current status for records created across all channels in the period.")}</p>
          <dl className="grid gap-3 md:grid-cols-2">{Object.entries(d.kpi_definitions).map(([k,v]) => <div key={k}><dt className="font-medium capitalize">{k.replace(/_/g," ")}</dt><dd>{String(v)}</dd></div>)}</dl>
        </details>
      </div>}
    </QueryState>
  </>;
}

function BudgetCard({ budget }: { budget?: any }) {
  const {lang} = useApp();
  const tr = (key: string) => lang === "fr" ? french[key] ?? key : key;
  const qc = useQueryClient();
  const [amount, setAmount] = useState<string>("");
  const [alert, setAlert] = useState<string>("");
  useEffect(() => { if (budget) { setAmount(String(budget.monthly_budget_usd)); setAlert(String(budget.alert_percent)); } }, [budget?.monthly_budget_usd, budget?.alert_percent]);
  const save = useMutation({
    mutationFn: async () => {
      await api("/costs/budget", { method:"PUT", body:{
        monthly_budget_usd:Number(amount), budget_alert_percent:Number(alert)
      }});
    },
    onSettled: () => qc.invalidateQueries({ queryKey: ["cost-summary"] }),
  });
  return (
    <Card title={tr("Monthly AI budget")} className="mb-4">
      <form onChange={() => save.reset()} className="flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
        <Field label={tr("Budget (USD per month, 0 = none)")}><Input required type="number" min={0} step="any" value={amount} onChange={(e) => setAmount(e.target.value)} /></Field>
        <Field label={tr("Alert at (% of budget)")}><Input required type="number" min={0} max={100} value={alert} onChange={(e) => setAlert(e.target.value)} /></Field>
        <Button type="submit" variant="primary" disabled={save.isPending}>{tr("Save budget")}</Button>
        <span className="pb-2 text-xs text-slate-500">{tr("Alerts appear here only.")}</span>
      </form>
      <ErrorText error={save.error} />{save.isSuccess && <p role="status">{tr("Budget saved.")}</p>}
    </Card>
  );
}

const LABELS: Record<string, string> = {
  ai_turns_per_conversation: "AI turns per conversation", input_tokens_per_turn: "Input tokens per AI turn", output_tokens_per_turn: "Output tokens per AI turn",
  usd_per_million_input_tokens: "USD per 1M input tokens", usd_per_million_output_tokens: "USD per 1M output tokens",
  whatsapp_share: "Share of conversations on WhatsApp (0–1)", billable_templates_per_whatsapp_conversation: "Billable templates per WhatsApp conversation",
  usd_per_whatsapp_template: "USD per WhatsApp template message", voice_share: "Share of conversations by voice (0–1)", voice_minutes_per_call: "Voice minutes per call",
  usd_per_voice_minute_stt_tts: "USD per voice minute (speech services)", fixed_monthly_hosting_usd: "Fixed monthly hosting (USD)", usd_to_xaf: "Exchange rate (FCFA per USD)",
};

export function Costs() {
  const {lang} = useApp();
  const tr = (key: string) => lang === "fr" ? french[key] ?? key : key;
  const {can} = useApp(); const qc = useQueryClient(); const summary = useQuery({ queryKey: ["cost-summary"], queryFn: () => api("/costs/summary?days=30") });
  const base = useQuery({ queryKey: ["cost-assumptions"], queryFn: () => api("/costs/assumptions") });
  const [a, setA] = useState<Record<string, any> | null>(null);
  const sim = useMutation({ mutationFn: (save: boolean) => api("/costs/simulate", { body: { assumptions: a, save } }), onSuccess: (_, save) => { if(save) { qc.invalidateQueries({queryKey:["cost-summary"]}); qc.invalidateQueries({queryKey:["cost-assumptions"]}); } } });
  useEffect(() => { if (base.data && !a) { setA(base.data.assumptions); } }, [base.data, a]);
  useEffect(() => { if (a && a === base.data?.assumptions && !sim.data && !sim.isPending) sim.mutate(false); }, [a]); // eslint-disable-line react-hooks/exhaustive-deps
  const s = summary.data;
  return (
    <>
      <PageHeader title={tr("Cost Management")} />
      <QueryState q={summary}>
        {s && (
          <div className="mb-4 grid grid-cols-2 gap-3 md:grid-cols-4">
            <Stat label={tr("Estimated AI cost (30 days)")} value={`$${s.total_usd}`} hint={`≈ ${s.total_xaf.toLocaleString("fr-FR")} FCFA`} />
            <Stat label={tr("Model requests")} value={s.requests} />
            <Stat label={tr("Tokens in / out")} value={`${s.input_tokens.toLocaleString()} / ${s.output_tokens.toLocaleString()}`} />
            <Stat label={tr("Est. cost per conversation")} value={s.cost_per_conversation_usd == null ? "—" : `$${s.cost_per_conversation_usd}`} />
          </div>
        )}
      </QueryState>
      {s?.budget && s.budget.status !== "none" && (
        <div className="mb-4"><Notice tone={s.budget.status === "ok" ? "green" : s.budget.status === "warning" ? "amber" : "red"}>
          {lang === "fr" ? `Budget IA utilisé : ${s.budget.month_to_date_usd} USD sur ${s.budget.monthly_budget_usd} USD (${s.budget.used_percent} %). Prévision mensuelle : ${s.budget.forecast_month_usd} USD. ${s.budget.status === "exceeded" ? "Budget dépassé." : s.budget.status === "warning" ? "Seuil d’alerte atteint." : ""}` : <>Monthly AI budget: ${s.budget.month_to_date_usd} of ${s.budget.monthly_budget_usd} used ({s.budget.used_percent}%) · simple forecast for the month: ${s.budget.forecast_month_usd}.
          {s.budget.status === "exceeded" ? " The budget is exceeded." : s.budget.status === "warning" ? ` Alert threshold (${s.budget.alert_percent}%) reached.` : ""}
          </>}
        </Notice></div>
      )}
      {can("settings.manage") && s?.budget && <BudgetCard budget={s.budget} />}
      <Card title={tr("Cost simulator — monthly conversations")}>
        {a && !a.verified && <div className="mb-3"><Notice>{tr("Use your provider’s tariffs before marking prices as verified. Default prices are illustrative.")}</Notice></div>}
        <QueryState q={base}>
          {a && (
            <>
              <form onSubmit={e => {e.preventDefault(); sim.mutate((e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "save");}} onChange={() => sim.reset()}><div className="grid items-end gap-4 sm:grid-cols-2 xl:grid-cols-3">
                {Object.keys(LABELS).map((k) => (
                  <Field key={k} label={tr(LABELS[k])}><Input required type="number" min={0} disabled={sim.isPending} max={k.endsWith("_share") ? 1 : undefined} step="any" value={a[k]} onChange={(e) => setA({ ...a, verified: false, [k]: e.target.value === "" ? "" : Number(e.target.value) })} /></Field>
                ))}
              </div>
              <div className="mt-5 flex flex-wrap items-center gap-3 border-t border-slate-200 pt-4 dark:border-navy-700">
                <label className="flex items-center gap-2 text-sm"><input type="checkbox" disabled={sim.isPending} checked={!!a.verified} onChange={(e) => setA({ ...a, verified: e.target.checked })} />{tr("I verified these unit prices against current price lists")}</label>
                <Button variant="primary" disabled={sim.isPending} type="submit">{tr("Recalculate")}</Button>
                {can("settings.manage","pricing.approve") && <Button type="submit" disabled={sim.isPending} value="save">{tr("Save assumptions")}</Button>}{sim.isSuccess && sim.variables && <span role="status">{tr("Assumptions saved.")}</span>}
                <ErrorText error={sim.error} />
              </div>
            </form></>
          )}
        </QueryState>
        {sim.data && (
          <div className="mt-4">
            <Table head={["Conversations / month", "LLM", "WhatsApp", "Voice", "Hosting", "Total USD", "Total FCFA", "Per conversation"].map(tr)}>
              {sim.data.rows.map((r: any) => (
                <tr key={r.conversations} className="tabular-nums">
                  <td className="font-medium">{r.conversations.toLocaleString()}</td><td>${r.llm_usd}</td><td>${r.whatsapp_usd}</td><td>${r.voice_usd}</td><td>${r.hosting_usd}</td>
                  <td className="font-semibold text-teal-800 dark:text-teal-300">${r.total_usd}</td><td>{r.total_xaf.toLocaleString("fr-FR")}</td><td>${r.per_conversation_usd} · {r.per_conversation_xaf} FCFA</td>
                </tr>
              ))}
            </Table>
            <p className="mt-2 text-xs text-slate-500">{sim.data.verified ? tr("Based on unit prices marked as verified.") : tr("ESTIMATE based on unverified placeholder prices.")}</p>
          </div>
        )}
      </Card>
    </>
  );
}

/* ═══════════════════════════════════════════════════════════
   SENTIMENT INTELLIGENCE
   ═══════════════════════════════════════════════════════════ */
/* Sentiment semantic colors */
const SENT_COLOR: Record<string, string> = {
  positive: "#0d9488", negative: "#e11d48", neutral: "#64748b",
  mixed: "#d97706", uncertain: "#94a3b8",
};

export function Sentiment() {
  const { lang, dark } = useApp();
  const tr = (k: string) => lang === "fr" ? french[k] ?? k : k;
  const [days, setDays] = useState(30);
  const dash = useQuery({ queryKey: ["dashboard", days, ""], queryFn: () => api(`/analytics/dashboard?days=${days}`) });
  const fb   = useQuery({ queryKey: ["feedback"],             queryFn: () => api("/feedback?limit=5") });
  const sent = useQuery({ queryKey: ["sentiment", days],      queryFn: () => api(`/analytics/sentiment?days=${days}`) });
  const analyze = useMutation({ mutationFn: () => api("/analytics/sentiment/analyze", { method: "POST" }) });
  const d = dash.data;
  const s = sent.data;
  const ax  = dark ? "var(--muted)" : "#94a3b8";

  const totalConvs = d?.totals?.conversations || 0;
  const escalated = d?.totals?.escalated_conversations || 0;
  const negRate = totalConvs ? Math.round((escalated / totalConvs) * 100) : 0;
  const aiContainment = d?.totals?.ai_containment_rate;
  const avgFeedback = fb.data?.average;

  // NLP sentiment data (from /analytics/sentiment)
  const hasSentiment = s && s.total_analyzed > 0;
  const sentDist = s?.by_sentiment as Record<string, number> | undefined;
  const sentDistData = sentDist ? Object.entries(sentDist)
    .filter(([, v]) => v > 0)
    .map(([k, v]) => ({ name: k, value: v, color: SENT_COLOR[k] || "#94a3b8" }))
    .sort((a, b) => b.value - a.value) : [];
  const totalAnalyzed = s?.total_analyzed || 0;
  const coverage = totalConvs > 0 && totalAnalyzed > 0 ? Math.round((totalAnalyzed / totalConvs) * 100) : 0;
  const avgConfidence = s?.avg_confidence != null ? Math.round(s.avg_confidence * 100) : null;

  // Escalation / intent proxy data
  const escalationData = d ? Object.entries(d.escalation_reasons as Record<string, number>)
    .sort((a, b) => b[1] - a[1]).slice(0, 8)
    .map(([k, v]) => ({ name: k.replace(/_/g, " "), value: v })) : [];

  const intentData = d ? Object.entries(d.by_intent as Record<string, number>)
    .sort((a, b) => b[1] - a[1]).slice(0, 8)
    .map(([k, v]) => ({ name: k.replace(/_/g, " "), value: v })) : [];

  const statusData = d ? Object.entries(d.by_status as Record<string, number>)
    .map(([k, v]) => ({ name: k.replace(/_/g, " "), value: v, color: STS_COLOR[k] || "#94a3b8" })) : [];

  return (
    <>
      <PageHeader title={tr("Sentiment")}
        actions={<>
          <Button size="sm" disabled={analyze.isPending} onClick={() => analyze.mutate()}>
            {analyze.isPending ? tr("Analyzing...") : tr("Run analysis")}
          </Button>
          <Select aria-label={tr("Period")} value={days} onChange={e => setDays(Number(e.target.value))}>
            {[7,30,90,365].map(n => <option key={n} value={n}>{n} {tr("days")}</option>)}
          </Select>
        </>}/>

      {analyze.isSuccess && <Notice tone="green">{analyze.data?.message || tr("Sentiment analysis complete.")}</Notice>}

      <QueryState q={dash}>
        {d && (
          <div className="space-y-4">
            {/* KPI row — operational indicators */}
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-3 xl:grid-cols-6">
              <Stat label={tr("Conversations analyzed")} value={totalAnalyzed.toLocaleString()} hint={coverage ? `${coverage}% ${tr("coverage")}` : tr("Run analysis to populate")} />
              <Stat label={tr("Patient satisfaction")} value={avgFeedback != null ? `${avgFeedback}/5` : "—"} hint={`${fb.data?.responses || 0} ${tr("surveys")}`} />
              <Stat label={tr("Escalation rate")} value={`${negRate}%`} hint={`${escalated} ${tr("escalated")}`} />
              <Stat label={tr("AI containment")} value={aiContainment != null ? `${aiContainment}%` : "—"} hint={tr("Resolved by AI")} />
              <Stat label={tr("Avg confidence")} value={avgConfidence != null ? `${avgConfidence}%` : "—"} hint={tr("NLP classifier")} />
              <Stat label={tr("Total conversations")} value={totalConvs.toLocaleString()} hint={`${tr("Last")} ${days}d`} />
            </div>

            {/* NLP Sentiment distribution */}
            {hasSentiment && (
              <div className="grid gap-4 md:grid-cols-2">
                <Card title={tr("Sentiment distribution")}>
                  <div style={{ height:210 }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={sentDistData} cx="42%" cy="50%" innerRadius="52%" outerRadius="78%"
                          paddingAngle={2} dataKey="value" isAnimationActive animationDuration={600}>
                          {sentDistData.map((e, i) => <Cell key={i} fill={e.color} stroke="none"/>)}
                        </Pie>
                        <Tooltip content={({ active, payload }) => {
                          if (!active || !payload?.length) return null;
                          const p = payload[0].payload;
                          const pct = totalAnalyzed ? Math.round(p.value / totalAnalyzed * 100) : 0;
                          return (
                            <div style={{ background:"var(--surface)", border:"1px solid var(--line)", borderRadius:6,
                              padding:"8px 12px", boxShadow:"var(--shadow-sm)", fontSize:12 }}>
                              <div style={{ display:"flex", alignItems:"center", gap:6 }}>
                                <span style={{ width:8, height:8, borderRadius:2, background:p.color }}/>
                                <span style={{ fontWeight:600, textTransform:"capitalize" }}>{p.name}</span>
                              </div>
                              <div style={{ color:"var(--muted)", marginTop:3 }}>{p.value.toLocaleString()} ({pct}%)</div>
                            </div>
                          );
                        }}/>
                        <Legend layout="vertical" align="right" verticalAlign="middle" iconType="circle" iconSize={8}
                          formatter={(value: string) => <span style={{ fontSize:11, color:"var(--ink-3)", textTransform:"capitalize" }}>{value}</span>}/>
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                {/* Sentiment by channel */}
                {s?.by_channel && (
                  <Card title={tr("Sentiment by channel")}>
                    <div style={{ display:"flex", flexDirection:"column", gap:10, padding:"8px 0" }}>
                      {Object.entries(s.by_channel as Record<string, Record<string, number>>).map(([ch, sentiments]) => {
                        const total = Object.values(sentiments).reduce((a: number, b: number) => a + b, 0);
                        return (
                          <div key={ch}>
                            <div style={{ display:"flex", justifyContent:"space-between", fontSize:12, marginBottom:4 }}>
                              <span style={{ fontWeight:500, textTransform:"capitalize" }}>{friendlyName(ch)}</span>
                              <span style={{ color:"var(--muted)" }}>{total}</span>
                            </div>
                            <div style={{ display:"flex", height:6, borderRadius:3, overflow:"hidden", background:"var(--hover)" }}>
                              {Object.entries(sentiments).filter(([, v]) => v > 0).map(([sentiment, count]) => (
                                <div key={sentiment} style={{
                                  width: `${(count / total) * 100}%`,
                                  background: SENT_COLOR[sentiment] || "#94a3b8",
                                }} title={`${sentiment}: ${count}`}/>
                              ))}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                    <div style={{ display:"flex", flexWrap:"wrap", gap:12, marginTop:12, fontSize:11, color:"var(--muted)" }}>
                      {Object.entries(SENT_COLOR).map(([k, c]) => (
                        <span key={k} style={{ display:"flex", alignItems:"center", gap:4 }}>
                          <span style={{ width:8, height:8, borderRadius:2, background:c }}/>{k}
                        </span>
                      ))}
                    </div>
                  </Card>
                )}
              </div>
            )}

            {!hasSentiment && (
              <Notice tone="amber">
                {tr("NLP sentiment data not yet available. Click")} <strong>{tr("Run analysis")}</strong> {tr("to classify conversations using the heuristic engine, or configure an AI provider for real-time NLP scoring.")}
              </Notice>
            )}

            {/* Escalation and intent analysis */}
            <div className="grid gap-4 md:grid-cols-2">
              <Card title={tr("Top escalation reasons")}>
                {!escalationData.length
                  ? <p style={{ padding:"24px 0", textAlign:"center", fontSize:12, color:"var(--muted)" }}>{tr("No escalations in this period.")}</p>
                  : <div style={{ height: Math.max(170, escalationData.length * 32 + 20) }}>
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={escalationData} layout="vertical" margin={{ left:0, right:48, top:4, bottom:0 }}>
                          <CartesianGrid horizontal={false} stroke={dark ? "rgba(255,255,255,.05)" : "rgba(0,0,0,.04)"} strokeDasharray="3 3"/>
                          <XAxis type="number" tick={{ fontSize:10, fill:ax }} axisLine={false} tickLine={false}/>
                          <YAxis type="category" dataKey="name" width={110} tick={{ fontSize:11, fill:dark?"var(--ink-3)":"#334155" }} axisLine={false} tickLine={false}/>
                          <Tooltip content={<ChartTip/>} cursor={{ fill: dark ? "rgba(255,255,255,.04)" : "rgba(0,0,0,.02)" }}/>
                          <Bar dataKey="value" radius={[0,3,3,0]} maxBarSize={16} fill="#e11d48"
                            isAnimationActive animationDuration={600}>
                            <LabelList dataKey="value" position="right" style={{ fontSize:10, fill:ax, fontVariantNumeric:"tabular-nums" }}/>
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>}
              </Card>

              <Card title={tr("Conversation outcomes")}>
                {!statusData.length
                  ? <p style={{ padding:"24px 0", textAlign:"center", fontSize:12, color:"var(--muted)" }}>{tr("No data for this period.")}</p>
                  : <div style={{ height:200 }}>
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie data={statusData} cx="42%" cy="50%" innerRadius="52%" outerRadius="78%" paddingAngle={2} dataKey="value"
                            isAnimationActive animationDuration={600}>
                            {statusData.map((e, i) => <Cell key={i} fill={e.color} stroke="none"/>)}
                          </Pie>
                          <Tooltip content={({ active, payload }) => {
                            if (!active || !payload?.length) return null;
                            const p = payload[0].payload;
                            const total = statusData.reduce((a, b) => a + b.value, 0);
                            return (
                              <div style={{ background:"var(--surface)", border:"1px solid var(--line)", borderRadius:6,
                                padding:"8px 12px", boxShadow:"var(--shadow-sm)", fontSize:12 }}>
                                <div style={{ display:"flex", alignItems:"center", gap:6 }}>
                                  <span style={{ width:8, height:8, borderRadius:2, background:p.color }}/>
                                  <span style={{ fontWeight:600 }}>{p.name}</span>
                                </div>
                                <div style={{ color:"var(--muted)", marginTop:3 }}>{p.value.toLocaleString()} ({total ? Math.round(p.value/total*100) : 0}%)</div>
                              </div>
                            );
                          }}/>
                          <Legend layout="vertical" align="right" verticalAlign="middle" iconType="circle" iconSize={8}
                            formatter={(value: string) => <span style={{ fontSize:11, color:"var(--ink-3)" }}>{value}</span>}/>
                        </PieChart>
                      </ResponsiveContainer>
                    </div>}
              </Card>
            </div>

            <Card title={tr("Patient contact reasons (top intents)")}>
              {!intentData.length
                ? <p style={{ padding:"24px 0", textAlign:"center", fontSize:12, color:"var(--muted)" }}>{tr("No intent data yet.")}</p>
                : <div style={{ height: Math.max(170, intentData.length * 32 + 20) }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={intentData} layout="vertical" margin={{ left:0, right:48, top:4, bottom:0 }}>
                        <CartesianGrid horizontal={false} stroke={dark ? "rgba(255,255,255,.05)" : "rgba(0,0,0,.04)"} strokeDasharray="3 3"/>
                        <XAxis type="number" tick={{ fontSize:10, fill:ax }} axisLine={false} tickLine={false}/>
                        <YAxis type="category" dataKey="name" width={110} axisLine={false} tickLine={false}
                          tick={{ fontSize:11, fill:dark?"var(--ink-3)":"#334155" }}/>
                        <Tooltip content={<ChartTip/>} cursor={{ fill: dark ? "rgba(255,255,255,.04)" : "rgba(0,0,0,.02)" }}/>
                        <Bar dataKey="value" radius={[0,3,3,0]} maxBarSize={16}
                          isAnimationActive animationDuration={600}>
                          {intentData.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]}/>)}
                          <LabelList dataKey="value" position="right" style={{ fontSize:10, fill:ax, fontVariantNumeric:"tabular-nums" }}/>
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>}
            </Card>

            {/* Recent negative conversations */}
            {s?.recent_negative?.length > 0 && (
              <Card title={tr("Recent negative sentiment conversations")}>
                <Table head={[tr("Conversation"), tr("Sentiment"), tr("Confidence"), tr("Topics"), tr("Date")]}>
                  {s.recent_negative.slice(0, 10).map((r: any) => (
                    <tr key={r.id}>
                      <td><a href={`/inbox`} style={{ color:"var(--brand)", textDecoration:"none" }}>{r.conversation_id?.slice(0, 8)}...</a></td>
                      <td><Badge tone="red">{r.sentiment}</Badge></td>
                      <td>{r.confidence != null ? `${Math.round(r.confidence * 100)}%` : "—"}</td>
                      <td>{(r.topics || []).join(", ") || "—"}</td>
                      <td style={{ fontSize:12, color:"var(--muted)" }}>{r.created_at ? fmtUtc(r.created_at) : "—"}</td>
                    </tr>
                  ))}
                </Table>
              </Card>
            )}

            <details style={{ border:"1px solid var(--line)", borderRadius:"var(--radius-sm)", background:"var(--surface)", padding:"12px 16px", fontSize:13 }}>
              <summary style={{ cursor:"pointer", fontWeight:500 }}>{tr("About Sentiment Intelligence")}</summary>
              <div style={{ marginTop:12, display:"flex", flexDirection:"column", gap:8, color:"var(--ink-3)", lineHeight:1.6 }}>
                <p><strong>{tr("NLP sentiment scoring")}:</strong> {tr("Classifies conversations as positive, negative, neutral, mixed or uncertain. Uses heuristic rules when no AI provider is configured. Click 'Run analysis' to process unscored conversations.")}</p>
                <p><strong>{tr("Operational indicators")}:</strong> {tr("Escalation rate is a negative sentiment proxy. AI containment indicates patient issues resolved without escalation. Satisfaction scores are from voluntary post-resolution surveys.")}</p>
              </div>
            </details>
          </div>
        )}
      </QueryState>
    </>
  );
}


/* ══════════════════════════════════════════════════════════════════════════
   AI BI Assistant — conversational analytics
══════════════════════════════════════════════════════════════════════════ */
type ChatMsg = { role: "user" | "assistant"; text: string; ts: number };

const QUICK_QUESTIONS = [
  "What is today's conversation volume?",
  "Show top escalation reasons",
  "Compare AI vs human resolution",
  "What channels drive most traffic?",
  "Summarize patient satisfaction",
  "Cost breakdown this month",
];

export function BIAssistant() {
  const { t } = useApp();
  const [messages, setMessages] = useState<ChatMsg[]>([
    { role: "assistant", text: t("Hello! I can help you explore your contact centre data. Ask me about conversations, channels, costs, escalations, satisfaction or any KPI."), ts: Date.now() },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = React.useRef<HTMLDivElement>(null);

  const dashQ = useQuery({ queryKey: ["dashboard", 30], queryFn: () => api("/analytics/dashboard?days=30") });
  const costQ = useQuery({ queryKey: ["costs", 30], queryFn: () => api("/costs/summary?days=30") });
  const feedQ = useQuery({ queryKey: ["feedback-bi"], queryFn: () => api("/feedback?limit=200") });

  React.useEffect(() => { scrollRef.current?.scrollTo(0, scrollRef.current.scrollHeight); }, [messages]);

  function answer(question: string): string {
    const d = dashQ.data as any;
    const c = costQ.data as any;
    const f = feedQ.data as any;
    const q = question.toLowerCase();

    if (!d) return t("Analytics data is still loading. Please try again in a moment.");

    if (q.includes("volume") || q.includes("conversation") && q.includes("today") || q.includes("how many"))
      return `${t("In the last 30 days")}: **${d.total_conversations?.toLocaleString() ?? "N/A"}** ${t("conversations")}. ` +
        `${t("Active")}: ${d.open_conversations ?? "?"}. ${t("Resolved")}: ${d.resolved_conversations ?? "?"}. ` +
        `${t("AI handled")}: ${d.ai_conversations ?? "?"}. ${t("Human handled")}: ${d.human_conversations ?? "?"}.`;

    if (q.includes("escalat"))
      return `${t("Top escalation reasons (30d)")}: ` +
        (d.escalation_reasons ? Object.entries(d.escalation_reasons as Record<string, number>)
          .sort(([, a], [, b]) => (b as number) - (a as number)).slice(0, 5)
          .map(([k, v]) => `**${friendlyName(k)}**: ${v}`).join(", ") : t("No data"));

    if (q.includes("channel") || q.includes("traffic"))
      return `${t("Conversations by channel (30d)")}: ` +
        (d.by_channel ? Object.entries(d.by_channel as Record<string, number>)
          .sort(([, a], [, b]) => (b as number) - (a as number))
          .map(([k, v]) => `**${friendlyName(k)}**: ${v}`).join(", ") : t("No data"));

    if (q.includes("ai") && (q.includes("human") || q.includes("resolution")))
      return `${t("AI resolved")}: **${d.ai_conversations ?? "?"}** | ${t("Human resolved")}: **${d.human_conversations ?? "?"}** | ` +
        `${t("AI containment rate")}: **${d.ai_conversations && d.total_conversations ? Math.round(d.ai_conversations / d.total_conversations * 100) : "?"}%**`;

    if (q.includes("satisfac") || q.includes("feedback") || q.includes("survey"))
      return f ? `${t("Average satisfaction")}: **${f.average ?? "N/A"} / 5** (${f.responses ?? 0} ${t("responses")}). ` +
        (f.distribution ? `${t("Distribution")}: ` + Object.entries(f.distribution as Record<string, number>).map(([k, v]) => `${k}-star: ${v}`).join(", ") : "") :
        t("Feedback data not available.");

    if (q.includes("cost") || q.includes("spend") || q.includes("budget"))
      return c ? `${t("Estimated AI costs (30d)")}: **$${c.total_cost_usd?.toFixed(2) ?? "0.00"}**. ` +
        `${t("Tokens used")}: ${c.total_tokens?.toLocaleString() ?? "?"}. ` +
        `${t("API calls")}: ${c.total_calls?.toLocaleString() ?? "?"}.` : t("Cost data not available.");

    if (q.includes("status") || q.includes("open") || q.includes("pending"))
      return `${t("By status (30d)")}: ` +
        (d.by_status ? Object.entries(d.by_status as Record<string, number>)
          .map(([k, v]) => `**${friendlyName(k)}**: ${v}`).join(", ") : t("No data"));

    if (q.includes("intent") || q.includes("topic") || q.includes("reason"))
      return `${t("Top intents (30d)")}: ` +
        (d.by_intent ? Object.entries(d.by_intent as Record<string, number>)
          .sort(([, a], [, b]) => (b as number) - (a as number)).slice(0, 8)
          .map(([k, v]) => `**${friendlyName(k)}**: ${v}`).join(", ") : t("No data"));

    return t("I can answer questions about: conversation volume, channels, escalation reasons, AI vs human resolution, patient satisfaction, costs, intents, and conversation status. Try asking one of those!");
  }

  function send(text?: string) {
    const q = (text || input).trim();
    if (!q) return;
    setInput("");
    const userMsg: ChatMsg = { role: "user", text: q, ts: Date.now() };
    setMessages(prev => [...prev, userMsg]);
    setLoading(true);
    setTimeout(() => {
      const reply: ChatMsg = { role: "assistant", text: answer(q), ts: Date.now() };
      setMessages(prev => [...prev, reply]);
      setLoading(false);
    }, 400);
  }

  return (
    <>
      <PageHeader title="BI Assistant" />
      <div style={{ display: "flex", gap: 16, height: "calc(100vh - 160px)", minHeight: 400 }}>
        {/* Chat panel */}
        <div className="panel" style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
          <div ref={scrollRef} style={{ flex: 1, overflowY: "auto", padding: "16px 20px" }}>
            {messages.map((m, i) => (
              <div key={i} style={{
                display: "flex", justifyContent: m.role === "user" ? "flex-end" : "flex-start",
                marginBottom: 12,
              }}>
                <div style={{
                  maxWidth: "80%", padding: "8px 12px", borderRadius: 8,
                  fontSize: 13, lineHeight: 1.6,
                  background: m.role === "user" ? "var(--brand)" : "var(--hover)",
                  color: m.role === "user" ? "#fff" : "var(--ink)",
                }}>
                  {m.role === "assistant" && <Sparkles size={14} style={{ marginRight: 6, opacity: 0.6, verticalAlign: "text-bottom" }}/>}
                  <span dangerouslySetInnerHTML={{ __html: m.text.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>") }}/>
                </div>
              </div>
            ))}
            {loading && (
              <div style={{ display: "flex", gap: 4, padding: "8px 0" }}>
                {[0,1,2].map(i => <span key={i} style={{
                  width: 8, height: 8, borderRadius: "50%", background: "var(--muted)",
                  animation: "skel-pulse 1.4s ease-in-out infinite", animationDelay: `${i * 200}ms`,
                }}/>)}
              </div>
            )}
          </div>

          <div style={{ borderTop: "1px solid var(--line)", padding: 12, display: "flex", gap: 8 }}>
            <input
              className="field-base"
              style={{ flex: 1 }}
              value={input}
              placeholder={t("Ask about your data...")}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === "Enter" && send()}
            />
            <Button variant="primary" onClick={() => send()} disabled={loading || !input.trim()}>
              <Send size={16}/>
            </Button>
          </div>
        </div>

        {/* Quick questions sidebar */}
        <div style={{ width: 260, flexShrink: 0 }}>
          <div className="panel" style={{ padding: 16 }}>
            <h3 style={{ fontSize: 13, fontWeight: 650, marginBottom: 12, color: "var(--ink-2)" }}>
              {t("Quick questions")}
            </h3>
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {QUICK_QUESTIONS.map(q => (
                <button key={q} type="button" className="action ghost small"
                  style={{ textAlign: "left", fontSize: 12, padding: "6px 10px" }}
                  onClick={() => send(q)}>
                  {t(q)}
                </button>
              ))}
            </div>
          </div>
          <div className="panel" style={{ padding: 16, marginTop: 12 }}>
            <h3 style={{ fontSize: 13, fontWeight: 650, marginBottom: 8, color: "var(--ink-2)" }}>
              {t("Data sources")}
            </h3>
            <ul style={{ fontSize: 12, color: "var(--muted)", listStyle: "disc", paddingLeft: 16, lineHeight: 1.8 }}>
              <li>{t("Analytics dashboard (30d)")}</li>
              <li>{t("Cost management")}</li>
              <li>{t("Patient feedback")}</li>
              <li>{t("Conversation metadata")}</li>
            </ul>
          </div>
        </div>
      </div>
    </>
  );
}
