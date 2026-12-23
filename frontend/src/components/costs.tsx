import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BarChart3 } from "lucide-react";
import { useState } from "react";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, num, usd } from "../lib/format";
import { Bars, ChartTable, Columns, Point } from "./charts";
import { Badge, Button, failed, Field, Form, Input, Note, Panel, Select, Table, toast } from "./ui";

const CATEGORIES: [string, string][] = [["ai", "AI provider"], ["whatsapp", "WhatsApp"], ["email", "Email provider"], ["sms", "SMS"], ["telephony", "Telephony"], ["infrastructure", "Infrastructure"], ["other", "Other"]];
const TASKS: Record<string, string> = { chatbot: "Patient chatbot", rag: "Document answers", embeddings: "Embeddings", summarization: "Summaries", sentiment: "Sentiment", intent: "Intent", speech_to_text: "Speech to text", text_to_speech: "Text to speech", translation: "Translation", agent_assist: "Agent assistance" };
const utcDay = (d: string, o: Intl.DateTimeFormatOptions) => date(new Date(d + "T00:00:00Z"), { ...o, timeZone: "UTC" });
const DM: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" }, LONG: Intl.DateTimeFormatOptions = { weekday: "long", day: "numeric", month: "long" };
const label = (c: string) => CATEGORIES.find((x) => x[0] === c)?.[1] ?? c;
const ms = (n: number) => (n >= 1000 ? `${(n / 1000).toFixed(1)} s` : `${num(n)} ms`);
const monthName = (p: string) => new Date(`${p}-01T12:00:00Z`).toLocaleDateString(undefined, { month: "short", year: "numeric", timeZone: "UTC" });

/** What the AI was asked, by provider, model and job, with speed. Calculated from the recorded calls, never invented. */
export function UsagePanels({ days = 30 }: { days?: number }) {
  const { t } = useApp();
  const q = useQuery({ queryKey: ["cost-usage", days], queryFn: () => api(`/costs/usage?days=${days}`) });
  const u = q.data;
  const perDay: Point[] = (u?.requests_per_day ?? []).map((x: any) => ({ label: utcDay(x.date, DM), tip: utcDay(x.date, LONG), v: x.requests }));
  const empty = !!u && !u.requests && { icon: BarChart3, title: "No AI calls in this period", text: "Calls appear here once an AI provider answers patients or staff. The built-in test provider records none." };
  return (
    <>
      <div className="grid wide-side eq">
        <Panel title="Requests each day" sub="Calls to an AI model, by date in UTC" q={q} empty={empty}>{u?.requests ? <Columns data={perDay} unit="requests" label="Requests each day" height={200} /> : null}</Panel>
        <Panel title="Speed" sub="Time to the answer, all providers" q={q} empty={empty}>{u?.requests ? <dl className="kv"><dt>{t("Median")}</dt><dd>{ms(u.latency_median_ms)}</dd><dt>{t("Slowest 5%")}</dt><dd>{ms(u.latency_p95_ms)}</dd><dt>{t("Calls")}</dt><dd>{num(u.requests)}</dd></dl> : null}</Panel>
      </div>
      <div className="grid c2 eq">
        <Panel title="By provider and model" sub="Cost is an estimate from the unit prices set for each provider" q={q} empty={empty}>
          {u?.requests ? <ChartTable><Table caption="By provider and model" cards={false} filter={false} rows={u.by_provider_model} rowKey={(r: any) => r.provider + r.model} cols={[
            { h: "Provider", c: "main", v: (r: any) => `${r.provider} · ${r.model}` }, { h: "Requests", c: "n", v: (r: any) => num(r.requests), s: (r: any) => r.requests },
            { h: "Tokens in", c: "n", v: (r: any) => num(r.input_tokens) }, { h: "Tokens out", c: "n", v: (r: any) => num(r.output_tokens) },
            { h: "Median", c: "n", v: (r: any) => ms(r.latency_median_ms) }, { h: "Slowest 5%", c: "n", v: (r: any) => ms(r.latency_p95_ms) }, { h: "Estimated cost", c: "n", v: (r: any) => usd(r.est_cost_usd) }]} /></ChartTable> : null}
        </Panel>
        <Panel title="By AI job" sub="Which task the calls were made for" q={q} empty={empty}>
          {u?.requests ? <Bars rows={u.by_task.map((r: any) => ({ label: t(TASKS[r.task] ?? r.task), v: r.requests }))} label="Requests by AI job" /> : null}
        </Panel>
      </div>
    </>
  );
}

/** Month by month: the calculated AI cost beside what suppliers actually billed (typed in from invoices). The two are never added together. */
export function Ledger() {
  const { t, can } = useApp(); const qc = useQueryClient();
  const q = useQuery({ queryKey: ["cost-monthly"], queryFn: () => api("/costs/monthly?months=6") });
  const list = useQuery({ queryKey: ["cost-entries"], queryFn: () => api("/costs/entries") });
  const edit = can("settings.manage", "pricing.approve");
  const [kind, setKind] = useState("billed");
  const refresh = () => { qc.invalidateQueries({ queryKey: ["cost-monthly"] }); qc.invalidateQueries({ queryKey: ["cost-entries"] }); };
  const add = useMutation({ mutationFn: (b: any) => api("/costs/entries", { body: b }), onSuccess: () => { toast("Cost saved"); refresh(); }, onError: failed });
  const del = useMutation({ mutationFn: (id: string) => api(`/costs/entries/${id}`, { method: "DELETE" }), onSuccess: () => { toast("Cost removed"); refresh(); }, onError: failed });
  const m = q.data, current = new Date().toISOString().slice(0, 7);
  return (
    <Panel title="Month by month" sub="Calculated AI cost, and what suppliers billed" q={q}>
      {m && <div className="stack g20">
        <Note>{t("The AI figure is calculated from token use and unit prices. Billed figures are only what someone typed in from an invoice. A month with nothing typed in shows a dash, not zero.")}</Note>
        <Table caption="Month by month" cards={false} filter={false} rows={[...m.months].reverse()} rowKey={(r: any) => r.period} cols={[
          { h: "Month", c: "main", v: (r: any) => monthName(r.period) },
          { h: "AI, calculated", c: "n", v: (r: any) => (r.ai_estimated_usd ? usd(r.ai_estimated_usd) : "–") },
          { h: "Billed, typed in", c: "n", v: (r: any) => (r.billed_usd ? usd(r.billed_usd) : "–") },
          { h: "Estimates, typed in", c: "n", v: (r: any) => (r.estimated_usd ? usd(r.estimated_usd) : "–") },
          { h: "Messages sent", c: "n", v: (r: any) => { const v = m.volumes[r.period]; return v ? Object.entries(v).map(([k, n]) => `${k} ${num(n as number)}`).join(" · ") : "–"; } }]} />
        {edit && <Form error={add.error} onSubmit={(v) => add.mutate({ category: v.category, period: v.period, kind: v.kind, amount: Number(v.amount), currency: v.currency, reference: v.reference, note: "" })}>
          <div className="grid c4">
            <Field label="Cost type"><Select name="category" opts={CATEGORIES} defaultValue="whatsapp" /></Field>
            <Field label="Month"><Input name="period" type="month" required defaultValue={current} max={current} /></Field>
            <Field label="Kind"><Select name="kind" opts={[["billed", "Billed (from an invoice)"], ["estimate", "My estimate"]]} value={kind} onChange={(e) => setKind(e.target.value)} /></Field>
            <Field label="Amount"><Input name="amount" type="number" min={0.01} step="any" required /></Field>
            <Field label="Currency"><Select name="currency" opts={[["USD", "USD"], ["XAF", "FCFA"]]} defaultValue="USD" /></Field>
            <Field label={kind === "billed" ? "Invoice or receipt number" : "What is it based on?"}><Input name="reference" required={kind === "billed"} maxLength={80} /></Field>
          </div>
          <div><Button type="submit" kind="primary" busy={add.isPending}>Add cost</Button></div>
        </Form>}
        {list.data?.items?.length ? <Table caption="Typed-in costs" cards={false} filter={false} rows={list.data.items} rowKey={(r: any) => r.id} cols={[
          { h: "Month", c: "main", v: (r: any) => monthName(r.period) }, { h: "Type", v: (r: any) => t(label(r.category)) },
          { h: "Kind", v: (r: any) => <Badge tone={r.kind === "billed" ? "ok" : "warn"}>{t(r.kind === "billed" ? "Billed" : "Estimate")}</Badge> },
          { h: "Amount", c: "n", v: (r: any) => `${num(r.amount)} ${r.currency === "XAF" ? "FCFA" : "USD"}` }, { h: "Reference", v: (r: any) => r.reference || "–" },
          ...(edit ? [{ h: "", v: (r: any) => <Button kind="quiet" sm onClick={() => del.mutate(r.id)}>Remove</Button> }] : [])]} /> : <p className="small sec">{t("No costs have been typed in. Add an invoice amount above when one arrives.")}</p>}
      </div>}
    </Panel>
  );
}
