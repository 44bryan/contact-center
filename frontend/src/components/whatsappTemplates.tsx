import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Clock, FileText, Search, Send } from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { newKey } from "../lib/format";
import { Badge, Button, Dialog, ErrorNote, Field, Input, Note, Select, Skeleton, State, failed, toast, useDebounced } from "./ui";

/** Lines of a WhatsApp-style bubble: what the patient will read. */
export function Bubble({ p }: { p: { header?: string; body: string; footer?: string; buttons?: { text: string }[] } }) {
  return (
    <div className="phone"><div className="bub" style={{ whiteSpace: "pre-wrap" }}>
      {p.header && <b className="b">{p.header}<br /></b>}{p.body}
      {p.footer && <div className="cap mut" style={{ marginTop: 6 }}>{p.footer}</div>}
      {!!p.buttons?.length && <div className="row wrap g4" style={{ marginTop: 6 }}>{p.buttons.map((b, i) => <Badge key={i}>{b.text}</Badge>)}</div>}
    </div></div>
  );
}

const left = (s: number) => { const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60); return h ? `${h} h ${m} min` : `${m} min`; };

/** The 24-hour customer-service window of a WhatsApp conversation: open, closing soon or closed. */
export function WindowBadge({ w }: { w?: any }) {
  const { t } = useApp();
  if (!w?.applies) return null;
  const tone = w.state === "closed" ? "bad" : w.state === "closing_soon" ? "warn" : "ok";
  const text = w.state === "closed" ? t("WhatsApp window closed: a template is needed") : w.state === "closing_soon" ? t("WhatsApp window closes in {x}", { x: left(w.seconds_left) }) : t("WhatsApp window open, {x} left", { x: left(w.seconds_left) });
  return <span className="row g4"><Badge tone={tone} icon={Clock}>{text}</Badge>{w.simulated && <Badge>{t("Simulated, nothing is delivered")}</Badge>}</span>;
}

const CATEGORY = [["", "All categories"], ["UTILITY", "Utility"], ["MARKETING", "Marketing"]] as [string, string][];

/** Guided flow: pick an approved template, fill the variables, check the patient is eligible, preview, confirm, send. */
export function TemplateSender({ id, onClose, onSent }: { id: string; onClose: () => void; onSent: () => void }) {
  const { t } = useApp(); const qc = useQueryClient();
  const [q, setQ] = useState(""); const [cat, setCat] = useState(""); const [lang, setLang] = useState("");
  const [pick, setPick] = useState<any>(null); const [vals, setVals] = useState<Record<string, string>>({}); const [confirm, setConfirm] = useState(false);
  const key = useRef(newKey()); const dq = useDebounced(q);
  const opts = useQuery({ queryKey: ["template-options", id, dq, cat, lang], queryFn: () => api(`/conversations/${id}/template-options?${new URLSearchParams({ ...(dq ? { q: dq } : {}), ...(cat ? { category: cat } : {}), ...(lang ? { language: lang } : {}) })}`) });
  const dv = useDebounced(vals, 250);
  const check = useQuery({ queryKey: ["template-check", id, pick?.id, dv], enabled: !!pick, queryFn: () => api(`/conversations/${id}/template-check`, { body: { template_id: pick.id, values: dv } }) });
  const send = useMutation({ mutationFn: () => api(`/conversations/${id}/template-send`, { body: { template_id: pick.id, values: vals, idempotency_key: key.current } }),
    onSuccess: (r) => { toast(r.simulated ? "Recorded as simulated. Nothing was delivered to the patient." : r.delivery_status === "failed" ? "WhatsApp refused the message. See the reason in the conversation." : "Sent to WhatsApp"); onSent(); qc.invalidateQueries({ queryKey: ["conversation", id] }); onClose(); },
    onError: (e) => { failed(e); setConfirm(false); } });
  const items: any[] = opts.data?.items ?? [];
  const choose = (x: any) => { setPick(x); setVals(x.suggested ?? {}); setConfirm(false); key.current = newKey(); };
  const blocking: any[] = check.data?.problems ?? [];
  const simulated = check.data?.simulated;
  return (
    <Dialog title="Send an approved template" onClose={onClose} className="wide"
      foot={pick ? <>
        <Button onClick={() => (confirm ? setConfirm(false) : setPick(null))}>Back</Button>
        {confirm ? <Button kind="primary" icon={Send} busy={send.isPending} onClick={() => send.mutate()}>{simulated ? "Record simulated message" : "Send now"}</Button>
          : <Button kind="primary" disabled={!check.data?.ok} onClick={() => setConfirm(true)}>Review and confirm</Button>}
      </> : <Button onClick={onClose}>Close</Button>}>
      <div className="db stack g16">
        {!pick && <>
          <p className="small sec">{t("The 24-hour window is closed. WhatsApp only allows a template that Meta has approved.")}</p>
          <div className="row wrap">
            <div className="grow"><Input aria-label={t("Search templates")} placeholder={t("Search templates")} value={q} onChange={(e) => setQ(e.target.value)} /></div>
            <Select label="Category" opts={CATEGORY} value={cat} onChange={(e) => setCat(e.target.value)} />
            <Select label="Language" opts={[["", "All languages"], ["en", "English"], ["fr", "French"]]} value={lang} onChange={(e) => setLang(e.target.value)} />
          </div>
          {opts.isLoading ? <Skeleton n={3} /> : !items.length ? <State icon={FileText} title="No approved template" text="Only templates approved by Meta can be sent. Ask a supervisor, or use another channel." /> : (
            <div className="stack g8" role="list">{items.map((x) => (
              <button key={x.id} type="button" role="listitem" className="card-btn" style={{ textAlign: "left", padding: 12 }} onClick={() => choose(x)}>
                <div className="row wrap g4"><b className="b mono">{x.name}</b><Badge tone={x.language_match ? "ok" : "warn"}>{x.language}</Badge><Badge>{x.category.toLowerCase()}</Badge>{!x.language_match && <Badge tone="warn">{t("Not the patient's language")}</Badge>}</div>
                <div className="small sec" style={{ marginTop: 4 }}>{x.body.slice(0, 160)}</div>
              </button>))}</div>)}
        </>}
        {pick && !confirm && <>
          <div className="row wrap g4"><b className="b mono">{pick.name}</b><Badge>{pick.language}</Badge></div>
          {(pick.variables ?? []).map((v: any) => (
            <Field key={v.index} label={`{{${v.index}}} ${v.name.replace(/_/g, " ")}`} hint={`${t("Example")}: ${v.example}`}>
              <Input value={vals[String(v.index)] ?? ""} maxLength={200} onChange={(e) => setVals({ ...vals, [String(v.index)]: e.target.value })} />
            </Field>))}
          {check.data?.preview && <Bubble p={check.data.preview} />}
          {blocking.map((p: any) => <Note key={p.code + p.field} tone="bad" icon={AlertTriangle}>{p.message}</Note>)}
          {check.data?.ok && <Note tone="ok" icon={CheckCircle2}>{t("This patient can receive this message.")}</Note>}
        </>}
        {pick && confirm && <>
          <Note tone={simulated ? "warn" : ""}>{simulated ? t("WhatsApp is not connected for patients. This message will be recorded as simulated and will not be delivered.") : t("This message will be sent to the patient's WhatsApp now.")}</Note>
          {check.data?.preview && <Bubble p={check.data.preview} />}
        </>}
        <ErrorNote error={send.error} />
      </div>
    </Dialog>
  );
}

export function useTemplateLanguages() {
  return useMemo(() => [["", "All languages"], ["en", "English"], ["fr", "French"], ["en_US", "English (US)"], ["fr_FR", "French (France)"]] as [string, string][], []);
}
