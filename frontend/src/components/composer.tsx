/** The chat reply bar, laid out like a chat app: emoji, a "+" menu to share and reuse text, the text box, and one button that is the microphone when the box is empty and Send when you type. */
import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, BarChart3, BookOpen, CalendarPlus, Camera, MapPin, UserRound, FileText, Image as ImageIcon, Lightbulb, Mic, Plus, Send, Smile, Square, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { clock, peaks } from "./media";
import { failed, IconButton, LoadError, SearchBox, Skeleton, toast } from "./ui";
import { useAssist } from "./workspace";
import { api } from "../lib/api";
import { useApp } from "../lib/app";

/* ---------- Voice notes: record, listen, delete or send. One flow, shown in place of the text box. ---------- */
export function useVoice(id: string, note: boolean, onSent: () => void) {
  const [rec, setRec] = useState<{ r: MediaRecorder; t0: number } | null>(null); const [secs, setSecs] = useState(0);
  const [take, setTake] = useState<{ blob: Blob; ms: number; wave: number[]; url: string } | null>(null); const [err, setErr] = useState("");
  const drop = () => { setTake((x) => { if (x) URL.revokeObjectURL(x.url); return null; }); setErr(""); };
  const send = useMutation({
    mutationFn: (x: { blob: Blob | File; name: string; ms?: number; wave?: number[] }) => { const f = new FormData(); f.set("file", x.blob, x.name); f.set("note", String(note)); if (x.ms) f.set("duration_ms", String(x.ms)); if (x.wave?.length) f.set("waveform", JSON.stringify(x.wave)); return api(`/conversations/${id}/media`, { form: f }); },
    onSuccess: () => { toast(note ? "Added to the conversation" : "Sent"); drop(); onSent(); }, onError: failed,
  });
  useEffect(() => { if (!rec) return; const timer = window.setInterval(() => setSecs(Math.round((Date.now() - rec.t0) / 1000)), 500); return () => window.clearInterval(timer); }, [rec]);
  useEffect(() => () => { rec?.r.stream.getTracks().forEach((x) => x.stop()); }, [rec]);
  const start = async () => {
    setErr("");
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") { setErr("This browser cannot record sound."); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true }); const r = new MediaRecorder(stream), chunks: Blob[] = []; const t0 = Date.now();
      r.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      r.onstop = async () => { stream.getTracks().forEach((x) => x.stop()); const blob = new Blob(chunks, { type: r.mimeType || "audio/webm" }); const ms = Date.now() - t0; setRec(null); setSecs(0); setTake({ blob, ms, wave: await peaks(blob), url: URL.createObjectURL(blob) }); };
      r.start(); setRec({ r, t0 });
    } catch { setErr("The microphone is blocked. Allow it in the browser to record."); }
  };
  const stop = () => { if (rec?.r.state === "recording") rec.r.stop(); };
  const cancel = () => { if (rec) { rec.r.onstop = () => rec.r.stream.getTracks().forEach((x) => x.stop()); rec.r.stop(); setRec(null); setSecs(0); } };
  const file = (f: File) => send.mutate({ blob: f, name: f.name });
  return { rec, secs, take, err, send, start, stop, cancel, drop, file, active: !!rec || !!take };
}
type Voice = ReturnType<typeof useVoice>;

export function VoiceBar({ v, note }: { v: Voice; note: boolean }) {
  const { t } = useApp();
  return (
    <div className="voicebar" role="group" aria-label={t("Voice note")}>
      {v.rec && <>
        <IconButton icon={Trash2} label="Discard the recording" onClick={v.cancel} />
        <span className="row grow" role="status" aria-label={t("Recording")}><span className="recdot" aria-hidden="true" /><b className="num">{clock(v.secs * 1000)}</b><span className="small sec">{t("Recording…")}</span></span>
        <button type="button" className="btn primary round" aria-label={t("Stop")} title={t("Stop")} onClick={v.stop}><Square size={18} aria-hidden="true" /></button>
      </>}
      {v.take && <>
        <IconButton icon={Trash2} label="Discard the recording" onClick={v.drop} />
        <audio className="grow" src={v.take.url} controls aria-label={t("Your recording")} style={{ height: 36, minWidth: 0 }} />
        <button type="button" className="btn primary round" disabled={v.send.isPending} aria-label={t(note ? "Add voice note" : "Send voice note")} title={t(note ? "Add voice note" : "Send voice note")} onClick={() => v.send.mutate({ blob: v.take!.blob, name: "voice-note.webm", ms: v.take!.ms, wave: v.take!.wave })}><Send size={18} aria-hidden="true" /></button>
      </>}
      {v.err && <span className="small" style={{ color: "var(--urgent-ink)" }} role="alert">{t(v.err)}</span>}
    </div>
  );
}

/* ---------- Pop-over helper: closes on Escape or a click outside ---------- */
function usePopover() {
  const [open, setOpen] = useState(false); const box = useRef<HTMLSpanElement>(null);
  useEffect(() => { if (!open) return; const away = (e: MouseEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); }; document.addEventListener("mousedown", away); return () => document.removeEventListener("mousedown", away); }, [open]);
  return { open, setOpen, box, key: (e: React.KeyboardEvent) => { if (e.key === "Escape") { e.stopPropagation(); setOpen(false); } } };
}

/* ---------- Emoji ---------- */
const EMOJI: [string, string[]][] = [
  ["Smileys", ["😀", "😃", "😄", "😁", "😊", "🙂", "😉", "😍", "🥰", "😘", "😇", "🤗", "🤝", "😌", "😎", "🤓", "😅", "😂", "🙃", "😢", "😭", "😔", "😟", "😷", "🤒", "🤕", "😴", "🥱", "😮", "😯"]],
  ["Gestures", ["👍", "👎", "👌", "✌️", "🤞", "🙏", "👏", "🙌", "💪", "👋", "🤲", "☝️", "👉", "👈", "✅", "❌", "⚠️", "❗", "❓", "ℹ️"]],
  ["Care", ["👁️", "👓", "🕶️", "🩺", "💊", "💉", "🏥", "🚑", "🩹", "🧴", "🦷", "❤️", "💙", "💚", "🌟", "✨", "🎉", "🌞", "🌿", "🍀"]],
  ["Time and places", ["📅", "🗓️", "⏰", "⌛", "📍", "📞", "☎️", "📱", "💬", "📧", "📄", "📎", "🔔", "🚗", "🚌", "🏠", "🕐", "🕘", "🕛", "🕒"]],
];
export function EmojiButton({ onPick, disabled }: { onPick: (e: string) => void; disabled?: boolean }) {
  const { t } = useApp(); const p = usePopover();
  return (
    <span className="pop" ref={p.box} onKeyDown={p.key}>
      <IconButton icon={Smile} label="Emoji" aria-expanded={p.open} aria-haspopup="true" disabled={disabled} onClick={() => p.setOpen(!p.open)} />
      {p.open && <div className="popbox emoji" role="group" aria-label={t("Emoji")}>
        {EMOJI.map(([g, list]) => <section key={g}><h3 className="cap mut">{t(g)}</h3><div className="emgrid">{list.map((e) => <button key={e} type="button" className="em" onClick={() => onPick(e)}>{e}</button>)}</div></section>)}
      </div>}
    </span>
  );
}

/* ---------- The "+" menu: share a picture, the camera, a document, or reuse text ---------- */
export function AttachMenu({ id, note, canMedia, french, onFile, onText, onShare, disabled }: { id: string; note: boolean; canMedia: boolean; french: boolean; onFile: (f: File) => void; onText: (s: string) => void; onShare?: (k: "location" | "contact" | "poll" | "event") => void; disabled?: boolean }) {
  const { t } = useApp(); const p = usePopover(); const [view, setView] = useState<"menu" | "saved" | "ideas">("menu"); const [find, setFind] = useState("");
  const gallery = useRef<HTMLInputElement>(null), cam = useRef<HTMLInputElement>(null), doc = useRef<HTMLInputElement>(null);
  const touch = typeof matchMedia === "function" && matchMedia("(pointer:coarse)").matches;
  const close = () => { p.setOpen(false); setView("menu"); setFind(""); };
  const pick = (ref: React.RefObject<HTMLInputElement>) => { ref.current?.click(); close(); };
  const saved = useQuery({ queryKey: ["saved-replies"], queryFn: () => api("/saved-replies?limit=100"), enabled: p.open && view === "saved" });
  const ideas = useAssist(id, p.open && view === "ideas");
  const draft = useMutation({ mutationFn: () => api(`/conversations/${id}/assist/draft`, { body: { kind: "reply" } }), onSuccess: (d) => { onText(d.text); close(); toast("Draft placed in the reply box. Check it before sending."); }, onError: failed });
  const all: any[] = saved.data?.items ?? [], list = all.filter((r) => `${r.title} ${r.category} ${r.body_en} ${r.body_fr}`.toLowerCase().includes(find.trim().toLowerCase()));
  const text = (r: any): string => (french && r.body_fr ? r.body_fr : r.body_en || r.body_fr);
  const sug: any[] = ideas.data?.suggestions ?? [];
  const onChosen = (e: React.ChangeEvent<HTMLInputElement>) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) onFile(f); };
  return (
    <span className="pop" ref={p.box} onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); close(); } }}>
      <input ref={gallery} type="file" hidden accept="image/png,image/jpeg,image/webp" onChange={onChosen} />
      <input ref={cam} type="file" hidden accept="image/*" capture="environment" onChange={onChosen} />
      <input ref={doc} type="file" hidden accept="application/pdf,.docx,.txt" onChange={onChosen} />
      <IconButton icon={Plus} label="Share or reuse text" aria-expanded={p.open} aria-haspopup="true" disabled={disabled} onClick={() => (p.open ? close() : p.setOpen(true))} />
      {p.open && <div className="popbox plusmenu" role="group" aria-label={t("Share or reuse text")}>
        {view === "menu" && <>
          {(canMedia || note) && <div className="shares">
            <button type="button" className="shr" onClick={() => pick(gallery)}><span className="shi c1"><ImageIcon size={22} aria-hidden="true" /></span>{t("Photos")}</button>
            {touch && <button type="button" className="shr" onClick={() => pick(cam)}><span className="shi c2"><Camera size={22} aria-hidden="true" /></span>{t("Camera")}</button>}
            <button type="button" className="shr" onClick={() => pick(doc)}><span className="shi c3"><FileText size={22} aria-hidden="true" /></span>{t("Document")}</button>
          </div>}
          {onShare && <div className="shares">
            {([["location", MapPin, "sa", "Location"], ["contact", UserRound, "sb", "Contact"], ["poll", BarChart3, "sc", "Poll"], ["event", CalendarPlus, "sd", "Event"]] as const).map(([k, I, c, l]) => <button key={k} type="button" className="shr" onClick={() => { close(); onShare(k); }}><span className={`shi ${c}`}><I size={22} aria-hidden="true" /></span>{t(l)}</button>)}
          </div>}
          {!note && <div className="reuse">
            <button type="button" onClick={() => setView("saved")}><BookOpen size={18} aria-hidden="true" />{t("Saved replies")}</button>
            <button type="button" onClick={() => setView("ideas")}><Lightbulb size={18} aria-hidden="true" />{t("Suggested replies")}</button>
          </div>}
        </>}
        {view === "saved" && <>
          <button type="button" className="backrow" onClick={() => setView("menu")}><ArrowLeft size={16} aria-hidden="true" />{t("Saved replies")}</button>
          {all.length > 6 && <div style={{ padding: 8 }}><SearchBox label="Search saved replies" value={find} onChange={setFind} /></div>}
          {saved.isLoading ? <Skeleton n={3} /> : saved.error ? <LoadError q={saved} /> : !list.length ? <p className="small sec" style={{ padding: 14 }}>{t(all.length ? "Nothing matches your search." : "There are no saved replies yet.")}</p>
            : list.map((r) => <button key={r.id} type="button" className="opt" onClick={() => { onText(text(r)); close(); api(`/saved-replies/${r.id}/use`, { method: "POST" }).catch(() => undefined); }}><b className="b">{r.title}</b>{r.category && <span className="cap mut"> {r.category}</span>}<span className="small sec trunc" style={{ display: "block" }}>{text(r)}</span></button>)}
        </>}
        {view === "ideas" && <>
          <button type="button" className="backrow" onClick={() => setView("menu")}><ArrowLeft size={16} aria-hidden="true" />{t("Suggested replies")}</button>
          <p className="small sec" style={{ padding: "0 14px 8px" }}>{t("Passages from your published documents that match the patient's last message. Choosing one only fills the box.")}</p>
          <div style={{ padding: "0 14px 8px" }}><button type="button" className="btn sm" disabled={draft.isPending} onClick={() => draft.mutate()}>{t("Draft a reply")}</button></div>
          {ideas.isFetching ? <Skeleton n={3} /> : ideas.error ? <LoadError q={ideas} /> : !sug.length ? <p className="small sec" style={{ padding: 14 }}>{t("No published document answers the last message.")}</p>
            : sug.map((x) => <button key={x.document_id} type="button" className="opt" onClick={() => { onText(x.text); close(); }}><b className="b">{x.source}</b><span className="small sec" style={{ display: "block" }}>{x.text.slice(0, 180)}</span></button>)}
        </>}
      </div>}
    </span>
  );
}
