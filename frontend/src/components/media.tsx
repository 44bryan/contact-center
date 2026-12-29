/** Images, documents and voice notes in a conversation: showing them, recording a voice note, attaching a file. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText, Mic, Paperclip, Pause, Play, Square, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button, ErrorNote, failed, IconButton, toast } from "./ui";
import { api, apiBlob } from "../lib/api";
import { useApp } from "../lib/app";

export type Media = { id: string; kind: "image" | "document" | "audio"; filename: string; size: number; duration_ms: number; waveform: number[]; transcript: string; transcript_status: string };

/** The file fetched once, with the sign-in, as a temporary address. Revoked when the message leaves the screen. */
export function useFile(id: string, wanted = true) {
  const [url, setUrl] = useState(""); const [bad, setBad] = useState(false);
  useEffect(() => {
    if (!wanted) return;
    const stop = new AbortController(); let made = "";
    apiBlob(`/media/${id}`, stop.signal).then((b) => { made = URL.createObjectURL(b); setUrl(made); }, () => { if (!stop.signal.aborted) setBad(true); });
    return () => { stop.abort(); if (made) URL.revokeObjectURL(made); };
  }, [id, wanted]);
  return { url, bad };
}

export const clock = (ms: number) => { const s = Math.round(ms / 1000); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };
const size = (n: number) => (n > 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1000))} KB`);

function Image({ m }: { m: Media }) {
  const { t } = useApp(); const { url, bad } = useFile(m.id);
  if (bad) return <p className="small sec">{t("The image could not be opened.")}</p>;
  return url ? <a href={url} target="_blank" rel="noreferrer"><img src={url} alt={t("Image sent in the conversation: {x}", { x: m.filename })} style={{ maxWidth: 260, maxHeight: 220, borderRadius: 8, display: "block" }} /></a> : <div className="skel" style={{ width: 180, height: 120 }} aria-hidden="true" />;
}

function Doc({ m }: { m: Media }) {
  const { t } = useApp();
  const open = useMutation({ mutationFn: async () => { const b = await apiBlob(`/media/${m.id}?download=true`); const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = m.filename; a.click(); window.setTimeout(() => URL.revokeObjectURL(a.href), 4000); }, onError: failed });
  return <button type="button" className="chip" disabled={open.isPending} onClick={() => open.mutate()} aria-label={t("Download {x}", { x: m.filename })}><FileText size={14} aria-hidden="true" /><span className="trunc" style={{ maxWidth: 200 }}>{m.filename}</span><span className="mut">{size(m.size)}</span></button>;
}

function Transcript({ m, edit }: { m: Media; edit: boolean }) {
  const { t } = useApp(); const qc = useQueryClient(); const [open, setOpen] = useState(false);
  const save = useMutation({ mutationFn: (text: string) => api(`/media/${m.id}/transcript`, { method: "PUT", body: { text } }), onSuccess: () => { setOpen(false); toast("Transcript saved"); qc.invalidateQueries({ queryKey: ["conversation"] }); }, onError: failed });
  const note = { unavailable: "No speech-to-text service is connected. Listen to the voice note, or type what it says.", failed: "The voice note could not be transcribed. Listen to it, or type what it says.", pending: "Transcribing…", manual: "Typed by staff" }[m.transcript_status as string];
  return (
    <div className="small" style={{ marginTop: 6 }}>
      {m.transcript ? <p><span className="mut">{t(m.transcript_status === "manual" ? "Typed by staff" : "Automatic transcript")}: </span>{m.transcript}</p> : note && <p className="sec">{t(note)}</p>}
      {edit && !open && <button type="button" className="link" onClick={() => setOpen(true)}>{t(m.transcript ? "Correct the transcript" : "Type the transcript")}</button>}
      {open && <form onSubmit={(e) => { e.preventDefault(); save.mutate(String(new FormData(e.currentTarget).get("text"))); }} className="stack g8">
        <textarea name="text" className="in" rows={3} maxLength={4000} defaultValue={m.transcript} aria-label={t("Transcript")} autoFocus />
        <div className="row"><Button sm type="submit" kind="primary" busy={save.isPending}>Save</Button><Button sm onClick={() => setOpen(false)}>Cancel</Button></div>
      </form>}
    </div>
  );
}

export function VoiceNote({ m, edit }: { m: Media; edit: boolean }) {
  const { t } = useApp(); const { url, bad } = useFile(m.id); const el = useRef<HTMLAudioElement>(null);
  const [playing, setPlaying] = useState(false); const [at, setAt] = useState(0);
  const bars = m.waveform.length ? m.waveform : Array.from({ length: 32 }, () => 30);
  const toggle = () => { const a = el.current; if (!a) return; if (a.paused) a.play().catch(() => undefined); else a.pause(); };
  return (
    <div>
      <div className="row" style={{ gap: 8 }}>
        <IconButton icon={playing ? Pause : Play} label={playing ? "Pause voice note" : "Play voice note"} onClick={toggle} disabled={!url} />
        <div className="wave" role="progressbar" aria-label={t("Voice note position")} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(at * 100)} style={{ display: "flex", alignItems: "center", gap: 2, height: 32, flex: "1 1 160px", minWidth: 120 }}>
          {bars.map((v, i) => <span key={i} style={{ width: 3, height: `${Math.max(8, v)}%`, borderRadius: 2, background: i / bars.length <= at ? "var(--brand)" : "var(--line-strong, var(--line))" }} />)}
        </div>
        <span className="cap num mut">{clock(m.duration_ms)}</span>
        {url && <audio ref={el} src={url} preload="metadata" onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onEnded={() => { setPlaying(false); setAt(0); }} onTimeUpdate={(e) => { const a = e.currentTarget; if (a.duration) setAt(a.currentTime / a.duration); }} />}
      </div>
      {bad && <p className="small sec">{t("The voice note could not be opened.")}</p>}
      <Transcript m={m} edit={edit} />
    </div>
  );
}

export function MediaView({ items, edit }: { items: Media[]; edit: boolean }) {
  return <div className="stack g8" style={{ marginTop: 6 }}>{items.map((m) => m.kind === "image" ? <Image key={m.id} m={m} /> : m.kind === "audio" ? <VoiceNote key={m.id} m={m} edit={edit} /> : <Doc key={m.id} m={m} />)}</div>;
}

/** 40 bars, each the loudest moment in its slice of the recording. */
export async function peaks(blob: Blob): Promise<number[]> {
  try {
    const ctx = new AudioContext(); const buf = await ctx.decodeAudioData(await blob.arrayBuffer()); void ctx.close();
    const data = buf.getChannelData(0), n = 40, step = Math.max(1, Math.floor(data.length / n)), out: number[] = [];
    for (let i = 0; i < n; i++) { let hi = 0; for (let j = i * step; j < Math.min(data.length, (i + 1) * step); j++) hi = Math.max(hi, Math.abs(data[j])); out.push(hi); }
    const top = Math.max(...out, 0.001); return out.map((v) => Math.round((v / top) * 100));
  } catch { return []; }
}

/** Attach a file or record a voice note, then send it. Only shown where files are really delivered (or for internal notes). */
export function MediaTools({ id, note, disabled, onSent }: { id: string; note: boolean; disabled?: boolean; onSent: () => void }) {
  const { t } = useApp(); const file = useRef<HTMLInputElement>(null);
  const [rec, setRec] = useState<{ r: MediaRecorder; chunks: Blob[]; t0: number } | null>(null); const [secs, setSecs] = useState(0);
  const [take, setTake] = useState<{ blob: Blob; ms: number; wave: number[]; url: string } | null>(null); const [err, setErr] = useState("");
  const send = useMutation({
    mutationFn: (x: { blob: Blob | File; name: string; ms?: number; wave?: number[] }) => { const f = new FormData(); f.set("file", x.blob, x.name); f.set("note", String(note)); if (x.ms) f.set("duration_ms", String(x.ms)); if (x.wave?.length) f.set("waveform", JSON.stringify(x.wave)); return api(`/conversations/${id}/media`, { form: f }); },
    onSuccess: () => { toast(note ? "Added to the conversation" : "Sent"); drop(); onSent(); },
  });
  useEffect(() => { if (!rec) return; const timer = window.setInterval(() => setSecs(Math.round((Date.now() - rec.t0) / 1000)), 500); return () => window.clearInterval(timer); }, [rec]);
  useEffect(() => () => { rec?.r.stream.getTracks().forEach((x) => x.stop()); }, [rec]);
  const drop = () => { if (take) URL.revokeObjectURL(take.url); setTake(null); setErr(""); };
  const start = async () => {
    setErr("");
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") { setErr("This browser cannot record sound."); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true }); const r = new MediaRecorder(stream), chunks: Blob[] = [];
      r.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      r.onstop = async () => { stream.getTracks().forEach((x) => x.stop()); const blob = new Blob(chunks, { type: r.mimeType || "audio/webm" }); const ms = Date.now() - t0; setRec(null); setSecs(0); setTake({ blob, ms, wave: await peaks(blob), url: URL.createObjectURL(blob) }); };
      const t0 = Date.now(); r.start(); setRec({ r, chunks, t0 });
    } catch { setErr("The microphone is blocked. Allow it in the browser to record."); }
  };
  const stop = () => { if (rec?.r.state === "recording") rec.r.stop(); };
  const cancel = () => { if (rec) { rec.r.onstop = () => rec.r.stream.getTracks().forEach((x) => x.stop()); rec.r.stop(); setRec(null); setSecs(0); } };
  return (
    <div className="row wrap" style={{ gap: 6 }}>
      <input ref={file} type="file" hidden accept="image/png,image/jpeg,image/webp,application/pdf,.docx,.txt" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) send.mutate({ blob: f, name: f.name }); }} />
      {!rec && !take && <>
        <IconButton icon={Paperclip} label="Attach a file" disabled={disabled || send.isPending} onClick={() => file.current?.click()} />
        <IconButton icon={Mic} label="Record a voice note" disabled={disabled || send.isPending} onClick={start} />
      </>}
      {rec && <><span className="row" role="status" aria-label={t("Recording")}><span aria-hidden="true" style={{ width: 10, height: 10, borderRadius: 5, background: "var(--urgent-ink, #b91c1c)" }} /><b className="num">{clock(secs * 1000)}</b></span><Button sm icon={Square} onClick={stop}>Stop</Button><IconButton icon={Trash2} label="Discard the recording" onClick={cancel} /></>}
      {take && <>
        <audio src={take.url} controls aria-label={t("Your recording")} style={{ height: 32, maxWidth: 220 }} />
        <Button sm kind="primary" busy={send.isPending} onClick={() => send.mutate({ blob: take.blob, name: "voice-note.webm", ms: take.ms, wave: take.wave })}>{note ? "Add voice note" : "Send voice note"}</Button>
        <IconButton icon={Trash2} label="Discard the recording" onClick={drop} />
      </>}
      {err && <span className="small" style={{ color: "var(--urgent-ink)" }} role="alert">{t(err)}</span>}
      <ErrorNote error={send.error} />
    </div>
  );
}
