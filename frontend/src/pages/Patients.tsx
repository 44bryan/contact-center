/** Patient records: create and edit, tags, duplicates and controlled merging, consent history, follow-ups. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { Button, Dialog, Field, FormDrawer, Input, KV, Note, Select, State, Textarea, toast, Values } from "../components/ui";
import { ExtraPoints } from "../components/contactTools";
import { TaskDrawer, TaskList } from "./Tasks";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { when, utc } from "../lib/format";

const CONSENT: [string, string][] = [["unknown", "Not recorded"], ["opted_in", "Agreed to messages"], ["opted_out", "Asked not to be messaged"]];
const CHANNEL: [string, string][] = [["", "No preference"], ["whatsapp", "WhatsApp"], ["sms", "SMS"], ["email", "Email"], ["voice", "Telephone call"]];
const LANGS: [string, string][] = [["", "Not known"], ["en", "English"], ["fr", "French"]];

export function PatientForm({ c, onClose, onSaved }: { c?: any; onClose: () => void; onSaved?: (r: any) => void }) {
  const qc = useQueryClient();
  const save = useMutation({
    mutationFn: (v: Values) => {
      const body: Values = { display_name: v.name.trim(), phone: v.phone.trim() || null, email: v.email.trim() || null, preferred_language: v.lang || null, preferred_channel: v.channel, patient_ref: v.ref.trim() || null, tags: v.tags.split(",").map((x: string) => x.trim()).filter(Boolean), notes: v.notes };
      if (c) { body.consent_status = v.consent; body.email_consent = v.econsent; body.consent_note = v.cnote ?? ""; }
      return c ? api(`/contacts/${c.id}`, { method: "PATCH", body }) : api("/contacts", { body });
    },
    onSuccess: (r) => { toast(c ? "Patient record saved" : "Patient added"); for (const k of ["contacts", "contact", "contact-profile"]) qc.invalidateQueries({ queryKey: [k] }); onSaved?.(r); onClose(); },
  });
  const [consent, setConsent] = useState(c?.consent_status ?? "unknown");
  return (
    <FormDrawer title={c ? "Edit patient" : "Add a patient"} submit={c ? "Save" : "Add patient"} busy={save.isPending} error={save.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}>
      <Note>Administrative details only. Do not write medical information here.</Note>
      <Field label="Full name"><Input name="name" required minLength={2} maxLength={160} defaultValue={c?.display_name ?? ""} autoFocus /></Field>
      <div className="grid c2"><Field label="Phone" hint="With the country code, for example +237…"><Input name="phone" type="tel" pattern="\+?\d{8,15}" defaultValue={c?.phone ?? ""} /></Field><Field label="Email"><Input name="email" type="email" maxLength={200} defaultValue={c?.email ?? ""} /></Field></div>
      <div className="grid c2"><Field label="Language"><Select name="lang" opts={LANGS} defaultValue={c?.preferred_language ?? ""} /></Field><Field label="Prefers to be contacted by"><Select name="channel" opts={CHANNEL} defaultValue={c?.preferred_channel ?? ""} /></Field></div>
      {c && <ExtraPoints c={c} />}
      <Field label="Patient number" hint="The hospital's own reference, if known."><Input name="ref" maxLength={60} defaultValue={c?.patient_ref ?? ""} /></Field>
      <Field label="Tags" hint="Separated by commas. Example: insurance, glaucoma clinic"><Input name="tags" defaultValue={(c?.tags ?? []).join(", ")} /></Field>
      {c && <>
        <div className="grid c2"><Field label="Messages (phone)"><Select name="consent" opts={CONSENT} defaultValue={c.consent_status} onChange={(e) => setConsent(e.target.value)} /></Field><Field label="Messages (email)"><Select name="econsent" opts={CONSENT} defaultValue={c.email_consent ?? "unknown"} /></Field></div>
        {consent !== c.consent_status && <Field label="Where did the patient say so?" hint="Kept with the change. Example: at the front desk, on the phone."><Input name="cnote" maxLength={300} required /></Field>}
      </>}
      <Field label="Notes"><Textarea name="notes" rows={3} maxLength={4000} defaultValue={c?.notes ?? ""} /></Field>
    </FormDrawer>
  );
}

function MergeDialog({ a, b, onClose }: { a: any; b: any; onClose: () => void }) {
  const qc = useQueryClient(); const [keep, setKeep] = useState(a.id);
  const merge = useMutation({
    mutationFn: (v: Values) => api("/contacts/merge", { body: { keep_id: keep, merge_id: keep === a.id ? b.id : a.id, acting_password: v.pw, confirm: !!v.sure } }),
    onSuccess: () => { toast("The two records are now one"); for (const k of ["contacts", "contact", "contact-profile", "duplicates"]) qc.invalidateQueries({ queryKey: [k] }); onClose(); },
  });
  return (
    <FormDrawer title="Merge these two records?" submit="Merge" busy={merge.isPending} error={merge.error} onClose={onClose} onSubmit={(v) => merge.mutate(v)}>
      <Note tone="warn">All conversations, appointments, tickets and follow-ups move to the record you keep. Nothing is deleted, and the step is written to the audit log. If either patient asked not to be messaged, that choice is kept.</Note>
      <fieldset className="stack g8"><legend className="b">Keep which record?</legend>{[a, b].map((x) => <label key={x.id} className="row"><input type="radio" name="keep" checked={keep === x.id} onChange={() => setKeep(x.id)} /><span><b className="b">{x.display_name || "–"}</b><span className="small sec" style={{ display: "block" }}>{[x.phone, x.email].filter(Boolean).join(" · ")}</span></span></label>)}</fieldset>
      <label className="row"><input type="checkbox" name="sure" required /> <span>These are the same person.</span></label>
      <Field label="Your password" hint="Enter your own password to confirm."><Input name="pw" type="password" required autoComplete="current-password" /></Field>
    </FormDrawer>
  );
}

export function Duplicates({ onClose }: { onClose: () => void }) {
  const q = useQuery<any>({ queryKey: ["duplicates"], queryFn: () => api("/contacts/duplicates") });
  const [pair, setPair] = useState<[any, any] | null>(null); const groups: any[] = q.data?.groups ?? [];
  return (
    <Dialog drawer title="Possible duplicates" onClose={onClose}><div className="db stack g16">
      <Note>These records look alike. Only you decide whether they are the same person; nothing is merged on its own.</Note>
      {q.isLoading ? <p className="sec">Loading…</p> : !groups.length ? <State icon={Copy} title="No duplicates found" text="No two records share a phone number, email address, patient number or name." /> : groups.map((g, i) => (
        <section key={i} className="sect"><h3 className="small">{g.reason}</h3><ul className="stack g8">{g.contacts.map((x: any) => <li key={x.id} className="small"><b className="b">{x.display_name || "–"}</b> · {[x.phone, x.email].filter(Boolean).join(" · ")}</li>)}</ul>
          {g.contacts.length === 2 ? <Button sm icon={Copy} onClick={() => setPair([g.contacts[0], g.contacts[1]])}>Review and merge</Button> : <p className="small sec">More than two records: merge them two at a time.</p>}</section>))}
      {pair && <MergeDialog a={pair[0]} b={pair[1]} onClose={() => setPair(null)} />}
    </div></Dialog>
  );
}

/** Details, consent history and follow-ups shown under a patient's record. */
export function ProfileExtras({ id }: { id: string }) {
  const { t, can } = useApp(); const [edit, setEdit] = useState(false); const [task, setTask] = useState(false);
  const q = useQuery<any>({ queryKey: ["contact-profile", id], queryFn: () => api(`/contacts/${id}/profile`) });
  const c = q.data; if (!c) return null;
  const label = (v: string) => CONSENT.find((x) => x[0] === v)?.[1] ?? v;
  return (
    <>
      <div className="row wrap">{can("contacts.manage") && <Button sm icon={Pencil} onClick={() => setEdit(true)}>Edit patient</Button>}{can("tasks.manage") && <Button sm icon={Plus} onClick={() => setTask(true)}>Add a follow-up</Button>}</div>
      <KV rows={[["Email", c.email || "–"], ["Prefers", t(CHANNEL.find((x) => x[0] === c.preferred_channel)?.[1] ?? "No preference")], ["Patient number", c.patient_ref || "–"], ["Phone messages", t(label(c.consent_status))], ["Email messages", t(label(c.email_consent))]]} />
      {!!c.tags.length && <div className="row wrap g4">{c.tags.map((x: string) => <span key={x} className="chip">{x}</span>)}</div>}
      {c.notes && <p className="small sec" style={{ whiteSpace: "pre-wrap" }}>{c.notes}</p>}
      {c.merged_records > 0 && <Note>{t("{n} duplicate record(s) were merged into this one.", { n: c.merged_records })}{c.also_known_as.length ? ` ${t("Also used")}: ${c.also_known_as.join(", ")}` : ""}</Note>}
      <section className="sect"><h3>{t("Follow-ups")}</h3>{c.tasks.length ? <TaskList filter={{ contact_id: id }} compact /> : <p className="small sec">{t("No follow-ups for this patient.")}</p>}</section>
      {!!c.consent_history.length && <section className="sect"><h3>{t("Consent history")}</h3><ul className="stack g4">{c.consent_history.map((h: any, i: number) => { const ch = h.changes.consent_status ?? h.changes.email_consent; return <li key={i} className="small"><span className="mut num">{when(utc(h.at))}</span> {h.by}: {t(label(ch.from))} → {t(label(ch.to))} <span className="mut">({ch.source})</span></li>; })}</ul></section>}
      {edit && <PatientForm c={c} onClose={() => setEdit(false)} />}
      {task && <TaskDrawer link={{ contact_id: id }} onClose={() => setTask(false)} />}
    </>
  );
}
