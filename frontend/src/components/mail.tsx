/** Email composer and conversation view. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Paperclip, Reply, Send, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api, download } from "../lib/api";
import { useApp } from "../lib/app";
import { utc, when, words } from "../lib/format";
import { ask, Button, failed, Field, Input, LinkButton, Note, Panel, SearchBox, Select, Status, Textarea, toast, useDebounced } from "./ui";

export type Draft = { id?: string; thread_id?: string | null; contact_id?: string | null; to?: string; name?: string; language?: string; mailbox_id?: string; cc: string; bcc: string; subject: string; body: string; attachments?: any[] };
export const blank = (): Draft => ({ cc: "", bcc: "", subject: "", body: "" });
const list = (s: string) => s.split(/[,;\s]+/).filter(Boolean);
const useMailRefresh = () => { const qc = useQueryClient(); return () => qc.invalidateQueries({ queryKey: ["email"] }); };

export function Composer({ start, onDone }: { start: Draft; onDone: (threadId?: string) => void }) {
  const { t } = useApp(); const refresh = useMailRefresh();
  const [d, setD] = useState<Draft>(start); const [find, setFind] = useState(""); const q = useDebounced(find);
  const [later, setLater] = useState(""); const [typed, setTyped] = useState(""); const [saved, setSaved] = useState<"" | "saving" | "saved" | "error">("");
  const current = useRef(d); current.current = d;
  const chain = useRef<Promise<any>>(Promise.resolve()); const dirty = useRef(false);
  const reply = !!start.thread_id;
  const set = (patch: Partial<Draft>) => { dirty.current = true; setD((x) => ({ ...x, ...patch })); };
  const people = useQuery({ queryKey: ["email", "recipients", q], queryFn: () => api(`/email/recipients?q=${encodeURIComponent(q)}`), enabled: !reply && !d.to });
  const templates = useQuery({ queryKey: ["email", "templates"], queryFn: () => api("/email/templates") });
  const boxes = useQuery({ queryKey: ["email", "mailboxes"], queryFn: () => api("/email/mailboxes") });

  // Saves run one after another, so that two quick changes never create two drafts.
  const save = () => {
    const run = chain.current.catch(() => undefined).then(async () => {
      const x = current.current;
      const body = { thread_id: x.thread_id ?? null, contact_id: x.contact_id ?? null, to: !x.contact_id && !x.thread_id && x.to ? x.to : null, mailbox_id: x.mailbox_id || null, cc: list(x.cc), bcc: list(x.bcc), subject: x.subject, body: x.body };
      setSaved("saving");
      try {
        const r = x.id ? await api(`/email/drafts/${x.id}`, { method: "PUT", body }) : await api("/email/drafts", { body });
        current.current = { ...current.current, id: r.id, thread_id: r.thread_id };
        setD((y) => ({ ...y, id: r.id, thread_id: r.thread_id, attachments: r.attachments }));
        setSaved("saved"); return r;
      } catch (e) { setSaved("error"); throw e; }
    });
    chain.current = run; return run;
  };
  useEffect(() => {
    if (!dirty.current) return;
    const timer = setTimeout(() => { dirty.current = false; save().then(refresh, () => undefined); }, 1500);
    return () => clearTimeout(timer);
  }, [d.contact_id, d.to, d.mailbox_id, d.cc, d.bcc, d.subject, d.body]); // eslint-disable-line react-hooks/exhaustive-deps

  const send = useMutation({
    mutationFn: async () => { dirty.current = false; const r = await save(); return api(`/email/drafts/${r.id}/send`, { body: { schedule_at: later ? new Date(later).toISOString() : null } }); },
    onSuccess: (r) => { toast(r.status === "scheduled" ? (r.error ? "The email could not be sent yet. It will be tried again." : "Email scheduled") : r.status === "simulated" ? "Recorded as simulated. Nothing left this computer." : r.status === "sent" ? "Email sent" : "The email could not be sent", r.status === "failed"); refresh(); onDone(r.thread_id); },
    onError: failed,
  });
  const file = useMutation({
    mutationFn: async (f: File) => { const r = current.current.id ? current.current : await save(); const form = new FormData(); form.append("file", f); return api(`/email/drafts/${r.id}/attachments`, { method: "POST", form }); },
    onSuccess: (r) => setD((y) => ({ ...y, id: r.id, attachments: r.attachments })), onError: failed,
  });
  const detach = useMutation({ mutationFn: (id: string) => api(`/email/drafts/${d.id}/attachments/${id}`, { method: "DELETE" }), onSuccess: (r) => setD((y) => ({ ...y, attachments: r.attachments })), onError: failed });
  const discard = async () => {
    if (d.id) {
      if (!(await ask({ title: "Delete this draft?", text: "The draft and its files are removed.", yes: "Delete", danger: true }))) return;
      await api(`/email/drafts/${d.id}`, { method: "DELETE" }).catch(failed); refresh();
    }
    onDone();
  };
  const use = async (id: string) => {
    const x = templates.data?.items.find((k: any) => k.id === id); if (!x) return;
    if ((d.subject || d.body) && !(await ask({ title: "Replace what you wrote?", text: "The template takes the place of the subject and message.", yes: "Replace" }))) return;
    const french = d.language === "fr", fill = (s: string) => s.split("{name}").join(d.name ?? "");
    set({ subject: fill((french && x.subject_fr) || x.subject), body: fill((french && x.body_fr) || x.body) });
  };
  return (
    <Panel title={reply ? "Reply" : "New email"} sub={saved === "saved" ? t("Draft saved") : saved === "saving" ? t("Saving") : saved === "error" ? t("The draft is not saved") : undefined}>
      <div className="stack g16">
        {d.to ? <div className="row wrap"><span className="grow"><span className="mut">{t("To")}</span> <b className="b">{d.name || d.to}</b> <span className="mut">{d.to}</span></span>{!reply && <Button sm onClick={() => set({ contact_id: null, to: undefined, name: undefined })}>Change</Button>}</div>
          : <div className="stack g8"><SearchBox label="Find a patient with an email address" value={find} onChange={setFind} />
            {!!people.data && !people.data.items.length && <p className="small sec">{t("No patient with a usable email address matches. Add the address on the patient record.")}</p>}
            <div className="row wrap" style={{ alignItems: "end" }}><Field label="Or write an email address"><Input type="email" value={typed} maxLength={200} onChange={(e) => setTyped(e.target.value)} placeholder="name@example.com" /></Field>
              <Button sm disabled={!/^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+$/.test(typed.trim())} onClick={() => { set({ contact_id: null, to: typed.trim().toLowerCase(), name: undefined }); setTyped(""); }}>{t("Use this address")}</Button></div>
            {typed.trim() && <p className="small sec">{t("This address is not from the patient directory. The email is recorded in the audit log, and it is simulated until real sending is switched on.")}</p>}
            <ul className="divide">{people.data?.items.slice(0, 6).map((p: any) => <li key={p.id} style={{ padding: "6px 0" }}><LinkButton onClick={() => set({ contact_id: p.id, to: p.email, name: p.name, language: p.language })}>{p.name}</LinkButton> <span className="small mut">{p.email}</span></li>)}</ul></div>}
        {!reply && !!boxes.data?.items.length && <Field label="From mailbox"><Select raw opts={[["", t("My own messages")], ...boxes.data.items.filter((b: any) => b.is_active).map((b: any): [string, string] => [b.id, `${b.name} (${b.address})`])]} value={d.mailbox_id ?? ""} onChange={(e) => set({ mailbox_id: e.target.value })} /></Field>}
        <div className="form"><Field label="Copy to" hint="Any email address, separated by commas."><Input value={d.cc} onChange={(e) => set({ cc: e.target.value })} /></Field><Field label="Hidden copy"><Input value={d.bcc} onChange={(e) => set({ bcc: e.target.value })} /></Field></div>
        {!!templates.data?.items.length && <Field label="Template"><Select raw value="" disabled={!d.to} opts={[["", t("Choose a template")], ...templates.data.items.map((x: any): [string, string] => [x.id, x.name])]} onChange={(e) => use(e.target.value)} /></Field>}
        <Field label="Subject"><Input value={d.subject} maxLength={200} onChange={(e) => set({ subject: e.target.value })} /></Field>
        <Field label="Message" hint="**bold**, _italic_, and lines starting with a dash make a list. Your signature is added when you send."><Textarea rows={10} value={d.body} maxLength={20000} onChange={(e) => set({ body: e.target.value })} /></Field>
        <div className="stack g4">
          {!!d.attachments?.length && <ul className="divide">{d.attachments.map((a) => <li key={a.id} className="row" style={{ padding: "4px 0" }}><Paperclip size={16} aria-hidden="true" /><span className="grow">{a.filename}</span><span className="cap mut">{Math.ceil(a.size / 1024)} KB</span><Button sm kind="quiet" onClick={() => detach.mutate(a.id)}>Remove</Button></li>)}</ul>}
          <Field label="Attach a file" hint="PDF, PNG, JPG, DOCX or TXT, up to 5 MB. Files are not scanned for viruses."><input className="in" type="file" accept=".pdf,.png,.jpg,.jpeg,.docx,.txt" disabled={file.isPending || (!d.to && !d.id)} onChange={(e) => { const f = e.target.files?.[0]; if (f) file.mutate(f); e.target.value = ""; }} /></Field>
        </div>
        <Field label="Send later" hint="Leave empty to send now. In the time zone of this computer."><Input type="datetime-local" value={later} onChange={(e) => setLater(e.target.value)} /></Field>
        <div className="row wrap"><Button kind="primary" icon={Send} busy={send.isPending} disabled={!d.to || !d.subject.trim() || !d.body.trim()} onClick={() => send.mutate()}>{later ? "Schedule" : "Send email"}</Button><Button onClick={() => onDone(d.thread_id ?? undefined)}>Close</Button><Button kind="quiet" icon={Trash2} onClick={discard}>Delete draft</Button></div>
      </div>
    </Panel>
  );
}

export function ThreadView({ id, onCompose }: { id: string; onCompose: (d: Draft) => void }) {
  const { t, user, can } = useApp(); const refresh = useMailRefresh();
  const q = useQuery({ queryKey: ["email", "thread", id], queryFn: () => api(`/email/threads/${id}`), refetchInterval: 20000, refetchOnMount: "always" });
  const staff = useQuery({ queryKey: ["assignees"], queryFn: () => api("/assignees") });
  const patch = useMutation({ mutationFn: (body: object) => api(`/email/threads/${id}`, { method: "PATCH", body }), onSuccess: () => toast("Email updated"), onError: failed, onSettled: refresh });
  const act = useMutation({ mutationFn: (x: { m: string; to: string }) => api(`/email/messages/${x.m}/${x.to}`, { method: "POST" }), onSuccess: () => toast("Email updated"), onError: failed, onSettled: refresh });
  const [tags, setTags] = useState<string | null>(null);
  const c = q.data;
  const lead = can("sla.supervise", "settings.manage");
  const edit = (m: any) => onCompose({ id: m.id, thread_id: c.id, contact_id: m.contact_id, to: m.address, name: m.contact_name, mailbox_id: c.mailbox_id ?? "", cc: m.cc.join(", "), bcc: m.bcc.join(", "), subject: m.subject, body: m.body, attachments: m.attachments });
  const reply = () => {
    const last = [...c.messages].reverse().find((m: any) => m.direction === "in") ?? c.messages[0];
    onCompose({ ...blank(), thread_id: c.id, contact_id: c.contact_id, to: last.direction === "in" ? last.from_address : last.address, name: c.contact_name || last.contact_name, mailbox_id: c.mailbox_id ?? "", subject: /^re:/i.test(c.subject) ? c.subject : `Re: ${c.subject}` });
  };
  return (
    <Panel q={q} title={c ? <>{c.subject}</> : "Email"} sub={c ? <>{c.mailbox || t("My own messages")}</> : undefined} acts={c && <Button kind="primary" icon={Reply} onClick={reply}>Reply</Button>}>
      {c && <div className="stack g16">
        <div className="form">
          <Field label="Assigned to"><Select raw value={c.assigned_user_id ?? ""} disabled={patch.isPending || (!!c.assigned_user_id && c.assigned_user_id !== user!.id && !lead)} opts={[["", t("Nobody")], ...(staff.data?.items ?? []).map((u: any): [string, string] => [u.id, u.full_name])]} onChange={(e) => patch.mutate({ assigned_user_id: e.target.value || null })} /></Field>
          <Field label="Category"><Input key={c.category} defaultValue={c.category} maxLength={60} onBlur={(e) => { if (e.target.value !== c.category) patch.mutate({ category: e.target.value }); }} /></Field>
          <Field label="Tags" hint="Separated by commas."><Input value={tags ?? c.tags.join(", ")} onChange={(e) => setTags(e.target.value)} onBlur={() => { if (tags !== null) { patch.mutate({ tags: tags.split(",") }); setTags(null); } }} /></Field>
        </div>
        <div><Button sm disabled={patch.isPending} onClick={() => patch.mutate({ status: c.status === "open" ? "closed" : "open" })}>{c.status === "open" ? "Close conversation" : "Reopen"}</Button></div>
        {c.messages.map((m: any) => (
          <article key={m.id} className="stack g8" style={{ borderTop: "1px solid var(--line)", paddingTop: 12 }}>
            <div className="row wrap"><b className="b grow">{m.direction === "in" ? m.from_address : m.written_by || m.from_address}</b><span className="cap mut">{when(utc(m.created_at))}</span><Status value={m.status} /></div>
            <p className="small mut">{t("To")} {m.address}{m.cc.length ? ` · ${t("Copy to")} ${m.cc.join(", ")}` : ""}{m.bcc.length ? ` · ${t("Hidden copy")} ${m.bcc.join(", ")}` : ""}</p>
            {m.direction === "in" ? <p style={{ whiteSpace: "pre-wrap" }}>{m.body}</p> : <div className="richmail" dangerouslySetInnerHTML={{ __html: m.html /* the server escapes all text before adding these few tags */ }} />}
            {m.attachments.map((a: any) => <div key={a.id}><Button sm kind="quiet" icon={Download} onClick={() => download(`/email/attachments/${a.id}`, a.filename).catch(failed)}>{a.filename}</Button></div>)}
            {m.error && <Note tone="warn">{words(m.error)}</Note>}
            {m.schedule_at && m.status === "scheduled" && <p className="small">{t("Scheduled")} {when(utc(m.schedule_at))}</p>}
            <div className="row wrap">
              {m.status === "draft" && <Button sm onClick={() => edit(m)}>Continue writing</Button>}
              {(m.status === "failed" || m.status === "scheduled") && <Button sm disabled={act.isPending} onClick={() => act.mutate({ m: m.id, to: "retry" })}>Send now</Button>}
              {m.status === "scheduled" && <Button sm kind="quiet" disabled={act.isPending} onClick={() => act.mutate({ m: m.id, to: "cancel" })}>Cancel sending</Button>}
            </div>
          </article>
        ))}
      </div>}
    </Panel>
  );
}
