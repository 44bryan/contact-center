/** Users and roles, audit log, system health and settings. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, AlertTriangle, Check, Minus, Plus, RefreshCw, ScrollText, UserCog } from "lucide-react";
import { useState } from "react";
import { ask, Badge, Button, CheckBox, Dialog, failed, Field, Form, FormDrawer, Input, KV, Kpis, Note, PageHead, Pager, Panel, QueryState, SearchBox, Select, Table, Tabs, Textarea, toast, Tone, useDebounced, Values, FilterSheet } from "../components/ui";
import { deptName, useDepartments } from "../components/records";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { num, time, utc, when, words } from "../lib/format";

/* ---------- Users and roles ---------- */
const GROUPS: [string, string[]][] = [["Conversations", ["conversations", "contacts"]], ["Appointments and tickets", ["appointments", "tickets", "referrals"]], ["Services and prices", ["services", "pricing"]], ["AI and knowledge", ["ai", "governance", "knowledge", "workflows"]], ["Analytics", ["dashboard", "costs", "reports", "qa"]], ["Marketing", ["campaigns"]]];
const groupsOf = (all: string[]) => { const known = GROUPS.flatMap((g) => g[1]); return [...GROUPS.map(([h, k]) => [h, all.filter((p) => k.includes(p.split(".")[0]))] as [string, string[]]), ["Administration", all.filter((p) => !known.includes(p.split(".")[0]))] as [string, string[]]].filter((g) => g[1].length); };
export function Users() {
  const { t, user } = useApp(); const qc = useQueryClient(); const [tab, setTab] = useState<"u" | "r">("u"); const [pick, setPick] = useState<string | null>(null); const [form, setForm] = useState(false); const [skill, setSkill] = useState<any>(null);
  const users = useQuery({ queryKey: ["users"], queryFn: () => api("/users?limit=200") }), roles = useQuery({ queryKey: ["roles"], queryFn: () => api("/roles") }), U: any[] = users.data?.items ?? [], R: any[] = roles.data?.items ?? [], r = R.find((x) => x.id === pick) ?? R[0], done = () => qc.invalidateQueries({ queryKey: ["users"] });
  const patch = useMutation({ mutationFn: (x: { id: string; body: object; say: string }) => api(`/users/${x.id}`, { method: "PATCH", body: x.body }), onSuccess: (_, x) => toast(x.say), onError: failed, onSettled: done });
  const add = useMutation({ mutationFn: (v: Values) => api("/users", { body: { full_name: v.name.trim(), email: v.email.trim(), role_id: v.role, password: v.pw } }), onSuccess: () => { toast("User created"); setForm(false); }, onSettled: done });
  const [sens, setSens] = useState<Sens | null>(null);
  const setRole = (u: any, role_id: string) => setSens({ kind: "role", u, role_id, role: R.find((x) => x.id === role_id)?.name ?? "" });
  const flip = (u: any) => setSens({ kind: "active", u });
  const roleOpts = (cur: string) => R.filter((x) => x.assignable || x.id === cur).map((x): [string, string] => [x.id, x.name]);
  const addRoleOpts = R.filter((x) => x.assignable).map((x): [string, string] => [x.id, x.name]);
  return (
    <>
      <PageHead left={<Tabs label="View" value={tab} onChange={setTab} items={[["u", "Accounts", users.data ? U.length : null], ["r", "Roles", roles.data ? R.length : null]]} />}><Button kind="primary" icon={Plus} onClick={() => { add.reset(); setForm(true); }}>Create user</Button></PageHead>
      {tab === "u" ? <Panel title="Accounts" flush q={users} empty={!!users.data && !U.length && { icon: UserCog, title: "No accounts", text: "Create an account for each member of staff." }}><Table caption="Accounts" rows={U} rowKey={(u) => u.id} cols={[
        { h: "Name", c: "main", s: (u) => `${u.full_name} ${u.email}`, v: (u) => <span className="row"><span className="avatar" aria-hidden="true">{u.full_name.slice(0, 1)}</span><span>{u.full_name}<span className="cap mut" style={{ display: "block", fontWeight: 400 }}>{u.email}</span></span></span> }, { h: "Role", s: (u) => t(u.role), v: (u) => (u.id === user!.id || !u.can_manage ? t(u.role) : <select className="in sel" aria-label={`${t("Role")}: ${u.full_name}`} value={u.role_id} disabled={patch.isPending || !R.length} onChange={(e) => setRole(u, e.target.value)}>{roleOpts(u.role_id).map(([v, l]) => <option key={v} value={v}>{t(l)}</option>)}</select>) },
        { h: "Two-step sign-in", s: (u) => Number(u.mfa_enabled), v: (u) => t(u.mfa_enabled ? "On" : "Off") }, { h: "Last sign-in", s: (u) => u.last_login_at, v: (u) => (u.last_login_at ? when(utc(u.last_login_at)) : t("Never")) }, { h: "Status", c: "st", s: (u) => Number(u.is_active), v: (u) => <Badge tone={u.is_active ? "ok" : ""}>{u.is_active ? "Active" : "Inactive"}</Badge> }, { h: "", c: "ac", v: (u) => <div className="acts">{(u.can_manage || u.id === user!.id) && <Button sm onClick={() => setSkill(u)}>Routing</Button>}{u.id === user!.id ? <span className="small mut">{t("This is you")}</span> : u.can_manage ? <><Button sm onClick={async () => { if (await ask({ title: "Sign this person out everywhere?", text: "Every device is signed out at once. The account stays active.", yes: "Sign out all sessions", danger: true })) api(`/users/${u.id}/sessions/revoke`, { method: "POST" }).then((r: any) => toast(r.revoked ? "Signed out everywhere" : "No active sessions")).catch(failed); }}>Sign out all sessions</Button><Button sm disabled={patch.isPending} onClick={() => setSens({ kind: "reset", u })}>Reset password</Button><Button sm disabled={patch.isPending} onClick={() => flip(u)}>{u.is_active ? "Deactivate" : "Activate"}</Button></> : <span className="small mut">{t("Managed by a Super Administrator")}</span>}</div> }]} /></Panel>
        : <QueryState q={roles}>{r && <div className="grid side-main"><Panel title="Roles" flush><ul className="list" style={{ borderTop: "1px solid var(--line)" }}>{R.map((x) => <li key={x.id}><button type="button" className="row" aria-current={x.id === r.id} onClick={() => setPick(x.id)}><span className="grow">{t(x.name)}</span><span className="small mut num" title={t("Accounts")}>{num(U.filter((u) => u.role_id === x.id).length)}</span></button></li>)}</ul></Panel>
          {roles.data?.can_edit_roles && <Delegation roles={R} delegated={roles.data.delegated} />}{roles.data?.can_edit_roles && <ApprovalPolicy roles={R} />}<Panel title={r.name} sub="Permissions are set by the system and cannot be edited here."><div className="grid c2">{groupsOf(roles.data.permissions).map(([h, L]) => <div key={h}><h3 style={{ marginBottom: 8 }}>{t(h)}</h3><ul className="stack g8 small">{L.map((p) => { const y = r.permissions.includes("*") || r.permissions.includes(p), I = y ? Check : Minus; return <li key={p} className={`row ${y ? "" : "mut"}`}><I size={16} aria-hidden="true" style={y ? { color: "var(--staff)" } : undefined} /><span>{t(words(p.replace(".", " ")))}<span className="sr">: {t(y ? "Yes" : "No")}</span></span></li>; })}</ul></div>)}</div></Panel></div>}</QueryState>}
      {sens && <SensitiveDrawer s={sens} onClose={() => setSens(null)} />}
      {skill && <RoutingDrawer u={skill} onClose={() => setSkill(null)} />}
      {form && <FormDrawer title="Create user" submit="Create user" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => add.mutate(v)}><Field label="Full name"><Input name="name" required minLength={2} maxLength={120} autoComplete="off" /></Field><Field label="Email"><Input name="email" type="email" required autoComplete="off" /></Field><Field label="Role"><Select name="role" required opts={[["", "Select a role"], ...addRoleOpts]} /></Field><Field label="Temporary password" hint="At least 10 characters, with a capital letter and a number."><Input name="pw" type="password" required minLength={10} pattern="(?=.*[A-Z])(?=.*[0-9]).{10,}" autoComplete="new-password" /></Field></FormDrawer>}
    </>
  );
}

type Sens = { kind: "role" | "active" | "reset"; u: any; role_id?: string; role?: string };
const ELEVATED = ["*", "users.manage", "settings.manage", "ai.manage", "governance.manage"];
function SensitiveDrawer({ s, onClose }: { s: Sens; onClose: () => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const [temp, setTemp] = useState("");
  const run = useMutation({
    mutationFn: (v: Values) => s.kind === "reset" ? api(`/users/${s.u.id}/reset-password`, { body: { acting_password: v.acting_password } })
      : api(`/users/${s.u.id}`, { method: "PATCH", body: { acting_password: v.acting_password, ...(s.kind === "role" ? { role_id: s.role_id } : { is_active: !s.u.is_active }) } }),
    onSuccess: (r: any) => { qc.invalidateQueries({ queryKey: ["users"] }); if (s.kind === "reset") setTemp(r.temporary_password); else { toast(s.kind === "role" ? "Role changed" : s.u.is_active ? "Account deactivated" : "Account activated"); onClose(); } },
  });
  const what = s.kind === "role" ? ["Change the role of this user?", "What they can see and do changes at once.", "Change role"] : s.kind === "reset" ? ["Reset this password?", "A one-time password is made. This person is signed out and must choose their own password at the next sign-in.", "Reset password"] : s.u.is_active ? ["Deactivate this account?", "This person is signed out and cannot sign in again.", "Deactivate"] : ["Activate this account?", "This person can sign in again.", "Activate"];
  if (temp) return (
    <Dialog drawer title={t("Temporary password")} onClose={onClose}><div className="db stack g16">
      <Note tone="warn">{t("Shown once. Give it to the person yourself, in person or by telephone. It cannot be shown again, and it is not written to the activity log.")}</Note>
      <p><span className="b">{s.u.full_name}</span></p><p><code className="mono" style={{ fontSize: 18, overflowWrap: "anywhere" }} data-testid="temp-password">{temp}</code></p>
      <div className="df"><Button onClick={() => navigator.clipboard?.writeText(temp).then(() => toast("Copied"))}>Copy</Button><Button kind="primary" onClick={onClose}>Done</Button></div>
    </div></Dialog>
  );
  return (
    <FormDrawer title={t(what[0])} submit={what[2]} busy={run.isPending} error={run.error} onClose={onClose} onSubmit={(v) => run.mutate(v)}>
      <p>{s.u.full_name}{s.role ? ` → ${t(s.role)}` : ""}</p><Note>{what[1]}</Note>
      <Field label="Your password" hint="Enter your own password to confirm."><Input name="acting_password" type="password" required autoComplete="current-password" autoFocus /></Field>
    </FormDrawer>
  );
}
function Delegation({ roles, delegated }: { roles: any[]; delegated: string[] }) {
  const qc = useQueryClient(); const [mine, setMine] = useState<string[]>(delegated);
  const save = useMutation({ mutationFn: () => api("/settings/delegated_roles", { method: "PUT", body: { value: mine } }), onSuccess: () => { toast("Saved"); qc.invalidateQueries({ queryKey: ["roles"] }); } });
  const ok = roles.filter((x) => !(x.permissions ?? []).some((p: string) => ELEVATED.includes(p)));
  return (
    <Panel title="Roles an IT Administrator may manage" sub="IT Administrators can create, reset and deactivate accounts with these roles only. Roles with administrative permissions can never be listed.">
      <Form onSubmit={() => save.mutate()} error={save.error}>
        <fieldset className="stack g8"><legend className="sr">Roles</legend>{ok.map((x) => <CheckBox key={x.id} label={x.name} checked={mine.includes(x.name)} onChange={(e) => setMine((m) => e.target.checked ? [...m, x.name] : m.filter((n) => n !== x.name))} />)}</fieldset>
        <div><Button type="submit" kind="primary" busy={save.isPending}>Save</Button></div>
      </Form>
    </Panel>
  );
}

/** Who may review and approve bulk messages (campaigns, newsletters, WhatsApp broadcasts). Super Administrator only. */
function ApprovalPolicy({ roles }: { roles: any[] }) {
  const qc = useQueryClient(); const q = useQuery({ queryKey: ["settings", "approval"], queryFn: () => api("/settings") }); const pol = q.data?.values?.campaign_approval;
  const [rev, setRev] = useState<string[] | null>(null), [app, setApp] = useState<string[] | null>(null), [need, setNeed] = useState<boolean | null>(null), [two, setTwo] = useState<boolean | null>(null);
  const R: string[] = rev ?? pol?.reviewer_roles ?? [], A: string[] = app ?? pol?.approver_roles ?? [];
  const save = useMutation({ mutationFn: () => api("/settings/campaign_approval", { method: "PUT", body: { value: { reviewer_roles: R, approver_roles: A, require_review: need ?? pol?.require_review ?? true, distinct_reviewer_and_approver: two ?? pol?.distinct_reviewer_and_approver ?? false } } }), onSuccess: () => { toast("Saved"); qc.invalidateQueries({ queryKey: ["settings"] }); } });
  const box = (list: string[], set: (v: string[]) => void, x: any) => <CheckBox key={x.id} label={x.name} checked={list.includes(x.name)} onChange={(e) => set(e.target.checked ? [...list, x.name] : list.filter((n) => n !== x.name))} />;
  if (!pol) return null;
  return (
    <Panel title="Who approves bulk messages" sub="The person who writes or submits a campaign, newsletter or broadcast can never review or approve it. The hospital confirms which roles, for example the Administrative Director and Deputy.">
      <Form onSubmit={() => save.mutate()} error={save.error}>
        <fieldset className="stack g8"><legend className="b">Reviewers</legend>{roles.map((x) => box(R, setRev, x))}</fieldset>
        <fieldset className="stack g8"><legend className="b">Approvers</legend>{roles.map((x) => box(A, setApp, x))}</fieldset>
        <CheckBox label="A review is required before approval" checked={need ?? pol.require_review} onChange={(e) => setNeed(e.target.checked)} />
        <CheckBox label="The reviewer and the approver must be different people" checked={two ?? pol.distinct_reviewer_and_approver} onChange={(e) => setTwo(e.target.checked)} />
        <div><Button type="submit" kind="primary" busy={save.isPending} disabled={!R.length || !A.length}>Save</Button></div>
      </Form>
    </Panel>
  );
}

const SKILLS: [string, string][] = [["appointment", "Appointments"], ["price", "Prices"], ["services", "Services"], ["complaint", "Complaints"]];
function RoutingDrawer({ u, onClose }: { u: any; onClose: () => void }) {
  const { t, lang } = useApp(); const qc = useQueryClient(); const deps = useDepartments();
  const save = useMutation({ mutationFn: (v: Values) => api(`/users/${u.id}`, { method: "PATCH", body: { department_id: v.department || null, languages: ["en", "fr"].filter((x) => v[`lang_${x}`]), skills: [...SKILLS.map((x) => x[0]).filter((x) => v[`skill_${x}`]), ...u.skills.filter((x: string) => !SKILLS.some((s) => s[0] === x))] } }), onSuccess: () => { toast("Routing saved"); onClose(); }, onSettled: () => qc.invalidateQueries({ queryKey: ["users"] }) });
  return (
    <FormDrawer title={<>{t("Routing")}: {u.full_name}</>} submit="Save" busy={save.isPending} error={save.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}>
      <Field label="Department" hint="Limits which conversations and mailboxes this person receives.">{deps.data ? <Select name="department" raw defaultValue={u.department_id ?? ""} opts={[["", t("All departments")], ...deps.data.items.map((d: any): [string, string] => [d.id, deptName(d, lang)])]} /> : <Input disabled />}</Field>
      <fieldset className="stack g8"><legend className="b">{t("Languages spoken")}</legend><CheckBox name="lang_en" label="English" defaultChecked={u.languages.includes("en")} /><CheckBox name="lang_fr" label="French" defaultChecked={u.languages.includes("fr")} /></fieldset>
      <fieldset className="stack g8"><legend className="b">{t("Handles best")}</legend>{SKILLS.map(([k, label]) => <CheckBox key={k} name={`skill_${k}`} label={label} defaultChecked={u.skills.includes(k)} />)}</fieldset>
      <Note>Languages and skills are preferences. A patient is not left waiting when nobody matches.</Note>
    </FormDrawer>
  );
}

/* ---------- Audit log ---------- */
const DONE: Record<string, string> = {
  "email_template.create": "Added an email template", "email_template.update": "Changed an email template", "campaign.retry": "Retried a campaign", "newsletter.retry": "Retried a newsletter", "broadcast.retry": "Retried a broadcast", "whatsapp_broadcast.retry": "Retried a broadcast",
  "ai.draft": "Asked for a draft", "ai.feedback": "Rated an AI reply", "appointment.attendance": "Recorded attendance", "contact.subscription": "Changed message consent", "contact.unsubscribe": "Patient unsubscribed", "conversation.route": "Changed who handles a conversation", "email.attachment_download": "Downloaded an email file", "email.cancel": "Cancelled a scheduled email", "email.retry": "Sent an email again", "email.send": "Wrote an email", "email.thread": "Changed an email conversation", "email_template.delete": "Deleted an email template", "mailbox.save": "Saved a mailbox", "newsletter.cancel": "Cancelled a newsletter", "waiting.add": "Added to the waiting list", "waiting.status": "Changed a waiting-list entry",
  "auth.login": "Signed in", "auth.login_failed": "Failed sign-in", "auth.lockout": "Account locked", "auth.mfa_enabled": "Turned on two-step sign-in", "auth.mfa_disabled": "Turned off two-step sign-in", "auth.mfa_failed": "Wrong sign-in code",
  "conversation.takeover": "Took over a conversation", "conversation.release": "Gave a conversation back", "conversation.resolve": "Resolved a conversation", "appointment.book": "Booked an appointment", "appointment.cancel": "Cancelled an appointment", "appointment.reschedule": "Moved an appointment", "slots.create": "Added appointment times",
  "price.propose": "Proposed a price", "price.approve": "Approved a price", "price.retire": "Retired a price", "service.create": "Added a service", "ticket.create": "Created a ticket", "ticket.update": "Changed a ticket", "referral.create": "Added a referral", "referral.update": "Changed a referral", "referral.status": "Moved a referral",
  "knowledge.create": "Added a document", "knowledge.edit": "Edited a document", "knowledge.status": "Changed a document status", "user.create": "Created a user", "user.update": "Changed a user", "role.create": "Created a role", "backup.create": "Created a backup", "backup.verify": "Verified a backup", "settings.update": "Changed a setting", "report.export": "Downloaded a report",
  "ai.agent.update": "Changed an AI agent", "ai.kill_switch": "Turned AI replies on or off", "ai.provider.create": "Added an AI provider", "ai.provider.update": "Changed an AI provider", "ai.provider.test": "Tested an AI provider", "ai.provider.set_default": "Changed the default AI provider", "automation.run": "Sent reminders", "automation.settings": "Changed automatic messages",
  "outreach.create": "Added an outreach event", "outreach.update": "Changed an outreach event", "outreach.register": "Registered a participant", "outreach.participant_update": "Changed a participant", "campaign.create": "Created a campaign", "campaign.update": "Changed a campaign", "campaign.submit": "Submitted a campaign", "campaign.approve": "Approved a campaign", "campaign.schedule": "Scheduled a campaign", "campaign.cancel": "Cancelled a campaign",
  "newsletter.create": "Created a newsletter", "newsletter.update": "Changed a newsletter", "newsletter.submit": "Submitted a newsletter", "newsletter.approve": "Approved a newsletter", "newsletter.schedule": "Scheduled a newsletter", "newsletter.delete": "Deleted a newsletter", "broadcast.create": "Created a broadcast", "broadcast.update": "Changed a broadcast", "broadcast.approve": "Approved a broadcast", "broadcast.schedule": "Scheduled a broadcast", "broadcast.cancel": "Cancelled a broadcast", "whatsapp.template_sync": "Asked for new WhatsApp templates",
  "workflow.create": "Created a workflow", "workflow.publish": "Published a workflow", "workflow.run": "Simulated a workflow run", "sentiment.analyze": "Analysed conversations", "sentiment.correct": "Corrected a sentiment", "qa.create": "Scored a conversation", "qa.update": "Changed an evaluation", "qa.submit": "Submitted an evaluation", "qa.review": "Reviewed an evaluation", "qa.return": "Returned an evaluation", "qa.approve": "Approved an evaluation", "qa.delete": "Deleted an evaluation", "qa.export": "Downloaded the evaluations", "workflow.update": "Changed a workflow", "workflow.pause": "Paused a workflow", "workflow.archive": "Archived a workflow", "sla.policy_create": "Added a reply target", "sla.policy_update": "Changed a reply target", "sla.policy_delete": "Deleted a reply target", "sla.breach": "A reply target was missed", "costs.assumptions.save": "Changed the price assumptions",
};
const AREAS: [string, string][] = [["", "All actions"], ["auth.", "Sign-in"], ["conversation.", "Conversations"], ["appointment.", "Appointments"], ["ticket.", "Tickets"], ["referral.", "Referrals"], ["price.", "Prices"], ["knowledge.", "Documents"], ["ai.", "AI"], ["user.", "Users"], ["settings.", "Settings"], ["report.", "Reports"], ["backup.", "Backups"], ["campaign.", "Campaigns"], ["newsletter.", "Newsletters"], ["broadcast.", "WhatsApp"], ["outreach.", "Outreach"], ["workflow.", "Workflows"], ["qa.", "Quality"], ["sla.", "Reply targets"]];
export function AuditLogs() {
  const { t } = useApp(); const [term, setTerm] = useState(""); const [page, setPage] = useState(0); const action = useDebounced(term.trim());
  const q = useQuery({ queryKey: ["audit", action, page], queryFn: ({ signal }) => api(`/audit?limit=50&offset=${page * 50}${action ? `&action=${encodeURIComponent(action)}` : ""}`, { signal }) }), list: any[] = q.data?.items ?? [];
  const set = (v: string) => { setTerm(v); setPage(0); }, act = (a: any) => t(DONE[a.action] ?? words(a.action.replace(/\./g, " "))), text = (v: unknown) => (typeof v === "string" ? v : JSON.stringify(v)), bad = (a: any) => /failed|lockout/.test(a.action);
  return (
    <Panel title="Activity" sub="Newest first. Records cannot be changed or deleted here." flush>
      <div className="row wrap" style={{ padding: "2px 20px 12px" }}><SearchBox label="Action code, for example auth.login" value={term} onChange={set} /><FilterSheet active={AREAS.some((a) => a[0] === term) && term ? 1 : 0}><Select fit label="Action" value={AREAS.some((a) => a[0] === term) ? term : ""} onChange={(e) => set(e.target.value)} opts={AREAS} /></FilterSheet></div>
      <QueryState q={q} n={10} empty={!!q.data && !list.length && { icon: ScrollText, title: action ? "No activity matches your search." : "No activity recorded", text: action ? "Choose another action." : "Actions by staff and the system appear here." }}><Table caption="Activity" rows={list} rowKey={(a) => a.id} size={50} cols={[{ h: "Action", c: "main", s: act, v: (a) => <span className="row g8">{bad(a) && <AlertTriangle size={16} aria-hidden="true" style={{ color: "var(--urgent)" }} />}<span>{act(a)}<span className="cap mut mono" style={{ display: "block", fontWeight: 400 }}>{a.action}</span></span></span> }, { h: "Person", s: (a) => a.actor, v: (a) => (a.actor === "system" ? t("System") : a.actor) },
        { h: "Details", s: (a) => JSON.stringify(a.detail), v: (a) => (Object.keys(a.detail ?? {}).length ? <span className="small" style={{ display: "block", maxWidth: 380, overflowWrap: "anywhere" }}>{Object.entries(a.detail).map(([k, v]) => `${words(k)}: ${text(v)}`).join(", ")}</span> : "–") }, { h: "Record", s: (a) => a.entity, v: (a) => (a.entity ? <span className="mono" title={a.entity_id}>{words(a.entity)}{a.entity_id && ` ${String(a.entity_id).slice(0, 8)}`}</span> : "–") }, { h: "Address", s: (a) => a.ip, v: (a) => <span className="mono">{a.ip || "–"}</span> }, { h: "Time", s: (a) => a.created_at, v: (a) => <span className="num" style={{ whiteSpace: "nowrap" }}>{when(utc(a.created_at))}</span> }]} /></QueryState>
      {(page > 0 || list.length === 50) && <Pager page={page} more={list.length === 50} busy={q.isFetching} onPage={setPage} />}
    </Panel>
  );
}

/* ---------- System health ---------- */
const HEALTH: Record<string, [string, Tone, number]> = { down: ["Not working", "bad", 0], disabled: ["Turned off", "bad", 1], unknown: ["Needs attention", "warn", 2], warning: ["Needs attention", "warn", 2], simulated: ["Simulated", "warn", 3], not_implemented: ["Not built yet", "", 4], ok: ["Working", "ok", 5], live: ["Working", "ok", 5] };
const NOTES: Record<string, string> = { "Deterministic mock — no real model": "Demo model. No real AI is used.", "Not configured — messages are simulated": "Not set up. Messages are simulated.", "Running inside the API process": "Runs together with the server.", "Expected to run as a separate worker (python -m app.worker)": "Must run as a separate program on the server.", "Public widget API": "", "Call simulator only — live SIP bridge not implemented": "Only the call simulator works.", "Not configured — demo outbox only": "Not set up. Messages are simulated.", "Encryption key configured": "The encryption key is set.", "BACKUP_KEY not set — backups cannot be created": "BACKUP_KEY is not set, so backups cannot be created.", "See IMPLEMENTATION_STATUS.md": "This part has not been built.", "Live sending enabled": "Messages are really sent.", "Credentials present, live sending disabled": "Access is set up, but sending is turned off.", "Configured (not health-checked)": "Set up, but not tested." };
export function Health() {
  const { t } = useApp(); const q = useQuery({ queryKey: ["health"], queryFn: () => api("/health/status"), refetchInterval: 15000 }), h = q.data, list: any[] = [...(h?.checks ?? [])].sort((a, b) => (HEALTH[a.status]?.[2] ?? 2) - (HEALTH[b.status]?.[2] ?? 2)), bad = list.filter((c) => (HEALTH[c.status]?.[2] ?? 2) < 3).length, up = h?.uptime_seconds ?? 0, days = Math.floor(up / 86400);
  const off = list.filter((c) => ["simulated", "not_implemented"].includes(c.status)).length;
  return (
    <>
      {h && !q.isError && <Note tone={bad ? "warn" : "ok"}><>{bad ? t(bad === 1 ? "{n} part needs attention." : "{n} parts need attention.", { n: bad }) : t("Everything that is connected is working.")}{!!off && ` ${t("{n} parts are simulated or not built yet.", { n: off })}`}</></Note>}
      <Kpis small q={q} items={[{ label: "Running for", value: `${days ? `${days} ${t("d#days")} ` : ""}${Math.floor((up % 86400) / 3600)} h ${days ? "" : `${Math.floor((up % 3600) / 60)} min`}`, sub: t("Since the last restart") }, { label: "Open escalations", value: num(h?.open_escalations) }, { label: "Messages not sent", value: num(h?.failed_messages) }, { label: "Published documents", value: num(h?.published_documents) }, { label: "Open live connections", value: num(h?.websocket_clients) }]} />
      <Panel title="Parts of the system" sub={q.dataUpdatedAt ? t("Problems first. Checked every 15 seconds, last at {x}.", { x: time(new Date(q.dataUpdatedAt)) }) : undefined} flush q={q} acts={<Button sm icon={RefreshCw} busy={q.isFetching} onClick={async () => { const r = await q.refetch(); r.isError ? failed(r.error) : toast("Checked just now"); }}>Check now</Button>} empty={!!h && !list.length && { icon: Activity, title: "No checks yet", text: "Results appear in a few seconds." }}><Table caption="Parts of the system" filter={false} rows={list} rowKey={(c) => c.name} cols={[{ h: "Part", c: "main", s: (c) => c.name, v: (c) => t(c.name) }, { h: "Details", s: (c) => c.detail, v: (c) => (c.detail ? t(NOTES[c.detail] ?? c.detail) || "–" : "–") }, { h: "Status", c: "st", s: (c) => HEALTH[c.status]?.[2] ?? 2, v: (c) => { const [l, tone] = HEALTH[c.status] ?? [words(c.status), ""]; return <Badge tone={tone}>{l}</Badge>; } }]} /></Panel>
    </>
  );
}

/* ---------- Settings. The API saves one key at a time. ---------- */
const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
/** How long a sign-in lasts. Empty values use the server defaults. Saving applies to new sign-ins; the idle limit applies at once. */
function SessionPolicy({ values, environment }: { values: any; environment: any }) {
  const qc = useQueryClient(); const p = values?.session_policy ?? {};
  const save = useMutation({ mutationFn: (f: Values) => api("/settings/session_policy", { method: "PUT", body: { value: { absolute_hours: Number(f.hours), idle_minutes: Number(f.idle) } } }), onSuccess: () => { qc.invalidateQueries({ queryKey: ["settings"] }); toast("Saved"); }, onError: failed });
  if (!values || !environment) return null;
  return (
    <Panel title="Sign-in security" sub="Signing out ends a session on the server at once. These limits apply to everyone.">
      <Form error={save.error} onSubmit={(f) => save.mutate(f)}>
        <Field label="Longest sign-in (hours)" hint="A person signs in again after this time, whatever they are doing."><Input name="hours" type="number" min={1} max={24} step={1} required defaultValue={p.absolute_hours ?? environment.session_absolute_hours} /></Field>
        <Field label="Sign out after no activity (minutes)" hint="Not more than the longest sign-in."><Input name="idle" type="number" min={5} max={480} step={1} required defaultValue={p.idle_minutes ?? environment.session_idle_minutes} /></Field>
        <div><Button type="submit" kind="primary" busy={save.isPending}>Save</Button></div>
      </Form>
    </Panel>
  );
}

type Section = "ai" | "routing" | "emergency" | "contact" | "system";
export function SettingsPage() {
  const { t } = useApp(); const qc = useQueryClient(); const [sec, setSec] = useState<Section>("ai"); const q = useQuery({ queryKey: ["settings"], queryFn: () => api("/settings") }), v = q.data?.values, e = q.data?.environment;
  const save = useMutation({ mutationFn: async (x: Record<string, unknown>) => { for (const [k, value] of Object.entries(x)) if (JSON.stringify(value) !== JSON.stringify(v[k])) await api(`/settings/${k}`, { method: "PUT", body: { value } }); }, onSuccess: () => toast("Settings saved"), onSettled: () => { qc.invalidateQueries({ queryKey: ["settings"] }); qc.invalidateQueries({ queryKey: ["governance"] }); } });
  const send = (f: Values) => save.mutate(sec === "routing" ? { routing: { auto_assign: f.auto === "yes", max_open_per_agent: Number(f.max), reassign_minutes: Number(f.again) }, opening_hours: { enabled: f.hours_on === "yes", days: DAYS.map((_, i) => i).filter((i) => f[`day_${i}`]), start: f.start, end: f.end }, out_of_hours_message: { en: f.closed_en.trim(), fr: f.closed_fr.trim() } } : sec === "ai" ? { confidence_threshold: Number(f.conf), default_language: f.lang, complaint_sla_hours: Number(f.hours) } : sec === "emergency" ? { emergency_message: { ...v.emergency_message, en: f.en.trim(), fr: f.fr.trim() }, emergency_patterns: f.words.split("\n").map((s: string) => s.trim()).filter(Boolean) } : { hospital_contact: { ...v.hospital_contact, phone: f.phone.trim(), email: f.email.trim(), address: f.address.trim() } });
  const go = async (s: Section) => { if (s === sec) return; if (document.querySelector("[data-dirty=true]") && !(await ask({ title: "Leave without saving?", text: "Your changes will be lost.", yes: "Leave", danger: true }))) return; save.reset(); setDirty(false); setSec(s); };
  const [dirty, setDirty] = useState(false), form = (children: React.ReactNode) => <div data-dirty={dirty}><Form key={sec} guard error={save.error} onEdit={() => { save.reset(); setDirty(true); }} onSubmit={(f) => { setDirty(false); send(f); }}>{children}<div><Button type="submit" kind="primary" busy={save.isPending}>Save</Button></div></Form></div>;
  return (
    <>
      <Tabs label="Sections" value={sec} onChange={go} items={[["ai", "AI replies"], ["routing", "Routing"], ["emergency", "Emergencies"], ["contact", "Hospital contact"], ["system", "System"]]} />
      <div style={{ maxWidth: 760 }}>
        {sec === "ai" && <Panel title="AI replies" sub="How careful the AI assistant is." q={q}>{v && form(<><Field label="Lowest confidence" hint="Between 0.2 and 0.95. Below this level, the assistant asks a question, then passes the patient to staff."><Input name="conf" type="number" min={0.2} max={0.95} step="any" required defaultValue={v.confidence_threshold} /></Field><Field label="Default language" hint="Used when the language of a message is not clear."><Select name="lang" opts={[["fr", "French"], ["en", "English"]]} defaultValue={v.default_language} /></Field><Field label="Time to resolve a complaint (hours)"><Input name="hours" type="number" min={1} max={720} step={1} required defaultValue={v.complaint_sla_hours} /></Field></>)}</Panel>}
        {sec === "routing" && <Panel title="Routing" sub="Who receives a conversation that needs a person." q={q}>{v && form(<><Field label="Assign automatically" hint="To the available agent with the fewest open conversations. Urgent cases still alert everyone."><Select name="auto" opts={[["no", "No, staff pick from the queue"], ["yes", "Yes"]]} defaultValue={v.routing.auto_assign ? "yes" : "no"} /></Field><Field label="Most open conversations per agent"><Input name="max" type="number" min={1} max={100} step={1} required defaultValue={v.routing.max_open_per_agent} /></Field>
          <Field label="Move to a colleague after (minutes)" hint="When the assigned agent has not taken it up, or has left. 0 keeps the first choice."><Input name="again" type="number" min={0} max={1440} step={1} required defaultValue={v.routing.reassign_minutes ?? 0} /></Field>
          <Field label="Opening hours" hint="Outside these hours only urgent cases are handed out, and patients waiting for staff are told."><Select name="hours_on" opts={[["no", "Not used"], ["yes", "Use these hours"]]} defaultValue={v.opening_hours.enabled ? "yes" : "no"} /></Field>
          <fieldset className="row wrap"><legend className="b">{t("Open days")}</legend>{DAYS.map((d, i) => <CheckBox key={d} name={`day_${i}`} label={d} defaultChecked={v.opening_hours.days.includes(i)} />)}</fieldset>
          <div className="form"><Field label="Opens at"><Input name="start" type="time" required defaultValue={v.opening_hours.start} /></Field><Field label="Closes at"><Input name="end" type="time" required defaultValue={v.opening_hours.end} /></Field></div>
          <Note tone="warn">MICEI must confirm the hours and these messages before real use.</Note>
          <Field label="Message when closed, in English"><Textarea name="closed_en" rows={3} required defaultValue={v.out_of_hours_message.en} /></Field><Field label="Message when closed, in French"><Textarea name="closed_fr" rows={3} required defaultValue={v.out_of_hours_message.fr} /></Field></>)}</Panel>}
        {sec === "emergency" && <Panel title="Emergencies" q={q}>{v && form(<><Note tone="warn">MICEI clinicians must approve these messages and words before real use.</Note><Field label="Emergency message in English"><Textarea name="en" rows={3} defaultValue={v.emergency_message.en} placeholder="Uses the standard message" /></Field><Field label="Emergency message in French"><Textarea name="fr" rows={3} defaultValue={v.emergency_message.fr} placeholder="Uses the standard message" /></Field><Field label="Emergency patterns" hint="One regular expression on each line, in lower case, without accents. Leave empty to use the standard ones. Your own list replaces them."><Textarea name="words" rows={5} className="mono" spellCheck={false} defaultValue={(v.emergency_patterns ?? []).join("\n")} /></Field></>)}</Panel>}
        {sec === "contact" && <Panel title="Hospital contact" sub="The AI assistant gives these details to patients." q={q}>{v && form(<><Field label="Phone"><Input name="phone" type="tel" defaultValue={v.hospital_contact.phone ?? ""} /></Field><Field label="Email"><Input name="email" type="email" defaultValue={v.hospital_contact.email ?? ""} /></Field><Field label="Address"><Input name="address" defaultValue={v.hospital_contact.address ?? ""} /></Field></>)}</Panel>}
        {sec === "system" && <Panel title="System" sub="Set on the server by IT. These values cannot be changed here." q={q}>{e && <KV rows={[["Mode", <Badge tone={e.app_mode === "production" ? "ok" : "warn"}>{words(e.app_mode)}</Badge>], ["Hospital", e.hospital_name], ["Time zone", e.timezone], ["Currency", e.currency], ["WhatsApp access", t(e.whatsapp_configured ? "Set up" : "Not set up")], ["WhatsApp messages", <Badge tone={e.whatsapp_live_enabled ? "ok" : "warn"}>{e.whatsapp_live_enabled ? "Really sent" : "Simulated"}</Badge>], ["Sign-in token life (minutes)", e.access_token_minutes]]} />}</Panel>}
        {sec === "system" && <SessionPolicy values={v} environment={e} />}
      </div>
    </>
  );
}
