import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, FilePlus2, FileText, RefreshCw, Send, Sparkles, Trash2 } from "lucide-react";
import { useState } from "react";
import { Bubble, useTemplateLanguages } from "../components/whatsappTemplates";
import { ask, Badge, Button, Dialog, ErrorNote, failed, Field, Input, Note, PageHead, Panel, Select, Table, Textarea, toast } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { when, utc } from "../lib/format";

const STATUS: Record<string, [string, "" | "ok" | "warn" | "bad"]> = {
  LOCAL_DRAFT: ["Local draft", ""], SUBMITTED: ["Submitted, waiting for Meta", "warn"], APPROVED: ["Approved by Meta", "ok"],
  REJECTED: ["Rejected by Meta", "bad"], PAUSED: ["Paused by Meta", "warn"], DISABLED: ["Disabled by Meta", "bad"],
};
export const TemplateStatus = ({ s }: { s: string }) => { const { t } = useApp(); const [l, tone] = STATUS[s] ?? [s, ""]; return <Badge tone={tone}>{t(l)}</Badge>; };
const EMPTY = { name: "", language: "en", category: "UTILITY", header: "", body: "", footer: "", buttons: [] as any[], variables: [] as any[], note: "" };

/** Variables found in the text as {{1}}, {{2}}: keep what was typed, add rows for new numbers. */
const syncVars = (body: string, old: any[]) => [...new Set([...body.matchAll(/\{\{\s*(\d+)\s*\}\}/g)].map((m) => Number(m[1])))].sort((a, b) => a - b).map((i) => old.find((v) => v.index === i) ?? { index: i, name: "", example: "" });

function Editor({ start, onClose }: { start: any | null; onClose: () => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const langs = useTemplateLanguages().slice(1);
  const [f, setF] = useState<any>(start ? { ...EMPTY, ...start } : EMPTY);
  const set = (k: string, v: any) => setF((o: any) => ({ ...o, [k]: v, ...(k === "body" ? { variables: syncVars(v, o.variables) } : {}) }));
  const payload = { ...f, variables: syncVars(f.body, f.variables) };
  const check = useQuery({ queryKey: ["wat-validate", payload], queryFn: () => api("/whatsapp-templates/validate", { body: payload }), placeholderData: (p) => p });
  const save = useMutation({ mutationFn: () => (start ? api(`/whatsapp-templates/${start.id}`, { method: "PUT", body: payload }) : api("/whatsapp-templates", { body: payload })), onSuccess: () => { toast("Template saved as a local draft"); onClose(); }, onSettled: () => qc.invalidateQueries({ queryKey: ["wat"] }) });
  const sample: Record<number, string> = Object.fromEntries(payload.variables.map((v: any) => [v.index, v.example || `{{${v.index}}}`]));
  const fill = (s: string) => s.replace(/\{\{\s*(\d+)\s*\}\}/g, (_, n) => sample[Number(n)] ?? `{{${n}}}`);
  return (
    <Dialog drawer title={start ? "Edit template (saved as a new version)" : "New template"} onClose={onClose}
      foot={<><Button onClick={onClose}>Cancel</Button><Button kind="primary" busy={save.isPending} onClick={() => save.mutate()}>Save as local draft</Button></>}>
      <div className="db stack g16">
        <div className="row wrap">
          <Field label="Name"><Input value={f.name} onChange={(e) => set("name", e.target.value)} placeholder="appointment_reminder" /></Field>
          <Field label="Language"><Select opts={langs} value={f.language} onChange={(e) => set("language", e.target.value)} /></Field>
          <Field label="Category"><Select opts={[["UTILITY", "Utility"], ["MARKETING", "Marketing"]]} value={f.category} onChange={(e) => set("category", e.target.value)} /></Field>
        </div>
        <Field label="Header (optional, text only)" hint={`${f.header.length}/60`}><Input value={f.header} onChange={(e) => set("header", e.target.value)} /></Field>
        <Field label="Message text" hint={`${f.body.length}/1024. Variables: {{1}}, {{2}}`}><Textarea rows={5} value={f.body} onChange={(e) => set("body", e.target.value)} /></Field>
        <Field label="Footer (optional)" hint={`${f.footer.length}/60`}><Input value={f.footer} onChange={(e) => set("footer", e.target.value)} /></Field>
        {!!payload.variables.length && <div className="stack g8"><b className="b">{t("Variables")}</b>
          {payload.variables.map((v: any) => (
            <div className="row wrap" key={v.index}><span className="mono">{`{{${v.index}}}`}</span>
              <Input aria-label={t("Meaning")} placeholder="patient_first_name" value={v.name} onChange={(e) => setF({ ...f, variables: payload.variables.map((x: any) => (x.index === v.index ? { ...x, name: e.target.value } : x)) })} />
              <Input aria-label={t("Example value")} placeholder={t("Example value")} value={v.example} onChange={(e) => setF({ ...f, variables: payload.variables.map((x: any) => (x.index === v.index ? { ...x, example: e.target.value } : x)) })} />
            </div>))}</div>}
        <Bubble p={{ header: fill(f.header), body: fill(f.body), footer: f.footer, buttons: f.buttons }} />
        {(check.data?.errors ?? []).map((e: any, i: number) => <Note key={i} tone="bad" icon={AlertTriangle}>{e.message}</Note>)}
        {(check.data?.warnings ?? []).map((e: any, i: number) => <Note key={i} tone="warn">{e.message}</Note>)}
        <ErrorNote error={save.error} />
      </div>
    </Dialog>
  );
}

export function WhatsAppTemplates() {
  const { t, can } = useApp(); const qc = useQueryClient();
  const [status, setStatus] = useState(""); const [cat, setCat] = useState(""); const [lang, setLang] = useState(""); const [q, setQ] = useState(""); const [sel, setSel] = useState<string | null>(null); const [edit, setEdit] = useState<null | "new" | any>(null);
  const list = useQuery({ queryKey: ["wat", status, cat, lang, q], queryFn: () => api(`/whatsapp-templates?${new URLSearchParams({ ...(status && { status }), ...(cat && { category: cat }), ...(lang && { language: lang }), ...(q && { q }) })}`) });
  const items: any[] = list.data?.items ?? [], conn = list.data?.connection, flagged: any[] = list.data?.availability?.flagged ?? [];
  const one = useQuery({ queryKey: ["wat-one", sel], enabled: !!sel, queryFn: () => api(`/whatsapp-templates/${sel}`) }), x = one.data;
  const manage = can("whatsapp_templates.manage"), submit = can("whatsapp_templates.submit");
  const done = () => { qc.invalidateQueries({ queryKey: ["wat"] }); qc.invalidateQueries({ queryKey: ["wat-one"] }); };
  const call = useMutation({ mutationFn: (v: { path: string; method?: string }) => api(`/whatsapp-templates${v.path}`, { method: v.method ?? "POST" }), onError: failed, onSettled: done,
    onSuccess: (r: any, v) => { if (r?.ok === false) toast(r.message, true); else if (v.path === "/sync") toast(r.message ?? "Statuses updated"); else if (v.path === "/seed") toast(`${r.created} starter drafts created, ${r.existing} already existed`); else if (v.path.endsWith("/submit")) toast(r.message); else toast("Done"); if (v.method === "DELETE") setSel(null); if (v.path.endsWith("/new-version")) setSel(r.id); } });
  const why = conn && !conn.connected ? `${t("WhatsApp is not connected for templates.")} ${t("Missing")}: ${conn.missing.join(", ")}` : "";
  const langs = useTemplateLanguages();
  return (
    <>
      {conn && !conn.connected && <Note tone="warn">{t("WhatsApp is not connected for templates. You can write and preview drafts, but nothing is sent to Meta and no status is updated.")}</Note>}
      {!!flagged.length && <Note tone="bad" icon={AlertTriangle}>{t("Templates that Meta paused, disabled or no longer lists. Messages using them are blocked")}: {flagged.map((f) => `${f.name} (${f.language}, ${f.flag})`).join(", ")}</Note>}
      <PageHead left={<div className="row wrap">
        <Input aria-label={t("Search templates")} placeholder={t("Search templates")} value={q} onChange={(e) => setQ(e.target.value)} />
        <Select label="Status" opts={[["", "All statuses"], ...Object.entries(STATUS).map(([k, v]) => [k, v[0]] as [string, string])]} value={status} onChange={(e) => setStatus(e.target.value)} />
        <Select label="Category" opts={[["", "All categories"], ["UTILITY", "Utility"], ["MARKETING", "Marketing"]]} value={cat} onChange={(e) => setCat(e.target.value)} />
        <Select label="Language" opts={langs} value={lang} onChange={(e) => setLang(e.target.value)} /></div>}>
        {manage && <Button icon={Sparkles} busy={call.isPending && call.variables?.path === "/seed"} onClick={async () => { if (await ask({ title: "Create the starter drafts?", text: "Nine hospital templates in English and French are created as local drafts. They are not approved and not sent to Meta. Existing ones are kept.", yes: "Create drafts" })) call.mutate({ path: "/seed" }); }}>Create starter drafts</Button>}
        {submit && <Button icon={RefreshCw} disabled={!conn?.connected} title={why} busy={call.isPending && call.variables?.path === "/sync"} onClick={() => call.mutate({ path: "/sync" })}>Sync from Meta</Button>}
        {manage && <Button kind="primary" icon={FilePlus2} onClick={() => setEdit("new")}>New template</Button>}
      </PageHead>
      <div className="grid main-side">
        <Panel title="Message templates" flush q={list} empty={!!list.data && !items.length && { icon: FileText, title: "No templates", text: "Create a draft, or create the starter drafts." }}>
          <Table caption="Message templates" rows={items} rowKey={(r) => r.id} isOn={(r) => r.id === sel} onRow={(r) => setSel(r.id)} cols={[
            { h: "Name", c: "main", v: (r) => <span className="mono">{r.name}</span>, s: (r) => r.name }, { h: "Language", v: (r) => r.language, s: (r) => r.language },
            { h: "Category", v: (r) => t(r.category === "MARKETING" ? "Marketing" : "Utility"), s: (r) => r.category }, { h: "Status", c: "st", v: (r) => <TemplateStatus s={r.origin_status} />, s: (r) => r.origin_status },
            { h: "Version", c: "n", v: (r) => r.version, s: (r) => r.version }]} />
        </Panel>
        <Panel title={x ? <span className="mono">{x.name}</span> : "Details"} sub={x && <TemplateStatus s={x.origin_status} />} q={one} empty={!sel && { icon: FileText, title: "Choose a template", text: "Its preview, variables and history appear here." }}>
          {x && <div className="stack g16">
            <Bubble p={x.preview} />
            {x.siblings?.map((s: any) => <div key={s.language}><span className="cap mut">{s.language}</span><Bubble p={s} /></div>)}
            {x.origin_status === "REJECTED" && <Note tone="bad" icon={AlertTriangle}>{t("Rejected by Meta")}: {x.rejected_reason || t("no reason given")}. {t("Edit the text and submit again.")}</Note>}
            {x.availability_flag && <Note tone="bad" icon={AlertTriangle}>{t("This template is not usable")}: {x.availability_flag}. {t("Messages that use it are blocked.")}</Note>}
            {x.origin_status === "LOCAL_DRAFT" && <Note tone={x.wording_approved ? "ok" : "warn"}>{x.wording_approved ? t("The hospital approved this wording.") : t("The hospital must approve this wording before it is sent to Meta.")}</Note>}
            <div><b className="b">{t("Variables")}</b>{x.variables.length ? <Table caption="Variables" filter={false} rows={x.variables} rowKey={(v: any) => String(v.index)} cols={[{ h: "No.", v: (v: any) => `{{${v.index}}}` }, { h: "Meaning", v: (v: any) => v.name }, { h: "Example", v: (v: any) => v.example }]} /> : <p className="small sec">{t("None")}</p>}</div>
            {(x.validation?.errors ?? []).map((e: any, i: number) => <Note key={i} tone="bad">{e.message}</Note>)}
            <div className="row wrap">
              {manage && ["LOCAL_DRAFT", "REJECTED"].includes(x.origin_status) && <Button onClick={() => setEdit(x)}>Edit</Button>}
              {submit && x.origin_status === "LOCAL_DRAFT" && !x.wording_approved && <Button disabled={!x.validation?.ok} onClick={async () => { if (await ask({ title: "Approve this wording?", text: "Confirm that the hospital has approved the exact text of this template.", yes: "Wording approved" })) call.mutate({ path: `/${x.id}/wording-approval` }); }}>Approve wording</Button>}
              {submit && x.origin_status === "LOCAL_DRAFT" && <Button kind="primary" icon={Send} disabled={!conn?.connected || !x.wording_approved || !x.validation?.ok} title={why || (!x.wording_approved ? t("Approve the wording first") : "")} onClick={async () => { if (await ask({ title: "Send this template to Meta for review?", text: "Meta decides whether it is approved. Do not use real patient data in examples.", yes: "Submit to Meta" })) call.mutate({ path: `/${x.id}/submit` }); }}>Submit to Meta</Button>}
              {manage && x.origin_status !== "LOCAL_DRAFT" && <Button onClick={() => call.mutate({ path: `/${x.id}/new-version` })}>New version</Button>}
              {manage && x.origin_status === "LOCAL_DRAFT" && !x.in_use && <Button icon={Trash2} onClick={async () => { if (await ask({ title: "Delete this draft?", text: "The draft and its history are removed.", yes: "Delete", danger: true })) call.mutate({ path: `/${x.id}`, method: "DELETE" }); }}>Delete</Button>}
            </div>
            <div><b className="b">{t("History")}</b><ul className="small">{x.history.map((h: any) => <li key={h.version + h.created_at}>v{h.version}, {t(STATUS[h.state]?.[0] ?? h.state)}, {when(utc(h.created_at))}. {h.note}</li>)}</ul></div>
            <p className="cap mut">{x.meta_template_id ? `Meta ID ${x.meta_template_id}. ` : ""}{x.last_synced_at ? `${t("Last synced")} ${when(utc(x.last_synced_at))}` : t("Never synced")}</p>
          </div>}
        </Panel>
      </div>
      {edit && <Editor start={edit === "new" ? null : edit} onClose={() => { setEdit(null); done(); }} />}
    </>
  );
}
