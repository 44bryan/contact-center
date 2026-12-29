/** Patient surveys with the hospital's own questions. Answers are anonymous; the link is sent through campaigns, newsletters or WhatsApp broadcasts. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardList, Copy, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Dialog, failed, Field, IconButton, Input, Note, Panel, Select, Table, Textarea, ask, toast } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";

const KINDS: [string, string][] = [["rating", "Rating from 1 to 5"], ["yesno", "Yes or no"], ["choice", "Choose one answer"], ["text", "Free text"]];
type Q = { kind: string; text: string; text_fr: string; required: boolean; options: { en: string; fr: string }[] };
const blankQ = (): Q => ({ kind: "rating", text: "", text_fr: "", required: false, options: [{ en: "", fr: "" }, { en: "", fr: "" }] });

function Editor({ id, onClose }: { id?: string; onClose: () => void }) {
  const { t } = useApp(); const qc = useQueryClient();
  const [f, setF] = useState<any>({ title: "", title_fr: "", intro: "", intro_fr: "", thanks: "", thanks_fr: "", questions: [blankQ()] }); const [ready, setReady] = useState(!id);
  useQuery({ queryKey: ["survey", id], enabled: !!id, queryFn: async () => { const r = await api(`/surveys/${id}`); setF(r); setReady(true); return r; } });
  const save = useMutation({
    mutationFn: () => { const body = { ...f, questions: f.questions.map((q: Q) => ({ ...q, options: q.kind === "choice" ? q.options.filter((o) => o.en.trim()) : [] })) }; return id ? api(`/surveys/${id}`, { method: "PUT", body }) : api("/surveys", { body }); },
    onSuccess: () => { toast("Survey saved"); qc.invalidateQueries({ queryKey: ["surveys"] }); onClose(); }, onError: failed,
  });
  const q = (i: number, patch: Partial<Q>) => setF((x: any) => ({ ...x, questions: x.questions.map((a: Q, j: number) => (j === i ? { ...a, ...patch } : a)) }));
  if (!ready) return null;
  return (
    <Dialog drawer title={id ? "Edit survey" : "New survey"} onClose={onClose}>
      <div className="stack g12">
        <Note>{t("Write questions about the visit or the service. Do not ask for medical details. Answers are anonymous: no name or number is kept with them.")}</Note>
        <div className="grid c2"><Field label="Title"><Input value={f.title} maxLength={200} onChange={(e) => setF({ ...f, title: e.target.value })} /></Field><Field label="Title (French)"><Input value={f.title_fr} maxLength={200} onChange={(e) => setF({ ...f, title_fr: e.target.value })} /></Field></div>
        <div className="grid c2"><Field label="Introduction"><Textarea rows={2} value={f.intro} onChange={(e) => setF({ ...f, intro: e.target.value })} /></Field><Field label="Introduction (French)"><Textarea rows={2} value={f.intro_fr} onChange={(e) => setF({ ...f, intro_fr: e.target.value })} /></Field></div>
        {f.questions.map((x: Q, i: number) => (
          <fieldset key={i} className="stack g8" style={{ border: "1px solid var(--line)", borderRadius: 10, padding: 12 }}>
            <legend className="b">{t("Question {n}", { n: i + 1 })}</legend>
            <div className="grid c2"><Field label="Type"><Select value={x.kind} opts={KINDS} onChange={(e) => q(i, { kind: e.target.value })} /></Field>
              <label className="row" style={{ alignSelf: "end" }}><input type="checkbox" checked={x.required} onChange={(e) => q(i, { required: e.target.checked })} /> {t("Must be answered")}</label></div>
            <div className="grid c2"><Field label="Question"><Input value={x.text} maxLength={300} onChange={(e) => q(i, { text: e.target.value })} /></Field><Field label="Question (French)"><Input value={x.text_fr} maxLength={300} onChange={(e) => q(i, { text_fr: e.target.value })} /></Field></div>
            {x.kind === "choice" && <div className="stack g4">{x.options.map((o, k) => <div key={k} className="grid c2"><Input aria-label={t("Answer {n}", { n: k + 1 })} placeholder={t("Answer {n}", { n: k + 1 })} value={o.en} onChange={(e) => q(i, { options: x.options.map((p, j) => (j === k ? { ...p, en: e.target.value } : p)) })} />
              <Input aria-label={t("Answer {n} (French)", { n: k + 1 })} placeholder={t("Answer {n} (French)", { n: k + 1 })} value={o.fr} onChange={(e) => q(i, { options: x.options.map((p, j) => (j === k ? { ...p, fr: e.target.value } : p)) })} /></div>)}
              {x.options.length < 10 && <Button sm onClick={() => q(i, { options: [...x.options, { en: "", fr: "" }] })}>{t("Add an answer")}</Button>}</div>}
            {f.questions.length > 1 && <div><Button sm kind="quiet" icon={Trash2} onClick={() => setF({ ...f, questions: f.questions.filter((_: Q, j: number) => j !== i) })}>{t("Remove this question")}</Button></div>}
          </fieldset>))}
        {f.questions.length < 20 && <Button icon={Plus} onClick={() => setF({ ...f, questions: [...f.questions, blankQ()] })}>{t("Add a question")}</Button>}
        <div className="grid c2"><Field label="Thank-you message"><Input value={f.thanks} maxLength={1000} onChange={(e) => setF({ ...f, thanks: e.target.value })} /></Field><Field label="Thank-you message (French)"><Input value={f.thanks_fr} maxLength={1000} onChange={(e) => setF({ ...f, thanks_fr: e.target.value })} /></Field></div>
        <div className="row"><Button kind="primary" busy={save.isPending} disabled={f.title.trim().length < 3 || f.questions.some((x: Q) => x.text.trim().length < 3)} onClick={() => save.mutate()}>{t("Save")}</Button><Button kind="quiet" onClick={onClose}>{t("Cancel")}</Button></div>
      </div>
    </Dialog>
  );
}

function Results({ id, onClose }: { id: string; onClose: () => void }) {
  const { t } = useApp(); const q = useQuery<any>({ queryKey: ["survey-results", id], queryFn: () => api(`/surveys/${id}/results`) }); const d = q.data;
  return (
    <Dialog drawer title={d ? `${d.title}` : "Results"} onClose={onClose}>
      {!d ? null : !d.responses ? <p>{t("No answers yet.")}</p> : <div className="stack g16"><p className="b">{t("{n} answers", { n: d.responses })}</p>
        {d.items.map((i: any) => <section key={i.id} className="stack g4"><h3 className="b">{i.text}</h3><p className="small sec">{t("{n} answered", { n: i.answered })}</p>
          {i.kind === "rating" && <p>{t("Average")}: <b>{i.average ?? "–"}</b> / 5 · {[5, 4, 3, 2, 1].map((k) => `${k}★ ${i.counts[k]}`).join(" · ")}</p>}
          {i.kind === "yesno" && <p>{t("Yes")}: <b>{i.yes}</b> · {t("No")}: <b>{i.no}</b></p>}
          {i.kind === "choice" && <ul style={{ margin: 0, paddingLeft: 18, listStyleType: "disc" }}>{i.options.map((o: any, k: number) => <li key={k}>{o.label}: <b>{o.count}</b></li>)}</ul>}
          {i.kind === "text" && <ul style={{ margin: 0, paddingLeft: 18, listStyleType: "disc" }}>{i.texts.map((x: string, k: number) => <li key={k}>{x}</li>)}</ul>}</section>)}</div>}
    </Dialog>
  );
}

export function Surveys() {
  const { t, can } = useApp(); const qc = useQueryClient(); const man = can("campaigns.manage") || can("settings.manage");
  const [edit, setEdit] = useState<string | null | undefined>(undefined); const [res, setRes] = useState("");
  const q = useQuery<any>({ queryKey: ["surveys"], queryFn: () => api("/surveys") }); const list: any[] = q.data?.items ?? [];
  const done = () => qc.invalidateQueries({ queryKey: ["surveys"] });
  const status = useMutation({ mutationFn: (v: { id: string; status: string }) => api(`/surveys/${v.id}/status`, { body: { status: v.status } }), onSuccess: done, onError: failed });
  const del = useMutation({ mutationFn: (id: string) => api(`/surveys/${id}`, { method: "DELETE" }), onSuccess: () => { toast("Deleted"); done(); }, onError: failed });
  const copy = async (s: any) => { try { await navigator.clipboard.writeText(s.link); toast("Link copied"); } catch { toast("Copy the link from the list", true); } };
  return (
    <>
      <Panel title="Surveys" sub="Your own questions, answered on a link" acts={man && <Button kind="primary" icon={Plus} onClick={() => setEdit(null)}>{t("New survey")}</Button>} flush q={q}
        empty={!!q.data && !list.length && { icon: ClipboardList, title: "No surveys yet", text: "Write your own questions, open the survey, then send its link to patients." }}>
        <Table caption="Surveys" rows={list} rowKey={(s: any) => s.id} cols={[
          { h: "Survey", c: "main", s: (s: any) => s.title, v: (s: any) => s.title },
          { h: "State", s: (s: any) => s.status, v: (s: any) => <Badge tone={s.status === "open" ? "ok" : ""}>{t(s.status === "open" ? "Open" : s.status === "closed" ? "Closed" : "Draft")}</Badge> },
          { h: "Answers", s: (s: any) => s.responses, v: (s: any) => s.responses },
          { h: "", c: "ac", v: (s: any) => <div className="acts"><Button sm onClick={() => setRes(s.id)}>{t("Results")}</Button>
            {s.status === "open" && <Button sm icon={Copy} onClick={() => copy(s)}>{t("Copy link")}</Button>}
            {man && s.status !== "open" && <Button sm onClick={() => status.mutate({ id: s.id, status: "open" })}>{t("Open")}</Button>}
            {man && s.status === "open" && <Button sm onClick={() => status.mutate({ id: s.id, status: "closed" })}>{t("Close")}</Button>}
            {man && !s.responses && <Button sm kind="quiet" onClick={() => setEdit(s.id)}>{t("Edit")}</Button>}
            {man && !s.responses && s.status !== "open" && <IconButton icon={Trash2} label={t("Delete")} onClick={async () => { if (await ask({ title: "Delete this survey?", text: "It has no answers.", yes: "Delete", danger: true })) del.mutate(s.id); }} />}</div> }]} />
      </Panel>
      <Note>{t("How to send it: open the survey, copy its link, and put the link in a campaign, a newsletter or a WhatsApp broadcast. Those already respect consent and approval, and they say “simulated” until real sending is switched on. The link works for anyone who has it, so share it only with patients.")}</Note>
      {edit !== undefined && <Editor id={edit ?? undefined} onClose={() => setEdit(undefined)} />}
      {res && <Results id={res} onClose={() => setRes("")} />}
    </>
  );
}
