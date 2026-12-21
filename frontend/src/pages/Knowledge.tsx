import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useState } from "react";
import { Badge, Button, Card, ConfirmButton, ErrorText, Field, Input, Notice, PageHeader, QueryState, Select, Table, Tabs, Textarea } from "../components/ui";
import { api, fmtUtc } from "../lib/api";
import { useApp } from "../lib/app";

const TABS = ["Documents", "Add document", "Retrieval testing"] as const;
// next step offered for each status: [target status, button label, permission]
const NEXT: Record<string, [string, string, string][]> = {
  draft: [["under_review", "Submit for review", "knowledge.manage"]],
  under_review: [["approved", "Approve", "knowledge.approve"], ["draft", "Back to draft", "knowledge.manage"]],
  approved: [["published", "Publish", "knowledge.approve"], ["draft", "Back to draft", "knowledge.manage"]],
  published: [["archived", "Archive", "knowledge.manage"]],
  archived: [["draft", "Restore as draft", "knowledge.manage"]],
};

function Documents() {
  const { can } = useApp();
  const qc = useQueryClient();
  const [status, setStatus] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const q = useQuery({ queryKey: ["documents", status], queryFn: () => api(`/knowledge/documents?limit=200${status ? `&status=${status}` : ""}`) });
  const detail = useQuery({ queryKey: ["document", open], queryFn: () => api(`/knowledge/documents/${open}`), enabled: !!open });
  const move = useMutation({
    mutationFn: ({ id, to }: { id: string; to: string }) => api(`/knowledge/documents/${id}/status`, { body: { status: to } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents"] }),
  });
  return (
    <Card title="Documents" actions={
      <Select aria-label="Status filter" value={status} onChange={(e) => setStatus(e.target.value)}>
        <option value="">All statuses</option>{Object.keys(NEXT).map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
      </Select>}>
      <div className="mb-3"><Notice tone="blue">Only <strong>published</strong>, unexpired, public documents can be used to answer patients. Editing a document sends it back to draft for re-approval; an author cannot approve their own document.</Notice></div>
      <ErrorText error={move.error} />
      <QueryState q={q} empty={!q.data?.items?.length}>
        <Table head={["Title", "Category", "Lang", "Access", "Status", "Version", "Updated", "Actions"]}>
          {q.data?.items?.map((d: any) => (
            <tr key={d.id}>
              <td><button className="text-left font-medium text-navy-700 hover:underline dark:text-accent-500" onClick={() => setOpen(open === d.id ? null : d.id)}>{d.title}</button> {d.is_sample && <Badge tone="amber">sample</Badge>}</td>
              <td>{d.category}</td><td>{d.language}</td><td>{d.access_level}</td><td><Badge>{d.status}</Badge></td><td>v{d.version}</td><td>{fmtUtc(d.updated_at)}</td>
              <td><div className="flex flex-wrap gap-1.5">
                {(NEXT[d.status] ?? []).filter(([, , perm]) => can(perm)).map(([to, label]) => (
                  <ConfirmButton key={to} label={label} message={`Move “${d.title}” to ${to.replace("_", " ")}?`} disabled={move.isPending} onConfirm={() => move.mutate({ id: d.id, to })} />
                ))}
              </div></td>
            </tr>
          ))}
        </Table>
      </QueryState>
      {open && detail.data && (
        <div className="mt-4 rounded-md border border-slate-200 p-3 dark:border-navy-800">
          <div className="mb-2 flex items-center justify-between"><strong className="text-sm">{detail.data.title}</strong><span className="text-xs text-slate-500">{detail.data.chunks} indexed chunk(s)</span></div>
          <pre className="max-h-64 overflow-y-auto whitespace-pre-wrap text-xs text-slate-700 dark:text-slate-300">{detail.data.content}</pre>
        </div>
      )}
    </Card>
  );
}

function AddDocument({ onDone }: { onDone: () => void }) {
  const qc = useQueryClient();
  const cats = useQuery({ queryKey: ["kb-categories"], queryFn: () => api("/knowledge/categories") });
  const [form, setForm] = useState({ title: "", category: "Frequently asked questions", language: "en", access_level: "public", content: "" });
  const [file, setFile] = useState<File | null>(null);
  const save = useMutation({
    mutationFn: () => {
      if (file) {
        if (file.size>15*1024*1024 || !file.size) throw new Error("Select a non-empty file up to 15 MB.");
        if (!/\.(pdf|docx|xlsx|pptx|csv|txt|md)$/i.test(file.name)) throw new Error("Unsupported document format.");
        const fd = new FormData();
        fd.append("file", file);
        (["title", "category", "language", "access_level"] as const).forEach((k) => fd.append(k, form[k]));
        return api("/knowledge/upload", { form: fd });
      }
      return api("/knowledge/documents", { body: form });
    },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["documents"] }); onDone(); },
  });
  const submit = (e: FormEvent) => { e.preventDefault(); save.mutate(); };
  return (
    <Card title="Add a knowledge document (created as draft)">
      <form onSubmit={submit} className="grid gap-3 md:grid-cols-2">
        <Field label="Title"><Input required={!file} minLength={3} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
        <Field label="Category"><Select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>{(cats.data?.items ?? [form.category]).map((c: string) => <option key={c}>{c}</option>)}</Select></Field>
        <Field label="Language"><Select value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value })}><option value="en">English</option><option value="fr">Français</option></Select></Field>
        <Field label="Access level" hint="Only public documents are ever shown to patients."><Select value={form.access_level} onChange={(e) => setForm({ ...form, access_level: e.target.value })}><option>public</option><option>internal</option><option>restricted</option></Select></Field>
        <div className="md:col-span-2"><Field label="Upload a file" hint="PDF, Word, Excel, PowerPoint, CSV, text or Markdown — max 15 MB. Scanned PDFs need OCR, which is not enabled.">
          <input type="file" accept=".pdf,.docx,.xlsx,.pptx,.csv,.txt,.md" onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="block text-sm" /></Field></div>
        {!file && <div className="md:col-span-2"><Field label="…or type the content (FAQ entry)"><Textarea rows={7} required minLength={10} value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} /></Field></div>}
        <div className="flex items-center gap-3 md:col-span-2"><Button type="submit" variant="primary" disabled={save.isPending}>{save.isPending ? "Saving…" : "Save as draft"}</Button><ErrorText error={save.error} /></div>
      </form>
    </Card>
  );
}

function RetrievalTest() {
  const [query, setQuery] = useState("");
  const [language, setLanguage] = useState("");
  const [internal, setInternal] = useState(false);
  const run = useMutation({ mutationFn: () => api("/knowledge/search", { body: { query, language: language || null, include_internal: internal } }) });
  return (
    <Card title="Retrieval testing">
      <form className="flex flex-wrap items-end gap-2" onSubmit={(e) => { e.preventDefault(); if (query.trim().length > 1) run.mutate(); }}>
        <div className="min-w-[260px] flex-1"><Field label="Question"><Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="e.g. What should I bring to my consultation?" /></Field></div>
        <Field label="Language preference"><Select value={language} onChange={(e) => setLanguage(e.target.value)}><option value="">Any</option><option value="en">English</option><option value="fr">Français</option></Select></Field>
        <label className="flex items-center gap-2 pb-2 text-sm"><input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} /> include internal</label>
        <Button type="submit" variant="primary" disabled={run.isPending || query.trim().length < 2}>Search</Button>
      </form>
      <ErrorText error={run.error} />
      {run.data && (
        <div className="mt-4 space-y-3">
          <p className="text-xs text-slate-500">Embedder: {run.data.embedder} (lexical, local) · {run.data.indexed_chunks} published chunk(s) searched. The AI answers only when the top score reaches the confidence threshold.</p>
          {!run.data.hits.length && <Notice>No published content matches. The AI would ask the patient to clarify, then hand over to staff.</Notice>}
          {run.data.hits.map((h: any, i: number) => (
            <div key={i} className="rounded-md border border-slate-200 p-3 dark:border-navy-800">
              <div className="flex flex-wrap items-center gap-2 text-sm"><strong>{h.title}</strong><Badge tone={h.score >= 0.5 ? "green" : "amber"}>score {h.score}</Badge><Badge tone="slate">{h.language}</Badge><Badge tone="slate">{h.access_level}</Badge>
                <span className="text-xs text-slate-500">keyword coverage {h.coverage} · cosine {h.cosine}</span></div>
              <p className="mt-1 whitespace-pre-wrap text-xs text-slate-700 dark:text-slate-300">{h.text}</p>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}

export function Knowledge() {
  const { can } = useApp();
  const [tab, setTab] = useState<(typeof TABS)[number]>("Documents");
  const tabs = can("knowledge.manage") ? TABS : TABS.filter((t) => t !== "Add document");
  return (
    <>
      <PageHeader title="Knowledge Base" />
      <Tabs tabs={tabs} value={tab} onChange={setTab} />
      {tab === "Documents" && <Documents />}
      {tab === "Add document" && <AddDocument onDone={() => setTab("Documents")} />}
      {tab === "Retrieval testing" && <RetrievalTest />}
    </>
  );
}
