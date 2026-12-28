import { ByDepartment, ComplaintTrend, SentimentConfidence, SentimentNotes, SentimentTrend, SupervisorReview } from "../components/sentimentpanels";
import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BarChart3, CircleCheck, Download, HeartPulse, Info, RefreshCw, Table2 } from "lucide-react";
import { ReactNode, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Ledger, UsagePanels } from "../components/costs";
import { Bars, ChartTable, Columns, Donut, Heatmap, Legend, Mix, Point, Row, SegBar, share, TrendLine } from "../components/charts";
import { deptName, patientName, useDepartments, useOpenConversation } from "../components/records";
import { Badge, Button, Change, channelLabel, CHANNELS, Dialog, failed, Field, Form, Input, KV, Kpis, LinkButton, Note, FilterSheet, PageHead, Panel, Segmented, Select, Table, toast, Toggle, Values } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { csv, date, dec, minutesSince, num, pct, saveFile, span, time, usd, utc, when, words, xaf } from "../lib/format";

const NOTHING = { icon: BarChart3, title: "Nothing to show yet", text: "Figures appear after the first conversation." };
const CALM = { icon: CircleCheck, title: "No escalations", text: "No conversation was escalated in this period." };
const SHORT_PERIODS: [number, string][] = [[1, "24 h"], [7, "7 days"], [30, "30 days"], [90, "90 days"], [365, "12 months"]];
const PERIODS: [number, string][] = [[1, "Last 24 hours"], [7, "Last 7 days"], [30, "Last 30 days"], [90, "Last 90 days"], [365, "Last 12 months"]];
const CHANNEL_OPTS: [string, string][] = [["", "All channels"], ...["whatsapp", "webchat", "voice", "sms"].map((c): [string, string] => [c, CHANNELS[c].label])];
const label = (k: string) => (k === "unknown" ? "Not known" : words(k));
const ranked = (o: Record<string, number> | undefined, name: (k: string) => string = label, max = 7): Row[] => Object.entries(o ?? {}).sort((a, b) => b[1] - a[1]).slice(0, max).map(([k, v]) => ({ label: name(k), v }));
/** Days from the API are UTC dates. */
const utcDay = (d: string, o: Intl.DateTimeFormatOptions) => date(new Date(d + "T00:00:00Z"), { ...o, timeZone: "UTC" });
const DM: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" }, LONG: Intl.DateTimeFormatOptions = { weekday: "long", day: "numeric", month: "long" };
const useDash = (days: number, channel = "", extra = "") => useQuery({ queryKey: ["dashboard", days, channel, extra], queryFn: () => api(`/analytics/dashboard?days=${days}${channel ? `&channel=${channel}` : ""}${extra}`), refetchInterval: 60000 });

/** Three groups that never overlap and always add up to all conversations. */
function handled(T: any): Row[] {
  const alone = Math.round((T.ai_handled_conversations * T.ai_containment_rate) / 100);
  return [
    { label: "AI assistant alone", v: alone, color: "var(--c-ai)" },
    { label: "With staff", v: T.human_handled_conversations, color: "var(--c-staff)" },
    { label: "No staff reply yet", v: Math.max(0, T.conversations - alone - T.human_handled_conversations), color: "var(--c-wait)" },
  ];
}
function dayPoints(daily: { date: string; n: number }[]): { step: number; data: Point[] } {
  const step = daily.length > 100 ? 30 : daily.length > 32 ? 7 : 1, data: Point[] = [];
  for (let end = daily.length; end > 0; end -= step) {
    const part = daily.slice(Math.max(0, end - step), end), a = part[0].date, b = part[part.length - 1].date;
    data.unshift({ label: utcDay(a, DM), tip: a === b ? utcDay(a, LONG) : `${utcDay(a, DM)} – ${utcDay(b, DM)}`, v: part.reduce((s, x) => s + x.n, 0), partial: end === daily.length, weekend: step === 1 && [0, 6].includes(new Date(a + "T00:00:00Z").getUTCDay()) });
  }
  return { step, data };
}
const perDay = (d: any) => (d?.daily_conversations ?? []).map((x: any) => ({ date: x.date as string, n: x.conversations as number }));

/* ---------- Overview ---------- */
function Waiting({ list }: { list: any[] | undefined }) {
  const { t } = useApp(); const open = useOpenConversation(); const go = useNavigate();
  const urgent = list?.filter((c) => c.priority === "urgent").slice(0, 3) ?? [], rest = list?.filter((c) => c.priority !== "urgent").slice(0, 4) ?? [];
  const why = (c: any) => t(label(c.reason || c.last_intent || "unknown"));
  return (
    <Panel title="Waiting for staff" sub="Larger type means a longer wait." q={{ isLoading: !list, error: null }} empty={!!list && !list.length && { icon: CircleCheck, title: "No one is waiting", text: "New conversations that need staff will appear here." }}>
      <div className="stack">
        {urgent.map((c) => <div key={c.id} className="note bad"><AlertTriangle size={20} aria-hidden="true" /><div className="grow"><b className="b">{patientName(c.contact)}, {span(c.wait)}</b><div className="small">{why(c)}</div></div><Button kind="danger" onClick={() => open(c.id)}>Open#verb</Button></div>)}
        <ol className="acuity stack g4">{rest.map((c, i) => <li key={c.id} className={`a${i + 1}`}><b className="num">{span(c.wait)}</b><div style={{ minWidth: 0 }}><LinkButton onClick={() => open(c.id)}>{patientName(c.contact)}</LinkButton><div className="small mut">{why(c)}</div></div></li>)}</ol>
        <Button block onClick={() => go("/inbox?view=waiting")}>See everyone in the inbox</Button>
      </div>
    </Panel>
  );
}

const HELP: [string, string][] = [
  ["First reply", "Average time from the first message of a patient to the first reply."],
  ["Handled by AI alone", "Conversations the AI assistant answered, with no escalation and no reply from staff. The percentage is of all conversations the AI assistant answered."],
  ["Why conversations reach staff", "Conversations with at least one escalation. One conversation can have several."],
  ["Appointments and tickets", "Records created in this period on every channel, with their status now."],
  ["Estimated AI cost", "Token use multiplied by the prices entered for each provider, on every channel."],
  ["Not measured yet", "Voice call quality, average handling time and system availability."],
];
export function Dashboard() {
  const { can, t, user } = useApp();
  const [days, setDays] = useState(30); const [channel, setChannel] = useState(""); const [table, setTable] = useState(false); const [help, setHelp] = useState(false);
  const [dept, setDept] = useState(""), [from, setFrom] = useState(""), [to, setTo] = useState(""), depts = useDepartments(can("services.view", "appointments.view", "tickets.view")), { lang } = useApp();
  const custom = !!from && !!to && from <= to, extra = `${dept ? `&department_id=${dept}` : ""}${custom ? `&date_from=${from}&date_to=${to}` : ""}`, plain = !dept && !custom;
  const see = can("conversations.view");
  const q = useDash(days, channel, extra);
  // The server compares periods of up to 183 days, for all departments.
  const cmp = useQuery({ queryKey: ["dashboard", "compare", days, channel], queryFn: () => api(`/analytics/compare?days=${days}${channel ? `&channel=${channel}` : ""}`), enabled: days <= 183 && plain, refetchInterval: 60000 });
  const wait = useQuery({
    queryKey: ["waiting", "list"], enabled: see, refetchInterval: 30000,
    queryFn: async () => {
      const [convs, escs] = await Promise.all([api("/conversations?status=needs_human&limit=200"), api("/escalations?status=open&limit=200")]);
      const first: Record<string, any> = {}; for (const e of escs.items) first[e.conversation_id] = e; // newest first, so the oldest one stays
      return convs.items.map((c: any) => ({ ...c, since: first[c.id]?.created_at ?? c.updated_at, reason: first[c.id]?.reason }));
    },
  });
  const waiting: any[] | undefined = wait.data?.map((c: any) => ({ ...c, wait: minutesSince(utc(c.since)) })).sort((a: any, b: any) => b.wait - a.wait);
  const d = q.data, T = d?.totals, p = days <= 183 && plain ? cmp.data?.previous : undefined;
  const daily: { date: string; n: number }[] = perDay(d), { step, data } = dayPoints(daily);
  // Twice the period gives the daily figures of the period before, for the dashed line. The server allows 366 days.
  const long = useDash(Math.min(366, days * 2), channel);
  const prior: { date: string; n: number }[] = plain && days >= 7 && days <= 183 && long.data ? perDay(long.data).slice(0, days + 1) : [];
  const before = dayPoints(prior).data;
  const trend = data.map((x, i) => ({ ...x, before: before[i + before.length - data.length]?.v }));
  // One request per channel; the server has no daily figures split by channel.
  const split = useQueries({ queries: (["whatsapp", "webchat", "voice", "sms"] as const).map((c) => ({ queryKey: ["dashboard", days, c, extra], queryFn: () => api(`/analytics/dashboard?days=${days}&channel=${c}${extra}`), refetchInterval: 60000, enabled: !channel })) });
  const used = (["whatsapp", "webchat", "voice", "sms"] as const).map((c, i) => ({ key: c, label: CHANNELS[c].label, color: `var(--ch-${c})`, days: dayPoints(perDay(split[i].data)).data })).filter((x) => x.days.some((p) => p.v));
  const stacked: Point[] = data.map((x, i) => ({ ...x, parts: Object.fromEntries(used.map((u) => [u.key, u.days[i]?.v ?? 0])) }));
  const inView = waiting?.filter((c) => !channel || c.channel === channel) ?? [], first = T?.avg_first_response_seconds;
  const empty = !!T && !T.conversations && NOTHING, langs = ranked(d?.by_language, (k) => ({ en: "English", fr: "French" })[k] ?? "Not known"), shade = ["var(--h5)", "var(--h3)", "var(--h2)", "var(--h4)"];
  const exportCsv = () => {
    const all = /^(appointments_|tickets_|estimated_ai_cost)/;
    saveFile(`micei-dashboard-${channel || "all"}-${days}d.csv`, csv([["metric", "value", "channel"], ...Object.entries(T).map(([k, v]) => [k, v as number, all.test(k) ? "all" : channel || "all"]), ...daily.map((x) => [`conversations ${x.date}`, x.n, channel || "all"])]));
    toast("CSV downloaded");
  };
  return (
    <>
      <div className="dashhead">
        <div className="grow"><><p style={{ color: "var(--ink)" }} className="b">{daily.length ? t("{a} to {b}", { a: utcDay(daily[0].date, DM), b: utcDay(daily[daily.length - 1].date, { ...DM, year: "numeric" }) }) : "\u00a0"}</p>
        <p className="small">{p && t("Compared with the period before.")} {!!q.dataUpdatedAt && t("Updated at {x}.", { x: time(new Date(q.dataUpdatedAt)) })} {(d?.contains_synthetic_data || user?.app_mode === "demo") && t("Includes demonstration data.")}</p></></div>
        <Button icon={Download} disabled={!T} onClick={exportCsv}>Export CSV</Button>
      </div>
      <div className="dashbar">
        <Segmented label="Period" items={SHORT_PERIODS} value={days} onChange={setDays} disabled={custom} />
        <FilterSheet active={[channel, dept, from, to].filter(Boolean).length}><>
        <Select fit label="Channel" opts={CHANNEL_OPTS} value={channel} onChange={(e) => setChannel(e.target.value)} />
        {depts.data && <Select fit label="Department" opts={[["", "All departments"], ...((depts.data?.items ?? []).map((x: any): [string, string] => [x.id, deptName(x, lang)]))]} value={dept} onChange={(e) => setDept(e.target.value)} />}
        <label className="small">{t("From")} <input type="date" value={from} max={to || undefined} onChange={(e) => setFrom(e.target.value)} aria-label={t("From")} /></label>
        <label className="small">{t("To")} <input type="date" value={to} min={from || undefined} onChange={(e) => setTo(e.target.value)} aria-label={t("To")} /></label>
        {(from || to) && <Button kind="quiet" onClick={() => { setFrom(""); setTo(""); }}>Clear the dates</Button>}
      </></FilterSheet>
      </div>
      <Kpis q={q} items={T ? [
        { label: "Conversations", value: num(T.conversations), change: <Change vs now={T.conversations} before={p?.conversations} />, sub: t("{n} active now", { n: num(T.active_conversations) }), spark: days >= 7 ? daily.slice(-10).map((x) => x.n) : null },
        { label: "Waiting for staff", value: num(T.needs_human), change: <Change vs now={T.needs_human} before={p?.needs_human} goodUp={false} />, sub: inView.length ? t("Longest wait {x}", { x: span(inView[0].wait) }) : t("From this period") },
        { label: "First reply", value: first == null ? "–" : first < 1 ? t("Under 1 s") : first < 120 ? `${num(Math.round(first))} s` : span(Math.round(first / 60)), sub: T.avg_first_response_ai_seconds != null || T.avg_first_response_staff_seconds != null ? `${t("AI")} ${T.avg_first_response_ai_seconds == null ? "–" : `${num(Math.round(T.avg_first_response_ai_seconds))} s`} · ${t("Staff")} ${T.avg_first_response_staff_seconds == null ? "–" : span(Math.round(T.avg_first_response_staff_seconds / 60))}` : t(channel ? "Average, this channel" : "Average, all channels") },
        { label: "Handled by AI alone", value: T.ai_handled_conversations ? pct(T.ai_containment_rate) : "–", change: T.ai_handled_conversations ? <Change vs points now={T.ai_containment_rate} before={p?.ai_containment_rate} /> : null, sub: t("{a} of {b} the AI answered", { a: num(handled(T)[0].v), b: num(T.ai_handled_conversations) }) },
        { label: "Appointments booked", value: num(T.appointments_booked), change: <Change vs now={T.appointments_booked} before={p?.appointments_booked} />, sub: t("{n} booked by AI assistant", { n: num(T.appointments_booked_by_ai) }) },
      ] : ["Conversations", "Waiting for staff", "First reply", "Handled by AI alone", "Appointments booked"].map((l) => ({ label: l, value: "" }))} />
      <div className={`grid eq ${see ? "wide-side" : ""}`}>
        <Panel title="Conversations each day" sub={step === 7 ? "Grouped by 7 days, in UTC." : step === 30 ? "Grouped by 30 days, in UTC." : "By start date in UTC. Today is still in progress."} q={q} empty={!!T && !T.conversations && { icon: BarChart3, title: "No conversations in this period", text: "Choose a longer period or another channel." }}
          acts={!!T?.conversations && <Button kind="quiet" sm icon={table ? BarChart3 : Table2} onClick={() => setTable(!table)}>{table ? "Show as chart" : "Show as table"}</Button>}>
          {table ? <ChartTable><Table caption="Conversations each day" cards={false} filter={false} size={400} rows={data} rowKey={(r) => r.tip} cols={[{ h: "Date", c: "main", v: (r) => r.tip }, { h: "Conversations", c: "n", v: (r) => num(r.v), s: (r) => r.v }]} /></ChartTable> : data.length > 1 ? <TrendLine data={trend} label="Conversations each day" /> : <Columns data={data} label="Conversations each day" />}
        </Panel>
        {see && (wait.error && !waiting ? <Panel title="Waiting for staff" q={wait} /> : <Waiting list={waiting} />)}
      </div>
      <div className="grid c2 eq">
        {!channel && <Panel title="Channels over time" sub="Stacked: the full column is all four channels." q={q} empty={empty}>{used.length > 0 && <div className="stack"><Columns data={stacked} parts={used} height={220} label="Channels over time" /><Legend rows={used} /></div>}</Panel>}
        <Panel title="Busy days" sub="Darker squares had more conversations. Dates in UTC." q={q} empty={empty}>{daily.length >= 7 ? <Heatmap label="Busy days" days={daily.slice(-182).map((x) => ({ ...x, tip: utcDay(x.date, LONG) }))} /> : <p className="sec">{t("Choose 7 days or more to see the pattern.")}</p>}</Panel>
      </div>
      <div className="grid c3 eq">
        <Panel title="Who handled the conversation" sub="AI assistant or hospital staff" q={q} empty={empty}>{T && <Mix rows={handled(T).filter((r: any) => r.v > 0)} label="Who handled the conversation" />}</Panel>
        <Panel title="What patients ask about" sub="Last subject of each conversation" q={q} empty={empty}><Bars rows={ranked(d?.by_intent)} label="What patients ask about" /></Panel>
        <Panel title="Why conversations reach staff" sub={T && t("{n} escalated, {p} of all conversations", { n: num(T.escalated_conversations), p: pct(T.escalation_rate) })} q={q} empty={!!T && !T.escalated_conversations && CALM}><Bars rows={ranked(d?.escalation_reasons)} label="Why conversations reach staff" /></Panel>
      </div>
      <div className="grid c4 eq">
        <Panel title="How patients reach us" sub="Share of conversations" q={q} empty={empty}><Mix rows={Object.entries(d?.by_channel ?? {}).sort((a: any, b: any) => b[1] - a[1]).map(([k, v]) => ({ label: channelLabel(k), v: v as number, color: `var(--ch-${k}, var(--h3))` }))} label="How patients reach us" /></Panel>
        <Panel title="Status now" q={q} empty={empty}><Bars rows={ranked(d?.by_status)} label="Status now" width={122} /></Panel>
        <Panel title="Languages" q={q} empty={empty}>{T && <div className="stack g16"><SegBar rows={langs.map((r, i) => ({ ...r, color: shade[i] }))} /><KV right rows={langs.map((r, i) => [r.label, <span className="row" style={{ justifyContent: "flex-end" }}><span className="sw" style={{ background: shade[i] }} />{num(r.v)} ({share(r.v, T.conversations)})</span>])} /></div>}</Panel>
        <Panel title="Follow-up and cost" q={q}>{T && <KV right rows={[["Open tickets", num(T.tickets_open)], ["Tickets resolved", num(T.tickets_resolved)], ["Appointments cancelled", num(T.appointments_cancelled)], ["Resolved by staff", num(T.resolved_by_human)], ["Messages in and out", `${num(T.messages_in)} / ${num(T.messages_out)}`], ["AI replies", num(T.ai_replies)], can("costs.view") && ["Estimated AI cost", usd(T.estimated_ai_cost_usd)]]} />}</Panel>
      </div>
      <div className="row wrap"><Button kind="quiet" icon={Info} onClick={() => setHelp(true)}>How these figures are calculated</Button></div>
      {help && <Dialog drawer title="How these figures are calculated" onClose={() => setHelp(false)}><div className="db stack g16">{HELP.map(([a, b]) => <div key={a}><h3>{t(a)}</h3><p className="sec">{t(b)}</p></div>)}</div></Dialog>}
    </>
  );
}

/* ---------- Costs ---------- */
const FIELDS: [string, string][] = [
  ["ai_turns_per_conversation", "AI replies in a conversation"], ["input_tokens_per_turn", "Tokens in for each reply"], ["output_tokens_per_turn", "Tokens out for each reply"], ["usd_per_million_input_tokens", "USD per 1M tokens in"],
  ["usd_per_million_output_tokens", "USD per 1M tokens out"], ["whatsapp_share", "Part on WhatsApp (0 to 1)"], ["billable_templates_per_whatsapp_conversation", "Paid templates in a WhatsApp conversation"], ["usd_per_whatsapp_template", "USD for each template"],
  ["voice_share", "Part by voice (0 to 1)"], ["voice_minutes_per_call", "Minutes in a call"], ["usd_per_voice_minute_stt_tts", "USD for each voice minute"], ["fixed_monthly_hosting_usd", "Hosting each month (USD)"], ["usd_to_xaf", "FCFA for 1 USD"],
];
function Budget({ b }: { b: any }) {
  const { t, can } = useApp(); const qc = useQueryClient();
  const save = useMutation({
    mutationFn: (v: Values) => api("/costs/budget", { method: "PUT", body: { monthly_budget_usd: Number(v.usd), budget_alert_percent: Number(v.alert) } }),
    onSuccess: () => { toast("Budget saved"); qc.invalidateQueries({ queryKey: ["cost-summary"] }); },
  });
  const used = Math.min(100, b.used_percent ?? 0);
  return (
    <div className="stack g16">
      {b.status === "none" ? <p className="sec">{t("No budget is set.")}</p> : <>
        <div><div className="row" style={{ marginBottom: 6 }}><b className="b">{t("{p} used", { p: pct(b.used_percent) })}</b><span className="end small sec num">{usd(b.month_to_date_usd)} / {usd(b.monthly_budget_usd)}</span></div>
          <div className={`prog ${b.status === "ok" ? "" : "warn"}`} role="progressbar" aria-label={t("Budget this month")} aria-valuenow={Math.round(used)} aria-valuemin={0} aria-valuemax={100}><i style={{ width: `${used}%` }} /></div></div>
        <p className="small sec">{t("At this rate, the month ends near {x}.", { x: usd(b.forecast_month_usd) })}</p>
        {b.status !== "ok" && <Note tone={b.status === "exceeded" ? "bad" : "warn"}>{b.status === "exceeded" ? "Spending passed the budget." : "Spending passed your alert level."}</Note>}
      </>}
      {can("settings.manage") && <Form guard error={save.error} onEdit={save.reset} onSubmit={(v) => save.mutate(v)} key={`${b.monthly_budget_usd}/${b.alert_percent}`}>
        <Field label="Monthly budget (USD)" hint="0 means no budget."><Input name="usd" type="number" min={0} step="any" required defaultValue={b.monthly_budget_usd} /></Field>
        <Field label="Alert at (% of budget)" hint="The alert appears on this page only."><Input name="alert" type="number" min={0} max={100} step="any" required defaultValue={b.alert_percent} /></Field>
        <div><Button type="submit" busy={save.isPending}>Save budget</Button></div>
      </Form>}
    </div>
  );
}
export function Costs() {
  const { t, can } = useApp(); const qc = useQueryClient();
  const summary = useQuery({ queryKey: ["cost-summary"], queryFn: () => api("/costs/summary?days=30") });
  const base = useQuery({ queryKey: ["cost-assumptions"], queryFn: () => api("/costs/assumptions") });
  const [checked, setChecked] = useState<boolean | null>(null);
  const sim = useMutation({
    mutationFn: (x: { a: Values; save: boolean }) => api("/costs/simulate", { body: { assumptions: x.a, save: x.save } }),
    onSuccess: (_, x) => { if (!x.save) return; toast("Assumptions saved"); qc.invalidateQueries({ queryKey: ["cost-summary"] }); qc.invalidateQueries({ queryKey: ["cost-assumptions"] }); },
  });
  const a = base.data?.assumptions, s = summary.data, ok = checked ?? !!a?.verified;
  useEffect(() => { if (a && !sim.data && !sim.isPending) sim.mutate({ a, save: false }); }, [!!a]); // eslint-disable-line react-hooks/exhaustive-deps
  // The API lists only days with a cost. Fill the quiet days so that the time axis is true.
  const cost = Object.fromEntries((s?.daily ?? []).map((x: any) => [x.date, x.usd])), fx = a?.usd_to_xaf ?? 0;
  const points = Array.from({ length: 31 }, (_, i) => new Date(Date.now() - (30 - i) * 864e5).toISOString().slice(0, 10)).map((x, i): Point => ({ label: utcDay(x, DM), tip: utcDay(x, LONG), v: Math.round((cost[x] ?? 0) * fx * 100) / 100, partial: i === 30 }));
  const short = (n: number) => num(n, { notation: "compact", maximumFractionDigits: 1 });
  return (
    <>
      <Kpis q={summary} items={[
        { label: "AI cost, last 30 days", value: xaf(s?.total_xaf), sub: t("Estimate, {x}", { x: usd(s?.total_usd) }) }, { label: "Requests to the model", value: num(s?.requests) },
        { label: "Tokens in and out", value: s && `${short(s.input_tokens)} / ${short(s.output_tokens)}`, sub: s && t("{n} in total", { n: num(s.input_tokens + s.output_tokens) }) },
        { label: "For each conversation", value: usd(s?.cost_per_conversation_usd), sub: t("AI cost only") }]} />
      <div className="grid wide-side eq">
        <Panel title="AI cost each day" sub="In FCFA, by date in UTC" q={summary.data ? base : summary} empty={!!s && !s.total_usd && { icon: BarChart3, title: "No cost in this period", text: s.requests ? "The model in use has no price, so its cost is zero." : "Costs appear after the first AI reply." }}><Columns data={points} height={190} unit="FCFA" label="AI cost each day" fmt={(n) => num(n, { maximumFractionDigits: n < 10 ? 2 : 0 })} /></Panel>
        <Panel title="Budget this month" q={summary}>{s && <Budget b={s.budget} />}</Panel>
      </div>
      <UsagePanels />
      <Ledger />
      <Panel title="Cost simulator" sub="What each month would cost at different volumes" acts={a && <Badge tone={ok ? "ok" : "warn"}>{ok ? "Prices checked" : "Example prices"}</Badge>} q={base}>
        {a && <div className="stack g20">
          <Form error={sim.error} onSubmit={(v, by) => sim.mutate({ a: { ...Object.fromEntries(FIELDS.map(([k]) => [k, Number(v[k])])), verified: ok }, save: by === "save" })}>
            <div className="grid c4">{FIELDS.map(([k, l]) => <Field key={k} label={l}><Input name={k} type="number" min={0} max={k.endsWith("_share") ? 1 : undefined} step="any" required defaultValue={a[k]} onChange={() => setChecked(false)} /></Field>)}</div>
            <Toggle label="I checked these prices with the provider" hint="Leave this off while the prices are examples." checked={ok} onChange={(e) => setChecked(e.target.checked)} />
            <div className="row wrap"><Button type="submit" kind="primary" busy={sim.isPending}>Calculate again</Button>{can("settings.manage", "pricing.approve") && <Button type="submit" value="save" disabled={sim.isPending}>Save assumptions</Button>}</div>
          </Form>
          {sim.data && <Table caption="Cost simulator" cards={false} filter={false} rows={sim.data.rows as any[]} rowKey={(r) => r.conversations} cols={[
            { h: "Conversations", c: "main", v: (r) => num(r.conversations) }, { h: "AI model", c: "n", v: (r) => usd(r.llm_usd) }, { h: "WhatsApp", c: "n", v: (r) => usd(r.whatsapp_usd) }, { h: "Voice", c: "n", v: (r) => usd(r.voice_usd) }, { h: "Hosting", c: "n", v: (r) => usd(r.hosting_usd) },
            { h: "Total USD", c: "n", v: (r) => <b className="b">{usd(r.total_usd)}</b> }, { h: "Total FCFA", c: "n", v: (r) => xaf(r.total_xaf) }, { h: "Each conversation", c: "n", v: (r) => <>{usd(r.per_conversation_usd)} · {xaf(r.per_conversation_xaf)}</> }]} />}
          {sim.data && <p className="small mut">{t(sim.data.verified ? "Based on prices marked as checked." : "An estimate based on example prices, not on provider tariffs.")}</p>}
        </div>}
      </Panel>
    </>
  );
}

/* ---------- Sentiment ---------- */
const FEEL: Record<string, string> = { positive: "var(--c-staff)", neutral: "var(--h3)", mixed: "var(--h4)", negative: "var(--urgent)", uncertain: "var(--h2)" };
const feelings = (v: Record<string, number>): Row[] => Object.keys(FEEL).map((k) => ({ label: words(k), v: v[k] ?? 0, color: FEEL[k] }));
export function Sentiment() {
  const { t, can, lang } = useApp(); const qc = useQueryClient(); const open = useOpenConversation(); const see = can("conversations.view");
  const [days, setDays] = useState(30), [chan, setChan] = useState(""), [dep, setDep] = useState(""); const deps = useDepartments(can("services.view") || can("appointments.view") || can("tickets.view"));
  const dash = useDash(days);
  const q = useQuery({ queryKey: ["sentiment", days, chan, dep], queryFn: () => api(`/analytics/sentiment?days=${days}${chan ? `&channel=${chan}` : ""}${dep ? `&department=${dep}` : ""}`) });
  const fb = useQuery({ queryKey: ["feedback", "summary"], queryFn: () => api("/feedback?limit=1") });
  const run = useMutation({ mutationFn: () => api("/analytics/sentiment/analyze", { method: "POST" }), onSuccess: (r) => { toast(r.analyzed ? t("{n} conversations analysed", { n: r.analyzed }) : "No new conversations to analyse"); qc.invalidateQueries({ queryKey: ["sentiment"] }); }, onError: failed });
  const s = q.data, D = s?.distribution ?? {}, n = s?.total_analyzed ?? 0, T = dash.data?.totals, neg: any[] = s?.recent_negative ?? [];
  // The API gives only the conversation. Read the patient and the subject from the conversation itself.
  const convs = useQueries({ queries: neg.map((r) => ({ queryKey: ["conversation", r.conversation_id], queryFn: () => api(`/conversations/${r.conversation_id}`), enabled: see, staleTime: 60000 })) });
  const rows = neg.map((r, i) => ({ ...r, c: convs[i]?.data as any }));
  const none = !!s && !n && { icon: HeartPulse, title: "No conversations analysed yet", text: can("settings.manage") ? "Use Analyse new conversations to start." : "An administrator can start the analysis." };
  return (
    <>
      <PageHead left={<p className="small">{t("Read from the words patients wrote, by fixed bilingual rules unless a model is chosen under AI tasks.")}</p>} active={[chan, dep].filter(Boolean).length + (days !== 30 ? 1 : 0)} sheet={<>
        <Select fit label="Period" opts={PERIODS.slice(1)} value={days} onChange={(e) => setDays(Number(e.target.value))} />
        <Select fit label="Channel" opts={[["", "All channels"], ...Object.keys(CHANNELS).map((c): [string, string] => [c, channelLabel(c)])]} value={chan} onChange={(e) => setChan(e.target.value)} />
        <Select fit label="Department" raw opts={[["", t("All departments")], ...(deps.data?.items ?? []).map((d: any): [string, string] => [d.code, deptName(d, lang)])]} value={dep} onChange={(e) => setDep(e.target.value)} />
      </>}>
        {can("settings.manage") && <Button kind="primary" icon={RefreshCw} busy={run.isPending} onClick={() => run.mutate()}>Analyse new conversations</Button>}
      </PageHead>
      <SentimentNotes s={s} />
      <Kpis small q={q} items={[
        { label: "Conversations analysed", value: num(n), sub: t("{p} of all conversations", { p: pct(s?.coverage_percent) }) }, { label: "Positive", value: n ? share(D.positive, n) : "–", sub: t("{n} conversations", { n: num(D.positive) }) }, { label: "Negative", value: n ? share(D.negative, n) : "–", sub: t("{n} conversations", { n: num(D.negative) }) },
        { label: "Average confidence", value: n ? pct(Math.round(s.avg_confidence * 100)) : "–", sub: t("Given by the rules") }, { label: "Patient rating", value: fb.data?.average != null ? `${dec(fb.data.average)} / 5` : "–", sub: t("{n} responses, all time", { n: num(fb.data?.responses) }) }, { label: "Escalated", value: T ? pct(T.escalation_rate) : "–", sub: t("{n} conversations", { n: num(T?.escalated_conversations) }) }]} />
      <div className="grid c2 eq">
        <Panel title="How conversations felt" q={q} empty={none}><Bars rows={feelings(D)} label="How conversations felt" /></Panel>
        <Panel title="By channel" q={q} empty={none}><div className="stack g16">{Object.entries((s?.by_channel ?? {}) as Record<string, Record<string, number>>).map(([ch, v]) => {
          const I = CHANNELS[ch]?.icon ?? HeartPulse, tot = Object.values(v).reduce((a, b) => a + b, 0);
          return <div key={ch}><div className="row small" style={{ marginBottom: 5 }}><I size={16} aria-hidden="true" />{t(channelLabel(ch))}<span className="end sec num">{t("{p} negative", { p: share(v.negative ?? 0, tot) })}</span></div><SegBar rows={feelings(v)} /></div>;
        })}<Legend rows={feelings({}).map((r) => ({ label: r.label, color: r.color! }))} /></div></Panel>
      </div>
      <div className="grid c2 eq"><SentimentTrend s={s} q={q} /><SentimentConfidence s={s} q={q} /></div>
      <div className="grid c2 eq"><ByDepartment s={s} q={q} /><ComplaintTrend s={s} q={q} /></div>
      <SupervisorReview canCorrect={can("qa.manage") || can("qa.edit") || can("ai.manage") || can("settings.manage")} onRead={see ? open : undefined} />
      <div className="grid wide-side">
        <Panel title="Negative conversations to read" flush q={q} empty={!!s && !neg.length && { icon: HeartPulse, title: "Nothing to read", text: "Negative conversations appear here." }}>
          <Table caption="Negative conversations to read" filter={false} rows={rows} rowKey={(r) => r.conversation_id} cols={[
            { h: "Patient", c: "main", v: (r) => (r.c ? patientName(r.c.contact) : `${t("Conversation")} ${r.conversation_id.slice(-6)}`) }, { h: "Subject", v: (r) => (r.c?.last_intent ? t(words(r.c.last_intent)) : "–") }, { h: "Confidence", c: "n", v: (r) => pct(Math.round(r.confidence * 100)), s: (r) => r.confidence }, { h: "Analysed", v: (r) => when(utc(r.created_at)), s: (r) => r.created_at },
            { h: "", c: "ac", v: (r) => see && <div className="acts"><Button sm onClick={() => open(r.conversation_id)}>Read#verb</Button></div> }]} />
        </Panel>
        <Panel title="Why conversations reach staff" q={dash} empty={!!T && !T.escalated_conversations && CALM}><Bars rows={ranked(dash.data?.escalation_reasons)} label="Why conversations reach staff" /></Panel>
      </div>
    </>
  );
}

/* ---------- BI Assistant: fixed questions, answered from the same data as the reports ---------- */
// The first match wins, so narrow subjects come before "how many".
const ASK: { key: string; q: string; find: RegExp }[] = [
  { key: "cost", q: "What did the AI cost?", find: /cost|spend|budget|token|coût|cout|dépens/i }, { key: "rating", q: "How do patients rate us?", find: /rate|rating|satisf|feedback|survey|avis|évalu|jugent/i },
  { key: "ai", q: "How much does the AI handle alone?", find: /\b(ai|ia)\b|human|resolution|alone/i }, { key: "channel", q: "Which channels do patients use?", find: /channel|traffic|whatsapp|canal|canaux/i },
  { key: "reason", q: "Why do conversations reach staff?", find: /escalat|escalad|staff|personnel|why|pourquoi/i }, { key: "status", q: "What is the status of conversations?", find: /status|statut|\bopen\b|pending|waiting|attente|ouvert/i },
  { key: "intent", q: "What do patients ask about?", find: /intent|topic|subject|ask about|sujet|demand/i }, { key: "volume", q: "How many conversations did we have?", find: /how many|volume|today|conversation|combien|aujourd/i },
];
const ORDER = ["volume", "channel", "reason", "ai", "intent", "status", "rating", "cost"];
export function BIAssistant() {
  const { t, can } = useApp(); const money = can("costs.view");
  const dash = useDash(30);
  const cost = useQuery({ queryKey: ["cost-summary"], queryFn: () => api("/costs/summary?days=30"), enabled: money });
  const fb = useQuery({ queryKey: ["feedback", "summary"], queryFn: () => api("/feedback?limit=1") });
  const [log, setLog] = useState<{ id: number; q: string; key?: string }[]>([]); const [text, setText] = useState("");
  const list = ORDER.map((k) => ASK.find((a) => a.key === k)!).filter((a) => a.key !== "cost" || money);
  const add = (q: string, key?: string) => setLog((l) => [{ id: (l[0]?.id ?? 0) + 1, q, key }, ...l]);
  const answer = (key: string): [string, ReactNode, string] => {
    const d = dash.data, T = d.totals, n = num(T.conversations), alone = handled(T)[0], days = perDay(d);
    const top = (o: Record<string, number>, name = label) => ranked(o, name)[0];
    if (!T.conversations && /channel|intent/.test(key)) return [t("No conversations in the last 30 days."), null, "/"];
    switch (key) {
      case "volume": return [t("{n} conversations in the last 30 days. {a} are active now, and {b} started today.", { n, a: num(T.active_conversations), b: num(days[days.length - 1]?.n ?? 0) }), <Columns data={dayPoints(days).data} height={150} label="Conversations each day" />, "/"];
      case "channel": return [t("{x} is used most, with {p} of conversations.", { x: t(top(d.by_channel, channelLabel).label), p: share(top(d.by_channel, channelLabel).v, T.conversations) }), <Bars rows={ranked(d.by_channel, channelLabel)} label="How patients reach us" />, "/"];
      case "reason": return T.escalated_conversations ? [t("{n} conversations reached staff. The first reason is: {x}.", { n: num(T.escalated_conversations), x: t(top(d.escalation_reasons).label).toLowerCase() }), <Bars rows={ranked(d.escalation_reasons)} label="Why conversations reach staff" />, "/"] : [t("No conversation was escalated in the last 30 days."), null, "/"];
      case "ai": return [t("The AI assistant handled {a} of {b} conversations alone. Staff resolved {c}.", { a: num(alone.v), b: n, c: num(T.resolved_by_human) }), T.conversations ? <Donut rows={handled(T)} centre="in total" label="Who handled the conversation" /> : null, "/"];
      case "status": return [t("{a} conversations are active and {b} wait for staff.", { a: num(T.active_conversations), b: num(T.needs_human) }), T.conversations ? <Bars rows={ranked(d.by_status)} label="Status now" /> : null, can("conversations.view") ? "/inbox" : "/"];
      case "intent": return [t("Patients ask most about: {x}.", { x: t(top(d.by_intent).label).toLowerCase() }), <Bars rows={ranked(d.by_intent)} label="What patients ask about" />, "/"];
      case "rating": {
        const f = fb.data; if (!f?.responses) return [t(f ? "No patient has answered a survey yet." : "The ratings did not load."), null, "/feedback"];
        return [t("The average rating is {a} out of 5, from {n} responses.", { a: dec(f.average), n: num(f.responses) }), <Bars rows={[5, 4, 3, 2, 1].map((k) => ({ label: t("{n} stars", { n: k }), v: f.distribution[k] }))} label="Ratings" />, "/feedback"];
      }
      default: {
        const c = cost.data; if (!c) return [t("The costs did not load."), null, "/costs"];
        return [t("The estimated cost is {x} for the last 30 days.", { x: `${xaf(c.total_xaf)} (${usd(c.total_usd)})` }), <KV rows={[["Requests to the model", num(c.requests)], ["Tokens in and out", `${num(c.input_tokens)} / ${num(c.output_tokens)}`], ["For each conversation", usd(c.cost_per_conversation_usd)], c.budget.status !== "none" && ["Budget used this month", pct(c.budget.used_percent)]]} />, "/costs"];
      }
    }
  };
  return (
    <div className="grid side-main">
      <Panel title="Questions you can ask" sub="Answers use the same figures as the reports. No AI model is involved."><div className="stack g8">{list.map((a) => <Button key={a.key} block style={{ justifyContent: "flex-start", whiteSpace: "normal", textAlign: "left" }} disabled={!dash.data} onClick={() => add(a.q, a.key)}>{a.q}</Button>)}</div></Panel>
      <Panel title="Answers" acts={!!log.length && <Button sm kind="quiet" onClick={() => setLog([])}>Clear</Button>} q={dash}>
        <div className="stack g20">
          <form className="row" onSubmit={(e) => { e.preventDefault(); const s = text.trim(); if (!s) return; add(s, ASK.find((a) => a.find.test(s) && (a.key !== "cost" || money))?.key); setText(""); }}>
            <Input value={text} maxLength={300} autoComplete="off" aria-label={t("Your question")} placeholder="Example: which channels do patients use?" onChange={(e) => setText(e.target.value)} /><Button type="submit" kind="primary">Ask</Button>
          </form>
          <div className="stack g20" aria-live="polite">
            {log.map((x) => {
              const a = x.key && dash.data ? answer(x.key) : null;
              return <article key={x.id} className="stack" style={{ borderTop: "1px solid var(--line)", paddingTop: 18 }}><h3 className="mut">{ASK.some((k) => k.q === x.q) ? t(x.q) : x.q}</h3>
                {a ? <><p style={{ fontSize: 17, lineHeight: "25px" }} className="b">{a[0]}</p>{a[1]}<p><Link className="link small" to={a[2]}>{t("Open the full page")}</Link></p></> : <p className="sec">{t("There is no answer for that yet. Try one of the questions in the list.")}</p>}</article>;
            })}
            {!log.length && <p className="sec">{t("Choose a question to see the answer here.")}</p>}
          </div>
        </div>
      </Panel>
    </div>
  );
}
