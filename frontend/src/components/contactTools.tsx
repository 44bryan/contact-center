/** Extra phone numbers and emails for one patient, and importing patients from a CSV or Excel file. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Star, Trash2, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { Badge, Button, Dialog, failed, Field, IconButton, Input, Note, Select, toast } from "./ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";

export function ExtraPoints({ c }: { c: any }) {
  const { t, can } = useApp(); const qc = useQueryClient(); const man = can("contacts.manage");
  const [kind, setKind] = useState("phone"); const [value, setValue] = useState(""); const [label, setLabel] = useState("");
  const q = useQuery<any>({ queryKey: ["contact-points", c.id], queryFn: () => api(`/contacts/${c.id}/points`) });
  const done = () => { for (const k of ["contact-points", "contacts", "contact", "contact-profile"]) qc.invalidateQueries({ queryKey: [k] }); };
  const add = useMutation({ mutationFn: () => api(`/contacts/${c.id}/points`, { body: { kind, value: value.trim(), label: label.trim() } }), onSuccess: () => { setValue(""); setLabel(""); toast("Saved"); done(); }, onError: failed });
  const del = useMutation({ mutationFn: (id: string) => api(`/contacts/${c.id}/points/${id}`, { method: "DELETE" }), onSuccess: done, onError: failed });
  const main = useMutation({ mutationFn: (id: string) => api(`/contacts/${c.id}/points/${id}/primary`, { method: "POST" }), onSuccess: () => { toast("Main number changed"); done(); }, onError: failed });
  const items: any[] = q.data?.items ?? [];
  return (
    <fieldset className="stack g8" style={{ border: 0, padding: 0, margin: 0 }}>
      <legend className="b">{t("Other phone numbers and emails")}</legend>
      <p className="small sec">{t("The phone and email above are the main ones. Messages and reminders use them. A number can belong to one patient only.")}</p>
      {!items.length && <p className="small mut">{t("No other numbers or emails.")}</p>}
      <ul className="stack g4" style={{ listStyle: "none", padding: 0, margin: 0 }}>{items.map((p) => (
        <li key={p.id} className="row"><Badge>{t(p.kind === "phone" ? "Phone" : "Email")}</Badge><span className="grow mono">{p.value}{p.label && <span className="sec"> · {p.label}</span>}</span>
          {man && <><IconButton icon={Star} label={t("Make main")} onClick={() => main.mutate(p.id)} /><IconButton icon={Trash2} label={t("Remove")} onClick={() => del.mutate(p.id)} /></>}</li>))}</ul>
      {man && <div className="row wrap" style={{ alignItems: "end" }}>
        <Field label="Type"><Select value={kind} opts={[["phone", "Phone"], ["email", "Email"]]} onChange={(e) => setKind(e.target.value)} /></Field>
        <Field label={kind === "phone" ? "Number" : "Address"}><Input value={value} type={kind === "phone" ? "tel" : "email"} onChange={(e) => setValue(e.target.value)} /></Field>
        <Field label="Label (optional)"><Input value={label} maxLength={40} onChange={(e) => setLabel(e.target.value)} placeholder={t("work, spouse…")} /></Field>
        <Button sm disabled={!value.trim() || add.isPending} onClick={() => add.mutate()}>{t("Add")}</Button></div>}
    </fieldset>
  );
}

const SAMPLE = "Name,Phone,Phone 2,Email,Language,Tags,Patient number\nAwa Mbarga,+237677112233,+237699001122,awa@example.org,fr,glaucoma clinic,P-0001\n";
export function ImportDialog({ onClose }: { onClose: () => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const ref = useRef<HTMLInputElement>(null); const [file, setFile] = useState<File | null>(null);
  const send = useMutation({
    mutationFn: (commit: boolean) => { const form = new FormData(); form.append("file", file!); form.append("commit", String(commit)); return api("/contacts/import", { method: "POST", form }); },
    onSuccess: (r) => { if (!r.dry_run) { toast("Patients imported"); for (const k of ["contacts", "segments"]) qc.invalidateQueries({ queryKey: [k] }); } }, onError: failed,
  });
  const r: any = send.data;
  const sample = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([SAMPLE], { type: "text/csv" })); a.download = "patients-example.csv"; a.click(); URL.revokeObjectURL(a.href); };
  return (
    <Dialog title="Import patients" onClose={onClose}>
      <div className="stack g12">
        <p className="small sec">{t("Use a CSV or Excel (.xlsx) file. The first row names the columns: Name, Phone, Email, and optionally Phone 2, Email 2, Language, Tags, Patient number, Notes. French column names work too.")}</p>
        <ul className="small sec" style={{ margin: 0, paddingLeft: 18, listStyleType: "disc" }}>
          <li>{t("Numbers without a country code are read as Cameroon (+237).")}</li>
          <li>{t("A phone number that already exists is never saved twice. The existing patient gets the new numbers and emails.")}</li>
          <li>{t("Imported patients are marked “consent not recorded”. Nothing is sent to anyone.")}</li></ul>
        <div className="row wrap">
          <input ref={ref} type="file" accept=".csv,.txt,.xlsx" aria-label={t("Choose a file")} onChange={(e) => { setFile(e.target.files?.[0] ?? null); send.reset(); }} />
          <Button sm icon={Download} onClick={sample}>{t("Example file")}</Button></div>
        {file && !r && <Button kind="primary" icon={Upload} busy={send.isPending} onClick={() => send.mutate(false)}>{t("Check the file")}</Button>}
        {r && <div className="stack g8">
          <p className="b" role="status">{t(r.dry_run ? "Preview. Nothing has been saved yet." : "Done.")}</p>
          <div className="row wrap"><Badge tone="ok">{t("New")}: {r.created}</Badge><Badge>{t("Updated")}: {r.updated}</Badge><Badge>{t("Unchanged")}: {r.unchanged}</Badge><Badge tone={r.skipped ? "warn" : undefined}>{t("Skipped")}: {r.skipped}</Badge></div>
          {!!r.errors.length && <details open><summary className="small">{t("Rows that were skipped")}</summary><ul className="small" style={{ margin: 0, paddingLeft: 18, maxHeight: 160, overflow: "auto" }}>{r.errors.map((e: any, i: number) => <li key={i}>{t("Row {n}", { n: e.row })}: {t(e.reason)}</li>)}</ul></details>}
          {r.dry_run && <Button kind="primary" busy={send.isPending} disabled={!r.created && !r.updated} onClick={() => send.mutate(true)}>{t("Import {n} patients", { n: r.created + r.updated })}</Button>}</div>}
      </div>
    </Dialog>
  );
}
