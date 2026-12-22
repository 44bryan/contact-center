import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { utc, when } from "../lib/format";
import { Badge, Button, failed, Note, Skeleton, Textarea, toast } from "./ui";

const LIST = [["main_enquiries", "Main enquiries"], ["information_provided", "Information provided"], ["pending_requests", "Pending requests"], ["actions_completed", "Actions completed"], ["recommended_follow_up", "Recommended follow-up"]] as const;
const TRIGGER: Record<string, string> = { handover: "At handover", closing: "At closing", manual: "Written on request", regenerated: "Made again", edited: "Edited by staff" };

/** The saved summary of one conversation: structured parts, who or what wrote it, and every earlier version. */
export function SavedSummary({ id }: { id: string }) {
  const { t, can } = useApp(); const qc = useQueryClient();
  const [history, setHistory] = useState(false), [editing, setEditing] = useState(false), [draft, setDraft] = useState<any>(null);
  const q = useQuery({ queryKey: ["summary", id, history], queryFn: () => api(`/conversations/${id}/summary?include_history=${history}`) });
  const reply = can("conversations.reply");
  const done = () => { qc.invalidateQueries({ queryKey: ["summary", id] }); setEditing(false); };
  const regen = useMutation({ mutationFn: () => api(`/conversations/${id}/summary/regenerate`, { method: "POST" }), onSuccess: () => { toast("Summary made again"); done(); }, onError: failed });
  const save = useMutation({ mutationFn: () => api(`/conversations/${id}/summary`, { method: "PUT", body: { sections: draft.sections, narrative: draft.narrative } }), onSuccess: () => { toast("Summary saved"); done(); }, onError: failed });
  const s = q.data?.current;
  const start = () => { setDraft({ sections: JSON.parse(JSON.stringify(s.sections)), narrative: s.narrative }); setEditing(true); };
  const lines = (v: string[]) => v.join("\n"), unlines = (v: string) => v.split("\n").map((x) => x.trim()).filter(Boolean);
  return (
    <section className="sect" aria-label={t("Conversation summary")}>
      <h3>{t("Summary")}</h3>
      {q.isLoading ? <Skeleton n={3} /> : !s ? <p className="small sec">{t("No summary yet. One is made when a patient is passed to staff and when the conversation is resolved.")}</p> : <>
        <div className="row wrap g4" style={{ marginBottom: 6 }}>
          <Badge tone={s.generated_by === "staff" ? "ok" : ""}>{t(s.generated_by === "ai" ? "Written by an AI model" : s.generated_by === "staff" ? "Edited by staff" : "Made from the record by fixed rules")}</Badge>
          <span className="cap mut">{t(TRIGGER[s.trigger] ?? s.trigger)} · {t("version {n}", { n: s.version })} · {when(utc(s.updated_at))}{s.model ? ` · ${s.provider} ${s.model}` : ""}</span>
        </div>
        <Note>{t("A working note for staff. It is not verified clinical information. Check it against the conversation.")}</Note>
        {editing ? <div className="stack g8" style={{ marginTop: 8 }}>
          <label className="small">{t("Reason for contact")}<Textarea rows={2} value={draft.sections.reason_for_contact} onChange={(e) => setDraft({ ...draft, sections: { ...draft.sections, reason_for_contact: e.target.value } })} /></label>
          {LIST.map(([k, l]) => <label className="small" key={k}>{t(l)} <span className="cap mut">({t("one per line")})</span><Textarea rows={2} value={lines(draft.sections[k])} onChange={(e) => setDraft({ ...draft, sections: { ...draft.sections, [k]: unlines(e.target.value) } })} /></label>)}
          <label className="small">{t("Escalation reason")}<Textarea rows={1} value={draft.sections.escalation_reason} onChange={(e) => setDraft({ ...draft, sections: { ...draft.sections, escalation_reason: e.target.value } })} /></label>
          <div className="row g8"><Button kind="primary" busy={save.isPending} onClick={() => save.mutate()}>Save as a new version</Button><Button onClick={() => setEditing(false)}>Cancel</Button></div>
        </div> : <div className="stack g4" style={{ marginTop: 8 }}>
          {s.narrative && <p className="small" style={{ whiteSpace: "pre-wrap" }}>{s.narrative}</p>}
          <p className="small"><b className="b">{t("Reason for contact")}:</b> {s.sections.reason_for_contact}</p>
          {LIST.map(([k, l]) => s.sections[k]?.length ? <div key={k}><b className="b small">{t(l)}</b><ul className="small" style={{ margin: "2px 0 0 16px" }}>{s.sections[k].map((x: string, i: number) => <li key={i}>{x}</li>)}</ul></div> : null)}
          <p className="small"><b className="b">{t("Escalation reason")}:</b> {t(s.sections.escalation_reason)}</p>
        </div>}
      </>}
      {!editing && <div className="row wrap g8" style={{ marginTop: 8 }}>
        {reply && <Button sm busy={regen.isPending} onClick={() => regen.mutate()}>{s ? "Make it again" : "Make a summary"}</Button>}
        {reply && s && <Button sm onClick={start}>Edit</Button>}
        {q.data?.versions > 1 && <Button sm kind="quiet" aria-expanded={history} onClick={() => setHistory(!history)}>{history ? "Hide earlier versions" : t("Earlier versions ({n})", { n: q.data.versions - 1 })}</Button>}
      </div>}
      {history && q.data?.history?.map((h: any) => <details key={h.id} style={{ marginTop: 6 }}><summary className="small">{t("Version {n}", { n: h.version })} · {t(TRIGGER[h.trigger] ?? h.trigger)} · {when(utc(h.created_at))}{h.created_by ? ` · ${h.created_by}` : ""}</summary>
        <p className="small" style={{ whiteSpace: "pre-wrap" }}>{h.sections.reason_for_contact}{"\n"}{(h.sections.pending_requests ?? []).join("\n")}</p></details>)}
    </section>
  );
}
