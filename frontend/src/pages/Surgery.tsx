/** Surgery status for patients, and the updates waiting to be sent. Staff keep it current; the AI assistant reads it only after the patient gives the EHR number and date of birth.
 *  Surgery is never booked here: this is information for the patient. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardList, Copy, MessageCircle, Plus, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ContactPicker } from "../components/records";
import { Badge, Button, Dialog, Field, FormDrawer, Input, Note, PageHead, Panel, Select, Status, Table, Tabs, Textarea, Toggle, failed, toast } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, utc, when } from "../lib/format";

const STAGES = ["enquiry", "assessment", "scheduled", "admitted", "done", "followup", "cancelled"];
const STAGE_LABEL: Record<string, string> = { enquiry: "Request registered", assessment: "Pre-operative assessment", scheduled: "Scheduled", admitted: "Admitted", done: "Surgery done", followup: "Follow-up", cancelled: "Cancelled" };

function ImportCases({ onClose }: { onClose: () => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const [file, setFile] = useState<File | null>(null); const ref = useRef<HTMLInputElement>(null);
  const send = useMutation({ mutationFn: (commit: boolean) => { const f = new FormData(); f.append("file", file!); f.append("commit", String(commit)); return api("/surgery/import", { method: "POST", form: f }); },
    onSuccess: (r) => { if (!r.dry_run) { toast("Cases imported"); qc.invalidateQueries({ queryKey: ["surgery"] }); qc.invalidateQueries({ queryKey: ["updates"] }); } }, onError: failed });
  const r: any = send.data;
  return (
    <Dialog title="Import surgery cases" onClose={onClose}>
      <div className="db stack g12">
        <p className="small sec">{t("Use a CSV or Excel (.xlsx) file. The first row names the columns: EHR number, Name, Date of birth and Procedure are needed. Phone, Status, Date and Note are optional. A second upload updates the same cases instead of adding them twice.")}</p>
        <input ref={ref} type="file" accept=".csv,.txt,.xlsx" aria-label={t("Choose a file")} onChange={(e) => { setFile(e.target.files?.[0] ?? null); send.reset(); }} />
        {file && !r && <Button kind="primary" icon={Upload} busy={send.isPending} onClick={() => send.mutate(false)}>{t("Check the file")}</Button>}
        {r && <div className="stack g8"><p className="b" role="status">{t(r.dry_run ? "Preview. Nothing has been saved yet." : "Done.")}</p>
          <div className="row wrap"><Badge tone="ok">{t("New")}: {r.created}</Badge><Badge>{t("Updated")}: {r.updated}</Badge><Badge tone={r.skipped ? "warn" : undefined}>{t("Skipped")}: {r.skipped}</Badge></div>
          {!!r.errors?.length && <ul className="small" style={{ margin: 0, paddingLeft: 18, maxHeight: 140, overflow: "auto" }}>{r.errors.map((e: any, i: number) => <li key={i}>{t("Row")} {e.row}: {t(e.reason)}</li>)}</ul>}
          {r.dry_run && <Button kind="primary" busy={send.isPending} disabled={!r.created && !r.updated} onClick={() => send.mutate(true)}>{t("Save {n} cases", { n: r.created + r.updated })}</Button>}</div>}
      </div>
    </Dialog>
  );
}

function AutoSend() {
  const { t, can } = useApp(); const qc = useQueryClient(); const q = useQuery<any>({ queryKey: ["updates", "auto"], queryFn: () => api("/updates/auto") }); const c = q.data;
  const save = useMutation({ mutationFn: (b: any) => api("/updates/auto", { method: "PUT", body: b }), onSuccess: () => toast("Saved"), onError: failed, onSettled: () => qc.invalidateQueries({ queryKey: ["updates", "auto"] }) });
  if (!c) return null; const hours = Array.from({ length: 24 }, (_, i): [string, string] => [String(i), `${String(i).padStart(2, "0")}:00`]); const mg = can("settings.manage");
  return (
    <Panel title="Automatic sending" sub="Off by default. Only patients who agreed to messages, only within these hours (Cameroon time), each update once.">
      <div className="row wrap"><Toggle label="Send updates automatically" checked={c.enabled} disabled={!mg || save.isPending} onChange={(e) => save.mutate({ ...c, enabled: e.target.checked })} />
        <Select fit label="From" value={String(c.start_hour)} disabled={!mg} opts={hours} onChange={(e) => save.mutate({ ...c, start_hour: Number(e.target.value) })} />
        <Select fit label="Until" value={String(c.end_hour)} disabled={!mg} opts={[...hours.slice(1), ["24", "24:00"]]} onChange={(e) => save.mutate({ ...c, end_hour: Number(e.target.value) })} /></div>
      <p className="small sec">{t("A surgery message only says that there is an update. The patient replies STATUS and passes the EHR number and date of birth check to see it. Outside the 24-hour chat window an approved template is used: approve surgery_update_notice and optical_ready_notice in WhatsApp templates. Anything that cannot be sent stays in the list below.")}</p>
    </Panel>
  );
}

function Updates() {
  const { t, can } = useApp(); const qc = useQueryClient(); const go = useNavigate();
  const q = useQuery<any>({ queryKey: ["updates"], queryFn: () => api("/updates?status=pending&limit=100") }); const items: any[] = q.data?.items ?? [];
  const open = useMutation({ mutationFn: (id: string) => api(`/updates/${id}/open`, { method: "POST" }), onSuccess: (r) => go(`/inbox?id=${r.conversation_id}`), onError: failed });
  const decide = useMutation({ mutationFn: (x: { id: string; status: string }) => api(`/updates/${x.id}/decide`, { body: { status: x.status } }), onSuccess: () => toast("Update recorded"), onError: failed, onSettled: () => qc.invalidateQueries({ queryKey: ["updates"] }) });
  const text = (n: any) => (n.language === "en" ? n.text_en : n.text_fr);
  return (
    <>
      <AutoSend />
      <Note>{t("A change of stage or date, or glasses becoming ready, appears here. Open the patient's chat and send the approved message (or this text within 24 hours of their last message), then press Sent. Nothing is sent from this list.")}</Note>
      <Panel title="Updates to send" flush q={q} empty={!!q.data && !items.length && { icon: ClipboardList, title: "Nothing waiting", text: "When a surgery stage, a date or a glasses order changes, the update to tell the patient appears here." }}>
        <Table caption="Updates to send" rows={items} rowKey={(n) => n.id} cols={[
          { h: "Patient", c: "main", s: (n) => n.patient_name, v: (n) => <div>{n.patient_name}<div className="cap mut" style={{ fontWeight: 400 }}>{n.contact_phone} · {t(n.kind === "surgery" ? "Surgery" : "Glasses")}</div></div> },
          { h: "Message", s: (n) => text(n), v: (n) => <span className="small">{text(n)}</span> },
          { h: "Consent", s: (n) => n.consent, v: (n) => <Badge tone={n.consent === "opted_in" ? "ok" : "warn"}>{t(n.consent === "opted_in" ? "Agreed" : "Not agreed")}</Badge> },
          { h: "", c: "ac", v: (n) => can("conversations.reply") && <div className="acts"><Button sm icon={Copy} onClick={() => navigator.clipboard?.writeText(text(n)).then(() => toast("Text copied"))}>{t("Copy text")}</Button><Button sm icon={MessageCircle} disabled={open.isPending} onClick={() => open.mutate(n.id)}>{t("Open chat")}</Button><Button sm onClick={() => decide.mutate({ id: n.id, status: "sent" })}>{t("Sent")}</Button><Button sm kind="quiet" onClick={() => decide.mutate({ id: n.id, status: "dismissed" })}>{t("Dismiss")}</Button></div> }]} />
      </Panel>
    </>
  );
}

export function Surgery() {
  const { t, can } = useApp(); const qc = useQueryClient(); const man = can("appointments.manage");
  const [tab, setTab] = useState("cases"); const [status, setStatus] = useState(""); const [form, setForm] = useState<any>(null); const [imp, setImp] = useState(false);
  const q = useQuery<any>({ queryKey: ["surgery", status], enabled: tab === "cases", queryFn: () => api(`/surgery/cases?limit=200${status ? `&status=${status}` : ""}`) }); const rows: any[] = q.data?.items ?? [];
  const pending = useQuery<any>({ queryKey: ["updates"], queryFn: () => api("/updates?status=pending&limit=100") }); const waiting = pending.data?.items?.length ?? 0;
  const save = useMutation({ mutationFn: (v: any) => { const body = { ehr_number: v.ehr.trim(), date_of_birth: v.dob, patient_name: v.name.trim(), contact_id: v.contact || null, procedure: v.proc.trim(), status: v.status, scheduled_at: v.when || null, patient_note: v.note.trim(), staff_note: v.staff.trim() };
      return form?.id ? api(`/surgery/cases/${form.id}`, { method: "PUT", body }) : api("/surgery/cases", { body }); },
    onSuccess: (r) => { toast(r.notice_created ? "Saved. An update for the patient is waiting in Updates to send." : "Saved"); setForm(null); }, onError: failed, onSettled: () => { qc.invalidateQueries({ queryKey: ["surgery"] }); qc.invalidateQueries({ queryKey: ["updates"] }); } });
  const f = form ?? {};
  return (
    <>
      <PageHead left={<Tabs label="Surgery status" value={tab} onChange={setTab} items={[["cases", "Cases"], ["updates", "Updates to send", waiting || undefined]]} />}>
        {man && tab === "cases" && <><Button icon={Upload} onClick={() => setImp(true)}>Import from Excel</Button><Button kind="primary" icon={Plus} onClick={() => { save.reset(); setForm({}); }}>New case</Button></>}</PageHead>
      {tab === "updates" ? <Updates /> : <>
        <Note>{t("Surgery is not booked here. This list lets the AI assistant and staff tell patients where their surgery stands. The assistant gives it only after the patient sends the EHR number and date of birth that match the registration. Costs and clinical details are never given by the assistant.")}</Note>
        <Panel title="Surgery cases" flush q={q} acts={<Select fit label="Stage" value={status} opts={[["", t("All stages")], ...STAGES.map((s): [string, string] => [s, t(STAGE_LABEL[s])])]} onChange={(e) => setStatus(e.target.value)} />}
          empty={!!q.data && !rows.length && { icon: ClipboardList, title: "No surgery cases yet", text: "Add a case, or import the list from Excel." }}>
          <Table caption="Surgery cases" rows={rows} rowKey={(c) => c.id} cols={[
            { h: "Patient", c: "main", s: (c) => c.patient_name, v: (c) => <div>{c.patient_name}<div className="cap mut mono" style={{ fontWeight: 400 }}>{c.ehr_number}</div></div> },
            { h: "Procedure", s: (c) => c.procedure, v: (c) => c.procedure },
            { h: "Date", s: (c) => c.scheduled_at ?? "", v: (c) => (c.scheduled_at ? when(utc(c.scheduled_at)) : "–") },
            { h: "Stage", c: "st", s: (c) => c.status, v: (c) => <Status value={c.status} /> },
            { h: "", c: "ac", v: (c) => man && <Button sm onClick={() => { save.reset(); setForm(c); }}>{t("Edit")}</Button> }]} />
        </Panel></>}
      {imp && <ImportCases onClose={() => setImp(false)} />}
      {form && <FormDrawer title={form.id ? "Edit surgery case" : "New surgery case"} busy={save.isPending} error={save.error} onClose={() => setForm(null)} onSubmit={(v) => save.mutate(v)}><div className="form">
        <Field label="EHR number" hint="As registered. The patient will be asked for it."><Input name="ehr" required defaultValue={f.ehr_number ?? ""} /></Field>
        <Field label="Date of birth" hint="As registered. The second check."><Input name="dob" type="date" required defaultValue={f.date_of_birth ?? ""} /></Field>
        <Field label="Patient name" wide><Input name="name" required minLength={2} defaultValue={f.patient_name ?? ""} /></Field>
        <Field label="Patient to inform" wide hint="Needed to tell the patient about changes. Search the patients."><ContactPicker name="contact" /></Field>
        <Field label="Procedure" wide><Input name="proc" required minLength={2} defaultValue={f.procedure ?? ""} placeholder="Cataract surgery" /></Field>
        <Field label="Stage"><Select name="status" defaultValue={f.status ?? "enquiry"} opts={STAGES.map((s): [string, string] => [s, t(STAGE_LABEL[s])])} /></Field>
        <Field label="Surgery date and time (if set)"><Input name="when" type="datetime-local" defaultValue={(f.scheduled_at ?? "").slice(0, 16)} /></Field>
        <Field label="Message for the patient" wide hint="Shown to the patient: what to bring, fasting, where to go. No costs, no clinical details."><Textarea name="note" maxLength={800} defaultValue={f.patient_note ?? ""} /></Field>
        <Field label="Staff note (never shown to the patient)" wide><Textarea name="staff" maxLength={2000} defaultValue={f.staff_note ?? ""} /></Field>
      </div></FormDrawer>}
    </>
  );
}
