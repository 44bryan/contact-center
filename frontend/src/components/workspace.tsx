import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Lightbulb } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { words } from "../lib/format";
import { deptName, useDepartments } from "./records";
import { Button, failed, Field, KV, LoadError, Select, Skeleton, toast } from "./ui";

const AVAILABILITY: Record<string, string> = { available: "Available", busy: "Busy", away: "Away", offline: "Offline", in_call: "In a call" };
const PRIORITY: [string, string][] = [["low", "Low"], ["normal", "Normal"], ["high", "High"], ["urgent", "Urgent"]];
const useAssist = (id: string, on: boolean) => useQuery({ queryKey: ["assist", id], queryFn: () => api(`/conversations/${id}/assist`), enabled: on, staleTime: 0 });

/** Who handles the conversation, how urgent it is, and what happened so far. */
export function Handover({ c }: { c: any }) {
  const { t, lang, user, can } = useApp(); const qc = useQueryClient();
  const staff = useQuery({ queryKey: ["assignees"], queryFn: () => api("/assignees"), refetchInterval: 30000 });
  const deps = useDepartments(can("services.view", "appointments.view", "tickets.view"));
  const assist = useAssist(c.id, true), s = assist.data?.summary;
  const move = useMutation({
    mutationFn: (body: Record<string, string | null>) => api(`/conversations/${c.id}/route`, { body }),
    onSuccess: () => toast("Conversation updated"), onError: failed,
    onSettled: () => { for (const k of [["conversations"], ["conversation", c.id], ["waiting"], ["assist", c.id]]) qc.invalidateQueries({ queryKey: k }); },
  });
  const closed = c.status === "resolved" || c.status === "closed";
  const locked = closed || move.isPending || (!!c.assigned_user_id && c.assigned_user_id !== user!.id && !can("sla.supervise"));
  const people: [string, string][] = (staff.data?.items ?? []).map((u: any) => [u.id, `${u.full_name} (${t(AVAILABILITY[u.availability] ?? "Offline")})`]);
  return (
    <section className="sect"><h3>{t("Handover")}</h3>
      {!closed && <div className="stack g8" style={{ marginBottom: 12 }}>
        <Field label="Assigned to"><Select raw opts={[["", t("Nobody")], ...people]} value={c.assigned_user_id ?? ""} disabled={locked} onChange={(e) => move.mutate({ user_id: e.target.value || null })} /></Field>
        <Field label="Priority"><Select opts={PRIORITY} value={c.priority} disabled={locked} onChange={(e) => move.mutate({ priority: e.target.value })} /></Field>
        {!!deps.data?.items?.length && <Field label="Department"><Select raw opts={[["", t("Not set")], ...deps.data.items.filter((d: any) => d.is_active).map((d: any): [string, string] => [d.id, deptName(d, lang)])]} value={c.department_id ?? ""} disabled={locked} onChange={(e) => move.mutate({ department_id: e.target.value || null })} /></Field>}
      </div>}
      {assist.isLoading ? <Skeleton n={3} /> : assist.error ? <LoadError q={assist} /> : s && <>
        <KV rows={[["Patient messages", s.patient_messages], ["AI replies", s.ai_replies], ["Staff replies", s.staff_replies], !!s.reasons.length && ["Why passed to staff", s.reasons.map((r: string) => t(words(r))).join(", ")]]} />
        <Summary id={c.id} />
        {!!s.recent.length && <><p className="cap mut" style={{ marginTop: 8 }}>{t("Latest from the patient")}</p><ul className="stack g4">{s.recent.map((m: string, i: number) => <li key={i} className="small sec">{m}</li>)}</ul></>}
      </>}
    </section>
  );
}

function Summary({ id }: { id: string }) {
  const { t, can } = useApp();
  const make = useMutation({ mutationFn: () => api(`/conversations/${id}/assist/draft`, { body: { kind: "summary" } }), onError: failed });
  if (!can("conversations.reply")) return null;
  const d = make.data;
  return <div className="stack g4" style={{ marginTop: 8 }}><div><Button sm busy={make.isPending} onClick={() => make.mutate()}>Summarise</Button></div>
    {d && <><p className="cap mut">{t(d.generated_by === "ai" ? "Written by an AI model. Check it." : "Put together from the record by fixed rules, not by AI.")}</p><p className="small" style={{ whiteSpace: "pre-wrap" }}>{d.text}</p></>}</div>;
}

/** Passages from published documents that match the patient's last message. Choosing one only fills the reply box. */
export function SuggestedReplies({ id, onPick }: { id: string; onPick: (text: string) => void }) {
  const { t } = useApp(); const box = useRef<HTMLSpanElement>(null);
  const [open, setOpen] = useState(false); const q = useAssist(id, open);
  useEffect(() => {
    if (!open) return;
    const away = (e: MouseEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", away); return () => document.removeEventListener("mousedown", away);
  }, [open]);
  const list: any[] = q.data?.suggestions ?? [];
  const draft = useMutation({ mutationFn: () => api(`/conversations/${id}/assist/draft`, { body: { kind: "reply" } }), onSuccess: (d) => { onPick(d.text); setOpen(false); toast("Draft placed in the reply box. Check it before sending."); }, onError: failed });
  return (
    <span className="pop" ref={box} onKeyDown={(e) => { if (e.key === "Escape") setOpen(false); }}>
      <Button kind="quiet" icon={Lightbulb} aria-expanded={open} onClick={() => setOpen(!open)}>Suggested replies</Button>
      {open && <div className="popbox" role="group" aria-label={t("Suggested replies")}>
        <div style={{ padding: "8px 14px" }}><Button sm busy={draft.isPending} onClick={() => draft.mutate()}>Draft a reply</Button></div>
        {q.isFetching ? <Skeleton n={3} /> : q.error ? <LoadError q={q} /> : !list.length ? <p className="small sec" style={{ padding: 14 }}>{t("No published document answers the last message.")}</p>
          : list.map((x) => <button key={x.document_id} type="button" onClick={() => { onPick(x.text); setOpen(false); }}><b className="b">{x.source}</b><span className="small sec" style={{ display: "block" }}>{x.text.slice(0, 180)}</span></button>)}
      </div>}
    </span>
  );
}
