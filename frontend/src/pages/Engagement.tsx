/**
 * Referral management, Workforce management, QA Scorecards, Workflow Builder, Integrations
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Badge, Button, Card, ErrorText, Field, Input, PageHeader, QueryState, Select, Stat, Table, Textarea } from "../components/ui";
import { api, fmtUtc } from "../lib/api";
import { useApp } from "../lib/app";

// ------------------------------------------------------------------ Referrals
const REF_STATUSES = ["received","contacted","booked","completed","lost"] as const;
const REF_TYPES = ["physician","partner","self","other"] as const;
export function Referrals() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("");
  const q = useQuery({ queryKey: ["referrals", status], queryFn: () => api(`/referrals?limit=50${status ? `&status=${status}` : ""}`) });
  const stats = useQuery({ queryKey: ["referral-stats"], queryFn: () => api("/referrals/stats") });
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ contact_id: "", referrer_name: "", referrer_type: "physician", referrer_organization: "", referrer_phone: "", referrer_email: "", reason: "", department_id: "" });
  const create = useMutation({
    mutationFn: () => api("/referrals", { body: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["referrals"] }); qc.invalidateQueries({ queryKey: ["referral-stats"] }); setShowCreate(false); },
  });
  const updateStatus = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) => api(`/referrals/${id}/status`, { method: "PUT", body: { status } }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["referrals"] }); qc.invalidateQueries({ queryKey: ["referral-stats"] }); },
  });
  const s = stats.data;
  return (
    <>
      <PageHeader title="Referrals"
        actions={<>
          <Select aria-label="Status" value={status} onChange={e => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            {REF_STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
          </Select>
          <Button variant="primary" onClick={() => setShowCreate(!showCreate)}>New referral</Button>
        </>} />
      {s && (
        <div className="mb-4 grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label="Total referrals" value={s.total} />
          <Stat label="Conversion rate" value={s.conversion_rate != null ? `${s.conversion_rate}%` : "—"} hint="Received → Completed" />
          <Stat label="Pending contact" value={s.by_status?.received || 0} />
          <Stat label="Booked" value={s.by_status?.booked || 0} />
        </div>
      )}
      {showCreate && (
        <Card title="New referral" className="mb-4">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); create.mutate(); }}>
            <Field label="Contact ID"><Input required value={form.contact_id} onChange={e => setForm({ ...form, contact_id: e.target.value })} /></Field>
            <Field label="Referrer name"><Input required value={form.referrer_name} onChange={e => setForm({ ...form, referrer_name: e.target.value })} /></Field>
            <Field label="Referrer type"><Select value={form.referrer_type} onChange={e => setForm({ ...form, referrer_type: e.target.value })}>
              {REF_TYPES.map(t => <option key={t} value={t}>{t.replace(/_/g, " ")}</option>)}
            </Select></Field>
            <Field label="Organization"><Input value={form.referrer_organization} onChange={e => setForm({ ...form, referrer_organization: e.target.value })} /></Field>
            <Field label="Phone"><Input value={form.referrer_phone} onChange={e => setForm({ ...form, referrer_phone: e.target.value })} /></Field>
            <Field label="Email"><Input type="email" value={form.referrer_email} onChange={e => setForm({ ...form, referrer_email: e.target.value })} /></Field>
            <div className="sm:col-span-2"><Field label="Reason for referral"><Textarea rows={3} value={form.reason} onChange={e => setForm({ ...form, reason: e.target.value })} /></Field></div>
            <div className="flex items-center gap-3 sm:col-span-2">
              <Button type="submit" variant="primary" disabled={create.isPending}>Create</Button>
              <Button onClick={() => setShowCreate(false)}>Cancel</Button>
              <ErrorText error={create.error} />
            </div>
          </form>
        </Card>
      )}
      <QueryState q={q} empty={!q.data?.items?.length}>
        <Table head={["Ref", "Referrer", "Type", "Organization", "Department", "Status", "Created", ""]}>
          {q.data?.items?.map((r: any) => (
            <tr key={r.id}>
              <td className="font-mono text-xs">{r.ref}</td>
              <td>{r.referrer_name}</td>
              <td>{r.referrer_type}</td><td>{r.referrer_organization || "—"}</td>
              <td>{r.department_name || "—"}</td>
              <td><Badge>{r.status}</Badge></td><td>{fmtUtc(r.created_at)}</td>
              <td>
                <Select value={r.status} onChange={e => updateStatus.mutate({ id: r.id, status: e.target.value })}>
                  {REF_STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
                </Select>
              </td>
            </tr>
          ))}
        </Table>
        <ErrorText error={updateStatus.error} />
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ QA Scorecards
const QA_DIMENSIONS = ["professionalism","accuracy","communication","empathy","timeliness","privacy","escalation","resolution","language"] as const;
export function QAScorecardsPage() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["qa-scorecards"], queryFn: () => api("/qa/scorecards?limit=50") });
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ conversation_id: "", agent_id: "", scores: {} as Record<string, number>, coaching_notes: "" });
  const create = useMutation({
    mutationFn: () => api("/qa/scorecards", { body: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["qa-scorecards"] }); setShowCreate(false); },
  });
  return (
    <>
      <PageHeader title="Quality Assurance"
        actions={<Button variant="primary" onClick={() => setShowCreate(!showCreate)}>New evaluation</Button>} />
      {showCreate && (
        <Card title="New QA evaluation" className="mb-4">
          <form className="space-y-3" onSubmit={e => { e.preventDefault(); create.mutate(); }}>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Conversation ID"><Input value={form.conversation_id} onChange={e => setForm({ ...form, conversation_id: e.target.value })} /></Field>
              <Field label="Agent user ID"><Input required value={form.agent_id} onChange={e => setForm({ ...form, agent_id: e.target.value })} /></Field>
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              {QA_DIMENSIONS.map(dim => (
                <Field key={dim} label={dim.charAt(0).toUpperCase() + dim.slice(1)}>
                  <Select value={form.scores[dim] || ""} onChange={e => setForm({ ...form, scores: { ...form.scores, [dim]: Number(e.target.value) } })}>
                    <option value="">—</option>
                    {[1,2,3,4,5].map(n => <option key={n} value={n}>{n}</option>)}
                  </Select>
                </Field>
              ))}
            </div>
            <Field label="Coaching notes"><Textarea rows={3} value={form.coaching_notes} onChange={e => setForm({ ...form, coaching_notes: e.target.value })} /></Field>
            <div className="flex items-center gap-3">
              <Button type="submit" variant="primary" disabled={create.isPending}>Submit</Button>
              <Button onClick={() => setShowCreate(false)}>Cancel</Button>
              <ErrorText error={create.error} />
            </div>
          </form>
        </Card>
      )}
      <QueryState q={q} empty={!q.data?.items?.length}>
        <Table head={["Agent", "Conversation", "Score", "Status", "AI Assisted", "Created"]}>
          {q.data?.items?.map((sc: any) => (
            <tr key={sc.id}>
              <td>{sc.agent_id}</td><td className="font-mono text-xs">{sc.conversation_id || "—"}</td>
              <td className="font-medium">{sc.overall_score} / {sc.max_score}</td>
              <td><Badge>{sc.status}</Badge></td>
              <td>{sc.ai_assisted ? "Yes" : "No"}</td>
              <td>{fmtUtc(sc.created_at)}</td>
            </tr>
          ))}
        </Table>
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Workforce Management
export function WorkforceManagement() {
  const { can } = useApp();
  const q = useQuery({ queryKey: ["workforce"], queryFn: () => api("/users?limit=100"), enabled: can("users.manage") });
  const agents = (q.data?.items || []).filter((u: any) => u.is_active);
  const byAvail: Record<string, number> = {};
  agents.forEach((a: any) => { byAvail[a.availability] = (byAvail[a.availability] || 0) + 1; });
  return (
    <>
      <PageHeader title="Workforce" />
      <div className="mb-4 grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Total agents" value={agents.length} />
        <Stat label="Available" value={byAvail.available || 0} />
        <Stat label="Busy" value={byAvail.busy || 0} />
        <Stat label="Offline" value={byAvail.offline || 0} />
      </div>
      <QueryState q={q} empty={!agents.length}>
        <Table head={["Name", "Email", "Role", "Department", "Availability", "Last login"]}>
          {agents.map((a: any) => (
            <tr key={a.id}>
              <td>{a.full_name}</td><td>{a.email}</td>
              <td>{a.role}</td><td>{a.department || "—"}</td>
              <td><Badge>{a.availability}</Badge></td>
              <td>{a.last_login_at ? fmtUtc(a.last_login_at) : "Never"}</td>
            </tr>
          ))}
        </Table>
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Visual Workflow Builder
const TRIGGER_TYPES = ["event","schedule","webhook","manual"] as const;
export function WorkflowBuilder() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["workflows"], queryFn: () => api("/workflows?limit=50") });
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: "", description: "", trigger_type: "event" as string });
  const create = useMutation({
    mutationFn: () => api("/workflows", { body: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["workflows"] }); setShowCreate(false); },
  });
  const transition = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) => api(`/workflows/${id}/${action}`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["workflows"] }),
  });
  return (
    <>
      <PageHeader title="Workflows"
        actions={<Button variant="primary" onClick={() => setShowCreate(!showCreate)}>New workflow</Button>} />
      {showCreate && (
        <Card title="Create workflow" className="mb-4">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); create.mutate(); }}>
            <Field label="Workflow name"><Input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Trigger type"><Select value={form.trigger_type} onChange={e => setForm({ ...form, trigger_type: e.target.value })}>
              {TRIGGER_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
            </Select></Field>
            <div className="sm:col-span-2"><Field label="Description"><Textarea rows={2} value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></Field></div>
            <div className="flex items-center gap-3 sm:col-span-2">
              <Button type="submit" variant="primary" disabled={create.isPending}>Create</Button>
              <Button onClick={() => setShowCreate(false)}>Cancel</Button>
              <ErrorText error={create.error} />
            </div>
          </form>
        </Card>
      )}
      <QueryState q={q} empty={!q.data?.items?.length}>
        <Table head={["Name", "Trigger", "Status", "Version", "Total runs", "Last run", ""]}>
          {q.data?.items?.map((wf: any) => (
            <tr key={wf.id}>
              <td>{wf.name}</td><td>{wf.trigger_type}</td>
              <td><Badge>{wf.status}</Badge></td>
              <td>v{wf.version}</td><td>{wf.total_runs}</td>
              <td>{wf.last_run_at ? fmtUtc(wf.last_run_at) : "Never"}</td>
              <td className="flex gap-1">
                {wf.status === "draft" && <Button size="sm" variant="primary" disabled={transition.isPending} onClick={() => transition.mutate({ id: wf.id, action: "publish" })}>Publish</Button>}
                {wf.status === "published" && <Button size="sm" disabled={transition.isPending} onClick={() => transition.mutate({ id: wf.id, action: "pause" })}>Pause</Button>}
                {wf.status === "paused" && <Button size="sm" variant="primary" disabled={transition.isPending} onClick={() => transition.mutate({ id: wf.id, action: "publish" })}>Resume</Button>}
              </td>
            </tr>
          ))}
        </Table>
        <ErrorText error={transition.error} />
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ SLA Policies
const SLA_PRIORITIES = ["low","normal","high","urgent"] as const;
export function SLAPolicies() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["sla-policies"], queryFn: () => api("/sla/policies") });
  const [editing, setEditing] = useState<any | null>(null);
  const [form, setForm] = useState({ name: "", description: "", priority: "normal", first_response_minutes: 30, resolution_minutes: 1440, business_hours_only: true, is_active: true });
  const create = useMutation({
    mutationFn: () => api("/sla/policies", { body: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["sla-policies"] }); setEditing(null); },
  });
  const update = useMutation({
    mutationFn: () => api(`/sla/policies/${editing.id}`, { method: "PUT", body: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["sla-policies"] }); setEditing(null); },
  });
  const remove = useMutation({
    mutationFn: (id: string) => api(`/sla/policies/${id}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["sla-policies"] }),
  });
  const openNew = () => { setEditing({ id: null }); setForm({ name: "", description: "", priority: "normal", first_response_minutes: 30, resolution_minutes: 1440, business_hours_only: true, is_active: true }); };
  const openEdit = (p: any) => { setEditing(p); setForm({ name: p.name, description: p.description || "", priority: p.priority, first_response_minutes: p.first_response_target_min, resolution_minutes: p.resolution_target_min, business_hours_only: p.business_hours_only, is_active: p.is_active }); };
  const fmtMin = (m: number) => m >= 60 ? `${Math.floor(m/60)}h ${m%60 ? m%60+"m" : ""}`.trim() : `${m}m`;
  return (
    <>
      <PageHeader title="SLA Policies"
        actions={<Button variant="primary" onClick={openNew}>New policy</Button>} />
      {editing && (
        <Card title={editing.id ? "Edit policy" : "New policy"} className="mb-4">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); editing.id ? update.mutate() : create.mutate(); }}>
            <Field label="Policy name"><Input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Priority"><Select value={form.priority} onChange={e => setForm({ ...form, priority: e.target.value })}>
              {SLA_PRIORITIES.map(p => <option key={p} value={p}>{p}</option>)}
            </Select></Field>
            <Field label="First response target (min)"><Input type="number" min={1} required value={form.first_response_minutes} onChange={e => setForm({ ...form, first_response_minutes: Number(e.target.value) })} /></Field>
            <Field label="Resolution target (min)"><Input type="number" min={1} required value={form.resolution_minutes} onChange={e => setForm({ ...form, resolution_minutes: Number(e.target.value) })} /></Field>
            <div className="sm:col-span-2"><Field label="Description"><Input value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></Field></div>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.business_hours_only} onChange={e => setForm({ ...form, business_hours_only: e.target.checked })} /> Business hours only</label>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.is_active} onChange={e => setForm({ ...form, is_active: e.target.checked })} /> Active</label>
            <div className="flex items-center gap-3 sm:col-span-2">
              <Button type="submit" variant="primary" disabled={create.isPending || update.isPending}>{editing.id ? "Save" : "Create"}</Button>
              <Button onClick={() => setEditing(null)}>Cancel</Button>
              <ErrorText error={create.error || update.error} />
            </div>
          </form>
        </Card>
      )}
      <QueryState q={q} empty={!q.data?.items?.length}>
        <Table head={["Name", "Priority", "First response", "Resolution", "Hours", "Active", ""]}>
          {q.data?.items?.map((p: any) => (
            <tr key={p.id}>
              <td><div className="font-medium">{p.name}</div>{p.description && <div className="text-xs text-slate-500">{p.description}</div>}</td>
              <td><Badge>{p.priority}</Badge></td>
              <td>{fmtMin(p.first_response_target_min)}</td>
              <td>{fmtMin(p.resolution_target_min)}</td>
              <td>{p.business_hours_only ? `${p.business_start}–${p.business_end}` : "24/7"}</td>
              <td><Badge tone={p.is_active ? "green" : "slate"}>{p.is_active ? "Active" : "Inactive"}</Badge></td>
              <td className="flex gap-1">
                <Button size="sm" onClick={() => openEdit(p)}>Edit</Button>
                <Button size="sm" variant="danger" disabled={remove.isPending} onClick={() => { if (confirm("Delete this SLA policy?")) remove.mutate(p.id); }}>Delete</Button>
              </td>
            </tr>
          ))}
        </Table>
        <ErrorText error={remove.error} />
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Integrations
export function Integrations() {
  const q = useQuery({ queryKey: ["health"], queryFn: () => api("/health/status") });
  const settings = useQuery({ queryKey: ["settings"], queryFn: () => api("/settings") });
  const integrations = [
    { key: "whatsapp", label: "WhatsApp Business", description: "Meta Cloud API for inbound/outbound messaging", configFields: ["WHATSAPP_ACCESS_TOKEN","WHATSAPP_PHONE_NUMBER_ID","WHATSAPP_APP_SECRET","WHATSAPP_VERIFY_TOKEN"] },
    { key: "ai", label: "AI Providers", description: "LLM providers for chatbot, sentiment and content generation", configFields: ["OPENAI_API_KEY or equivalent"] },
    { key: "email", label: "Email (SMTP/IMAP)", description: "Transactional and marketing email delivery", configFields: ["SMTP_HOST","SMTP_PORT","SMTP_USER","SMTP_PASSWORD","SMTP_FROM"] },
    { key: "telephony", label: "Issabel/Asterisk", description: "PBX integration for voice calls", configFields: ["AMI_HOST","AMI_USER","AMI_SECRET"] },
    { key: "ehr", label: "EHR System", description: "Electronic Health Records for patient data", configFields: ["EHR_API_URL","EHR_API_KEY"] },
    { key: "sms", label: "SMS Gateway", description: "SMS sending for notifications and OTP", configFields: ["SMS_API_URL","SMS_API_TOKEN"] },
    { key: "database", label: "Database", description: "SQLite (dev) or PostgreSQL (production)", configFields: ["DATABASE_URL"] },
    { key: "backup", label: "Backup System", description: "Encrypted database backups", configFields: ["BACKUP_KEY","BACKUP_DIR"] },
  ];
  const healthData = q.data?.components || {};
  return (
    <>
      <PageHeader title="Integrations" />
      <div className="grid gap-3 md:grid-cols-2">
        {integrations.map(int => {
          const h = healthData[int.key];
          const status = h?.status || "not_configured";
          return (
            <Card key={int.key} title={int.label}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm text-slate-600 dark:text-slate-300">{int.description}</p>
                  <div className="mt-2"><Badge>{status}</Badge></div>
                </div>
              </div>
              <div className="mt-3 border-t border-slate-100 pt-3 dark:border-navy-700">
                <p className="text-xs font-medium text-slate-500">Required environment variables:</p>
                <ul className="mt-1 space-y-0.5">
                  {int.configFields.map(f => (
                    <li key={f} className="font-mono text-xs text-slate-500">{f}</li>
                  ))}
                </ul>
              </div>
            </Card>
          );
        })}
      </div>
    </>
  );
}
