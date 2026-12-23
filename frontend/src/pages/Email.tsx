/** Shared and personal email: folders, conversations, templates, mailboxes and figures. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Mail, PenLine, Plus } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { blank, Composer, Draft, ThreadView } from "../components/mail";
import { deptName, useDepartments } from "../components/records";
import { ask, Badge, Button, CheckBox, failed, Field, Form, FormDrawer, Input, Kpis, LinkButton, Note, PageHead, Pager, Panel, SearchBox, Select, State, Table, Tabs, Textarea, toast, useDebounced, Values } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { num, span, utc, when } from "../lib/format";
type Tab = "mail" | "templates" | "signature" | "mailboxes" | "figures";
const FOLDERS: [string, string][] = [["inbox", "Inbox"], ["mine", "Assigned to me"], ["drafts", "Drafts"], ["scheduled", "Scheduled"], ["sent", "Sent"], ["problems", "Not delivered"], ["closed", "Closed"]];

export function EmailPage() {
  const { can } = useApp(); const [tab, setTab] = useState<Tab>("mail"); const admin = can("settings.manage"), lead = can("sla.supervise", "settings.manage");
  const items: [Tab, string][] = [["mail", "Mail"], ...(admin ? [["templates", "Templates"], ["mailboxes", "Mailboxes"]] as [Tab, string][] : []), ["signature", "My signature"], ...(lead ? [["figures", "Figures"] as [Tab, string]] : [])];
  return (
    <>
      <Note tone="warn" icon={Mail}>Sending is simulated unless real delivery has been set up on the server. No mail server is connected for incoming email unless IT configured one.</Note>
      <PageHead left={<Tabs label="Email" value={tab} onChange={setTab} items={items} />} />
      {tab === "mail" ? <Mailroom /> : tab === "templates" ? <Templates /> : tab === "mailboxes" ? <Mailboxes /> : tab === "figures" ? <Figures /> : <Signature />}
    </>
  );
}

function Mailroom() {
  const { t } = useApp(); const [params, setParams] = useSearchParams(); const sel = params.get("thread");
  const [folder, setFolder] = useState("inbox"); const [box, setBox] = useState(""); const [find, setFind] = useState(""); const q = useDebounced(find); const [page, setPage] = useState(0);
  const [draft, setDraft] = useState<Draft | null>(null); const [n, setN] = useState(0); const [sim, setSim] = useState(false);
  const boxes = useQuery({ queryKey: ["email", "mailboxes"], queryFn: () => api("/email/mailboxes") });
  const list = useQuery({ queryKey: ["email", "threads", folder, box, q, page], queryFn: () => api(`/email/threads?folder=${folder}&limit=50&offset=${page * 50}&q=${encodeURIComponent(q)}${box ? `&mailbox_id=${box}` : ""}`), refetchInterval: 20000, refetchOnMount: "always" });
  const rows: any[] = list.data?.items ?? [];
  const open = (id?: string) => { setDraft(null); setParams(id ? { thread: id } : {}); };
  const compose = (d: Draft) => { setN(n + 1); setDraft(d); };
  return (
    <>
      <div className="row wrap">
        <Select fit label="Folder" opts={FOLDERS} value={folder} onChange={(e) => { setFolder(e.target.value); setPage(0); }} />
        {!!boxes.data?.items.length && <Select fit raw label="Mailbox" value={box} opts={[["", t("All mailboxes")], ...boxes.data.items.map((b: any): [string, string] => [b.id, b.name])]} onChange={(e) => { setBox(e.target.value); setPage(0); }} />}
        <SearchBox label="Search email" value={find} onChange={(v) => { setFind(v); setPage(0); }} />
        <span className="grow" />
        {!!boxes.data?.items.length && <Button onClick={() => setSim(true)}>Simulate an incoming email</Button>}
        <Button kind="primary" icon={PenLine} onClick={() => compose(blank())}>Write</Button>
      </div>
      <div className="grid c2">
        <Panel title={FOLDERS.find((f) => f[0] === folder)![1]} flush q={list} empty={!!list.data && !rows.length && { icon: Mail, title: "Nothing here", text: "Emails in this folder appear here." }}>
          <ul className="divide">{rows.map((x) => <li key={x.id} style={{ padding: "10px 20px", background: x.id === sel && !draft ? "var(--surface-2)" : undefined }}>
            <div className="row"><span className="grow"><LinkButton onClick={() => open(x.id)}>{x.subject}</LinkButton></span>{x.unread && <Badge tone="warn">New</Badge>}<span className="cap mut">{when(utc(x.last_at))}</span></div>
            <div className="small mut">{[x.contact_name, x.mailbox, x.assigned_to].filter(Boolean).join(" · ")}</div>
            {!!x.tags.length && <div className="row wrap g4">{x.tags.map((g: string) => <span key={g} className="chip">{g}</span>)}</div>}
          </li>)}</ul>
          {(page > 0 || rows.length === 50) && <Pager page={page} more={rows.length === 50} busy={list.isFetching} onPage={setPage} />}
        </Panel>
        <div>{draft ? <Composer key={n} start={draft} onDone={open} /> : sel ? <ThreadView key={sel} id={sel} onCompose={compose} /> : <section className="panel"><State icon={Mail} title="No email selected" text="Choose a conversation, or write a new email." /></section>}</div>
      </div>
      {sim && <Simulate boxes={boxes.data?.items ?? []} onClose={() => setSim(false)} />}
    </>
  );
}

function Simulate({ boxes, onClose }: { boxes: any[]; onClose: () => void }) {
  const qc = useQueryClient();
  const send = useMutation({ mutationFn: (v: Values) => api("/email/simulate-incoming", { body: { mailbox_id: v.box, sender: v.sender.trim(), subject: v.subject.trim(), body: v.body } }), onSuccess: () => { toast("Incoming email simulated"); onClose(); }, onSettled: () => qc.invalidateQueries({ queryKey: ["email"] }) });
  return (
    <FormDrawer title="Simulate an incoming email" submit="Receive" busy={send.isPending} error={send.error} onClose={onClose} onSubmit={(v) => send.mutate(v)}>
      <Field label="Mailbox"><Select name="box" raw opts={boxes.map((b): [string, string] => [b.id, b.name])} /></Field>
      <Field label="From"><Input name="sender" type="email" required /></Field>
      <Field label="Subject"><Input name="subject" required maxLength={200} /></Field>
      <Field label="Message"><Textarea name="body" required rows={6} /></Field>
    </FormDrawer>
  );
}

function Mailboxes() {
  const { lang, t } = useApp(); const qc = useQueryClient(); const [form, setForm] = useState<any>(null); const deps = useDepartments();
  const q = useQuery({ queryKey: ["email", "mailboxes"], queryFn: () => api("/email/mailboxes") }); const rows: any[] = q.data?.items ?? [];
  const save = useMutation({ mutationFn: (v: Values) => api(form.id ? `/email/mailboxes/${form.id}` : "/email/mailboxes", { method: form.id ? "PUT" : "POST", body: { name: v.name.trim(), address: v.address.trim(), department_id: v.department || null, is_active: !!v.active } }), onSuccess: () => { toast("Mailbox saved"); setForm(null); }, onSettled: () => qc.invalidateQueries({ queryKey: ["email"] }) });
  const dep = (id?: string) => { const d = deps.data?.items.find((x: any) => x.id === id); return d ? deptName(d, lang) : t("Everyone who answers email"); };
  return (
    <>
      <Panel title="Mailboxes" sub="Shared addresses. IT connects the mail server separately." flush q={q} acts={<Button icon={Plus} onClick={() => { save.reset(); setForm({ is_active: true }); }}>New mailbox</Button>}
        empty={!!q.data && !rows.length && { icon: Mail, title: "No shared mailbox yet", text: "Add the hospital's reception or department addresses." }}>
        <Table<any> caption="Mailboxes" rows={rows} rowKey={(x) => x.id} cols={[{ h: "Name", c: "main", v: (x) => x.name }, { h: "Address", v: (x) => x.address }, { h: "Department", v: (x) => dep(x.department_id) },
          { h: "", c: "ac", v: (x) => <div className="acts"><Button sm onClick={() => { save.reset(); setForm(x); }}>Edit</Button></div> }]} />
      </Panel>
      {form && <FormDrawer title={form.id ? "Edit mailbox" : "New mailbox"} submit="Save" busy={save.isPending} error={save.error} onClose={() => setForm(null)} onSubmit={(v) => save.mutate(v)}>
        <Field label="Name"><Input name="name" required minLength={2} maxLength={120} defaultValue={form.name} /></Field>
        <Field label="Address"><Input name="address" type="email" required maxLength={200} defaultValue={form.address} /></Field>
        <Field label="Department"><Select name="department" raw defaultValue={form.department_id ?? ""} opts={[["", t("Everyone who answers email")], ...(deps.data?.items ?? []).map((d: any): [string, string] => [d.id, deptName(d, lang)])]} /></Field>
        <CheckBox name="active" label="In use" defaultChecked={form.is_active} />
      </FormDrawer>}
    </>
  );
}

function Figures() {
  const { t } = useApp();
  const q = useQuery({ queryKey: ["email", "analytics"], queryFn: () => api("/email/analytics") }); const d = q.data;
  return (
    <>
      <Kpis q={q} items={[
        { label: "Received, 30 days", value: d ? num(d.received) : "–" }, { label: "Outgoing, 30 days", value: d ? num(d.outgoing) : "–", sub: d?.by_status.simulated ? t("{n} simulated", { n: num(d.by_status.simulated) }) : undefined },
        { label: "Waiting for a reply", value: d ? num(d.unanswered) : "–" }, { label: "Typical reply time", value: d?.median_reply_minutes != null ? span(d.median_reply_minutes) : "–", sub: t("Half of replies are quicker") },
        { label: "Not delivered", value: d ? num((d.by_status.failed ?? 0) + (d.by_status.bounced ?? 0)) : "–" },
      ]} />
      <Note>Opens and clicks are not tracked.</Note>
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
