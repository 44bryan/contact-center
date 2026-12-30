/** Documents the AI assistant answers from, and a search test. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, FileText, Globe, Lock, Plus, Search } from "lucide-react";
import { useState } from "react";
import { useStaff } from "../components/records";
import { ask, Badge, Button, CheckBox, Dialog, failed, Field, Form, FormDrawer, Input, KV, LinkButton, Note, PageHead, Pager, Panel, Select, Status, Steps, Table, Tabs, Textarea, toast, Values, FilterSheet } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, num, pct, utc, when, words } from "../lib/format";

const STAGES = ["draft", "under_review", "approved", "published"];
/** For each status: next status, button, permission the API needs. */
const NEXT: Record<string, [string, string, string][]> = {
  draft: [["under_review", "Submit for review", "knowledge.manage"]], under_review: [["approved", "Approve", "knowledge.approve"], ["draft", "Back to draft", "knowledge.manage"]],
  approved: [["published", "Publish", "knowledge.approve"], ["draft", "Back to draft", "knowledge.manage"]], published: [["archived", "Archive", "knowledge.manage"]], archived: [["draft", "Restore as draft", "knowledge.manage"]],
};
const WHY: Record<string, string> = { under_review: "A second person will check it.", approved: "It can then be published.", published: "The AI assistant will start to use it.", draft: "It must be checked again before it is used.", archived: "The AI assistant will stop using it." };
const LANGS: [string, string][] = [["en", "English"], ["fr", "French"]], MAX = 15 * 1024 * 1024;

function AddDocument({ onClose, onDone }: { onClose: () => void; onDone: (id: string) => void }) {
  const { t } = useApp(); const [file, setFile] = useState<File | null>(null); const cats = useQuery({ queryKey: ["kb-categories"], queryFn: () => api("/knowledge/categories"), staleTime: Infinity });
  const save = useMutation({
    mutationFn: (v: Values) => {
      const meta = { title: v.title.trim(), category: v.cat, language: v.lang, access_level: v.access };
      if (!file) return api("/knowledge/documents", { body: { ...meta, content: v.text } });
      if (!file.size || file.size > MAX) throw new Error(t("Choose a file that is not empty and is at most 15 MB."));
      if (!/\.(pdf|docx|xlsx|pptx|csv|txt|md)$/i.test(file.name)) throw new Error(t("This type of file cannot be read."));
      const f = new FormData(); f.append("file", file); Object.entries(meta).forEach(([k, x]) => f.append(k, x)); return api("/knowledge/upload", { form: f });
    }, onSuccess: (r) => { toast("Draft saved"); onDone(r.id); },
  });
  return (
    <FormDrawer title="Add document" submit="Save as draft" busy={save.isPending} error={save.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}><div className="form">
      <Field label="Title" wide hint={file ? "Leave empty to use the name of the file." : undefined}><Input name="title" required={!file} minLength={3} maxLength={200} /></Field>
      <Field label="Category"><Select name="cat" key={String(!!cats.data)} defaultValue="Frequently asked questions" opts={(cats.data?.items ?? ["Frequently asked questions"]).map((c: string): [string, string] => [c, c])} /></Field><Field label="Language"><Select name="lang" opts={LANGS} /></Field>
      <Field label="Access" wide hint="Patients only ever see public documents."><Select name="access" opts={["public", "internal", "restricted"]} /></Field>
      <Field label="File" wide hint="PDF, Word, Excel, PowerPoint, CSV, text, or a scan or photo (PNG, JPG, TIFF), up to 15 MB. Scans are read with OCR on the server; check the text before publishing."><Input type="file" accept=".pdf,.docx,.xlsx,.pptx,.csv,.txt,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp,.md" onChange={(e) => { setFile(e.target.files?.[0] ?? null); save.reset(); }} /></Field>
      {!file && <Field label="Or write the content" wide><Textarea name="text" rows={7} required minLength={10} maxLength={400000} /></Field>}
    </div></FormDrawer>
  );
}

function ImportWebsite({ onClose }: { onClose: () => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const [url, setUrl] = useState("https://micei.org"); const [own, setOwn] = useState(false);
  const run = useMutation({ mutationFn: (commit: boolean) => api("/knowledge/import-website", { body: { url: url.trim(), max_pages: 25, commit, confirm_own: own } }),
    onSuccess: (r) => { if (r.committed) { toast("Pages saved as drafts"); qc.invalidateQueries({ queryKey: ["documents"] }); } }, onError: failed }); const r: any = run.data;
  return (
    <Dialog title="Import from the hospital website" onClose={onClose}>
      <div className="db stack g12">
        <p className="small sec">{t("The pages of the website are read and saved as drafts. Nothing reaches patients until a person reads, approves and publishes each document. Prices should come from Services and Pricing, not from website text.")}</p>
        <Field label="Website address"><Input value={url} onChange={(e) => { setUrl(e.target.value); run.reset(); }} inputMode="url" /></Field>
        <Button kind="primary" icon={Globe} busy={run.isPending && !r?.committed} disabled={url.trim().length < 8} onClick={() => run.mutate(false)}>{t("Read the website")}</Button>
        {r && <div className="stack g8"><p className="b" role="status">{t(r.committed ? "Done. Review the drafts in Documents." : "Preview. Nothing has been saved yet.")} {r.pages.length} {t("pages")}</p>
          <ul className="small" style={{ margin: 0, paddingLeft: 18, maxHeight: 200, overflow: "auto" }}>{r.pages.map((p: any) => <li key={p.url}>{p.title} <span className="mut">({t(p.status)})</span></li>)}</ul>
          {!r.committed && <><CheckBox label={t("This is the hospital's own website")} checked={own} onChange={(e) => setOwn(e.target.checked)} />
            <Button kind="primary" busy={run.isPending} disabled={!own || !r.pages.length} onClick={() => run.mutate(true)}>{t("Save as drafts")}</Button></>}</div>}
      </div>
    </Dialog>
  );
}

function Documents() {
  const { t, can, user } = useApp(); const qc = useQueryClient(); const staff = useStaff(); const [st, setSt] = useState(""); const [cat, setCat] = useState(""); const [sel, setSel] = useState<string | null>(null); const [page, setPage] = useState(0);
  const cats = useQuery({ queryKey: ["kb-categories"], queryFn: () => api("/knowledge/categories"), staleTime: Infinity });
  const q = useQuery({ queryKey: ["documents", st, cat, page], queryFn: () => api(`/knowledge/documents?limit=200&offset=${page * 200}${st ? `&status=${st}` : ""}${cat ? `&category=${encodeURIComponent(cat)}` : ""}`) }), list: any[] = q.data?.items ?? [], id = list.some((x) => x.id === sel) ? sel : list[0]?.id;
  const one = useQuery({ queryKey: ["documents", "one", id], queryFn: () => api(`/knowledge/documents/${id}`), enabled: !!id }), d = one.data;
  const move = useMutation({ mutationFn: (to: string) => api(`/knowledge/documents/${id}/status`, { body: { status: to } }), onSuccess: () => toast("Document updated"), onError: failed, onSettled: () => { qc.invalidateQueries({ queryKey: ["documents"] }); qc.invalidateQueries({ queryKey: ["health"] }); } });
  // The server refuses approval by the author, except for a super administrator.
  const locked = d && d.created_by === user!.id && !user!.permissions.includes("*"), acts = (NEXT[d?.status] ?? []).filter((x) => can(x[2]));
  const change = async ([to, label]: [string, string, string]) => { if (await ask({ title: "Change the status of this document?", text: WHY[to], yes: label, danger: to === "archived" })) move.mutate(to); };
  return (
    <div className="grid main-side">
      <Panel title="Documents" sub="The AI assistant answers only from published, public documents." flush q={q} acts={<FilterSheet active={(cat ? 1 : 0) + (st ? 1 : 0)} clear={() => { setCat(""); setSt(""); setPage(0); }}><Select fit label="Category" value={cat} onChange={(e) => { setCat(e.target.value); setPage(0); }} opts={[["", "All categories"], ...(cats.data?.items ?? []).map((c: string): [string, string] => [c, c])]} /><Select fit label="Status" value={st} onChange={(e) => { setSt(e.target.value); setPage(0); }} opts={[["", "All statuses"], ...Object.keys(NEXT)]} /></FilterSheet>} empty={!!q.data && !list.length && { icon: BookOpen, title: st || cat ? "No documents match" : "No documents yet", text: st || cat ? "Choose another status or category." : "Add opening hours, services and common questions." }}>
        <Table caption="Documents" rows={list} rowKey={(x) => x.id} onRow={(x) => setSel(x.id)} isOn={(x) => x.id === id} cols={[{ h: "Title", c: "main", s: (x) => x.title, v: (x) => <div><LinkButton onClick={() => setSel(x.id)}>{x.title}</LinkButton><div className="cap mut" style={{ fontWeight: 400 }}>{t("Version {n}", { n: x.version })}{x.is_sample && `, ${t("example")}`}</div></div> }, { h: "Category", s: (x) => t(x.category), v: (x) => t(x.category) }, { h: "Language", s: (x) => x.language, v: (x) => t(x.language === "fr" ? "French" : "English") }, { h: "Access", s: (x) => x.access_level, v: (x) => t(words(x.access_level)) }, { h: "Updated", s: (x) => x.updated_at, v: (x) => date(utc(x.updated_at), { day: "numeric", month: "short" }) }, { h: "Status", c: "st", s: (x) => x.status, v: (x) => <Status value={x.status} /> }]} />
        {(page > 0 || list.length === 200) && <Pager page={page} more={list.length === 200} busy={q.isFetching} onPage={setPage} />}
      </Panel>
      {!!id && <Panel title={d ? <>{d.title}</> : "Document"} sub={d && (d.source_filename ? <>{d.source_filename}</> : d.created_by && staff.all ? t("Written by {x}", { x: staff.name(d.created_by) }) : undefined)} q={one}>{d && <div className="stack g16">
        {d.status === "archived" ? <Status value="archived" /> : <Steps list={STAGES.map((s) => words(s))} at={STAGES.indexOf(d.status)} />}{d.is_sample && <Note tone="warn">This is an example text. MICEI must check it before real use.</Note>}
        <div tabIndex={0} role="region" aria-label={t("Content")} lang={d.language} style={{ background: "var(--sunken)", borderRadius: 8, padding: 14, whiteSpace: "pre-wrap", maxHeight: 340, overflow: "auto", overflowWrap: "anywhere" }}>{d.content}</div>
        <KV rows={[["Access", t(words(d.access_level))], ["Passages", num(d.chunks)], ["Updated", when(utc(d.updated_at))], d.expires_at && ["Valid until", date(new Date(d.expires_at + "T12:00:00"))]]} />
        {locked && d.status === "under_review" && <Note icon={Lock}>You wrote this document, so another person must approve it.</Note>}
        {!!acts.length && <div className="row wrap">{acts.map((x, i) => <Button key={x[0]} kind={i === 0 && x[0] !== "archived" ? "primary" : undefined} disabled={move.isPending || (locked && x[0] === "approved")} onClick={() => change(x)}>{x[1]}</Button>)}</div>}</div>}</Panel>}
    </div>
  );
}

function SearchTest() {
  const { t } = useApp(); const run = useMutation({ mutationFn: (v: Values) => api("/knowledge/search", { body: { query: v.q.trim(), language: v.lang || null, include_internal: v.internal } }) }), r = run.data;
  return (
    <div className="grid side-main">
      <Panel title="Ask a question" sub="See which documents the AI assistant would use."><Form className="stack" error={run.error} onSubmit={(v) => run.mutate(v)}><Field label="Question"><Input name="q" required minLength={2} maxLength={500} placeholder="Example: What should I bring to my consultation?" /></Field><Field label="Language"><Select name="lang" opts={[["", "Any"], ...LANGS]} /></Field><CheckBox name="internal" label="Include internal documents" /><div><Button type="submit" kind="primary" icon={Search} busy={run.isPending}>Search</Button></div></Form></Panel>
      <Panel title="Results" sub={r && t("{n} published passages searched", { n: num(r.indexed_chunks) })}><div aria-live="polite">{!r ? <p className="sec">{t("Ask a question to see the matching passages.")}</p> : !r.hits.length ? <Note tone="warn">No published document matches. The AI assistant would ask the patient to say more, then pass them to staff.</Note>
        : <ul className="stack">{r.hits.map((h: any, i: number) => <li key={i} className="tile" style={{ margin: 0 }}><div className="row wrap"><FileText size={16} aria-hidden="true" /><b className="b grow">{h.title}</b>{h.access_level !== "public" && <Badge>{words(h.access_level)}</Badge>}<span className="small sec num">{t("Match {n}", { n: pct(h.score * 100) })}</span></div><p className="sec" style={{ marginTop: 4, whiteSpace: "pre-wrap" }} lang={h.language}>{h.text}</p><p className="cap mut num">{t("Words found {a}, similar meaning {b}", { a: pct(h.coverage * 100), b: pct(h.cosine * 100) })}</p></li>)}</ul>}</div>
        {!!r?.hits.length && <p className="small mut" style={{ marginTop: 12 }}>{t("The AI assistant answers only when the best match reaches the lowest confidence in Settings.")}</p>}</Panel>
    </div>
  );
}

export function Knowledge() {
  const { can } = useApp(); const qc = useQueryClient(); const [tab, setTab] = useState<"docs" | "test">("docs"); const [form, setForm] = useState(false); const [web, setWeb] = useState(false);
  return (
    <>
      <PageHead left={<Tabs label="View" value={tab} onChange={setTab} items={[["docs", "Documents"], ["test", "Test the answers"]]} />}>{can("knowledge.manage") && <><Button icon={Globe} onClick={() => setWeb(true)}>Import from website</Button><Button kind="primary" icon={Plus} onClick={() => setForm(true)}>Add document</Button></>}</PageHead>
      {tab === "docs" ? <Documents /> : <SearchTest />}
      {web && <ImportWebsite onClose={() => setWeb(false)} />}
      {form && <AddDocument onClose={() => setForm(false)} onDone={() => { setForm(false); setTab("docs"); qc.invalidateQueries({ queryKey: ["documents"] }); }} />}
    </>
  );
}
