import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useEffect, useState } from "react";
import { Badge, Button, Card, ConfirmButton, ErrorText, Field, Input, Notice, PageHeader, QueryState, Select, Stat, Table, Textarea } from "../components/ui";
import { api, download, fmtUtc } from "../lib/api";
import { useApp } from "../lib/app";
import { DemoOutbox } from "./Inbox";

// ------------------------------------------------------------------ Calls (simulated voice)
export function Calls() {
  const { user, can } = useApp();
  const qc = useQueryClient();
  const history = useQuery({ queryKey: ["calls"], queryFn: () => api("/calls?limit=50"), refetchInterval: 10000 });
  const [phone, setPhone] = useState("+237000000950");
  const [call, setCall] = useState<any | null>(null);
  const [lines, setLines] = useState<{ who: string; text: string }[]>([]);
  const [text, setText] = useState("");
  const refresh = () => qc.invalidateQueries({ queryKey: ["calls"] });
  const start = useMutation({ mutationFn: () => api("/calls/simulate/start", { body: { phone } }), onSuccess: (c) => { setCall(c); setLines([{ who: "system", text: "Call connected (simulated). Speak by typing; use the keypad for digits." }]); refresh(); } });
  const say = useMutation({
    mutationFn: (payload: { text?: string; dtmf?: string }) => api(`/calls/${call.id}/say`, { body: payload }),
    onSuccess: (r, payload) => {
      if (payload.text) setText("");
      setCall(r.call);
      setLines((l) => [...l, { who: "caller", text: r.heard }, ...(r.spoken ? [{ who: "ai", text: r.spoken }] : []),
        ...(r.transferred ? [{ who: "system", text: "Caller transferred to the human operator queue (simulated transfer)." }] : [])]);
      refresh();
    },
  });
  const hangup = useMutation({ mutationFn: () => api(`/calls/${call.id}/hangup`, { method: "POST" }), onSuccess: () => { setCall(null); refresh(); } });
  const submit = (e: FormEvent) => { e.preventDefault(); if (text.trim() && call && !say.isPending && !hangup.isPending) say.mutate({ text }); };
  const active = call && call.status === "in_progress";
  const canSim = user?.app_mode !== "production" && can("conversations.reply", "ai.playground");
  return (
    <>
      <PageHeader title="Calls" />
      <div className="mb-4"><Notice>Telephony not connected — this page simulates calls via typed text.</Notice></div>
      <div className="grid gap-4 xl:grid-cols-[440px_1fr]">
        <div className="space-y-4">
          {canSim && (
            <Card title="Call simulator" actions={call && <Badge>{call.status}</Badge>}>
              {!call ? (
                <form className="flex flex-wrap items-end gap-2" onSubmit={(e) => { e.preventDefault(); if (!start.isPending) start.mutate(); }}>
                  <Field label="Caller number (simulated)"><Input required pattern="\+?\d{8,15}" value={phone} onChange={(e) => setPhone(e.target.value)} /></Field>
                  <Button type="submit" variant="primary" disabled={start.isPending}>Start call</Button>
                </form>
              ) : (
                <>
                  <div role="log" aria-label="Simulated transcript" className="break-words max-h-80 min-h-[160px] space-y-2 overflow-y-auto rounded-md bg-slate-50 p-3 text-sm dark:bg-navy-950">
                    {lines.map((l, i) => (
                      <div key={i} className={l.who === "system" ? "text-center text-xs text-slate-500" : l.who === "ai" ? "text-navy-800 dark:text-slate-100" : "text-slate-600 dark:text-slate-300"}>
                        {l.who !== "system" && <strong>{l.who === "ai" ? "AI says: " : "Caller: "}</strong>}{l.text}
                      </div>
                    ))}
                  </div>
                  {active && (
                    <>
                      <form onSubmit={submit} className="mt-3 flex gap-2">
                        <Input disabled={say.isPending || hangup.isPending} aria-label="What the caller says" placeholder="What the caller says…" value={text} onChange={(e) => setText(e.target.value)} />
                        <Button type="submit" variant="primary" disabled={say.isPending || hangup.isPending || !text.trim()}>Say</Button>
                      </form>
                      <div className="mt-2 flex flex-wrap gap-1.5" aria-label="Keypad">
                        {"1234567890".split("").map((d) => <Button key={d} size="sm" disabled={say.isPending || hangup.isPending} onClick={() => say.mutate({ dtmf: d })}>{d}</Button>)}
                      </div>
                    </>
                  )}
                  <div className="mt-3 flex items-center gap-3"><Button variant="danger" size="sm" disabled={say.isPending || hangup.isPending} onClick={() => hangup.mutate()}>Hang up</Button><ErrorText error={say.error || hangup.error} /></div>
                </>
              )}
              <ErrorText error={start.error} />
            </Card>
          )}
          <DemoOutbox />
        </div>
        <Card title="Call history">
          <QueryState q={history} empty={!history.data?.items?.length}>
            <Table head={["Started", "Caller", "Status", "Disposition", "Turns", "Duration", ""]}>
              {history.data?.items?.map((c: any) => (
                <tr key={c.id}><td>{fmtUtc(c.started_at)}</td><td>{c.phone}</td><td><Badge>{c.status}</Badge></td><td>{c.disposition.replace(/_/g, " ") || "—"}</td>
                  <td>{c.turns}</td><td>{c.duration_seconds}s</td><td>{c.is_simulated && <Badge tone="amber">simulated</Badge>}</td></tr>
              ))}
            </Table>
          </QueryState>
        </Card>
      </div>
    </>
  );
}

// ------------------------------------------------------------------ Automation
export function Automation() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["automation"], queryFn: () => api("/automation") });
  const [f, setF] = useState<any | null>(null);
  useEffect(() => { if (q.data && !f) setF({ ...q.data.settings, offsets: (q.data.settings.reminder_offsets_hours || []).join(", ") }); }, [q.data, f]);
  const refresh = () => qc.invalidateQueries({ queryKey: ["automation"] });
  const save = useMutation({
    mutationFn: () => api("/automation/settings", { method: "PUT", body: {
      reminders_enabled: f.reminders_enabled, survey_enabled: f.survey_enabled, ticket_notifications_enabled: f.ticket_notifications_enabled,
      whatsapp_reminder_template: f.whatsapp_reminder_template || "",
      reminder_offsets_hours: f.offsets.trim() ? f.offsets.split(",").map(Number) : [] } }),
    onSuccess: refresh,
  });
  const run = useMutation({ mutationFn: () => api("/automation/run", { method: "POST" }), onSuccess: refresh });
  const toggle = (k: string, label: string, hint: string) => (
    <label className="flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1" checked={!!f[k]} onChange={(e) => setF({ ...f, [k]: e.target.checked })} />
      <span><span className="font-medium">{label}</span><span className="block text-xs text-slate-500">{hint}</span></span></label>
  );
  return (
    <>
      <PageHeader title="Automation"
        actions={<ConfirmButton size="md" variant="primary" disabled={run.isPending || !q.data || save.isPending} onConfirm={() => run.mutate()} label="Run reminders now" message={q.data?.whatsapp_live?"This can send live WhatsApp messages using saved settings. Run now?":"Simulate reminders using saved settings?"}/>} />
      {run.data && <div className="mb-4"><Notice tone="green">Run complete: {run.data.reminders} reminder(s) sent or simulated, {run.data.skipped} skipped.</Notice></div>}
      <ErrorText error={run.error} />
      <QueryState q={q}>
        {f && q.data && (
          <div className="grid gap-4 lg:grid-cols-[420px_1fr]">
            <Card title="Workflows">
              <form className="space-y-4" onChange={()=>save.reset()} onSubmit={e=>{e.preventDefault();save.mutate()}}>
                {toggle("reminders_enabled", "Appointment reminders", "Sent on the patient's WhatsApp thread before the appointment.")}
                <Field label="Reminder times (hours before, comma-separated)" hint="Up to five values from 1 to 168 hours. Example 24, 2"><Input required={f.reminders_enabled} pattern="[0-9]{1,3}( *, *[0-9]{1,3}){0,4}" value={f.offsets} onChange={(e) => setF({ ...f, offsets: e.target.value })} /></Field>
                <Field label="Approved WhatsApp template name" hint="Required in live mode for reminders outside the 24-hour window. Without it those reminders are skipped and logged as “needs template”.">
                  <Input pattern="[a-z0-9_]*" value={f.whatsapp_reminder_template} onChange={(e) => setF({ ...f, whatsapp_reminder_template: e.target.value })} /></Field>
                {toggle("survey_enabled", "Satisfaction survey", "Asks for a 1–5 rating when an agent resolves a conversation.")}
                {toggle("ticket_notifications_enabled", "Complaint status notifications", "Tells the patient when the status of their complaint changes.")}
                <div className="flex items-center gap-3"><Button variant="primary" disabled={save.isPending} type="submit">Save</Button>{save.isSuccess && <span role="status">Saved</span>}<ErrorText error={save.error} /></div>
                <p className="text-xs text-slate-500">Scheduler: {q.data.scheduler_in_process ? "runs every minute inside the API process" : "expected as a separate worker (python -m app.worker)"}. WhatsApp sending is {q.data.whatsapp_live ? "LIVE" : "simulated"}.</p>
                <p className="text-xs text-slate-500">Not built yet: custom workflow builder, outreach campaigns, opening-hours notices, unanswered-enquiry follow-ups, approval steps.</p>
              </form>
            </Card>
            <Card title="Execution history (latest 100)">
              {!q.data.runs.length ? <p className="py-6 text-center text-sm text-slate-500">Nothing has been sent yet.</p> : (
                <Table head={["When", "Workflow", "Target", "Result"]}>
                  {q.data.runs.map((r: any) => <tr key={r.id}><td>{fmtUtc(r.created_at)}</td><td>{r.kind.replace(/_/g, " ")}</td><td className="font-mono text-xs">{r.target_ref}</td><td><Badge>{r.status}</Badge></td></tr>)}
                </Table>
              )}
            </Card>
          </div>
        )}
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Website chat
export function WebChat() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["settings"], queryFn: () => api("/settings") });
  const enabled = q.data?.values?.webchat_enabled;
  const toggle = useMutation({ mutationFn: (value: boolean) => api("/settings/webchat_enabled", { method: "PUT", body: { value } }), onSuccess: () => qc.invalidateQueries({ queryKey: ["settings"] }) });
  const [copyResult, setCopyResult] = useState("");
  const origin = window.location.origin;
  const snippet = `<script src="${origin}/widget.js" data-api="${origin}" data-lang="fr" defer></script>`;
  return (
    <>
      <PageHeader title="Website Chat" />
      <QueryState q={q}>
        <div className="grid gap-4 lg:grid-cols-2">
          <Card title="Status" actions={<Badge tone={enabled ? "green" : "red"}>{enabled ? "enabled" : "disabled"}</Badge>}>
            <p className="text-sm text-slate-600 dark:text-slate-300">When disabled, the public chat endpoints reject every request and the bubble shows an unavailable message.</p>
            <div className="mt-3"><ConfirmButton size="md" disabled={toggle.isPending || enabled === undefined} variant={enabled ? "danger" : "primary"} label={enabled ? "Disable website chat" : "Enable website chat"} message="Change the availability of the public website chat?" onConfirm={() => toggle.mutate(!enabled)} /></div>
            <ErrorText error={toggle.error} />
            <ul className="mt-4 list-disc space-y-1 pl-5 text-xs text-slate-600 dark:text-slate-300">
              <li>Visitors must accept the privacy notice before the first message.</li>
              <li>Limits: 15 messages per minute per chat, 10 new chats per hour per address.</li>
              <li>Identity-protected actions (viewing, cancelling or moving appointments) are refused on web chat and passed to staff; the authenticated patient portal is not built yet.</li>
            </ul>
          </Card>
          <Card title="Embed on the hospital website">
            <p className="text-sm text-slate-600 dark:text-slate-300">Paste this before <code>&lt;/body&gt;</code>. Replace the address with the public HTTPS address of this platform, and add the website's origin to <code>CORS_ORIGINS</code>.</p>
            <pre className="mt-3 overflow-x-auto rounded-md bg-slate-900 p-3 text-xs text-slate-100">{snippet}</pre>
            <p role="status" className="mt-2 text-sm">{copyResult}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button onClick={async () => {
                try { await navigator.clipboard.writeText(snippet); setCopyResult("Snippet copied."); }
                catch { setCopyResult("Clipboard unavailable. Select and copy the code above."); }
              }}>Copy snippet</Button>
              <a className="inline-flex items-center rounded-md border border-slate-300 px-3.5 py-2 text-sm font-medium hover:bg-slate-50 dark:border-navy-700 dark:hover:bg-navy-800" href="/widget-demo.html" target="_blank" rel="noreferrer">Open test page</a>
            </div>
          </Card>
        </div>
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Reports + feedback
export function Reports() {
  const [page, setPage] = useState(0); const [busy, setBusy] = useState(false); const [period, setPeriod] = useState("daily");
  const [days, setDays] = useState(30);
  const q = useQuery({ queryKey: ["report", period, days], queryFn: () => api(`/reports/operational?period=${period}&days=${days}`) });
  const fb = useQuery({ queryKey: ["feedback"], queryFn: () => api("/feedback?limit=20") });
  const [error, setError] = useState<Error | null>(null);
  const get = (format: string) => { setBusy(true); return download(`/reports/operational?period=${period}&days=${days}&format=${format}`, `micei-${period}-report.${format}`).then(() => setError(null)).catch(setError).finally(() => setBusy(false)); };
  return (
    <>
      <PageHeader title="Reports"
        actions={<>
          <Select aria-label="Period" value={period} onChange={(e) => {setPage(0); setPeriod(e.target.value)}}>{["daily", "weekly", "monthly", "annual"].map((p) => <option key={p}>{p}</option>)}</Select>
          <Select aria-label="Range" value={days} onChange={(e) => {setPage(0); setDays(Number(e.target.value))}}>{[7, 30, 90, 365, 1825].map((n) => <option key={n} value={n}>Last {n} days</option>)}</Select>
          {["csv", "xlsx", "pdf"].map((f) => <Button disabled={busy || !q.data?.rows?.length} key={f} onClick={() => get(f)}>{f.toUpperCase()}</Button>)}
        </>} />
      <ErrorText error={error} />
      <Card title={q.data?.title ?? "Report"}>
        {q.data?.app_mode === "demo" && <div className="mb-3"><Notice>Includes synthetic demonstration data.</Notice></div>}
        <QueryState q={q} empty={!q.data?.rows?.length}>
          <Table head={["Period", ...(q.data?.columns ?? []).map((c: any) => c.label)]}>
            {q.data?.rows?.slice(page*25, page*25+25).map((r: any) => (
              <tr key={r.period} className="tabular-nums"><td className="whitespace-nowrap font-medium">{r.period}</td>{q.data.columns.map((c: any) => <td key={c.key}>{r[c.key] ?? "—"}</td>)}</tr>
            ))}
          </Table>
                  {(q.data?.rows?.length ?? 0) > 25 && <div className="mt-3 flex flex-wrap items-center justify-end gap-3 text-sm">
            <Button disabled={!page} onClick={() => setPage(page-1)}>Previous</Button>
            <span role="status">Page {page+1} of {Math.ceil(q.data.rows.length/25)}</span>
            <Button disabled={(page+1)*25 >= q.data.rows.length} onClick={() => setPage(page+1)}>Next</Button>
          </div>}</QueryState>
        <p className="mt-3 text-xs text-slate-500">Not in this report yet: agent productivity, call abandonment, handling and waiting times, knowledge-base performance, SLA compliance, scheduled e-mail distribution.</p>
      </Card>
      <Card title="Patient satisfaction · all time" className="mt-4">
        <QueryState q={fb}>
          {fb.data && (
            <div className="grid gap-4 md:grid-cols-[220px_1fr]">
              <div className="space-y-3"><Stat label="Average rating" value={fb.data.average == null ? "—" : `${fb.data.average} / 5`} hint={`${fb.data.responses} response(s)`} /></div>
              <div className="space-y-1.5">
                {[5, 4, 3, 2, 1].map((n) => {
                  const count = fb.data.distribution[String(n)] ?? 0;
                  const pct = fb.data.responses ? Math.round((100 * count) / fb.data.responses) : 0;
                  return (<div key={n} className="flex items-center gap-2 text-xs"><span className="w-6 text-right font-medium">{n}</span>
                    <div className="h-3 flex-1 rounded bg-slate-100 dark:bg-navy-800"><div className="h-3 rounded bg-accent-500" style={{ width: `${pct}%` }} /></div><span className="w-16 tabular-nums text-slate-500">{count} ({pct}%)</span></div>);
                })}
              </div>
            </div>
          )}
        </QueryState>
      </Card>
    </>
  );
}

// ------------------------------------------------------------------ Backups
export function Backups() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["backups"], queryFn: () => api("/backups") });
  const refresh = () => qc.invalidateQueries({ queryKey: ["backups"] });
  const run = useMutation({ mutationFn: () => api("/backups/run", { method: "POST" }), onSuccess: refresh });
  const verify = useMutation({ mutationFn: (id: string) => api(`/backups/${id}/verify`, { method: "POST" }), onSuccess: refresh });
  return (
    <>
      <PageHeader title="Backups"
        actions={<ConfirmButton size="md" variant="primary" label="Create backup now" message="Export and encrypt the full database now?" disabled={run.isPending || !q.data?.key_configured} onConfirm={() => run.mutate()} />} />
      <QueryState q={q}>
        {q.data && (
          <div className="space-y-4">
            {!q.data.key_configured && <Notice tone="red">BACKUP_KEY is not set, so backups cannot be created. Generate a key (see .env.example), add it to the environment, restart the backend — and keep a copy of the key somewhere other than this server.</Notice>}
            <ErrorText error={run.error || verify.error} />
            <Card title={`Backup files — ${q.data.directory}`}>
              {!q.data.items.length ? <p className="py-6 text-center text-sm text-slate-500">No backup has been created yet.</p> : (
                <Table head={["Created", "File", "Size", "SHA-256", "Status", ""]}>
                  {q.data.items.map((b: any) => (
                    <tr key={b.id}><td>{fmtUtc(b.created_at)}</td><td className="font-mono text-xs">{b.filename}</td><td>{(b.size_bytes / 1024).toFixed(1)} KB</td>
                      <td className="font-mono text-xs" title={b.sha256}>{b.sha256.slice(0, 16)}…</td><td><Badge tone={b.status === "failed" ? "red" : "green"}>{b.status}</Badge> <span className="text-xs text-slate-500">{b.detail}</span></td>
                      <td><Button size="sm" disabled={verify.isPending} onClick={() => verify.mutate(b.id)}>Verify</Button></td></tr>
                  ))}
                </Table>
              )}
            </Card>
            <Notice tone="blue">Not automated yet: scheduled backups, off-site copy, retention clean-up. Restore with <code>python -m scripts.restore_backup &lt;file&gt;</code> into an empty database (see docs/OPERATIONS.md) — and rehearse it.</Notice>
          </div>
        )}
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Notifications center
const KIND_LIGHT: Record<string, { bg: string; color: string; label: string }> = {
  escalation:  { bg:"#fef2f2", color:"#b91c1c", label:"Escalation" },
  ticket:      { bg:"#fffbeb", color:"#92400e", label:"Ticket" },
  appointment: { bg:"#f0fdf4", color:"#166534", label:"Appointment" },
  system:      { bg:"#eff6ff", color:"#1e40af", label:"System" },
  mention:     { bg:"#faf5ff", color:"#6b21a8", label:"Mention" },
};
const KIND_DARK: Record<string, { bg: string; color: string; label: string }> = {
  escalation:  { bg:"rgba(185,28,28,.15)", color:"#f87171", label:"Escalation" },
  ticket:      { bg:"rgba(146,64,14,.15)", color:"#fbbf24", label:"Ticket" },
  appointment: { bg:"rgba(22,101,52,.15)", color:"#4ade80", label:"Appointment" },
  system:      { bg:"rgba(30,64,175,.15)", color:"#93c5fd", label:"System" },
  mention:     { bg:"rgba(107,33,168,.15)", color:"#c084fc", label:"Mention" },
};

export function Notifications() {
  const { dark } = useApp();
  const KIND_STYLE = dark ? KIND_DARK : KIND_LIGHT;
  const qc = useQueryClient();
  const [showAll, setShowAll] = useState(true);
  const q = useQuery({
    queryKey: ["notifications", showAll],
    queryFn: () => api(`/notifications?limit=100${showAll ? "" : "&unread_only=true"}`),
    refetchInterval: 30000,
  });
  const markRead = useMutation({
    mutationFn: (id: string) => api(`/notifications/${id}/read`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });
  const markAllRead = useMutation({
    mutationFn: () => api("/notifications/read-all", { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const items = q.data?.items || [];
  const unread = q.data?.unread || 0;

  return (
    <>
      <PageHeader title="Notifications"
        subtitle={`${unread} unread notification${unread !== 1 ? "s" : ""}`}
        actions={<>
          <Button size="sm" onClick={() => setShowAll(!showAll)}>
            {showAll ? "Unread only" : "Show all"}
          </Button>
          {unread > 0 && (
            <Button size="sm" variant="primary" disabled={markAllRead.isPending}
              onClick={() => markAllRead.mutate()}>
              Mark all read
            </Button>
          )}
        </>} />
      <QueryState q={q} empty={!items.length}>
        <div className="space-y-2">
          {items.map((n: any) => {
            const ks = KIND_STYLE[n.kind] || KIND_STYLE.system;
            return (
              <div key={n.id}
                style={{
                  display:"flex", alignItems:"flex-start", gap:12, padding:"12px 16px",
                  background: n.is_read ? "var(--surface)" : "var(--canvas)",
                  border: `1px solid ${n.is_read ? "var(--line)" : "var(--brand)"}`,
                  borderRadius:8, opacity: n.is_read ? 0.75 : 1,
                  cursor: n.link ? "pointer" : undefined,
                }}
                onClick={() => {
                  if (!n.is_read) markRead.mutate(n.id);
                  if (n.link) window.location.hash = "";  // navigate handled by Link below
                }}>
                <span style={{
                  display:"inline-flex", alignItems:"center", justifyContent:"center",
                  width:28, height:28, borderRadius:6, fontSize:11, fontWeight:700,
                  background: ks.bg, color: ks.color, flexShrink:0,
                  letterSpacing:".02em",
                }}>{ks.label.charAt(0)}</span>
                <div style={{ flex:1, minWidth:0 }}>
                  <div style={{ display:"flex", alignItems:"center", gap:8, marginBottom:2 }}>
                    <span style={{ fontWeight:600, fontSize:13 }}>{n.title}</span>
                    {!n.is_read && <span style={{ width:7, height:7, borderRadius:"50%", background:"var(--brand)", flexShrink:0 }}/>}
                  </div>
                  {n.body && <p style={{ fontSize:12, color:"var(--muted)", margin:0, lineHeight:1.5 }}>{n.body}</p>}
                  <div style={{ display:"flex", alignItems:"center", gap:8, marginTop:4, fontSize:11, color:"var(--muted)" }}>
                    <Badge>{ks.label}</Badge>
                    <span>{fmtUtc(n.created_at)}</span>
                    {n.link && <a href={n.link} style={{ color:"var(--brand)", fontWeight:600 }} onClick={e => e.stopPropagation()}>View</a>}
                  </div>
                </div>
                {!n.is_read && (
                  <Button size="sm" onClick={(e) => { e.stopPropagation(); markRead.mutate(n.id); }}>
                    Dismiss
                  </Button>
                )}
              </div>
            );
          })}
        </div>
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Campaigns
const CAMPAIGN_STATUSES = ["draft","pending_approval","approved","scheduled","running","paused","completed","cancelled","failed"] as const;
export function Campaigns() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("");
  const q = useQuery({ queryKey: ["campaigns", status], queryFn: () => api(`/campaigns?limit=50${status ? `&status=${status}` : ""}`) });
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: "", description: "", campaign_type: "one_time", channel: "whatsapp" });
  const create = useMutation({
    mutationFn: () => api("/campaigns", { body: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["campaigns"] }); setShowCreate(false); setForm({ name: "", description: "", campaign_type: "one_time", channel: "whatsapp" }); },
  });
  const transition = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) => api(`/campaigns/${id}/${action}`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["campaigns"] }),
  });
  return (
    <>
      <PageHeader title="Campaigns"
        actions={<>
          <Select aria-label="Status" value={status} onChange={e => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            {CAMPAIGN_STATUSES.map(s => <option key={s} value={s}>{s.replace(/_/g, " ")}</option>)}
          </Select>
          <Button variant="primary" onClick={() => setShowCreate(!showCreate)}>New campaign</Button>
        </>} />
      {showCreate && (
        <Card title="Create campaign" className="mb-4">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); create.mutate(); }}>
            <Field label="Campaign name"><Input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Type"><Select value={form.campaign_type} onChange={e => setForm({ ...form, campaign_type: e.target.value })}>
              <option value="one_time">One-time</option><option value="recurring">Recurring</option><option value="drip">Drip</option>
            </Select></Field>
            <Field label="Channel"><Select value={form.channel} onChange={e => setForm({ ...form, channel: e.target.value })}>
              <option value="whatsapp">WhatsApp</option><option value="email">Email</option><option value="sms">SMS</option>
            </Select></Field>
            <div className="sm:col-span-2"><Field label="Description"><Input value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></Field></div>
            <div className="flex items-center gap-3 sm:col-span-2">
              <Button type="submit" variant="primary" disabled={create.isPending}>Create</Button>
              <Button onClick={() => setShowCreate(false)}>Cancel</Button>
              <ErrorText error={create.error} />
            </div>
          </form>
        </Card>
      )}
      <QueryState q={q} empty={!q.data?.items?.length}>
        <Table head={["Name", "Type", "Channel", "Status", "Scheduled", "Created", ""]}>
          {q.data?.items?.map((c: any) => (
            <tr key={c.id}>
              <td>{c.name}</td><td>{c.campaign_type}</td><td>{c.channel}</td>
              <td><Badge>{c.status}</Badge></td>
              <td>{c.schedule_at ? fmtUtc(c.schedule_at) : "—"}</td>
              <td>{fmtUtc(c.created_at)}</td>
              <td className="flex gap-1">
                {c.status === "draft" && <Button size="sm" disabled={transition.isPending} onClick={() => transition.mutate({ id: c.id, action: "submit" })}>Submit</Button>}
                {c.status === "pending_approval" && <Button size="sm" variant="primary" disabled={transition.isPending} onClick={() => transition.mutate({ id: c.id, action: "approve" })}>Approve</Button>}
                {["draft","pending_approval","approved","scheduled"].includes(c.status) && <Button size="sm" variant="danger" disabled={transition.isPending} onClick={() => transition.mutate({ id: c.id, action: "cancel" })}>Cancel</Button>}
              </td>
            </tr>
          ))}
        </Table>
        <ErrorText error={transition.error} />
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Email Newsletter
const NL_TEMPLATES = ["blank","hospital_news","eye_health","glaucoma","cataract","pediatric","retina","outreach","world_sight_day","events","new_services","conferences","partners","staff","research"];
export function EmailNewsletter() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["newsletters"], queryFn: () => api("/newsletters?limit=50") });
  const [editing, setEditing] = useState<any | null>(null);
  const [form, setForm] = useState({ name: "", subject: "", subject_fr: "", preheader: "", template_key: "blank", html_content: "", text_content: "" });
  const create = useMutation({
    mutationFn: () => api("/newsletters", { body: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["newsletters"] }); setEditing(null); },
  });
  const update = useMutation({
    mutationFn: () => api(`/newsletters/${editing.id}`, { method: "PUT", body: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["newsletters"] }); setEditing(null); },
  });
  const transition = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) => api(`/newsletters/${id}/${action}`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["newsletters"] }),
  });
  const openEdit = (nl: any) => { setEditing(nl); setForm({ name: nl.name, subject: nl.subject, subject_fr: nl.subject_fr, preheader: nl.preheader, template_key: nl.template_key, html_content: nl.html_content, text_content: nl.text_content }); };
  const openNew = () => { setEditing({ id: null }); setForm({ name: "", subject: "", subject_fr: "", preheader: "", template_key: "blank", html_content: "", text_content: "" }); };
  return (
    <>
      <PageHeader title="Email Newsletters"
        actions={<Button variant="primary" onClick={openNew}>New newsletter</Button>} />
      {editing && (
        <Card title={editing.id ? "Edit newsletter" : "New newsletter"} className="mb-4">
          <form className="space-y-3" onSubmit={e => { e.preventDefault(); editing.id ? update.mutate() : create.mutate(); }}>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Name"><Input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></Field>
              <Field label="Template"><Select value={form.template_key} onChange={e => setForm({ ...form, template_key: e.target.value })}>
                {NL_TEMPLATES.map(t => <option key={t} value={t}>{t.replace(/_/g, " ")}</option>)}
              </Select></Field>
              <Field label="Subject (EN)"><Input required value={form.subject} onChange={e => setForm({ ...form, subject: e.target.value })} /></Field>
              <Field label="Subject (FR)"><Input value={form.subject_fr} onChange={e => setForm({ ...form, subject_fr: e.target.value })} /></Field>
              <Field label="Preheader"><Input value={form.preheader} onChange={e => setForm({ ...form, preheader: e.target.value })} /></Field>
            </div>
            <Field label="HTML content"><Textarea rows={8} value={form.html_content} onChange={e => setForm({ ...form, html_content: e.target.value })} /></Field>
            <Field label="Plain text alternative"><Textarea rows={4} value={form.text_content} onChange={e => setForm({ ...form, text_content: e.target.value })} /></Field>
            <div className="flex items-center gap-3">
              <Button type="submit" variant="primary" disabled={create.isPending || update.isPending}>{editing.id ? "Save" : "Create"}</Button>
              <Button onClick={() => setEditing(null)}>Cancel</Button>
              <ErrorText error={create.error || update.error} />
            </div>
          </form>
        </Card>
      )}
      <QueryState q={q} empty={!q.data?.items?.length}>
        <Table head={["Name", "Subject", "Template", "Status", "Sent", "Opens", "Clicks", "Created", ""]}>
          {q.data?.items?.map((nl: any) => (
            <tr key={nl.id}>
              <td>{nl.name}</td><td>{nl.subject}</td><td>{nl.template_key}</td>
              <td><Badge>{nl.status}</Badge></td>
              <td>{nl.sent_count || 0}</td><td>{nl.open_count || 0}</td><td>{nl.click_count || 0}</td>
              <td>{fmtUtc(nl.created_at)}</td>
              <td className="flex gap-1">
                {nl.status === "draft" && <Button size="sm" onClick={() => openEdit(nl)}>Edit</Button>}
                {nl.status === "draft" && <Button size="sm" disabled={transition.isPending} onClick={() => transition.mutate({ id: nl.id, action: "submit" })}>Submit</Button>}
                {nl.status === "review" && <Button size="sm" variant="primary" disabled={transition.isPending} onClick={() => transition.mutate({ id: nl.id, action: "approve" })}>Approve</Button>}
              </td>
            </tr>
          ))}
        </Table>
        <ErrorText error={transition.error} />
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ WhatsApp Broadcasts
export function WhatsAppBroadcasts() {
  const qc = useQueryClient();
  const templates = useQuery({ queryKey: ["wa-templates"], queryFn: () => api("/whatsapp/templates") });
  const broadcasts = useQuery({ queryKey: ["wa-broadcasts"], queryFn: () => api("/whatsapp/broadcasts?limit=50") });
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: "", template_id: "", variables: {} as Record<string, string> });
  const create = useMutation({
    mutationFn: () => api("/whatsapp/broadcasts", { body: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["wa-broadcasts"] }); setShowCreate(false); },
  });
  const transition = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) => api(`/whatsapp/broadcasts/${id}/${action}`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["wa-broadcasts"] }),
  });
  const syncTemplates = useMutation({
    mutationFn: () => api("/whatsapp/templates/sync", { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["wa-templates"] }),
  });
  return (
    <>
      <PageHeader title="WhatsApp Broadcasts"
        actions={<>
          <Button size="sm" disabled={syncTemplates.isPending} onClick={() => syncTemplates.mutate()}>Sync templates</Button>
          <Button variant="primary" onClick={() => setShowCreate(!showCreate)}>New broadcast</Button>
        </>} />
      {showCreate && (
        <Card title="Create broadcast" className="mb-4">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); create.mutate(); }}>
            <Field label="Broadcast name"><Input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Template">
              <Select value={form.template_id} onChange={e => setForm({ ...form, template_id: e.target.value })}>
                <option value="">Select template...</option>
                {(templates.data?.items || []).map((t: any) => <option key={t.id} value={t.id}>{t.name} ({t.language}) — {t.status}</option>)}
              </Select>
            </Field>
            <div className="flex items-center gap-3 sm:col-span-2">
              <Button type="submit" variant="primary" disabled={create.isPending}>Create</Button>
              <Button onClick={() => setShowCreate(false)}>Cancel</Button>
              <ErrorText error={create.error} />
            </div>
          </form>
        </Card>
      )}
      {!(templates.data?.items?.length) && (
        <div className="mb-4"><Notice tone="amber">No WhatsApp templates synced yet. Templates require Meta Business API credentials and approved message templates.</Notice></div>
      )}
      <Card title="Broadcasts">
        <QueryState q={broadcasts} empty={!broadcasts.data?.items?.length}>
          <Table head={["Name", "Template", "Status", "Recipients", "Delivered", "Read", "Failed", "Created", ""]}>
            {broadcasts.data?.items?.map((b: any) => (
              <tr key={b.id}>
                <td>{b.name}</td><td>{b.template_name || "—"}</td>
                <td><Badge>{b.status}</Badge></td>
                <td>{b.recipient_count || 0}</td><td>{b.delivered_count || 0}</td><td>{b.read_count || 0}</td><td>{b.failed_count || 0}</td>
                <td>{fmtUtc(b.created_at)}</td>
                <td className="flex gap-1">
                  {b.status === "draft" && <Button size="sm" variant="primary" disabled={transition.isPending} onClick={() => transition.mutate({ id: b.id, action: "approve" })}>Approve</Button>}
                  {["draft","approved"].includes(b.status) && <Button size="sm" variant="danger" disabled={transition.isPending} onClick={() => transition.mutate({ id: b.id, action: "cancel" })}>Cancel</Button>}
                </td>
              </tr>
            ))}
          </Table>
          <ErrorText error={transition.error} />
        </QueryState>
      </Card>
      <Card title="Synced templates" className="mt-4">
        <QueryState q={templates} empty={!templates.data?.items?.length}>
          <Table head={["Name", "Language", "Category", "Status", "Synced"]}>
            {templates.data?.items?.map((t: any) => (
              <tr key={t.id}><td>{t.name}</td><td>{t.language}</td><td>{t.category}</td><td><Badge>{t.status}</Badge></td><td>{t.synced_at ? fmtUtc(t.synced_at) : "—"}</td></tr>
            ))}
          </Table>
        </QueryState>
      </Card>
    </>
  );
}

// ------------------------------------------------------------------ My account (MFA)
export function Account() {
  const { user, refresh } = useApp();
  const [setup, setSetup] = useState<any | null>(null);
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const begin = useMutation({ mutationFn: () => api("/auth/mfa/setup", { method: "POST" }), onSuccess: setSetup });
  const enable = useMutation({ mutationFn: () => api("/auth/mfa/enable", { body: { code } }), onSuccess: async () => { setSetup(null); setCode(""); await refresh().catch(()=>window.location.reload()); } });
  const disable = useMutation({ mutationFn: () => api("/auth/mfa/disable", { body: { password } }), onSuccess: async () => { setPassword(""); await refresh().catch(()=>window.location.reload()); } });
  if (!user) return null;
  return (
    <>
      <PageHeader title="My Account" subtitle={`${user.full_name} · ${user.email} · ${user.role}`} />
      <div className="max-w-xl">
        <Card title="Two-step sign-in (authenticator app)" actions={<Badge tone={user.mfa_enabled ? "green" : "amber"}>{user.mfa_enabled ? "enabled" : "not enabled"}</Badge>}>
          {user.mfa_enabled ? (
            <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); disable.mutate(); }}>
              <p className="text-sm text-slate-600 dark:text-slate-300">A 6-digit code from your authenticator app is required each time you sign in.</p>
              <Field label="Confirm your password to turn it off"><Input type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
              <div className="flex items-center gap-3"><Button type="submit" variant="danger" disabled={disable.isPending}>Turn off two-step sign-in</Button><ErrorText error={disable.error} /></div>
            </form>
          ) : !setup ? (
            <div className="space-y-3">
              <p className="text-sm text-slate-600 dark:text-slate-300">Protect your account with a time-based code (Google Authenticator, Microsoft Authenticator, Authy…).</p>
              <Button variant="primary" disabled={begin.isPending} onClick={() => begin.mutate()}>Set up</Button><ErrorText error={begin.error} />
            </div>
          ) : (
            <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); enable.mutate(); }}>
              <p className="text-sm text-slate-600 dark:text-slate-300">1. In your authenticator app choose “enter a setup key” and type this key (time-based, 6 digits):</p>
              <pre className="select-all rounded-md bg-slate-100 p-3 text-center font-mono text-sm tracking-widest dark:bg-navy-800">{setup.secret.match(/.{1,4}/g).join(" ")}</pre>
              <p className="text-sm text-slate-600 dark:text-slate-300">2. Enter the 6-digit code the app shows:</p>
              <Input aria-label="Authentication code" autoComplete="one-time-code" pattern="[0-9]{6}" inputMode="numeric" required maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} />
              <div className="flex items-center gap-3"><Button type="submit" variant="primary" disabled={enable.isPending}>Confirm and enable</Button><ErrorText error={enable.error} /></div>
            </form>
          )}
        </Card>
      </div>
    </>
  );
}

