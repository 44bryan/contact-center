/** Data governance: retention policies, clean-ups with two people, holds, and patients' requests about their data. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileLock2, Plus, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { ContactPicker } from "../components/records";
import { ask, Badge, Button, Dialog, ErrorNote, failed, Field, FormDrawer, Input, Kpis, Note, PageHead, Panel, Select, Table, Tabs, Textarea, toast, Values } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, num, utc, when, words } from "../lib/format";

const TONE: Record<string, "" | "ok" | "warn" | "bad"> = { approved: "ok", executed: "ok", completed: "ok", draft: "", previewed: "warn", received: "warn", verified: "warn", blocked: "bad", rejected: "bad", cancelled: "", retired: "" };
const CATS: [string, string][] = [["conversation_text", "Conversation text"], ["media_files", "Attachments and voice notes"], ["call_records", "Call records"], ["inactive_contacts", "Inactive patient contacts"], ["test_mail", "Newsletter test mailbox"]];

function Policies({ ov }: { ov: any }) {
  const { t } = useApp(); const qc = useQueryClient(); const [form, setForm] = useState(false), [look, setLook] = useState<any>(null);
  const q = useQuery<any>({ queryKey: ["governance", "policies"], queryFn: () => api("/governance/policies") }); const list: any[] = q.data?.items ?? [];
  const done = () => qc.invalidateQueries({ queryKey: ["governance"] });
  const add = useMutation({ mutationFn: (v: Values) => api("/governance/policies", { body: { category: v.category, name: v.name.trim(), retention_days: Number(v.days), basis: v.basis.trim() } }), onSuccess: () => { toast("Policy saved as a draft"); setForm(false); done(); } });
  const act = useMutation({ mutationFn: (x: { id: string; to: string }) => api(`/governance/policies/${x.id}/${x.to}`, { method: "POST" }), onSuccess: () => { toast("Done"); done(); }, onError: failed });
  const run = useMutation({ mutationFn: (id: string) => api("/governance/runs", { body: { policy_id: id } }), onSuccess: () => { toast("Clean-up prepared. Another person must approve it."); done(); }, onError: failed });
  const peek = async (p: any) => setLook({ p, v: await api(`/governance/policies/${p.id}/preview`) });
  return <div className="stack g16">
    <Note tone="warn">{t(ov?.notice ?? "")}</Note>
    <Panel title="Retention policies" sub="Each needs the rule it comes from, and approval by a second person" acts={<Button sm kind="primary" icon={Plus} onClick={() => { add.reset(); setForm(true); }}>New policy</Button>} q={q} flush empty={!!q.data && !list.length && { icon: FileLock2, title: "No policies yet", text: "Nothing is removed until a policy is written, approved and run." }}>
      <Table caption="Retention policies" rows={list} rowKey={(x) => x.id} cols={[
        { h: "Policy", c: "main", s: (x) => x.name, v: (x) => <div><b className="b">{x.name}</b><div className="cap mut" style={{ fontWeight: 400 }}>{t(x.category_label)}</div></div> },
        { h: "Keep for", c: "n", s: (x) => x.retention_days, v: (x) => `${num(x.retention_days)} ${t("days")}` }, { h: "Then", s: (x) => x.action, v: (x) => t(x.action === "delete" ? "Delete" : "Anonymise") },
        { h: "Status", s: (x) => x.status, v: (x) => <Badge tone={TONE[x.status]}>{t(words(x.status))}</Badge> },
        { h: "", s: () => "", v: (x) => <span className="row wrap"><Button sm onClick={() => peek(x)}>See what it would affect</Button>
          {x.status === "draft" && <Button sm kind="primary" onClick={() => act.mutate({ id: x.id, to: "approve" })}>Approve</Button>}
          {x.status === "approved" && <Button sm kind="primary" onClick={() => run.mutate(x.id)}>Prepare a clean-up</Button>}
          {x.status !== "retired" && <Button sm kind="quiet" onClick={async () => { if (await ask({ title: "Retire this policy?", text: "It can no longer be run.", yes: "Retire", danger: true })) act.mutate({ id: x.id, to: "retire" }); }}>Retire</Button>}</span> }]} />
    </Panel>
    {look && <Dialog title={look.p.name} onClose={() => setLook(null)}><div className="db stack g16"><p>{t(look.v.what)}</p><p><b className="b">{num(look.v.count)}</b> {t("records are old enough right now.")}{look.v.capped ? ` ${t("Only the first batch is counted.")}` : ""}</p>
      <ul className="small sec">{look.v.never.map((x: string) => <li key={x}>{t(x)}</li>)}</ul><p className="small mut">{t("Records under a hold, and people with an open complaint, follow-up or appointment, are left out.")}</p></div></Dialog>}
    {form && <FormDrawer title="New retention policy" submit="Save as a draft" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => add.mutate(v)}>
      <Field label="What it covers"><Select name="category" opts={CATS} /></Field><Field label="Name"><Input name="name" required minLength={3} maxLength={160} /></Field>
      <Field label="Keep for (days)" hint="At least 30. The hospital decides this period."><Input name="days" type="number" required min={30} max={3650} /></Field>
      <Field label="The rule it comes from" hint="The hospital policy or legal obligation. It is kept with the approval."><Textarea name="basis" required minLength={15} maxLength={2000} rows={4} /></Field></FormDrawer>}
  </div>;
}

function Runs() {
  const { t } = useApp(); const qc = useQueryClient();
  const q = useQuery<any>({ queryKey: ["governance", "runs"], queryFn: () => api("/governance/runs") }); const list: any[] = q.data?.items ?? [];
  const go = useMutation({ mutationFn: (x: { id: string; to: string }) => api(`/governance/runs/${x.id}/${x.to}`, { method: "POST" }), onSuccess: () => { toast("Done"); qc.invalidateQueries({ queryKey: ["governance"] }); }, onError: failed });
  return <Panel title="Clean-ups" sub="Prepared by one person, approved by another, then carried out once" q={q} flush empty={!!q.data && !list.length && { icon: ShieldCheck, title: "No clean-ups yet", text: "Prepare one from an approved policy." }}>
    <Table caption="Clean-ups" rows={list} rowKey={(x) => x.id} cols={[
      { h: "Policy", c: "main", s: (x) => x.policy, v: (x) => <div><b className="b">{x.policy || "–"}</b><div className="cap mut" style={{ fontWeight: 400 }}>{when(utc(x.created_at))} · {x.created_by}</div></div> },
      { h: "Records", c: "n", s: (x) => x.preview?.count ?? 0, v: (x) => num(x.status === "executed" ? x.result?.records ?? 0 : x.preview?.count ?? 0) },
      { h: "Status", s: (x) => x.status, v: (x) => <Badge tone={TONE[x.status]}>{t(words(x.status))}</Badge> }, { h: "Approved by", s: (x) => x.approved_by, v: (x) => x.approved_by || "–" },
      { h: "", s: () => "", v: (x) => <span className="row wrap">{x.status === "previewed" && <Button sm kind="primary" onClick={() => go.mutate({ id: x.id, to: "approve" })}>Approve</Button>}
        {x.status === "approved" && <Button sm kind="primary" onClick={async () => { if (await ask({ title: "Carry out this clean-up?", text: "The words or files are removed for good. It cannot be undone.", yes: "Carry it out", danger: true })) go.mutate({ id: x.id, to: "execute" }); }}>Carry out</Button>}
        {["previewed", "approved"].includes(x.status) && <Button sm kind="quiet" onClick={() => go.mutate({ id: x.id, to: "cancel" })}>Cancel</Button>}</span> }]} /></Panel>;
}

function Holds() {
  const { t } = useApp(); const qc = useQueryClient(); const [form, setForm] = useState(false), [contact, setContact] = useState("");
  const q = useQuery<any>({ queryKey: ["governance", "holds"], queryFn: () => api("/governance/holds") }); const list: any[] = q.data?.items ?? [];
  const done = () => qc.invalidateQueries({ queryKey: ["governance"] });
  const add = useMutation({ mutationFn: (v: Values) => api("/governance/holds", { body: { scope: "contact", subject_id: contact, reason: v.reason.trim() } }), onSuccess: () => { toast("Hold placed"); setForm(false); setContact(""); done(); } });
  const rel = useMutation({ mutationFn: (id: string) => api(`/governance/holds/${id}/release`, { method: "POST" }), onSuccess: () => { toast("Hold released"); done(); }, onError: failed });
  return <>
    <Panel title="Retention holds" sub="While a hold is active nothing about that person is removed" acts={<Button sm kind="primary" icon={Plus} onClick={() => { add.reset(); setForm(true); }}>Place a hold</Button>} q={q} flush empty={!!q.data && !list.length && { icon: ShieldCheck, title: "No holds", text: "Place one when records must be kept, for example during a dispute." }}>
      <Table caption="Holds" rows={list} rowKey={(x) => x.id} cols={[{ h: "Subject", c: "main", s: (x) => x.subject, v: (x) => x.subject || t(x.scope) }, { h: "Reason", s: (x) => x.reason, v: (x) => x.reason }, { h: "Placed by", s: (x) => x.placed_by, v: (x) => x.placed_by },
        { h: "Status", s: (x) => x.active, v: (x) => <Badge tone={x.active ? "warn" : ""}>{t(x.active ? "Active" : "Released")}</Badge> }, { h: "", s: () => "", v: (x) => x.active ? <Button sm onClick={() => rel.mutate(x.id)}>Release</Button> : "" }]} />
    </Panel>
    {form && <FormDrawer title="Place a hold" submit="Place the hold" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => { if (!contact) { toast("Choose a patient", true); return; } add.mutate(v); }}>
      <Field label="Patient"><ContactPicker name="patient" required onPick={(c) => setContact(c?.id ?? "")} /></Field><Field label="Why" hint="At least 5 characters."><Textarea name="reason" required minLength={5} maxLength={300} rows={3} /></Field></FormDrawer>}
  </>;
}

function Requests() {
  const { t } = useApp(); const qc = useQueryClient(); const [form, setForm] = useState(false), [contact, setContact] = useState(""), [kind, setKind] = useState("access"), [exp, setExp] = useState<any>(null);
  const q = useQuery<any>({ queryKey: ["governance", "requests"], queryFn: () => api("/governance/requests") }); const list: any[] = q.data?.items ?? [];
  const done = () => qc.invalidateQueries({ queryKey: ["governance"] });
  const add = useMutation({ mutationFn: (v: Values) => api("/governance/requests", { body: { kind, contact_id: contact, requester_note: v.note.trim(), correction: kind === "correction" ? { [v.field]: v.value.trim() } : {} } }), onSuccess: () => { toast("Request recorded"); setForm(false); done(); } });
  const go = useMutation({ mutationFn: (x: { id: string; to: string; body?: any }) => api(`/governance/requests/${x.id}/${x.to}`, { body: x.body ?? {} }), onSuccess: (r: any) => { if (r.export) setExp(r); else toast(r.status === "blocked" ? "Blocked: see the reasons" : "Done"); done(); }, onError: failed });
  const step = (x: any) => x.status === "received" ? <Button sm kind="primary" onClick={() => { const m = window.prompt(t("How was the person's identity checked?")); if (m && m.trim().length >= 3) go.mutate({ id: x.id, to: "verify", body: { method: m.trim() } }); }}>Check identity</Button>
    : x.status === "verified" ? <><Button sm kind="primary" onClick={() => go.mutate({ id: x.id, to: "decide", body: { approve: true } })}>Approve</Button><Button sm onClick={() => { const n = window.prompt(t("Why is it refused?")); if (n && n.trim().length >= 5) go.mutate({ id: x.id, to: "decide", body: { approve: false, note: n.trim() } }); }}>Refuse</Button></>
    : ["approved", "blocked"].includes(x.status) ? <Button sm kind="primary" onClick={async () => { if (x.kind !== "deletion" || await ask({ title: "Remove this person's details?", text: "Their name, number, email and the words they wrote are removed for good. Dates and counts stay.", yes: "Remove", danger: true })) go.mutate({ id: x.id, to: "complete" }); }}>{x.kind === "access" ? "Prepare the copy" : x.kind === "correction" ? "Apply the correction" : "Carry out"}</Button> : null;
  return <>
    <Panel title="Patients' requests about their data" sub="See, correct or remove. Medical records are held elsewhere" acts={<Button sm kind="primary" icon={Plus} onClick={() => { add.reset(); setForm(true); }}>Record a request</Button>} q={q} flush empty={!!q.data && !list.length && { icon: FileLock2, title: "No requests", text: "Record a request when a patient asks." }}>
      <Table caption="Requests" rows={list} rowKey={(x) => x.id} cols={[
        { h: "Reference", c: "main", s: (x) => x.ref, v: (x) => <div><b className="b">{x.ref}</b><div className="cap mut" style={{ fontWeight: 400 }}>{t(words(x.kind))} · {x.patient}</div></div> },
        { h: "Due", s: (x) => x.due_at, v: (x) => <span>{x.due_at ? date(utc(x.due_at)) : "–"}{x.overdue && <> <Badge tone="bad">{t("Overdue")}</Badge></>}</span> },
        { h: "Status", s: (x) => x.status, v: (x) => <span><Badge tone={TONE[x.status]}>{t(words(x.status))}</Badge>{x.status === "blocked" && <span className="small sec" style={{ display: "block" }}>{(x.result?.reasons ?? []).join(" ")}</span>}</span> },
        { h: "", s: () => "", v: (x) => <span className="row wrap">{step(x)}</span> }]} />
    </Panel>
    {form && <FormDrawer title="Record a request" submit="Record" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => { if (!contact) { toast("Choose a patient", true); return; } add.mutate(v); }}>
      <Field label="Patient"><ContactPicker name="patient" required onPick={(c) => setContact(c?.id ?? "")} /></Field>
      <Field label="Kind"><Select value={kind} opts={[["access", "A copy of their data"], ["correction", "Correct a detail"], ["deletion", "Remove their details"]]} onChange={(e) => setKind(e.target.value)} /></Field>
      {kind === "correction" && <><Field label="Detail"><Select name="field" opts={[["display_name", "Name"], ["email", "Email"], ["phone", "Phone number"], ["preferred_language", "Language"]]} /></Field><Field label="New value"><Input name="value" required maxLength={200} /></Field></>}
      <Field label="What they asked"><Textarea name="note" rows={3} maxLength={2000} /></Field></FormDrawer>}
    {exp && <Dialog title={`${exp.ref}: ${t("copy of their data")}`} onClose={() => setExp(null)}><div className="db stack g16"><Note tone="warn">{t("This copy is shown once and is not kept. Give it to the patient only after the identity check, in person or by a secure way.")}</Note>
      <pre className="mono small" style={{ maxHeight: 360, overflow: "auto", whiteSpace: "pre-wrap" }} tabIndex={0}>{JSON.stringify(exp.export, null, 2)}</pre>
      <Button onClick={() => { const b = new Blob([JSON.stringify(exp.export, null, 2)], { type: "application/json" }); const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = `${exp.ref}.json`; a.click(); }}>Download</Button></div></Dialog>}
  </>;
}

export function Governance() {
  const { t } = useApp(); const [tab, setTab] = useState("policies");
  const ov = useQuery<any>({ queryKey: ["governance", "overview"], queryFn: () => api("/governance/overview") }); const o = ov.data;
  return (
    <>
      <PageHead><Tabs label="Data governance" value={tab} onChange={setTab} items={[["policies", "Policies"], ["runs", "Clean-ups"], ["requests", "Patient requests"], ["holds", "Holds"]]} /></PageHead>
      <Kpis q={ov} items={[{ label: "Approved policies", value: num(o?.policies.approved ?? 0) }, { label: "Requests open", value: num(o?.requests_open ?? 0), sub: o?.requests_overdue ? t("{n} overdue", { n: o.requests_overdue }) : undefined }, { label: "Active holds", value: num(o?.active_holds ?? 0) }, { label: "Draft policies", value: num(o?.policies.draft ?? 0) }]} />
      {tab === "policies" && <Policies ov={o} />}{tab === "runs" && <Runs />}{tab === "requests" && <Requests />}{tab === "holds" && <Holds />}
    </>
  );
}
