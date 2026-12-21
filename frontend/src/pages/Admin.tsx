import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Badge, Button, Card, ConfirmButton, ErrorText, Field, Input, Notice, PageHeader, QueryState, Select, Table, Textarea } from "../components/ui";
import { api, fmtUtc } from "../lib/api";
import { useApp } from "../lib/app";

// ------------------------------------------------------------------ Users
export function Users() {
  const { user: me } = useApp();
  const qc = useQueryClient();
  const users = useQuery({ queryKey: ["users"], queryFn: () => api("/users?limit=200") });
  const roles = useQuery({ queryKey: ["roles"], queryFn: () => api("/roles") });
  const [form, setForm] = useState({ email: "", full_name: "", password: "", role_id: "" });
  const refresh = () => qc.invalidateQueries({ queryKey: ["users"] });
  const create = useMutation({ mutationFn: () => api("/users", { body: form }), onSuccess: () => { setForm({ email: "", full_name: "", password: "", role_id: form.role_id }); refresh(); } });
  const patch = useMutation({ mutationFn: ({ id, body }: { id: string; body: object }) => api(`/users/${id}`, { method: "PATCH", body }), onSuccess: refresh });
  return (
    <>
      <PageHeader title="Users &amp; Roles" />
      <Card title="Accounts">
        <ErrorText error={patch.error} />
        <QueryState q={users} empty={!users.data?.items?.length}>
          <Table head={["Name", "Email", "Role", "Availability", "Last sign-in", "Status", ""]}>
            {users.data?.items?.map((u: any) => (
              <tr key={u.id}>
                <td className="font-medium">{u.full_name}</td><td>{u.email}</td>
                <td><Select aria-label={`Role for ${u.full_name}`} className="!w-auto !py-1 text-xs" value={u.role_id} disabled={patch.isPending || u.id === me?.id} onChange={(e) => patch.mutate({ id: u.id, body: { role_id: e.target.value } })}>
                  {roles.data?.items?.map((r: any) => <option key={r.id} value={r.id}>{r.name}</option>)}</Select></td>
                <td><Badge>{u.availability}</Badge></td><td>{fmtUtc(u.last_login_at)}</td><td><Badge tone={u.is_active ? "green" : "red"}>{u.is_active ? "active" : "deactivated"}</Badge></td>
                <td>{u.id !== me?.id && <ConfirmButton label={u.is_active ? "Deactivate" : "Activate"} variant={u.is_active ? "danger" : "secondary"} message={`${u.is_active ? "Deactivate" : "Activate"} the account of ${u.full_name}?`} onConfirm={() => patch.mutate({ id: u.id, body: { is_active: !u.is_active } })} />}</td>
              </tr>
            ))}
          </Table>
        </QueryState>
      </Card>
      <Card title="Create a user" className="mt-4">
        <form className="grid gap-3 md:grid-cols-4" onSubmit={(e) => { e.preventDefault(); create.mutate(); }}>
          <Field label="Full name"><Input required minLength={2} value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></Field>
          <Field label="Email"><Input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
          <Field label="Temporary password" hint="At least 10 characters, with an upper-case letter and a digit."><Input type="password" required minLength={10} autoComplete="new-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></Field>
          <Field label="Role"><Select required value={form.role_id} onChange={(e) => setForm({ ...form, role_id: e.target.value })}><option value="">Select…</option>{roles.data?.items?.map((r: any) => <option key={r.id} value={r.id}>{r.name}</option>)}</Select></Field>
          <div className="flex items-center gap-3 md:col-span-4"><Button type="submit" variant="primary" disabled={create.isPending}>Create user</Button><ErrorText error={create.error} /></div>
        </form>
      </Card>
      <Card title="Roles and permissions" className="mt-4">
        <QueryState q={roles}>
          <Table head={["Role", "Permissions"]}>
            {roles.data?.items?.map((r: any) => (
              <tr key={r.id}><td className="whitespace-nowrap font-medium">{r.name}</td>
                <td><div className="flex flex-wrap gap-1">{r.permissions.includes("*") ? <Badge tone="red">all permissions</Badge> : r.permissions.map((p: string) => <Badge key={p} tone="slate">{p}</Badge>)}</div></td></tr>
            ))}
          </Table>
        </QueryState>
      </Card>
    </>
  );
}

// ------------------------------------------------------------------ Audit
export function AuditLogs() {
  const [term,setTerm]=useState("");
  const [action, setAction] = useState("");
  useEffect(()=>{
    const timer=setTimeout(()=>setAction(term.trim()),300);
    return ()=>clearTimeout(timer);
  },[term]);
  const q = useQuery({ queryKey: ["audit", action], queryFn: ({signal}) => api(`/audit?limit=200${action ? `&action=${encodeURIComponent(action)}` : ""}`,{signal}) });
  return (
    <>
      <PageHeader title="Audit Logs" />
      <Card actions={<Input aria-label="Filter by action prefix" placeholder="Filter by action, e.g. auth. or knowledge." value={term} onChange={(e) => setTerm(e.target.value)} />}>
        <QueryState q={q} empty={!q.data?.items?.length}>
          <Table head={["When", "Actor", "Action", "Entity", "Detail", "IP"]}>
            {q.data?.items?.map((a: any) => (
              <tr key={a.id}><td className="whitespace-nowrap">{fmtUtc(a.created_at)}</td><td>{a.actor}</td><td><code className="text-xs">{a.action}</code></td>
                <td className="text-xs">{a.entity} {a.entity_id && <span className="text-slate-500">{String(a.entity_id).slice(0, 10)}</span>}</td>
                <td className="max-w-md truncate text-xs text-slate-600 dark:text-slate-300" title={JSON.stringify(a.detail)}>{Object.keys(a.detail || {}).length ? JSON.stringify(a.detail) : "—"}</td><td className="text-xs">{a.ip || "—"}</td></tr>
            ))}
          </Table>
        </QueryState>
      </Card>
    </>
  );
}

// ------------------------------------------------------------------ Health
export function Health() {
  const q = useQuery({ queryKey: ["health"], queryFn: () => api("/health/status"), refetchInterval: 15000 });
  const h = q.data;
  return (
    <>
      <PageHeader title="System Health" actions={<Button onClick={() => q.refetch()}>Refresh</Button>} />
      <QueryState q={q}>
        {h && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
              {[["Mode", h.app_mode], ["Uptime", `${Math.floor(h.uptime_seconds / 3600)}h ${Math.floor((h.uptime_seconds % 3600) / 60)}m`], ["Open escalations", h.open_escalations],
                ["Failed messages", h.failed_messages], ["Published documents", h.published_documents]].map(([label, value]) => (
                <div key={label} className="rounded-lg border border-slate-200 bg-white p-4 dark:border-navy-800 dark:bg-navy-900"><div className="text-xs uppercase tracking-wide text-slate-500">{label}</div><div className="mt-1 text-xl font-semibold">{value}</div></div>
              ))}
            </div>
            <Card title="Components">
              <Table head={["Component", "Status", "Detail"]}>
                {h.checks.map((c: any) => <tr key={c.name}><td className="font-medium">{c.name}</td><td><Badge>{c.status}</Badge></td><td className="text-slate-600 dark:text-slate-300">{c.detail || "—"}</td></tr>)}
              </Table>
            </Card>
          </div>
        )}
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Settings
export function SettingsPage() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["settings"], queryFn: () => api("/settings") });
  const [v, setV] = useState<any | null>(null);
  const [saved, setSaved] = useState("");
  useEffect(() => { if (q.data && !v) setV({ ...q.data.values, emergency_patterns_text: (q.data.values.emergency_patterns || []).join("\n") }); }, [q.data, v]);
  const save = useMutation({
    mutationFn: ({ key, value }: { key: string; value: unknown }) => api(`/settings/${key}`, { method: "PUT", body: { value } }),
    onSuccess: (_d, vars) => { setSaved(vars.key); qc.invalidateQueries({ queryKey: ["settings"] }); qc.invalidateQueries({ queryKey: ["governance"] }); },
  });
  const env = q.data?.environment;
  useEffect(()=>{setSaved("")},[v]);
  const SaveBtn = ({ k, value }: { k: string; value: unknown }) => (
    <span className="flex items-center gap-2"><Button size="sm" variant="primary" disabled={save.isPending} onClick={() => save.mutate({ key: k, value })}>Save</Button>{saved === k && !save.isPending && !save.error && <span className="text-xs text-emerald-600">Saved</span>}</span>
  );
  return (
    <>
      <PageHeader title="Settings" />
      <QueryState q={q}>
        {v && env && (
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="AI response policy">
              <div className="space-y-4">
                <Field label="Answer confidence threshold (0.2–0.95)" hint="Below this retrieval score the AI asks for clarification, then hands over to staff. Higher = more cautious.">
                  <div className="flex gap-2"><Input type="number" min={0.2} max={0.95} step={0.05} value={v.confidence_threshold} onChange={(e) => setV({ ...v, confidence_threshold: Number(e.target.value) })} /><SaveBtn k="confidence_threshold" value={v.confidence_threshold} /></div></Field>
                <Field label="Default language" hint="Used when a message carries no language signal.">
                  <div className="flex gap-2"><Select value={v.default_language} onChange={(e) => setV({ ...v, default_language: e.target.value })}><option value="en">English</option><option value="fr">Français</option></Select><SaveBtn k="default_language" value={v.default_language} /></div></Field>
                <Field label="Complaint resolution deadline (hours)">
                  <div className="flex gap-2"><Input type="number" min={1} max={720} value={v.complaint_sla_hours} onChange={(e) => setV({ ...v, complaint_sla_hours: Number(e.target.value) })} /><SaveBtn k="complaint_sla_hours" value={v.complaint_sla_hours} /></div></Field>
              </div>
            </Card>
            <Card title="Emergency escalation (requires clinical approval)">
              <Notice>The built-in emergency keyword rules and message are defaults. They must be reviewed and approved by MICEI clinicians before production use.</Notice>
              <div className="mt-3 space-y-3">
                <Field label="Approved emergency message — English" hint="Leave empty to use the built-in default."><Textarea rows={2} value={v.emergency_message.en} onChange={(e) => setV({ ...v, emergency_message: { ...v.emergency_message, en: e.target.value } })} /></Field>
                <Field label="Message d'urgence approuvé — français"><Textarea rows={2} value={v.emergency_message.fr} onChange={(e) => setV({ ...v, emergency_message: { ...v.emergency_message, fr: e.target.value } })} /></Field>
                <SaveBtn k="emergency_message" value={v.emergency_message} />
                <Field label="Custom emergency patterns (one regular expression per line)" hint="Leave empty to use the built-in defaults. Patterns are matched on lower-case, accent-stripped text.">
                  <Textarea rows={4} className="font-mono text-xs" value={v.emergency_patterns_text} onChange={(e) => setV({ ...v, emergency_patterns_text: e.target.value })} /></Field>
                <SaveBtn k="emergency_patterns" value={v.emergency_patterns_text.split("\n").map((s: string) => s.trim()).filter(Boolean)} />
              </div>
            </Card>
            <Card title="Hospital contact information">
              <div className="space-y-3">
                {(["phone", "email", "address"] as const).map((k) => <Field key={k} label={k[0].toUpperCase() + k.slice(1)}><Input value={v.hospital_contact[k] ?? ""} onChange={(e) => setV({ ...v, hospital_contact: { ...v.hospital_contact, [k]: e.target.value } })} /></Field>)}
                <SaveBtn k="hospital_contact" value={v.hospital_contact} />
              </div>
            </Card>
            <Card title="Environment (read-only)">
              <dl className="grid grid-cols-2 gap-y-2 text-sm">
                <dt className="text-slate-500">Mode</dt><dd><Badge tone={env.app_mode === "production" ? "green" : "amber"}>{env.app_mode}</Badge></dd>
                <dt className="text-slate-500">Hospital name</dt><dd>{env.hospital_name}</dd>
                <dt className="text-slate-500">Time zone</dt><dd>{env.timezone}</dd>
                <dt className="text-slate-500">Currency</dt><dd>{env.currency}</dd>
                <dt className="text-slate-500">WhatsApp credentials</dt><dd>{env.whatsapp_configured ? "configured" : "not configured"}</dd>
                <dt className="text-slate-500">WhatsApp live sending</dt><dd><Badge tone={env.whatsapp_live_enabled ? "green" : "amber"}>{env.whatsapp_live_enabled ? "live" : "simulated"}</Badge></dd>
              </dl>
              <p className="mt-3 text-xs text-slate-500">Change these in the .env file / secret manager and restart the backend.</p>
            </Card>
            <div className="lg:col-span-2"><ErrorText error={save.error} /></div>
          </div>
        )}
      </QueryState>
    </>
  );
}
