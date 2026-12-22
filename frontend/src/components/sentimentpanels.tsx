import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { HeartPulse } from "lucide-react";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { num, utc, words } from "../lib/format";
import { Bars, Columns, Legend, SegBar } from "./charts";
import { deptName } from "./records";
import { Badge, Button, failed, Note, Panel, Select, Table, toast } from "./ui";

const FEEL: Record<string, string> = { positive: "var(--c-staff)", neutral: "var(--h3)", mixed: "var(--h4)", negative: "var(--urgent)", uncertain: "var(--h2)" };
const KEYS = Object.keys(FEEL);
const DM: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" };
const LONG: Intl.DateTimeFormatOptions = { weekday: "long", day: "numeric", month: "long" };

/** The honest framing: these are signals in wording, not a reading of a person. Says so, and says when there is too little to draw a trend. */
export function SentimentNotes({ s }: { s: any }) {
  const { t } = useApp();
  return <>
    <Note>{t("These are signals in the words patients used. They do not say how a person feels or anything about their health. Read the conversation before you act.")}</Note>
    {s && s.has_data && !s.enough_data && <Note>{t("Only {n} conversations have a result, fewer than {m}. Treat the shares below as a first look, not a trend.", { n: s.total_analyzed, m: s.min_sample })}</Note>}
  </>;
}

export function SentimentTrend({ s, q }: { s: any; q: any }) {
  const { t, lang } = useApp(); const rows: any[] = s?.daily_trend ?? [];
  const parts = KEYS.map((k) => ({ key: k, label: words(k), color: FEEL[k] }));
  const data = rows.map((r) => ({ label: new Date(r.date + "T00:00:00Z").toLocaleDateString(lang, { ...DM, timeZone: "UTC" }), tip: new Date(r.date + "T00:00:00Z").toLocaleDateString(lang, { ...LONG, timeZone: "UTC" }), v: KEYS.reduce((a, k) => a + (r[k] ?? 0), 0), parts: Object.fromEntries(KEYS.map((k) => [k, r[k] ?? 0])) }));
  return <Panel title="Over time" sub="Conversations with a result, by day" q={q} empty={!!s && (rows.length < 2) && { icon: HeartPulse, title: "Not enough days to show a trend", text: "A trend needs results on at least two different days." }}>
    <Columns data={data} parts={parts} unit="conversations" label="Sentiment by day" height={220} /><Legend rows={parts.map((p) => ({ label: p.label, color: p.color }))} />
  </Panel>;
}

export function SentimentConfidence({ s, q }: { s: any; q: any }) {
  const { t } = useApp(); const c = s?.confidence_levels ?? {}, n = s?.total_analyzed ?? 0, models = Object.entries((s?.models ?? {}) as Record<string, number>);
  return <Panel title="How sure the analysis is" sub="Low confidence results need a person" q={q} empty={!!s && !n && { icon: HeartPulse, title: "Nothing analysed yet", text: "Results appear after the first analysis." }}>
    <div className="stack g16"><SegBar rows={[{ label: "High", v: c.high ?? 0, color: "var(--c-staff)" }, { label: "Medium", v: c.medium ?? 0, color: "var(--h4)" }, { label: "Low", v: c.low ?? 0, color: "var(--urgent)" }]} />
      <Legend rows={[{ label: "High", color: "var(--c-staff)" }, { label: "Medium", color: "var(--h4)" }, { label: "Low", color: "var(--urgent)" }]} />
      <p className="small sec">{t("{a} checked by a person, {b} changed.", { a: num(s?.reviewed ?? 0), b: num(s?.corrected ?? 0) })}{s?.voice_transcripts ? ` ${t("{n} from call or voice-note transcripts.", { n: num(s.voice_transcripts) })}` : ""}</p>
      {models.length > 0 && <p className="small mut">{t("Method")}: {models.map(([m, k]) => `${m} (${num(k)})`).join(", ")}</p>}</div>
  </Panel>;
}

export function ComplaintTrend({ s, q }: { s: any; q: any }) {
  const { t, lang } = useApp(); const c = s?.complaint_related ?? { total: 0, negative: 0, daily: [] };
  const data = (c.daily as any[]).map((r) => ({ label: new Date(r.date + "T00:00:00Z").toLocaleDateString(lang, { ...DM, timeZone: "UTC" }), tip: new Date(r.date + "T00:00:00Z").toLocaleDateString(lang, { ...LONG, timeZone: "UTC" }), v: r.n }));
  return <Panel title="Complaint wording" sub="Conversations that mention a complaint or a refund" q={q} empty={!!s && !c.total && { icon: HeartPulse, title: "No complaint wording found", text: "Conversations that use complaint wording are counted here." }}>
    <p className="small sec" style={{ marginBottom: 8 }}>{t("{a} conversations, {b} of them read as negative.", { a: num(c.total), b: num(c.negative) })}</p>
    {data.length > 1 && <Columns data={data} unit="conversations" label="Complaint wording by day" height={150} />}
  </Panel>;
}

export function ByDepartment({ s, q }: { s: any; q: any }) {
  const { t, lang } = useApp(); const rows = Object.entries((s?.by_department ?? {}) as Record<string, Record<string, number>>), names = s?.by_department_names ?? {};
  return <Panel title="By department" q={q} empty={!!s && !rows.length && { icon: HeartPulse, title: "No department results", text: "Results are grouped by the department of each conversation." }}>
    <div className="stack g16">{rows.map(([id, v]) => { const tot = Object.values(v).reduce((a, b) => a + b, 0); const nm = id === "unassigned" ? t("No department yet") : names[id] ?? id;
      return <div key={id}><div className="row small" style={{ marginBottom: 5 }}>{nm}<span className="end sec num">{t("{n} results", { n: num(tot) })}</span></div><SegBar rows={KEYS.map((k) => ({ label: words(k), v: v[k] ?? 0, color: FEEL[k] }))} /></div>; })}</div>
  </Panel>;
}

/** What a supervisor should look at. The list holds no patient words; "Read" opens the conversation, which has its own permission check. */
export function SupervisorReview({ onRead, canCorrect }: { onRead?: (id: string) => void; canCorrect: boolean }) {
  const { t } = useApp(); const qc = useQueryClient();
  const q = useQuery({ queryKey: ["sentiment-review"], queryFn: () => api("/analytics/sentiment/review"), enabled: canCorrect });
  const fix = useMutation({ mutationFn: (b: { id: string; sentiment: string }) => api(`/analytics/sentiment/${b.id}/correct`, { method: "POST", body: { sentiment: b.sentiment } }), onSuccess: () => { toast("Result corrected"); qc.invalidateQueries({ queryKey: ["sentiment-review"] }); qc.invalidateQueries({ queryKey: ["sentiment"] }); }, onError: failed });
  if (!canCorrect) return null;
  const rows: any[] = q.data?.items ?? [];
  return <Panel title="For a supervisor to check" sub="Negative, mixed or unsure results nobody has reviewed" flush q={q} empty={!!q.data && !rows.length && { icon: HeartPulse, title: "Nothing to check", text: "Results that need a person appear here." }}>
    <Table caption="Results to check" filter={false} rows={rows} rowKey={(r) => r.id} cols={[
      { h: "Reading", c: "main", v: (r: any) => <Badge tone={r.sentiment === "negative" ? "bad" : "warn"}>{t(words(r.sentiment))}</Badge> },
      { h: "Confidence", c: "n", v: (r: any) => `${Math.round(r.confidence * 100)}%` },
      { h: "Topics", v: (r: any) => (r.topics?.length ? r.topics.map((x: string) => t(words(x))).join(", ") : "–") },
      { h: "Date", v: (r: any) => utc(r.created_at)?.toLocaleDateString(undefined, DM) ?? "–" },
      { h: "", c: "ac", v: (r: any) => <div className="acts">{onRead && <Button sm onClick={() => onRead(r.conversation_id)}>Read#verb</Button>}
        <Select fit label="Correct to" raw value="" opts={[["", t("Correct to…")], ...KEYS.filter((k) => k !== r.sentiment).map((k): [string, string] => [k, t(words(k))])]} onChange={(e) => e.target.value && fix.mutate({ id: r.id, sentiment: e.target.value })} /></div> }]} />
  </Panel>;
}
