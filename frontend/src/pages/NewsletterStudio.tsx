/** Newsletter studio: build an email from blocks, preview it on desktop and phone, send a test, save as a template. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, Columns2, GripVertical, Heading1, Image as ImageIcon, Minus, MousePointerClick, PanelBottom, Rows3, Sparkles, Trash2, Type } from "lucide-react";
import { useEffect, useState } from "react";
import { Badge, Button, Dialog, ErrorNote, failed, Field, Input, Note, Select, Textarea, toast, useDebounced } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { when, utc } from "../lib/format";

type Block = { type: string; [k: string]: any };
const KINDS: [string, string, any][] = [["header", "Header", Heading1], ["text", "Text", Type], ["image", "Image", ImageIcon], ["button", "Button", MousePointerClick], ["columns", "Two columns", Columns2], ["divider", "Divider", Minus], ["spacer", "Space", Rows3], ["footer", "Footer", PanelBottom]];
const FRESH: Record<string, Block> = { header: { type: "header", text: "Title", sub: "" }, text: { type: "text", text: "Write here. Use **bold**, *italic*, [a link](https://example.org) and lines starting with - for a list." }, image: { type: "image", url: "", alt: "", link: "" }, button: { type: "button", label: "Learn more", url: "https://" }, columns: { type: "columns", columns: ["Left column", "Right column"] }, divider: { type: "divider" }, spacer: { type: "spacer", height: 24 }, footer: { type: "footer", text: "" } };
const summary = (b: Block) => b.type === "header" ? b.text : b.type === "text" ? String(b.text).slice(0, 60) : b.type === "image" ? b.alt || b.url : b.type === "button" ? b.label : b.type === "columns" ? (b.columns ?? []).join(" | ").slice(0, 60) : b.type === "footer" ? "Hospital address and unsubscribe link" : "";

function PicturePicker({ b, set }: { b: Block; set: (p: Partial<Block>) => void }) {
  const { t } = useApp();
  const samples = useQuery<any>({ queryKey: ["studio", "samples"], queryFn: () => api("/newsletter-studio/samples"), staleTime: 600000 });
  const up = useMutation({ mutationFn: (f: File) => { const form = new FormData(); form.append("file", f); return api("/newsletter-studio/images", { method: "POST", form }); }, onSuccess: (r) => { set({ url: r.url }); toast("Picture added"); }, onError: failed });
  const srcs = useQuery<any>({ queryKey: ["studio", "picture-sources"], queryFn: () => api("/newsletter-studio/picture-sources"), staleTime: 600000 });
  const [words, setWords] = useState(""); const [variant, setVariant] = useState(0); const [credit, setCredit] = useState("");
  const mode = srcs.data?.stock ? "stock" : srcs.data?.ai ? "ai" : "samples";
  const find = useMutation({ mutationFn: (v: number) => api("/newsletter-studio/find-picture", { body: { query: (words || b.alt || "").trim(), mode, variant: v } }),
    onSuccess: (r: any) => { set({ url: r.url, alt: b.alt || r.alt }); setCredit(r.credit || ""); toast(r.source === "sample" ? "No photo found: a drawing was used" : "Picture added"); }, onError: failed });
  return (
    <div className="stack g8">
      {mode !== "samples" && <Field label={mode === "ai" ? "Make a picture with AI" : "Find a photograph"} hint={mode === "ai" ? "Describe the picture in a few words. Only these words are sent to the image service." : "A few words, for example: optician eye test. Only these words are sent to the photo service."}>
        <div className="row wrap"><Input value={words} maxLength={200} placeholder={b.alt || t("Words to search")} onChange={(e) => setWords(e.target.value)} />
          <Button busy={find.isPending} disabled={(words || b.alt || "").trim().length < 2} onClick={() => { setVariant(0); find.mutate(0); }}>{t(mode === "ai" ? "Make picture" : "Find photo")}</Button>
          {find.data && <Button kind="quiet" busy={find.isPending} onClick={() => { const v = variant + 1; setVariant(v); find.mutate(v); }}>{t("Another one")}</Button>}</div>
        {credit && <p className="small sec">{credit}</p>}</Field>}
      <Field label="Upload your own picture" hint="JPEG, PNG or WebP, up to 4 MB. It is resized and stored on this server. Do not use pictures that show identifiable patients without their written consent."><input className="in" type="file" accept="image/jpeg,image/png,image/webp" disabled={up.isPending} aria-label={t("Upload your own picture")} onChange={(e) => { const f = e.target.files?.[0]; if (f) up.mutate(f); e.target.value = ""; }} /></Field>
      <fieldset className="stack g4" style={{ border: 0, padding: 0, margin: 0 }}><legend className="b small">{t("Or choose a sample picture")}</legend>
        <div className="row wrap" role="group" aria-label={t("Sample pictures")}>{(samples.data?.items ?? []).map((x: any) => (
          <button key={x.key} type="button" className="btn sm" aria-pressed={b.url === x.url || b.url === `sample:${x.key}`} onClick={() => set({ url: `sample:${x.key}`, alt: b.alt || x.alt })} title={x.alt}><img src={x.url} alt="" width={64} height={26} style={{ display: "block", borderRadius: 4 }} /><span className="sr">{x.alt}</span></button>))}</div>
        <p className="small sec">{t("The samples are drawings, not photographs. Replace them with the hospital's own pictures when you have them.")}</p></fieldset>
    </div>
  );
}

function Props({ b, set }: { b: Block; set: (p: Partial<Block>) => void }) {
  const f = (k: string, label: string, hint?: string, area = false) => <Field label={label} hint={hint}>{area ? <Textarea rows={6} value={b[k] ?? ""} maxLength={3000} onChange={(e) => set({ [k]: e.target.value })} /> : <Input value={b[k] ?? ""} maxLength={1000} onChange={(e) => set({ [k]: e.target.value })} />}</Field>;
  switch (b.type) {
    case "header": return <>{f("text", "Title")}{f("sub", "Line under the title")}</>;
    case "text": return f("text", "Text", "Placeholders: {{first_name}}, {{name}}, {{hospital}}", true);
    case "image": return <><PicturePicker b={b} set={set} />{f("url", "Picture address", "Filled in when you upload or choose a sample. Or paste an https:// address.")}{f("alt", "Describe the picture", "For people who cannot see it. Required.")}{f("link", "Link when tapped (optional)")}</>;
    case "button": return <>{f("label", "Button text")}{f("url", "Link", "https://, mailto: or tel:")}</>;
    case "columns": return <>{[0, 1].map((i) => <Field key={i} label={i ? "Right column" : "Left column"}><Textarea rows={4} maxLength={3000} value={b.columns?.[i] ?? ""} onChange={(e) => { const c = [...(b.columns ?? ["", ""])]; c[i] = e.target.value; set({ columns: c }); }} /></Field>)}</>;
    case "spacer": return <Field label="Height (pixels)"><Input type="number" min={8} max={80} value={b.height ?? 24} onChange={(e) => set({ height: Number(e.target.value) })} /></Field>;
    case "footer": return f("text", "Why they receive this", "Leave empty to use the standard sentence.", true);
    default: return <p className="small sec">Nothing to set for this block.</p>;
  }
}

export function Studio({ id, onClose }: { id: string; onClose: () => void }) {
  const { t, lang } = useApp(); const qc = useQueryClient();
  const q = useQuery<any>({ queryKey: ["studio", id], queryFn: () => api(`/newsletters/${id}/design`), staleTime: Infinity });
  const tpl = useQuery<any>({ queryKey: ["studio", "templates"], queryFn: () => api("/newsletter-studio/templates") });
  const [blocks, setBlocks] = useState<Block[]>([]); const [meta, setMeta] = useState({ name: "", subject: "", subject_fr: "", preheader: "" }); const [design, setDesign] = useState<any>({});
  const [sel, setSel] = useState(0); const [dirty, setDirty] = useState(false); const [mobile, setMobile] = useState(false); const [pl, setPl] = useState<"en" | "fr">(lang === "fr" ? "fr" : "en");
  const [drag, setDrag] = useState<number | string | null>(null); const [html, setHtml] = useState(""); const [check, setCheck] = useState<any>(null); const [mail, setMail] = useState(""); const [note, setNote] = useState("");
  useEffect(() => { const d = q.data; if (d) { setBlocks(d.blocks); setMeta({ name: d.name, subject: d.subject, subject_fr: d.subject_fr, preheader: d.preheader }); setDesign(d.design); setCheck(d.check); } }, [q.data]);
  const live = useDebounced(JSON.stringify({ blocks, design, meta, pl }), 400);
  useEffect(() => { if (!q.data) return; const v = JSON.parse(live); api("/newsletter-studio/preview", { body: { blocks: v.blocks, design: v.design, subject: v.meta.subject, preheader: v.meta.preheader, language: v.pl } }).then((r: any) => { setHtml(r.html); setCheck(r.check); }, () => undefined); }, [live, q.data]);
  const edit = (f: (b: Block[]) => Block[]) => { setBlocks(f); setDirty(true); };
  const move = (from: number, to: number) => edit((b) => { const n = [...b]; const [x] = n.splice(from, 1); n.splice(Math.max(0, Math.min(n.length, to)), 0, x); return n; }), at = (k: string, i = blocks.length) => { edit((b) => [...b.slice(0, i), { ...FRESH[k] }, ...b.slice(i)]); setSel(i); };
  const save = useMutation({ mutationFn: () => api(`/newsletters/${id}/design`, { method: "PUT", body: { ...meta, blocks, design } }), onSuccess: (r: any) => { setDirty(false); setCheck(r.check); toast("Design saved"); qc.invalidateQueries({ queryKey: ["newsletters"] }); }, });
  const test = useMutation({ mutationFn: () => api(`/newsletters/${id}/test-send`, { body: { to: mail.trim(), language: pl } }), onSuccess: (r: any) => { setNote(r.message); qc.invalidateQueries({ queryKey: ["studio", "mailbox", id] }); } });
  const box = useQuery<any>({ queryKey: ["studio", "mailbox", id], queryFn: () => api(`/newsletter-studio/test-mailbox?newsletter_id=${id}`) });
  const saveTpl = useMutation({ mutationFn: (name: string) => api("/newsletter-studio/templates", { body: { name, blocks, design } }), onSuccess: () => { toast("Template saved"); qc.invalidateQueries({ queryKey: ["studio", "templates"] }); } });
  const apply = (key: string) => { const x = tpl.data?.items.find((i: any) => i.key === key); if (!x) return; if (blocks.length > 1 && !window.confirm(t("Replace the current design with this template?"))) return; edit(() => x.blocks.map((b: Block) => ({ ...b }))); if (x.design && Object.keys(x.design).length) setDesign({ ...design, ...x.design }); setSel(0); };
  const [gallery, setGallery] = useState(false); const [aiOpen, setAiOpen] = useState(false);
  const close = () => { if (dirty && !window.confirm(t("Close without saving your changes?"))) return; onClose(); };
  const b = blocks[sel];
  return (
    <Dialog title={`${t("Newsletter studio")}: ${meta.name}`} onClose={close} className="studio">
      {q.isLoading ? <p className="db sec">Loading…</p> : <>
        <div className="studio-top">
          <Field label="Name"><Input value={meta.name} maxLength={200} onChange={(e) => { setMeta({ ...meta, name: e.target.value }); setDirty(true); }} /></Field>
          <Field label="Subject (English)"><Input value={meta.subject} maxLength={300} onChange={(e) => { setMeta({ ...meta, subject: e.target.value }); setDirty(true); }} /></Field>
          <Field label="Subject (French)"><Input value={meta.subject_fr} maxLength={300} onChange={(e) => { setMeta({ ...meta, subject_fr: e.target.value }); setDirty(true); }} /></Field>
          <Field label="Preview line" hint="Shown after the subject in the inbox."><Input value={meta.preheader} maxLength={200} onChange={(e) => { setMeta({ ...meta, preheader: e.target.value }); setDirty(true); }} /></Field>
          <div className="row wrap" style={{ alignSelf: "end" }}><Button icon={Sparkles} onClick={() => setAiOpen(true)}>{t("Describe it with AI")}</Button><Button onClick={() => setGallery(true)}>{t("Browse {n} templates", { n: tpl.data?.items?.length ?? 35 })}</Button></div>
          <div className="row" style={{ alignSelf: "end" }}><Button kind="primary" busy={save.isPending} onClick={() => save.mutate()}>Save design</Button>{dirty && <Badge tone="warn">Unsaved changes</Badge>}</div>
        </div>
        <ErrorNote error={save.error} />
        <div className="studio-body">
          <nav aria-label={t("Add a block")} className="studio-pal stack g4"><h3 className="small">{t("Add a block")}</h3>
            {KINDS.map(([k, label, I]) => <button key={k} type="button" className="chip" draggable onDragStart={() => setDrag(k)} onDragEnd={() => setDrag(null)} onClick={() => at(k)}><I size={14} aria-hidden="true" />{t(label)}</button>)}
          </nav>
          <section className="studio-canvas" aria-label={t("Blocks")}>
            <ol className="stack g8" onDragOver={(e) => e.preventDefault()} onDrop={() => { if (typeof drag === "string") at(drag); setDrag(null); }}>
              {blocks.map((x, i) => (
                <li key={i} draggable onDragStart={() => setDrag(i)} onDragEnd={() => setDrag(null)} onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.stopPropagation(); if (typeof drag === "number") move(drag, i); else if (typeof drag === "string") at(drag, i); setDrag(null); }}
                  className={`studio-block${i === sel ? " on" : ""}`}>
                  <GripVertical size={16} aria-hidden="true" className="mut" />
                  <button type="button" className="grow link" style={{ textAlign: "left" }} aria-current={i === sel} onClick={() => setSel(i)}><b className="b">{t(KINDS.find((k) => k[0] === x.type)?.[1] ?? x.type)}</b><span className="small sec trunc" style={{ display: "block" }}>{summary(x) || "–"}</span></button>
                  <button type="button" className="icon" aria-label={t("Move up")} disabled={i === 0} onClick={() => { move(i, i - 1); setSel(i - 1); }}><ArrowUp size={14} /></button>
                  <button type="button" className="icon" aria-label={t("Move down")} disabled={i === blocks.length - 1} onClick={() => { move(i, i + 1); setSel(i + 1); }}><ArrowDown size={14} /></button>
                  <button type="button" className="icon" aria-label={t("Delete block")} onClick={() => { edit((bl) => bl.filter((_, j) => j !== i)); setSel(Math.max(0, i - 1)); }}><Trash2 size={14} /></button>
                </li>))}
            </ol>
            {!blocks.length && <p className="small sec">{t("Choose a template above, or add your first block.")}</p>}
          </section>
          <aside className="studio-props stack g16" aria-label={t("Block settings")}>
            {b ? <><h3 className="small">{t(KINDS.find((k) => k[0] === b.type)?.[1] ?? b.type)}</h3><Props b={b} set={(p) => edit((bl) => bl.map((x, i) => (i === sel ? { ...x, ...p } : x)))} /></> : <p className="small sec">{t("Select a block to change it.")}</p>}
            <details><summary>{t("Look and feel")}</summary><div className="stack g8">
              <Field label="Hospital name"><Input value={design.hospital ?? ""} maxLength={300} onChange={(e) => { setDesign({ ...design, hospital: e.target.value }); setDirty(true); }} /></Field>
              <Field label="Address in the footer"><Input value={design.address ?? ""} maxLength={300} onChange={(e) => { setDesign({ ...design, address: e.target.value }); setDirty(true); }} /></Field>
              <Field label="Logo address" hint="A picture on the web, starting with https://. Shown at the top of the email."><Input value={design.logo ?? ""} maxLength={1000} placeholder="https://" onChange={(e) => { setDesign({ ...design, logo: e.target.value }); setDirty(true); }} /></Field>
              <Field label="Brand colour" hint="White text is shown on it."><Input type="color" value={design.brand ?? "#0F766E"} onChange={(e) => { setDesign({ ...design, brand: e.target.value }); setDirty(true); }} /></Field>
            </div></details>
            <button type="button" className="link" onClick={() => { const n = window.prompt(t("Name for the template")); if (n?.trim()) saveTpl.mutate(n.trim()); }}>{t("Save as a template")}</button>
          </aside>
          <section className="studio-prev" aria-label={t("Preview")}>
            <div className="row wrap"><Select fit label="Show as" value={mobile ? "m" : "d"} opts={[["d", "Computer"], ["m", "Phone"]]} onChange={(e) => setMobile(e.target.value === "m")} /><Select fit label="Language" value={pl} opts={[["en", "English"], ["fr", "French"]]} onChange={(e) => setPl(e.target.value as "en" | "fr")} /></div>
            <iframe title={t("Newsletter preview")} sandbox="" srcDoc={html} style={{ width: mobile ? 360 : "100%", maxWidth: "100%", height: 520, border: "1px solid var(--line)", borderRadius: 8, background: "#fff", margin: "8px auto 0", display: "block" }} />
            {check && (check.errors.length > 0 || check.warnings.length > 0) && <ul className="stack g4 small" aria-label={t("Things to fix")} style={{ marginTop: 8 }}>{check.errors.map((e: string, i: number) => <li key={"e" + i}><Badge tone="bad">Fix</Badge> {e}</li>)}{check.warnings.map((e: string, i: number) => <li key={"w" + i}><Badge tone="warn">Check</Badge> {e}</li>)}</ul>}
            {check && !check.errors.length && !check.warnings.length && <p className="small" style={{ marginTop: 8 }}><Badge tone="ok">Ready</Badge> {t("No problems found.")}</p>}
            <section className="sect" style={{ marginTop: 12 }}><h3 className="small">{t("Send a test")}</h3>
              <form className="row wrap" onSubmit={(e) => { e.preventDefault(); if (dirty) { toast("Save the design first", true); return; } test.mutate(); }}>
                <Input aria-label={t("Staff email address")} type="email" required placeholder="name@hospital" value={mail} onChange={(e) => setMail(e.target.value)} /><Button type="submit" busy={test.isPending}>Send test</Button></form>
              <ErrorNote error={test.error} />{note && <Note tone="warn">{note}</Note>}
              {!!box.data?.items.length && <details><summary>{t("Test mailbox")} ({box.data.items.length})</summary><ul className="stack g4 small">{box.data.items.map((m: any) => <li key={m.id}><button type="button" className="link" onClick={() => setHtml(m.html)}>{m.subject}</button> <span className="mut num">{m.recipient} · {when(utc(m.created_at))}</span></li>)}</ul><p className="small sec">{t("These were kept here. Nobody received them.")}</p></details>}
            </section>
          </section>
        </div>
      </>}
      {aiOpen && <AiDraft design={design} onClose={() => setAiOpen(false)} onUse={(d) => { if (blocks.length > 1 && !window.confirm(t("Replace the current design with this draft?"))) return; edit(() => d.blocks); if (d.design) setDesign((x: any) => ({ ...x, ...d.design })); setMeta((m) => ({ ...m, subject: d.subject || m.subject, preheader: d.preheader || m.preheader })); setSel(0); setAiOpen(false); toast("Draft added. Check every detail and add your links."); }} />}
      {gallery && <TemplateGallery items={tpl.data?.items ?? []} onClose={() => setGallery(false)} onPick={(k) => { setGallery(false); apply(k); }} />}
    </Dialog>
  );
}

/** Addresses that never receive bulk email: unsubscribed, bounced, complained or blocked by staff. */
export function SuppressionList() {
  const { t } = useApp(); const qc = useQueryClient(); const [raw, setRaw] = useState(""); const find = useDebounced(raw.trim()); const [add, setAdd] = useState(false);
  const q = useQuery<any>({ queryKey: ["suppressions", find], queryFn: () => api(`/email-suppressions?limit=50${find ? `&q=${encodeURIComponent(find)}` : ""}`) });
  const done = () => qc.invalidateQueries({ queryKey: ["suppressions"] });
  const make = useMutation({ mutationFn: (v: Record<string, any>) => api("/email-suppressions", { body: { email: v.email, note: v.note } }), onSuccess: () => { toast("Added to the list"); setAdd(false); done(); } });
  const drop = useMutation({ mutationFn: (x: { id: string; why: string }) => api(`/email-suppressions/${x.id}/remove`, { body: { why: x.why } }), onSuccess: () => { toast("Removed from the list"); done(); }, onError: (e: any) => toast(e.message, true) });
  const c = q.data?.counts ?? {};
  return (
    <details className="panel" style={{ padding: 16 }}><summary className="b">{t("People who will not receive emails")} ({q.data?.total ?? "…"})</summary>
      <p className="small sec">{t("Unsubscribed")}: {c.unsubscribed ?? 0} · {t("Address bounced")}: {c.bounced ?? 0} · {t("Complaints")}: {c.complaint ?? 0} · {t("Added by staff")}: {c.manual ?? 0}</p>
      <div className="row wrap"><Input aria-label={t("Search addresses")} placeholder={t("Search addresses")} value={raw} onChange={(e) => setRaw(e.target.value)} /><Button onClick={() => setAdd(true)}>Add an address</Button></div>
      <ul className="divide">{(q.data?.items ?? []).map((s: any) => <li key={s.id} className="row wrap" style={{ padding: "8px 0" }}><span className="grow">{s.email}</span><Badge>{t({ unsubscribed: "Unsubscribed", bounced: "Address bounced", complaint: "Complaint", manual: "Added by staff" }[s.reason as string] ?? s.reason)}</Badge><span className="small mut">{s.source}</span>
        {s.reason === "manual" && <Button sm onClick={() => { const why = window.prompt(t("Why is this address being removed?")); if (why && why.trim().length >= 5) drop.mutate({ id: s.id, why: why.trim() }); }}>Remove</Button>}</li>)}</ul>
      {add && <Dialog drawer title={t("Add an address")} onClose={() => setAdd(false)}><form className="db stack g16" onSubmit={(e) => { e.preventDefault(); make.mutate(Object.fromEntries(new FormData(e.currentTarget))); }}>
        <Field label="Email address"><Input name="email" type="email" required autoFocus /></Field><Field label="Reason" hint="Kept with the entry."><Input name="note" maxLength={120} /></Field><ErrorNote error={make.error} />
        <div className="df"><Button onClick={() => setAdd(false)}>Cancel</Button><Button type="submit" kind="primary" busy={make.isPending}>Add</Button></div></form></Dialog>}
    </details>
  );
}


/** A gallery of ready-made designs. Each card is drawn from the template's own colours and blocks, so what you see is the starting point you get. */
function TemplateGallery({ items, onClose, onPick }: { items: any[]; onClose: () => void; onPick: (key: string) => void }) {
  const { t } = useApp(); const [layout, setLayout] = useState(""); const [palette, setPalette] = useState("");
  const layouts = [...new Map(items.filter((i) => i.layout).map((i) => [i.layout, i.name.split(",")[0]])).entries()], palettes = [...new Map(items.filter((i) => i.palette).map((i) => [i.palette, i.name.split(", ").slice(1).join(", ")])).entries()];
  const shown = items.filter((i) => (!layout || i.layout === layout) && (!palette || i.palette === palette));
  return (
    <Dialog title="Choose a template" onClose={onClose} className="gallery">
      <div className="db stack g16">
        <div className="row wrap">
          <Select fit label="Layout" value={layout} opts={[["", "All layouts"], ...layouts.map(([k, n]): [string, string] => [k as string, n as string])]} onChange={(e) => setLayout(e.target.value)} />
          <Select fit label="Colours" value={palette} opts={[["", "All colours"], ...palettes.map(([k, n]): [string, string] => [k as string, n as string])]} onChange={(e) => setPalette(e.target.value)} />
          <span className="small sec">{t("{n} templates", { n: shown.length })}</span>
        </div>
        <ul className="tplgrid">{shown.map((x) => { const d = x.design ?? {}; const head = x.blocks.find((b: Block) => b.type === "header"); return (
          <li key={x.key}><button type="button" className="tplcard" onClick={() => onPick(x.key)} aria-label={`${x.name}. ${x.description}`}>
            <span className="tplpage" style={{ background: d.background ?? "#EEF4F8" }}><span className="tplmail">
              <span className="tplhead" style={{ background: d.brand ?? "#0B5F80" }}><i className="tpllogo" /><b>{head?.text ?? ""}</b></span>
              <span className="tplbody"><i /><i /><i className="s" />{x.blocks.some((b: Block) => b.type === "columns") && <span className="tplcols" style={{ background: d.accent }}><i /><i /></span>}</span>
              {x.blocks.some((b: Block) => b.type === "button") && <span className="tplbtn" style={{ background: d.brand ?? "#0B5F80" }} />}
            </span></span>
            <span className="tplname">{x.name}</span></button></li>); })}</ul>
      </div>
    </Dialog>
  );
}


/** Asks the chosen AI provider for a first draft from a description. Only this description is sent: never patient records. Nothing is sent to patients from here. */
function AiDraft({ onClose, onUse, design }: { onClose: () => void; onUse: (d: any) => void; design: any }) {
  const { t, lang } = useApp(); const [text, setText] = useState(""); const [language, setLanguage] = useState<"en" | "fr">(lang === "fr" ? "fr" : "en");
  const srcs = useQuery<any>({ queryKey: ["studio", "picture-sources"], queryFn: () => api("/newsletter-studio/picture-sources"), staleTime: 600000 });
  const [pictures, setPictures] = useState("");
  const kind = pictures || (srcs.data?.stock ? "stock" : srcs.data?.ai ? "ai" : "samples");
  const go = useMutation({ mutationFn: () => api("/newsletter-studio/ai-draft", { body: { description: text.trim(), language, pictures: kind, design: { brand: design?.brand, accent: design?.accent, background: design?.background } } }) });
  const d = go.data as any;
  return (
    <Dialog title="Describe your newsletter" onClose={onClose}>
      <div className="db stack g16">
        <Note tone="warn">{t("Only the description below is sent to your AI provider. Do not type patient names, phone numbers or health details. The AI can make mistakes: read every line before you send.")}</Note>
        <Field label="What should it say?" hint="For example: a friendly reminder about a free glaucoma screening day for adults over 40, with two tips to protect your eyes."><Textarea rows={5} maxLength={1500} value={text} onChange={(e) => setText(e.target.value)} /></Field>
        <Field label="Language"><Select value={language} opts={[["en", "English"], ["fr", "Français"]]} onChange={(e) => setLanguage(e.target.value as "en" | "fr")} /></Field>
        <Field label="Pictures" hint={srcs.data?.stock || srcs.data?.ai ? "The AI chooses a picture for each section. Your colours are sent with the description." : "Real photographs need a photo service key on the server (PEXELS_API_KEY). Until then the built-in drawings are used."}>
          <Select value={kind} opts={[...(srcs.data?.stock ? [["stock", "Real photographs"]] : []), ...(srcs.data?.ai ? [["ai", "Pictures made by AI"]] : []), ["samples", "Built-in drawings"], ["none", "No pictures"]] as [string, string][]} onChange={(e) => setPictures(e.target.value)} /></Field>
        {go.error && <ErrorNote error={go.error} />}
        {d && <div className="stack g8"><p className="small sec">{t("Draft by {x}.", { x: `${d.provider} ${d.model}` })}{d.external ? ` ${t("The description left this server.")}` : ""}</p>
          <p><b>{d.subject}</b></p>{d.design && <p className="row small sec">{t("Colours from your description")}{Object.values(d.design as Record<string, string>).map((c, i) => <span key={i} title={c} style={{ width: 18, height: 18, borderRadius: 4, background: c, border: "1px solid var(--line)" }} />)}</p>}<ol className="small stack g4" style={{ margin: 0, paddingLeft: 18 }}>{d.blocks.map((b: any, i: number) => <li key={i}><span className="mut">{b.type}</span> {b.type === "image" ? <img src={b.url} alt={b.alt} width={160} style={{ display: "block", borderRadius: 6, marginTop: 4 }} /> : (b.text ?? b.label ?? (b.columns ?? []).join(" | "))}</li>)}</ol>{!!d.credits?.length && <p className="small sec">{d.credits.join(" · ")}</p>}</div>}
        <div className="row wrap"><Button kind="primary" busy={go.isPending} disabled={text.trim().length < 10} onClick={() => go.mutate()}>{t(d ? "Make another" : "Write a draft")}</Button>{d && <Button onClick={() => onUse(d)}>{t("Use this draft")}</Button>}<Button kind="quiet" onClick={onClose}>{t("Cancel")}</Button></div>
      </div>
    </Dialog>
  );
}
