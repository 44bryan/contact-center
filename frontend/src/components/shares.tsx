/** Share a location, a contact, a poll or an event in a chat; star messages; see starred messages.
 *  Meta's WhatsApp Business API has no native poll or event message, so those are clear text and a patient answers a poll by replying with a number. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MapPin, Plus, Star, Trash2 } from "lucide-react";
import { useState } from "react";
import { Button, Dialog, Field, Input, Note, Textarea, failed, toast } from "./ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";

export type ShareKind = "location" | "contact" | "poll" | "event";
const TITLE: Record<ShareKind, string> = { location: "Share a location", contact: "Share a contact", poll: "Create a poll", event: "Share an event" };

export function ShareDialog({ kind, id, note, onClose, onDone }: { kind: ShareKind; id: string; note: boolean; onClose: () => void; onDone: () => void }) {
  const { t } = useApp(); const [f, setF] = useState<Record<string, string>>({}); const [opts, setOpts] = useState(["", ""]); const set = (k: string, v: string) => setF((x) => ({ ...x, [k]: v }));
  const [key] = useState(() => `share-${Math.random().toString(36).slice(2)}${Date.now()}`);
  const here = () => navigator.geolocation?.getCurrentPosition((p) => { set("lat", p.coords.latitude.toFixed(6)); set("lng", p.coords.longitude.toFixed(6)); }, () => toast("Your position could not be read. Type the numbers instead."));
  const send = useMutation({ mutationFn: () => api(`/conversations/${id}/share`, { body: { kind, note, idempotency_key: key, data: kind === "poll" ? { question: f.question, options: opts } : kind === "location" ? { ...f, lat: Number(f.lat), lng: Number(f.lng) } : f } }), onSuccess: () => { onDone(); onClose(); }, onError: failed });
  return (
    <Dialog title={TITLE[kind]} onClose={onClose} foot={<><Button onClick={onClose}>Cancel</Button><Button kind="primary" busy={send.isPending} onClick={() => send.mutate()}>{note ? "Add as note" : "Send"}</Button></>}>
      <div className="db stack g12">
        {kind === "location" && <>
          <Field label="Place name"><Input value={f.name ?? ""} onChange={(e) => set("name", e.target.value)} placeholder="MICEI, Yaoundé" /></Field>
          <Field label="Address (optional)"><Input value={f.address ?? ""} onChange={(e) => set("address", e.target.value)} /></Field>
          <div className="row g8"><Field label="Latitude"><Input inputMode="decimal" value={f.lat ?? ""} onChange={(e) => set("lat", e.target.value)} /></Field><Field label="Longitude"><Input inputMode="decimal" value={f.lng ?? ""} onChange={(e) => set("lng", e.target.value)} /></Field></div>
          {!!navigator.geolocation && <div><Button icon={MapPin} onClick={here}>Use my current position</Button></div>}
          <p className="small sec">{t("The patient receives the place and a map link. It is sent as text; a native map pin is not connected yet.")}</p>
        </>}
        {kind === "contact" && <>
          <Field label="Name"><Input value={f.name ?? ""} onChange={(e) => set("name", e.target.value)} placeholder="Front desk" /></Field>
          <Field label="Phone number"><Input inputMode="tel" value={f.phone ?? ""} onChange={(e) => set("phone", e.target.value)} placeholder="+237 6 77 00 00 00" /></Field>
          <p className="small sec">{t("Share only numbers that are meant to be public, such as the hospital's own lines. Do not share another patient's number.")}</p>
        </>}
        {kind === "poll" && <>
          <Field label="Question"><Input value={f.question ?? ""} onChange={(e) => set("question", e.target.value)} placeholder="Which day suits you for the screening?" /></Field>
          {opts.map((o, i) => <div key={i} className="row g8"><span className="grow"><Field label={`${t("Answer")} ${i + 1}`}><Input value={o} onChange={(e) => setOpts(opts.map((x, j) => (j === i ? e.target.value : x)))} /></Field></span>{opts.length > 2 && <Button sm icon={Trash2} onClick={() => setOpts(opts.filter((_, j) => j !== i))} title={t("Remove answer")}><span className="sr">{t("Remove answer")}</span></Button>}</div>)}
          {opts.length < 8 && <div><Button sm icon={Plus} onClick={() => setOpts([...opts, ""])}>Add an answer</Button></div>}
          <Note>{t("WhatsApp has no poll for business accounts. The patient answers by replying with the number, and answers are counted here.")}</Note>
        </>}
        {kind === "event" && <>
          <Field label="Title"><Input value={f.title ?? ""} onChange={(e) => set("title", e.target.value)} placeholder="Free eye screening day" /></Field>
          <div className="row g8"><Field label="Starts"><Input value={f.start ?? ""} onChange={(e) => set("start", e.target.value)} placeholder="Saturday 14 March, 09:00" /></Field><Field label="Ends (optional)"><Input value={f.end ?? ""} onChange={(e) => set("end", e.target.value)} placeholder="13:00" /></Field></div>
          <Field label="Place (optional)"><Input value={f.place ?? ""} onChange={(e) => set("place", e.target.value)} /></Field>
          <Field label="Note (optional)"><Textarea value={f.note ?? ""} onChange={(e) => set("note", e.target.value)} /></Field>
          <p className="small sec">{t("WhatsApp has no event invitation for business accounts, so it is sent as a clear message.")}</p>
        </>}
      </div>
    </Dialog>
  );
}

/** Poll results under a poll message. */
export function PollResult({ share }: { share: any }) {
  const { t } = useApp(); const votes = Object.values(share.votes ?? {}) as number[]; if (!votes.length) return <p className="small sec">{t("No answers yet.")}</p>;
  return <ul className="small" aria-label={t("Poll answers")} style={{ margin: "4px 0 0", paddingLeft: 16 }}>{share.options.map((o: string, i: number) => <li key={i}>{o}: <b className="b">{votes.filter((v) => v === i + 1).length}</b></li>)}</ul>;
}

export function StarButton({ m }: { m: any }) {
  const { t } = useApp(); const qc = useQueryClient(); const [on, setOn] = useState(!!m.starred);
  const flip = useMutation({ mutationFn: () => api(`/messages/${m.id}/${on ? "unstar" : "star"}`, { method: "POST" }), onSuccess: () => { setOn(!on); qc.invalidateQueries({ queryKey: ["starred"] }); }, onError: failed });
  const label = t(on ? "Remove star" : "Star this message");
  return <button type="button" className="chip starbtn" aria-pressed={on} aria-label={label} title={label} disabled={flip.isPending} onClick={() => flip.mutate()}><Star size={13} aria-hidden="true" fill={on ? "currentColor" : "none"} /></button>;
}

export function StarredList({ onClose, onOpen }: { onClose: () => void; onOpen: (conversationId: string) => void }) {
  const { t } = useApp(); const q = useQuery<any>({ queryKey: ["starred"], queryFn: () => api("/messages/starred") }); const items: any[] = q.data?.items ?? [];
  return (
    <Dialog title="Starred messages" onClose={onClose}>
      <div className="db stack g8">
        {q.isSuccess && !items.length && <p className="sec">{t("Nothing starred yet. Use the star under a message to find it here.")}</p>}
        <ul className="divide" style={{ maxHeight: 360, overflow: "auto" }}>{items.map((m) => <li key={m.id}><button type="button" className="opt" onClick={() => { onOpen(m.conversation_id); onClose(); }}><b className="b">{m.patient}</b><span className="small sec trunc" style={{ display: "block" }}>{m.body}</span></button></li>)}</ul>
      </div>
    </Dialog>
  );
}
