/** Email one patient at a time, with templates and a signature. Sending only: there is no shared inbox yet. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Mail, Plus, Send } from "lucide-react";
import { useRef, useState } from "react";
import { ask, Button, failed, Field, Form, FormDrawer, Input, LinkButton, Note, PageHead, Pager, Panel, SearchBox, Select, Status, Table, Tabs, Textarea, toast, useDebounced, Values } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { newKey, utc, when } from "../lib/format";

type Tab = "write" | "sent" | "templates" | "signature";

export function EmailPage() {
  const { can } = useApp(); const [tab, setTab] = useState<Tab>("write");
  const items: [Tab, string][] = [["write", "Write"], ["sent", "Sent"], ...(can("settings.manage") ? [["templates", "Templates"] as [Tab, string]] : []), ["signature", "My signature"]];
  return (
    <>
      <Note tone="warn" icon={Mail}>Emails are recorded as simulated unless real delivery has been set up on the server. Replies from patients do not arrive here yet.</Note>
      <PageHead left={<Tabs label="Email" value={tab} onChange={setTab} items={items} />} />
      {tab === "write" ? <Compose onSent={() => setTab("sent")} /> : tab === "sent" ? <Sent /> : tab === "templates" ? <Templates /> : <Signature />}
    </>
  );
}

function Compose({ onSent }: { onSent: () => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const key = useRef(newKey());
  const [find, setFind] = useState(""); const q = useDebounced(find);
  const [to, setTo] = useState<any>(null); const [subject, setSubject] = useState(""); const [body, setBody] = useState("");
  const people = useQuery({ queryKey: ["email", "recipients", q], queryFn: () => api(`/email/recipients?q=${encodeURIComponent(q)}`), enabled: !to });
  const templates = useQuery({ queryKey: ["email", "templates"], queryFn: () => api("/email/templates") });
  const send = useMutation({
    mutationFn: () => api("/email/messages", { body: { contact_id: to.id, subject: subject.trim(), body, idempotency_key: key.current } }),
    onSuccess: (r) => { toast(r.status === "failed" ? "The email could not be sent" : r.status === "simulated" ? "Recorded as simulated. Nothing left this computer." : "Email sent", r.status === "failed"); qc.invalidateQueries({ queryKey: ["email", "messages"] }); onSent(); },
    onError: failed,
  });
  const use = async (id: string) => {
    const x = templates.data?.items.find((k: any) => k.id === id); if (!x) return;
    if ((subject || body) && !(await ask({ title: "Replace what you wrote?", text: "The template takes the place of the subject and message.", yes: "Replace" }))) return;
    const french = to?.language === "fr", fill = (s: string) => s.split("{name}").join(to?.name ?? "");
    setSubject(fill((french && x.subject_fr) || x.subject)); setBody(fill((french && x.body_fr) || x.body));
  };
  return (
    <Panel title="New email" q={templates}>
      <div className="stack g16" style={{ maxWidth: 760 }}>
        {to ? <div className="row wrap"><span className="grow"><b className="b">{to.name}</b> <span className="mut">{to.email}</span></span><Button sm onClick={() => setTo(null)}>Change</Button></div>
          : <div className="stack g8"><SearchBox label="Find a patient with an email address" value={find} onChange={setFind} />
            {!!people.data && !people.data.items.length && <p className="small sec">{t("No patient with a usable email address matches. Add the address on the patient record.")}</p>}
            <ul className="divide">{people.data?.items.slice(0, 6).map((p: any) => <li key={p.id} style={{ padding: "6px 0" }}><LinkButton onClick={() => setTo(p)}>{p.name}</LinkButton> <span className="small mut">{p.email}</span></li>)}</ul></div>}
        {!!templates.data?.items.length && <Field label="Template" hint="Choose the patient first so that the name and language are filled in."><Select raw value="" disabled={!to} opts={[["", t("Choose a template")], ...templates.data.items.map((x: any): [string, string] => [x.id, x.name])]} onChange={(e) => use(e.target.value)} /></Field>}
        <Field label="Subject"><Input value={subject} maxLength={200} onChange={(e) => setSubject(e.target.value)} /></Field>
        <Field label="Message" hint="Your signature is added when you send."><Textarea rows={10} value={body} maxLength={20000} onChange={(e) => setBody(e.target.value)} /></Field>
        <div><Button kind="primary" icon={Send} busy={send.isPending} disabled={!to || !subject.trim() || !body.trim()} onClick={() => send.mutate()}>Send email</Button></div>
      </div>
    </Panel>
  );
}

function Sent() {
  const [page, setPage] = useState(0); const [sel, setSel] = useState<string | null>(null);
  const q = useQuery({ queryKey: ["email", "messages", page], queryFn: () => api(`/email/messages?limit=50&offset=${page * 50}`), refetchOnMount: "always" });
  const rows: any[] = q.data?.items ?? [], m = rows.find((x) => x.id === sel);
  return (
    <>
      <Panel title="Sent" sub="Your messages. Supervisors and administrators see everyone's." flush q={q} empty={!!q.data && !rows.length && { icon: Mail, title: "No emails yet", text: "Emails you write appear here." }}>
        <Table<any> caption="Sent" rows={rows} rowKey={(x) => x.id} onRow={(x) => setSel(x.id)} isOn={(x) => x.id === sel} cols={[
          { h: "Patient", c: "main", s: (x) => x.contact_name, v: (x) => <LinkButton onClick={() => setSel(x.id)}>{x.contact_name}</LinkButton> },
          { h: "Subject", s: (x) => x.subject, v: (x) => x.subject }, { h: "Written by", s: (x) => x.written_by, v: (x) => x.written_by },
          { h: "When", s: (x) => x.created_at, v: (x) => when(utc(x.created_at)) }, { h: "Status", c: "st", s: (x) => x.status, v: (x) => <Status value={x.status} /> },
        ]} />
        {(page > 0 || rows.length === 50) && <Pager page={page} more={rows.length === 50} busy={q.isFetching} onPage={setPage} />}
      </Panel>
      {m && <Panel title={<>{m.subject}</>} sub={<>{m.address}</>}><p style={{ whiteSpace: "pre-wrap" }}>{m.body}</p>{m.error && <Note tone="warn">{m.error}</Note>}</Panel>}
    </>
  );
}

function Templates() {
  const qc = useQueryClient(); const [form, setForm] = useState<any>(null);
  const q = useQuery({ queryKey: ["email", "templates"], queryFn: () => api("/email/templates") }); const rows: any[] = q.data?.items ?? [];
  const done = () => qc.invalidateQueries({ queryKey: ["email", "templates"] });
  const save = useMutation({ mutationFn: (v: Values) => api(form.id ? `/email/templates/${form.id}` : "/email/templates", { method: form.id ? "PUT" : "POST", body: { name: v.name.trim(), subject: v.subject.trim(), body: v.body, subject_fr: v.subject_fr.trim(), body_fr: v.body_fr } }), onSuccess: () => { toast("Template saved"); setForm(null); }, onSettled: done });
  const remove = useMutation({ mutationFn: (id: string) => api(`/email/templates/${id}`, { method: "DELETE" }), onSuccess: () => toast("Template deleted"), onError: failed, onSettled: done });
  return (
    <>
      <Panel title="Templates" sub="Write {name} where the patient's name belongs." flush q={q} acts={<Button icon={Plus} onClick={() => { save.reset(); setForm({}); }}>New template</Button>}
        empty={!!q.data && !rows.length && { icon: Mail, title: "No templates yet", text: "Save wording that staff send often." }}>
        <Table<any> caption="Templates" rows={rows} rowKey={(x) => x.id} cols={[
          { h: "Name", c: "main", s: (x) => x.name, v: (x) => x.name }, { h: "Subject", v: (x) => x.subject },
          { h: "", c: "ac", v: (x) => <div className="acts"><Button sm onClick={() => { save.reset(); setForm(x); }}>Edit</Button><Button sm kind="quiet" disabled={remove.isPending} onClick={async () => { if (await ask({ title: "Delete this template?", text: "Emails already sent are not changed.", yes: "Delete", danger: true })) remove.mutate(x.id); }}>Delete</Button></div> },
        ]} />
      </Panel>
      {form && <FormDrawer title={form.id ? "Edit template" : "New template"} submit="Save" busy={save.isPending} error={save.error} onClose={() => setForm(null)} onSubmit={(v) => save.mutate(v)}>
        <Field label="Name"><Input name="name" required minLength={2} maxLength={120} defaultValue={form.name} /></Field>
        <Field label="Subject (English)"><Input name="subject" required maxLength={200} defaultValue={form.subject} /></Field>
        <Field label="Message (English)"><Textarea name="body" required rows={6} maxLength={20000} defaultValue={form.body} /></Field>
        <Field label="Subject (French)"><Input name="subject_fr" maxLength={200} defaultValue={form.subject_fr} /></Field>
        <Field label="Message (French)"><Textarea name="body_fr" rows={6} maxLength={20000} defaultValue={form.body_fr} /></Field>
      </FormDrawer>}
    </>
  );
}

function Signature() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["email", "signature"], queryFn: () => api("/email/signature") });
  const save = useMutation({ mutationFn: (v: Values) => api("/email/signature", { method: "PUT", body: { body: v.body } }), onSuccess: () => toast("Signature saved"), onSettled: () => qc.invalidateQueries({ queryKey: ["email", "signature"] }) });
  return (
    <Panel title="My signature" sub="Added under every email you write." q={q}>
      {q.data && <Form className="stack g16" guard error={save.error} onSubmit={(v) => save.mutate(v)}>
        <Field label="Signature"><Textarea name="body" rows={5} maxLength={1000} defaultValue={q.data.body} /></Field>
        <div><Button type="submit" kind="primary" busy={save.isPending}>Save</Button></div></Form>}
    </Panel>
  );
}
