import { useIsMutating, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MessagesSquare, UserRound, ChevronLeft, ChevronRight, Search, X, Tag, BookOpen } from "lucide-react";
import { FormEvent, useEffect, useRef, useState } from "react";
import { Badge, Button, Card, ConfirmButton, ErrorText, Input, Notice, PageHeader, QueryState, Select, Table, Textarea } from "../components/ui";
import { api, fmtUtc } from "../lib/api";
import { useApp } from "../lib/app";

/* ── Saved Replies picker ── */
function SavedRepliesPicker({ onSelect, lang }: { onSelect: (text: string) => void; lang?: string }) {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");
  const ref = useRef<HTMLDivElement>(null);
  const q = useQuery({ queryKey: ["saved-replies"], queryFn: () => api("/saved-replies?limit=100"), enabled: open });
  useEffect(() => {
    if (!open) return;
    const handler = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [open]);
  const items = (q.data?.items || []).filter((r: any) =>
    !search || r.title.toLowerCase().includes(search.toLowerCase()) ||
    r.body_en.toLowerCase().includes(search.toLowerCase())
  );
  const pick = (r: any) => {
    const text = lang === "fr" && r.body_fr ? r.body_fr : r.body_en;
    onSelect(text);
    api(`/saved-replies/${r.id}/use`, { method: "POST" }).catch(() => {});
    setOpen(false);
    setSearch("");
  };
  return (
    <div ref={ref} style={{ position:"relative", display:"inline-flex" }}>
      <button type="button" title="Saved replies" onClick={() => setOpen(!open)}
        style={{ display:"inline-flex", alignItems:"center", gap:4, fontSize:12, color:"var(--ink-3)",
          padding:"3px 8px", borderRadius:6, border:"1px solid var(--line)", background:"transparent", cursor:"pointer" }}>
        <BookOpen size={13}/> Saved replies
      </button>
      {open && (
        <div style={{ position:"absolute", bottom:"110%", left:0, width:320, maxHeight:300,
          background:"var(--surface)", border:"1px solid var(--line)", borderRadius:8,
          boxShadow:"var(--shadow-md)", zIndex:50, overflow:"hidden", display:"flex", flexDirection:"column" }}>
          <div style={{ padding:8, borderBottom:"1px solid var(--line)" }}>
            <input autoFocus placeholder="Search saved replies…" value={search} onChange={e => setSearch(e.target.value)}
              style={{ width:"100%", fontSize:12, padding:"5px 8px", border:"1px solid var(--line)",
                borderRadius:4, background:"var(--surface)", color:"var(--ink)", outline:"none" }}/>
          </div>
          <div style={{ flex:1, overflowY:"auto" }}>
            {!items.length ? (
              <div style={{ padding:16, textAlign:"center", fontSize:12, color:"var(--muted)" }}>
                {q.isLoading ? "Loading…" : "No saved replies found"}
              </div>
            ) : items.map((r: any) => (
              <button key={r.id} type="button" onClick={() => pick(r)}
                style={{ display:"block", width:"100%", textAlign:"left", padding:"8px 12px",
                  borderBottom:"1px solid var(--line)", background:"transparent", cursor:"pointer",
                  fontSize:12, color:"var(--ink)" }}
                onMouseOver={e => (e.currentTarget.style.background = "var(--hover)")}
                onMouseOut={e => (e.currentTarget.style.background = "transparent")}>
                <div style={{ fontWeight:600, marginBottom:2 }}>{r.title}
                  {r.category && <span style={{ fontWeight:400, color:"var(--muted)", marginLeft:6 }}>({r.category})</span>}
                </div>
                <div style={{ color:"var(--ink-3)", whiteSpace:"nowrap", overflow:"hidden", textOverflow:"ellipsis" }}>
                  {r.body_en.slice(0, 80)}{r.body_en.length > 80 ? "…" : ""}
                </div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/** Shows what the mock SMS adapter "sent" (one-time codes) so demo flows can be completed. Demo mode only. */
export function DemoOutbox() {
  const { user, can } = useApp();
  const q = useQuery({ queryKey: ["outbox"], queryFn: () => api("/simulator/outbox"), refetchInterval: 4000, enabled: user?.app_mode === "demo" && can("conversations.reply", "ai.playground") });
  if (user?.app_mode !== "demo" || !q.data?.items?.length) return null;
  return (
    <Card title="Demo SMS outbox (mock adapter)">
      <ul className="space-y-1 text-xs">
        {q.data.items.slice(0, 3).map((m: any, i: number) => (
          <li key={i}><span className="text-slate-500">{fmtUtc(m.created_at)} → {m.recipient}:</span> {m.body}</li>
        ))}
      </ul>
    </Card>
  );
}

function Simulator() {
  const qc = useQueryClient();
  const [phone, setPhone] = useState("+237000000900");
  const [text, setText] = useState("");
  const send = useMutation({
    mutationFn: () => api("/simulator/inbound", { body: { phone, text, name: "Simulated patient", channel: "whatsapp" } }),
    onSuccess: () => { setText(""); qc.invalidateQueries({ queryKey: ["conversations"] }); qc.invalidateQueries({ queryKey: ["conversation"] }); },
  });
  const submit = (e: FormEvent) => { e.preventDefault(); if (text.trim() && !send.isPending) send.mutate(); };
  return (
    <Card title="Simulate inbound message">
      <form onSubmit={submit} className="space-y-2">
        <Input required pattern="\+?\d{8,15}" disabled={send.isPending} aria-label="Simulated phone number" value={phone} onChange={(e) => setPhone(e.target.value)} />
        <Input maxLength={2000} disabled={send.isPending} aria-label="Message" placeholder="Type as a patient, e.g. Bonjour, je voudrais un rendez-vous" value={text} onChange={(e) => setText(e.target.value)} />
        <div className="flex items-center justify-between">
          <span className="text-xs text-slate-500">Test pipeline only</span>
          <Button type="submit" size="sm" variant="primary" disabled={send.isPending || !text.trim()}>Send as patient</Button>
        </div>
        <ErrorText error={send.error} />
      </form>
    </Card>
  );
}

function useSearch(raw: string) {
  const [value,set] = useState("");
  useEffect(() => {
    const timer = window.setTimeout(() => set(raw.trim()), 300);
    return () => clearTimeout(timer);
  }, [raw]);
  return value;
}

type Drafts = Map<string,string>;

/* ── Channel icon badge colours ── */
const CH_DOT: Record<string,string> = { whatsapp:"#25d366", webchat:"#3b82f6", sms:"#8b5cf6", voice:"#f59e0b" };

function ConvTags({ convId, canEdit }: { convId: string; canEdit: boolean }) {
  const qc = useQueryClient();
  const tags = useQuery({ queryKey: ["conv-tags", convId], queryFn: () => api(`/conversations/${convId}/tags`) });
  const addTag = useMutation({
    mutationFn: (tag: string) => api(`/conversations/${convId}/tags`, { body: { tag } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["conv-tags", convId] }),
  });
  const removeTag = useMutation({
    mutationFn: (tagId: string) => api(`/conversations/${convId}/tags/${tagId}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["conv-tags", convId] }),
  });
  const [adding, setAdding] = useState(false);
  const [val, setVal] = useState("");
  const submit = () => {
    const v = val.trim();
    if (v) { addTag.mutate(v); setVal(""); setAdding(false); }
  };
  const items = tags.data?.items || [];
  return (
    <div style={{ marginTop:4, display:"flex", flexWrap:"wrap", alignItems:"center", gap:4 }}>
      <Tag size={12} style={{ color:"var(--muted)", flexShrink:0 }}/>
      {items.map((t: any) => (
        <span key={t.id} style={{
          display:"inline-flex", alignItems:"center", gap:3,
          padding:"1px 7px", fontSize:11, fontWeight:500, borderRadius:4,
          background:"var(--hover)", color:"var(--ink-3)", border:"1px solid var(--line)",
        }}>
          {t.tag}
          {canEdit && (
            <button onClick={() => removeTag.mutate(t.id)} title="Remove tag"
              style={{ padding:0, lineHeight:1, color:"var(--muted)" }}>
              <X size={10}/>
            </button>
          )}
        </span>
      ))}
      {canEdit && !adding && (
        <button onClick={() => setAdding(true)}
          style={{ fontSize:11, color:"var(--brand)", fontWeight:600, padding:"1px 6px",
            borderRadius:4, border:"1px dashed var(--line)", background:"transparent" }}>
          + tag
        </button>
      )}
      {adding && (
        <form onSubmit={e => { e.preventDefault(); submit(); }} style={{ display:"inline-flex" }}>
          <input autoFocus maxLength={60} pattern="[a-zA-Z0-9_ -]+"
            value={val} onChange={e => setVal(e.target.value)}
            onBlur={() => { if (!val.trim()) setAdding(false); }}
            onKeyDown={e => { if (e.key === "Escape") { setAdding(false); setVal(""); } }}
            style={{ width:100, fontSize:11, padding:"2px 6px", borderRadius:4,
              border:"1px solid var(--brand)", outline:"none", background:"var(--surface)" }}
            placeholder="Tag name"/>
        </form>
      )}
    </div>
  );
}

function Thread({ id, drafts, back }: { id: string; drafts: Drafts; back: () => void }) {
  const { user, can, t } = useApp();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["conversation", id], queryFn: ({signal}) => api(`/conversations/${id}`, {signal}), refetchInterval: 12000 });
  const [note, setNote] = useState(false);
  const draftKey = id + (note ? ":note" : ":reply");
  const [body, setBody] = useState(() => drafts.get(draftKey) || "");
  const [pending, setPending] = useState(false);
  const saving = drafts.has(id + ":saving") || pending;
  const bottom = useRef<HTMLDivElement>(null);
  const done = () => { qc.invalidateQueries({ queryKey: ["conversations"] }); qc.invalidateQueries({ queryKey: ["conversation", id] }); };
  const action = useMutation({ mutationFn: (name: string) => api(`/conversations/${id}/${name}`, { method: "POST" }), onSuccess: done });
  const send = useMutation({
    mutationKey: ["reply",id],
    mutationFn: () => api(`/conversations/${id}/messages`, { body: { body, note } }),
    onMutate: () => { setPending(true); drafts.set(id + ":saving", "yes"); },
    onSuccess: () => { drafts.delete(draftKey); setBody(""); },
    onSettled: () => { drafts.delete(id + ":saving"); setPending(false); done(); }
  });
  const count = q.data?.messages?.at(-1)?.id;
  useEffect(() => { bottom.current?.scrollIntoView({ behavior:"smooth" }); }, [count, id]);
  useEffect(() => { if (q.data?.unread) api(`/conversations/${id}/read`, { method: "POST" }).then(() => qc.invalidateQueries({ queryKey: ["conversations"] })).catch(() => undefined); }, [q.data?.unread, id, qc]);

  const c = q.data;
  const mine   = c?.control === "human" && c?.assigned_user_id === user?.id;
  const locked = c?.assigned_user_id && !mine;
  const closed = ["closed","resolved"].includes(c?.status);
  const busy   = saving || action.isPending;
  const canReply = can("conversations.reply");

  /* ── layout: header + scroll-area + composer ── */
  const S: React.CSSProperties = {
    display:"flex", flexDirection:"column", height:"100%", minHeight:0, overflow:"hidden",
  };
  const msgArea: React.CSSProperties = {
    flex:1, overflowY:"auto", minHeight:0,
    background:"var(--canvas)", padding:"16px 16px 8px",
    display:"flex", flexDirection:"column", gap:8,
  };

  if (!c && !q.error) return null;
  return (
    <div style={S}>
      {/* Back button (mobile only) */}
      {(!c || !!q.error) && (
        <div style={{ padding:"12px 16px", borderBottom:"1px solid var(--line)" }}>
          <Button size="sm" onClick={back}><ChevronLeft size={15}/>Back</Button>
        </div>
      )}

      <QueryState q={q}>
        {c && (<>
          {/* ── Thread header ── */}
          <div style={{ display:"flex", alignItems:"center", justifyContent:"space-between", gap:12,
            padding:"12px 16px", borderBottom:"1px solid var(--line)", flexWrap:"wrap",
            flexShrink:0, background:"var(--surface)" }}>
            <div style={{ minWidth:0, flex:1 }}>
              <button style={{ display:"flex", alignItems:"center", gap:4, fontSize:12.5, color:"var(--muted)",
                marginBottom:4, padding:0 }} className="lg:hidden" disabled={busy} onClick={back}>
                <ChevronLeft size={14}/>Back to queue
              </button>
              <div style={{ display:"flex", alignItems:"center", gap:8, minWidth:0 }}>
                {/* Channel dot */}
                <span style={{ width:9, height:9, borderRadius:"50%", background:CH_DOT[c.channel]||"#94a3b8", flexShrink:0 }}/>
                <span style={{ fontWeight:600, fontSize:13.5, color:"var(--ink)", overflow:"hidden", textOverflow:"ellipsis", whiteSpace:"nowrap" }}>
                  {c.contact.display_name || c.contact.phone}
                </span>
              </div>
              <div style={{ marginTop:5, display:"flex", flexWrap:"wrap", alignItems:"center", gap:5 }}>
                <span style={{ fontSize:11.5, color:"var(--muted)" }}>{c.contact.phone}</span>
                <Badge>{c.channel}</Badge>
                <Badge>{c.status}</Badge>
                <Badge tone={c.control === "ai" ? "blue" : "amber"}>
                  {c.control === "ai" ? "AI" : mine ? "Assigned to me" : locked ? "With another agent" : "Awaiting agent"}
                </Badge>
                {c.priority !== "normal" && <Badge tone="red">{c.priority}</Badge>}
                {c.is_synthetic && <Badge tone="amber">synthetic</Badge>}
                {c.contact.identity_verified && <Badge tone="green">verified</Badge>}
              </div>
              {/* Conversation tags */}
              <ConvTags convId={id} canEdit={canReply && !closed}/>
            </div>
            <div style={{ display:"flex", flexWrap:"wrap", gap:6, flexShrink:0 }}>
              {canReply && !locked && !closed && <>
                {!mine && <Button size="sm" variant="primary" disabled={busy} onClick={() => action.mutate("takeover")}>{t("Take over")}</Button>}
                {mine && <ConfirmButton disabled={busy} label={t("Return to AI")} message="The AI assistant will answer the patient's next message." onConfirm={() => action.mutate("release")} />}
                {c.status !== "resolved" && <ConfirmButton disabled={busy} label={t("Resolve")} message="Mark this conversation as resolved?" onConfirm={() => action.mutate("resolve")} />}
              </>}
            </div>
          </div>

          {/* ── Escalation banners ── */}
          {c.escalations.filter((e: any) => e.status === "open").map((e: any) => (
            <div key={e.id} className="escalation-banner">
              <span style={{ fontWeight:650 }}>⚠ Escalated:</span>
              <span>{e.reason.replace(/_/g, " ")}</span>
              <span style={{ color:"var(--muted)", marginLeft:"auto" }}>Priority {e.priority} · {fmtUtc(e.created_at)}</span>
            </div>
          ))}
          <ErrorText error={action.error} />

          {/* ── Main: message log + contact sidebar ── */}
          <div style={{ flex:1, minHeight:0, display:"flex", overflow:"hidden" }}>

            {/* Message log */}
            <div role="log" aria-label="Conversation history" style={msgArea}>
              {c.has_older && <Notice>Showing the latest 500 messages.</Notice>}
              {c.messages.map((m: any) => m.direction === "note" ? (
                <div key={m.id} style={{ alignSelf:"center", maxWidth:"78%", textAlign:"center",
                  background:"var(--hover)", color:"var(--ink-3)", borderRadius:8, padding:"6px 14px",
                  fontSize:12, border:"1px dashed var(--line-2)", lineHeight:1.5 }}>
                  📝 <strong>Note:</strong> {m.body}
                  <span style={{ display:"block", fontSize:10.5, color:"var(--muted)", marginTop:2 }}>{fmtUtc(m.created_at)}</span>
                </div>
              ) : (
                <div key={m.id} style={{ display:"flex", flexDirection:"column",
                  alignItems: m.direction === "out" ? "flex-end" : "flex-start" }}>
                  {/* Sender label */}
                  <span style={{ fontSize:10.5, color:"var(--muted)", marginBottom:3, paddingLeft:4, paddingRight:4 }}>
                    {m.direction === "out"
                      ? (m.sender_type === "ai" ? "AI Assistant" : "Agent")
                      : (c.contact.display_name || "Patient")}
                  </span>
                  <div className={m.direction === "out" ? (m.sender_type === "ai" ? "msg-bubble-out-ai" : "msg-bubble-out-human") : "msg-bubble-in"}
                    style={{ maxWidth:"72%", borderRadius:10, padding:"8px 12px", fontSize:13, lineHeight:1.5,
                      boxShadow:"0 1px 2px rgba(0,0,0,.04)",
                      borderBottomRightRadius: m.direction === "out" ? 3 : 10,
                      borderBottomLeftRadius:  m.direction === "in"  ? 3 : 10,
                    }}>
                    <div style={{ whiteSpace:"pre-wrap", wordBreak:"break-word" }}>{m.body}</div>
                    <div style={{ marginTop:5, display:"flex", flexWrap:"wrap", alignItems:"center", gap:5, fontSize:11, opacity:.65 }}>
                      <span>{fmtUtc(m.created_at)}</span>
                      {m.direction === "out" && <Badge tone={m.delivery_status === "failed" ? "red" : "slate"}>{m.delivery_status}</Badge>}
                      {m.meta?.intent && <span>· {m.meta.intent.replace(/_/g," ")}</span>}
                      {m.meta?.provider === "mock" && <Badge tone="amber">mock</Badge>}
                      {(m.meta?.sources||[]).map((s: any) => <span key={s.chunk_id} title={`score ${s.score}`}>· {s.title}</span>)}
                      {(m.meta?.flags||[]).map((f: string) => <Badge key={f} tone="slate">{f}</Badge>)}
                    </div>
                  </div>
                </div>
              ))}
              <div ref={bottom}/>
            </div>

            {/* Contact detail sidebar — always visible on xl */}
            <aside style={{ display:"none", width:260, flexShrink:0, overflowY:"auto",
              borderLeft:"1px solid var(--line)", padding:"16px", background:"var(--surface)" }}
              className="xl:block" aria-label="Contact details">
              <p style={{ fontSize:11, fontWeight:600, letterSpacing:".06em", textTransform:"uppercase",
                color:"var(--muted)", marginBottom:12 }}>Contact</p>
              <ContactSummary c={c}/>
            </aside>
          </div>

          {/* ── Composer ── */}
          {canReply && (
            <form style={{ borderTop:"1px solid var(--line)", padding:"12px 14px", flexShrink:0, background:"var(--surface)" }}
              onSubmit={(e) => { e.preventDefault(); if (body.trim() && !busy && (note || (mine && !closed))) send.mutate(); }}>
              {!mine && !note && (
                <p style={{ fontSize:12, color:"var(--muted)", marginBottom:8 }}>
                  {closed ? "Resolved — internal notes only." : locked ? "Another agent is handling this." : "Take over to send a reply."}
                </p>
              )}
              {/* Note mode banner */}
              {note && (
                <div style={{ background:"var(--hover)", border:"1px solid var(--line-2)", borderRadius:6,
                  padding:"5px 10px", fontSize:11.5, color:"var(--ink-3)", marginBottom:8 }}>
                  📝 Internal note — not sent to the patient
                </div>
              )}
              <Textarea maxLength={4000} disabled={busy || (!note && (!mine || closed))} rows={note ? 3 : 2}
                aria-label={note ? "Internal note" : "Reply to patient"}
                onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); e.currentTarget.form?.requestSubmit(); } }}
                placeholder={note ? "Add a private note for your team…" : "Reply to the patient…"}
                value={body} onChange={(e) => { drafts.set(draftKey, e.target.value); setBody(e.target.value); }}
                style={{ borderRadius:8, resize:"none" }}/>
              <div style={{ marginTop:8, display:"flex", alignItems:"center", justifyContent:"space-between", gap:8 }}>
                <div style={{ display:"flex", alignItems:"center", gap:10 }}>
                  <label style={{ display:"flex", alignItems:"center", gap:7, fontSize:12.5, color:"var(--ink-3)", cursor:"pointer" }}>
                    <input type="checkbox" disabled={busy} checked={note}
                      onChange={(e) => { setNote(e.target.checked); setBody(drafts.get(id+(e.target.checked?":note":":reply"))||""); }}/>
                    Internal note
                  </label>
                  {!note && mine && !closed && (
                    <SavedRepliesPicker lang={c?.contact?.preferred_language} onSelect={(text) => {
                      setBody(text);
                      drafts.set(draftKey, text);
                    }}/>
                  )}
                </div>
                <div style={{ display:"flex", alignItems:"center", gap:8 }}>
                  <ErrorText error={send.error}/>
                  <span style={{ fontSize:11, color:"var(--muted)" }}>Ctrl+Enter</span>
                  <Button type="submit" variant="primary" size="sm"
                    disabled={busy || !body.trim() || ((!mine || closed) && !note)}>
                    {note ? "Add note" : t("Send")}
                  </Button>
                </div>
              </div>
            </form>
          )}
        </>)}
      </QueryState>
    </div>
  );
}

function ContactSummary({ c }: { c: any }) {
  const {can} = useApp();
  const rows = [
    ["Channel", c.channel], ["Language", c.language || c.contact.preferred_language],
    ["Opened", fmtUtc(c.created_at)], ["Last activity", fmtUtc(c.updated_at)],
    ["Last intent", c.last_intent?.replace(/_/g," ")], ["Priority", c.priority],
    ["Thread tags", c.tags?.join(", ")],
    ...(can("contacts.view") ? [["Consent", c.contact.consent_status], ["Contact tags", c.contact.tags?.join(", ")]] : [])
  ];
  return <dl className="grid gap-3 break-words text-sm">
    {rows.map(([label,value]) => value && <div key={label}><dt className="text-xs text-slate-500">{label}</dt><dd>{value}</dd></div>)}
  </dl>;
}

export function Inbox() {
  const { user, can } = useApp();
  const [status, setStatus] = useState("open");
  const [channel, setChannel] = useState("");
  const [raw, setSearch] = useState("");
  const search = useSearch(raw);
  const [page, setPage] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);
  const replying = useIsMutating({ mutationKey: ["reply"] }) > 0;
  const drafts = useRef<Drafts>(new Map());
  const [mine,setMine] = useState(false);
  const params = new URLSearchParams({ limit: "30", offset:String(page * 30), mine:String(mine) });
  if (status) params.set("status", status);
  if (channel) params.set("channel", channel);
  if (search) params.set("q", search);
  const q = useQuery({ queryKey: ["conversations", status, channel, search, mine, page], queryFn: ({signal}) => api(`/conversations?${params}`, {signal}), refetchInterval: 15000 });
  return (
    <div className="flex h-full min-h-[520px] flex-col">
      <PageHeader title="Inbox" actions={<Button size="sm" aria-pressed={mine} variant={mine ? "primary" : "secondary"} onClick={() => { setMine(!mine); setPage(0); }}>Assigned to me</Button>} />
      <div className="grid min-h-0 flex-1 grid-cols-1 grid-rows-1 gap-4 lg:grid-cols-[minmax(275px,30%)_minmax(0,1fr)]">
        <div className={`min-h-0 min-w-0 flex-col gap-2 lg:flex ${selected ? "hidden" : "flex"}`}>
          <div className="relative">
            <Search size={16} className="absolute left-3 top-3 text-slate-500"/>
            <Input type="search" className="!pl-9" maxLength={100} aria-label="Search conversations" placeholder="Search name or phone" value={raw} onChange={(e) => { setPage(0); setSearch(e.target.value); }} />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <Select aria-label="Status filter" value={status} onChange={(e) => {setPage(0); setStatus(e.target.value)}}>
              <option value="open">Open</option><option value="needs_human">Needs a human</option><option value="resolved">Resolved</option><option value="">All</option>
            </Select>
            <Select aria-label="Channel filter" value={channel} onChange={(e) => {setPage(0); setChannel(e.target.value)}}>
              <option value="">All channels</option><option value="whatsapp">WhatsApp</option><option value="webchat">Web chat</option><option value="voice">Voice</option><option value="sms">SMS</option>
            </Select>
          </div>
          <div className="conv-list">
            <QueryState q={q} empty={!q.data?.items?.length}>
              <ul>
                {q.data?.items?.map((c: any) => (
                  <li key={c.id}>
                    <button disabled={replying} aria-pressed={selected === c.id} onClick={() => setSelected(c.id)} className="conv-item">
                      <div className="conv-item-top">
                        <span className="conv-name">{c.contact.display_name || c.contact.phone}</span>
                        <div style={{ display:"flex", alignItems:"center", gap:6 }}>
                          {c.unread > 0 && <span className="conv-unread">{c.unread}</span>}
                          <span className="conv-time">{fmtUtc(c.updated_at)}</span>
                        </div>
                      </div>
                      <div className="conv-preview">{c.last_message || "—"}</div>
                      <div className="conv-badges">
                        <span className={`conv-ch-dot ch-${c.channel}`}/>
                        <span style={{ fontSize:11, color:"var(--muted)", textTransform:"capitalize" }}>{c.channel}</span>
                        <Badge>{c.status.replace(/_/g," ")}</Badge>
                        {c.priority !== "normal" && <Badge tone="red">{c.priority}</Badge>}
                        {(c.tags || []).slice(0, 3).map((tag: string) => (
                          <span key={tag} style={{ fontSize:10, color:"var(--muted)", background:"var(--hover)",
                            padding:"0 4px", borderRadius:3, border:"1px solid var(--line)" }}>{tag}</span>
                        ))}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            </QueryState>
          </div>
          {(page > 0 || q.data?.total > 30) && <div className="flex items-center justify-between text-xs">
            <Button size="sm" disabled={!page} aria-label="Previous conversations" onClick={()=>setPage(page-1)}><ChevronLeft size={15}/></Button>
            Page {page+1} of {Math.max(1,Math.ceil((q.data?.total ?? 0)/30))}
            <Button size="sm" disabled={!q.data || q.data.total <= (page+1)*30} aria-label="Next conversations" onClick={()=>setPage(page+1)}><ChevronRight size={15}/></Button>
          </div>}
          {user?.app_mode !== "production" && can("conversations.reply") && <details>
            <summary className="cursor-pointer py-2 text-sm font-medium">WhatsApp simulator</summary>
            <Simulator /><DemoOutbox />
          </details>}
        </div>
        <div style={{ minHeight:0, overflow:"hidden", borderRadius:"var(--radius)", border:"1px solid var(--line)", background:"var(--surface)" }} className={selected ? "" : "hidden lg:block"}>
          {selected ? <Thread key={selected} id={selected} drafts={drafts.current} back={() => setSelected(null)} /> :
          <div style={{ display:"flex", flexDirection:"column", alignItems:"center", justifyContent:"center",
            height:"100%", gap:8, padding:32, textAlign:"center", color:"var(--muted)", fontSize:13 }}>
            <MessagesSquare size={24} strokeWidth={1.5} style={{ color:"var(--subtle)" }}/>
            <span style={{ color:"var(--ink-3)" }}>Select a conversation</span>
          </div>}
        </div>
      </div>
    </div>
  );
}

const TL_ICON: Record<string, { dot: string; label: string }> = {
  conversation: { dot:"#3b82f6", label:"Conversation" },
  appointment:  { dot:"#10b981", label:"Appointment" },
  ticket:       { dot:"#f59e0b", label:"Ticket" },
};

function ContactDetail({ id, onClose }: { id: string; onClose: () => void }) {
  const q = useQuery({ queryKey: ["contact-detail", id], queryFn: () => api(`/contacts/${id}`) });
  const c = q.data;
  return (
    <Card title={c ? (c.display_name || c.phone || "Contact") : "Loading..."} actions={<Button size="sm" onClick={onClose}>Close</Button>}>
      <QueryState q={q}>
        {c && (
          <div className="space-y-4">
            {/* Contact info */}
            <div className="grid grid-cols-2 gap-3 text-sm md:grid-cols-4">
              <div><span style={{ fontSize:11, color:"var(--muted)", display:"block" }}>Phone</span>{c.phone || "—"}</div>
              <div><span style={{ fontSize:11, color:"var(--muted)", display:"block" }}>Language</span>{c.preferred_language || "—"}</div>
              <div><span style={{ fontSize:11, color:"var(--muted)", display:"block" }}>Consent</span><Badge>{c.consent_status}</Badge></div>
              <div><span style={{ fontSize:11, color:"var(--muted)", display:"block" }}>Verified</span>{c.identity_verified ? <Badge tone="green">yes</Badge> : "no"}</div>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-3 gap-3">
              <div className="rounded-lg border p-3 text-center" style={{ borderColor:"var(--line)" }}>
                <div style={{ fontSize:20, fontWeight:700 }}>{c.stats.conversations}</div>
                <div style={{ fontSize:11, color:"var(--muted)" }}>Conversations</div>
              </div>
              <div className="rounded-lg border p-3 text-center" style={{ borderColor:"var(--line)" }}>
                <div style={{ fontSize:20, fontWeight:700 }}>{c.stats.appointments}</div>
                <div style={{ fontSize:11, color:"var(--muted)" }}>Appointments</div>
              </div>
              <div className="rounded-lg border p-3 text-center" style={{ borderColor:"var(--line)" }}>
                <div style={{ fontSize:20, fontWeight:700 }}>{c.stats.tickets}</div>
                <div style={{ fontSize:11, color:"var(--muted)" }}>Tickets</div>
              </div>
            </div>

            {/* Timeline */}
            <div>
              <h3 style={{ fontSize:13, fontWeight:650, marginBottom:8 }}>Activity timeline</h3>
              {!c.timeline?.length
                ? <p style={{ fontSize:12, color:"var(--muted)" }}>No activity recorded.</p>
                : <div style={{ position:"relative", paddingLeft:20 }}>
                    <div style={{ position:"absolute", left:5, top:0, bottom:0, width:2, background:"var(--line)" }}/>
                    {c.timeline.map((ev: any, i: number) => {
                      const tl = TL_ICON[ev.type] || TL_ICON.conversation;
                      return (
                        <div key={i} style={{ position:"relative", paddingBottom:12, paddingLeft:16 }}>
                          <span style={{ position:"absolute", left:-2, top:4, width:10, height:10,
                            borderRadius:"50%", background:tl.dot, border:"2px solid var(--surface)" }}/>
                          <div style={{ fontSize:12, display:"flex", alignItems:"center", gap:6, flexWrap:"wrap" }}>
                            <span style={{ fontWeight:600 }}>{tl.label}</span>
                            {ev.ref && <span style={{ color:"var(--muted)" }}>{ev.ref}</span>}
                            <Badge>{ev.status}</Badge>
                            {ev.channel && <Badge>{ev.channel}</Badge>}
                            {ev.intent && <span style={{ color:"var(--muted)" }}>{ev.intent.replace(/_/g," ")}</span>}
                            {ev.kind && <Badge>{ev.kind}</Badge>}
                          </div>
                          <span style={{ fontSize:10.5, color:"var(--muted)" }}>{fmtUtc(ev.at)}</span>
                        </div>
                      );
                    })}
                  </div>}
            </div>
          </div>
        )}
      </QueryState>
    </Card>
  );
}

export function Contacts() {
  const [raw, setSearch] = useState("");
  const search = useSearch(raw);
  const [page, setPage] = useState(0);
  const [detail, setDetail] = useState<string | null>(null);
  const q = useQuery({ queryKey: ["contacts", search, page], queryFn: ({signal}) => api(`/contacts?limit=50&offset=${page*50}${search ? `&q=${encodeURIComponent(search)}` : ""}`, {signal}) });
  return (
    <>
      <PageHeader title="Contacts" />
      {detail && <div className="mb-4"><ContactDetail id={detail} onClose={() => setDetail(null)}/></div>}
      <Card actions={<Input aria-label="Search contacts" placeholder="Search name or phone" maxLength={100} value={raw} onChange={(e) => {setPage(0); setSearch(e.target.value)}} />}>
        <QueryState q={q} empty={!q.data?.items?.length}>
          <Table head={["Name", "Phone", "Language", "Consent", "Identity", "Tags", "Created"]}>
            {q.data?.items?.map((c: any) => (
              <tr key={c.id} style={{ cursor:"pointer" }} onClick={() => setDetail(c.id)}>
                <td className="font-medium">{c.display_name || "—"} {c.is_synthetic && <Badge tone="amber">synthetic</Badge>}</td>
                <td>{c.phone}</td><td>{c.preferred_language || "—"}</td><td><Badge>{c.consent_status}</Badge></td>
                <td>{c.identity_verified ? <Badge tone="green">verified</Badge> : "—"}</td>
                <td><div className="flex flex-wrap gap-1">{(c.tags || []).map((t: string) => <Badge key={t} tone="slate">{t}</Badge>)}</div></td>
                <td>{fmtUtc(c.created_at)}</td>
              </tr>
            ))}
          </Table>
        </QueryState>
        {(page > 0 || q.data?.items.length === 50) && <div className="mt-3 flex items-center gap-2">
          <Button size="sm" disabled={!page} onClick={()=>setPage(page-1)}>Previous</Button>
          Page {page+1}
          <Button size="sm" disabled={q.data?.items.length !== 50} onClick={()=>setPage(page+1)}>Next</Button>
        </div>}
      </Card>
    </>
  );
}
