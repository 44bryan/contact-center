/** Workflows: design the steps, test them safely, publish a version, and watch what each run did. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { GitBranch, History, Pause, Play, Plus, Trash2, Zap } from "lucide-react";
import { useEffect, useState } from "react";
import { useDepartments } from "../components/records";
import { ask, Badge, Button, Dialog, ErrorNote, failed, Field, FormDrawer, Input, Note, PageHead, Panel, QueryState, Select, Table, Textarea, toast, Values } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { num, utc, when, words } from "../lib/format";

type Node = { id: string; type: string; label: string; config: Record<string, any> };
type Edge = { from: string; to: string; label?: string };
const KIND: [string, string][] = [["condition", "Condition (yes or no)"], ["decision", "Decision (several ways)"], ["action", "Action"], ["notification", "Tell staff"], ["delay", "Wait"], ["approval", "Ask for approval"], ["handover", "Hand over to a person"]];
const STATUS: Record<string, "" | "ok" | "warn" | "bad"> = { published: "ok", draft: "", paused: "warn", archived: "", completed: "ok", failed: "bad", rejected: "bad", waiting: "warn", awaiting_approval: "warn", running: "warn", cancelled: "" };
const TRIGGER: [string, string][] = [["event", "When something happens"], ["schedule", "On a schedule"], ["manual", "Started by staff"]];
const STARTS: Record<string, string> = { event: "When something happens", schedule: "On a schedule", manual: "Started by staff", webhook: "From another system" };
const PRIORITIES: [string, string][] = [["low", "Low"], ["normal", "Normal"], ["high", "High"], ["urgent", "Urgent"]];
const TO: [string, string][] = [["supervisors", "Supervisors"], ["assignee", "The person handling the conversation"], ["perm:conversations.reply", "Everyone who answers patients"], ["perm:appointments.manage", "Appointment staff"]];
const APPROVERS: [string, string][] = [["sla.supervise", "Supervisors"], ["settings.manage", "Administrators"], ["tasks.manage", "Anyone who manages follow-ups"]];

const n = (id: string, type: string, label: string, config: Record<string, any> = {}): Node => ({ id, type, label, config });
const TEMPLATES: Record<string, { name: string; text: string; trigger: any; nodes: Node[]; edges: Edge[] }> = {
  handover: { name: "AI hands over to a person", text: "Tell the right people and make sure someone follows it up.", trigger: { event: "handover.requested" }, nodes: [n("t", "trigger", "The AI asks for a person"), n("c", "condition", "Is it urgent?", { field: "priority", op: "in", value: "high,urgent" }), n("a", "notification", "Alert supervisors", { title: "Urgent patient waiting", body: "{{reason}}", to: "supervisors" }), n("b", "action", "Create a follow-up", { action: "create_task", title: "Check the handover", kind: "follow_up", due_minutes: 60 })], edges: [{ from: "t", to: "c" }, { from: "c", to: "a", label: "yes" }, { from: "c", to: "b", label: "no" }] },
  afterhours: { name: "After-hours message", text: "Create a morning follow-up for messages that arrive when the hospital is closed.", trigger: { event: "message.after_hours" }, nodes: [n("t", "trigger", "A patient writes when closed"), n("k", "action", "Follow-up for the morning", { action: "create_task", title: "Answer the after-hours message", kind: "callback", due_minutes: 600 })], edges: [{ from: "t", to: "k" }] },
  missedcall: { name: "Missed call", text: "Make sure every missed call gets a call back.", trigger: { event: "call.missed" }, nodes: [n("t", "trigger", "A call was missed"), n("k", "action", "Call back", { action: "create_task", title: "Call back the missed call", kind: "callback", priority: "high", due_minutes: 120, assign: "unassigned" }), n("a", "notification", "Tell staff", { title: "A call was missed", to: "perm:conversations.reply" })], edges: [{ from: "t", to: "k" }, { from: "k", to: "a" }] },
  unanswered: { name: "Unanswered message", text: "Alert supervisors when a patient's message has had no reply.", trigger: { event: "message.unanswered", minutes: 15 }, nodes: [n("t", "trigger", "No answer after 15 minutes"), n("a", "notification", "Alert", { title: "A patient is still waiting for an answer", to: "supervisors" })], edges: [{ from: "t", to: "a" }] },
  complaint: { name: "Complaint escalation", text: "Ask a supervisor to approve a follow-up for every complaint.", trigger: { event: "complaint.opened" }, nodes: [n("t", "trigger", "A complaint is opened"), n("a", "notification", "Tell supervisors", { title: "A complaint was opened", to: "supervisors" }), n("p", "approval", "Supervisor reviews", { title: "Review the complaint", permission: "sla.supervise" }), n("k", "action", "Follow-up with the patient", { action: "create_task", title: "Follow up the complaint", kind: "complaint", priority: "high", due_minutes: 1440 })], edges: [{ from: "t", to: "a" }, { from: "a", to: "p" }, { from: "p", to: "k" }] },
  noshow: { name: "Missed appointment follow-up", text: "Wait a day, then create a follow-up with the patient.", trigger: { event: "appointment.no_show" }, nodes: [n("t", "trigger", "A patient did not come"), n("d", "delay", "Wait a day", { minutes: 1440 }), n("k", "action", "Follow-up", { action: "create_task", title: "Call the patient about the missed visit", kind: "missed_appointment", due_minutes: 240 })], edges: [{ from: "t", to: "d" }, { from: "d", to: "k" }] },
  reminder: { name: "Appointment reminder", text: "Tell the patient the day before. Nothing is sent unless a channel is connected.", trigger: { event: "appointment.reminder", hours_before: 24 }, nodes: [n("t", "trigger", "24 hours before"), n("m", "action", "Message the patient", { action: "message_patient", text: "Reminder: you have an appointment at Magrabi ICO Cameroon Eye Institute tomorrow.", text_fr: "Rappel : vous avez un rendez-vous demain à l'Institut ophtalmologique Magrabi ICO Cameroun." })], edges: [{ from: "t", to: "m" }] },
  sla: { name: "Target missed", text: "Alert supervisors and raise the priority when a target is missed.", trigger: { event: "sla.breach" }, nodes: [n("t", "trigger", "A target is missed"), n("p", "action", "Raise the priority", { action: "set_priority", priority: "high" }), n("a", "notification", "Alert", { title: "A target was missed", to: "supervisors" })], edges: [{ from: "t", to: "p" }, { from: "p", to: "a" }] },
  campaign: { name: "Answer to a campaign", text: "Make sure a patient who answers a broadcast gets a person.", trigger: { event: "campaign.response" }, nodes: [n("t", "trigger", "A patient answered"), n("a", "action", "Tag it", { action: "add_tag", tag: "campaign-response" }), n("k", "action", "Follow-up", { action: "create_task", title: "Answer the campaign response", due_minutes: 480 })], edges: [{ from: "t", to: "a" }, { from: "a", to: "k" }] },
};

function Fields({ node, set, depts }: { node: Node; set: (c: Record<string, any>) => void; depts: [string, string][] }) {
  const c = node.config, f = (k: string) => ({ value: c[k] ?? "", onChange: (e: { target: { value: string } }) => set({ [k]: e.target.value }) });
  const meta = useQuery<any>({ queryKey: ["workflows", "meta"], queryFn: () => api("/workflows/meta"), staleTime: Infinity }).data;
  const fields: [string, string][] = Object.entries(meta?.fields ?? {}).map(([k, v]) => [k, String(v)]), ops: [string, string][] = Object.entries(meta?.ops ?? {}).map(([k, v]) => [k, String(v)]);
  const retry = <><Field label="Try again if it fails"><Select value={String(c.retries ?? 0)} opts={[["0", "Never"], ["1", "Once"], ["2", "Twice"], ["3", "Three times"]]} onChange={(e) => set({ retries: Number(e.target.value) })} /></Field>
    <Field label="If it still fails"><Select value={c.on_error ?? "stop"} opts={[["stop", "Stop and show the problem"], ["continue", "Carry on with the next step"]]} onChange={(e) => set({ on_error: e.target.value })} /></Field></>;
  switch (node.type) {
    case "condition": return <><Field label="Check"><Select {...f("field")} opts={[["", "Choose…"], ...fields]} /></Field><Field label="How"><Select {...f("op")} opts={[["", "Choose…"], ...ops]} /></Field><Field label="Value" hint="For 'is one of', separate with commas."><Input {...f("value")} maxLength={200} /></Field></>;
    case "decision": return <Field label="Look at"><Select {...f("field")} opts={[["", "Choose…"], ...fields]} /></Field>;
    case "delay": return <Field label="Wait (minutes)" hint="From 1 minute to 30 days (43200)."><Input type="number" min={1} max={43200} {...f("minutes")} /></Field>;
    case "approval": return <><Field label="Who can approve"><Select {...f("permission")} opts={[["", "Choose…"], ...APPROVERS]} /></Field><Field label="What they are asked"><Input {...f("title")} maxLength={200} /></Field></>;
    case "notification": return <><Field label="Who is told"><Select value={c.to ?? "supervisors"} opts={TO} onChange={(e) => set({ to: e.target.value })} /></Field><Field label="Title" hint="Placeholders: {{reason}}, {{priority}}, {{channel}}"><Input {...f("title")} maxLength={200} /></Field><Field label="Details"><Input {...f("body")} maxLength={500} /></Field></>;
    case "handover": return <Field label="Priority"><Select value={c.priority ?? "normal"} opts={PRIORITIES} onChange={(e) => set({ priority: e.target.value })} /></Field>;
    default: return <>
      <Field label="Do this"><Select {...f("action")} opts={[["", "Choose…"], ...Object.entries(meta?.actions ?? {}).filter(([k]) => k !== "notify").map(([k, v]): [string, string] => [k, String(v)])]} /></Field>
      {c.action === "create_task" && <><Field label="Follow-up title"><Input {...f("title")} maxLength={160} /></Field><Field label="Due in (minutes)"><Input type="number" min={5} {...f("due_minutes")} /></Field><Field label="Priority"><Select value={c.priority ?? "normal"} opts={PRIORITIES} onChange={(e) => set({ priority: e.target.value })} /></Field><Field label="Given to"><Select value={c.assign ?? "assignee"} opts={[["assignee", "The person handling the conversation"], ["unassigned", "Nobody yet"]]} onChange={(e) => set({ assign: e.target.value })} /></Field></>}
      {c.action === "set_priority" && <Field label="Priority"><Select value={c.priority ?? ""} opts={[["", "Choose…"], ...PRIORITIES]} onChange={(e) => set({ priority: e.target.value })} /></Field>}
      {c.action === "add_tag" && <Field label="Tag"><Input {...f("tag")} maxLength={40} /></Field>}
      {c.action === "set_department" && <Field label="Department"><Select {...f("department_id")} opts={[["", "Choose…"], ...depts]} /></Field>}
      {c.action === "message_patient" && <><Note tone="warn">The message is only delivered when the patient's channel is connected. Until then it is recorded as simulated.</Note><Field label="Message (English)"><Textarea rows={3} {...f("text")} maxLength={1000} /></Field><Field label="Message (French)"><Textarea rows={3} {...f("text_fr")} maxLength={1000} /></Field></>}
      {retry}</>;
  }
}

function Editor({ w, onClose }: { w: any; onClose: () => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const depts = useDepartments(); const dopts: [string, string][] = ((depts as any).data?.items ?? (depts as any).items ?? []).map((d: any): [string, string] => [d.id, d.name_en]);
  const meta = useQuery<any>({ queryKey: ["workflows", "meta"], queryFn: () => api("/workflows/meta"), staleTime: Infinity }).data;
  const [name, setName] = useState(w.name), [trig, setTrig] = useState<string>(w.trigger_type), [cfg, setCfg] = useState<Record<string, any>>(w.trigger_config ?? {});
  const [nodes, setNodes] = useState<Node[]>(w.nodes?.length ? w.nodes : [n("t", "trigger", "Start")]), [edges, setEdges] = useState<Edge[]>(w.edges ?? []), [dirty, setDirty] = useState(false), [add, setAdd] = useState("");
  const touch = () => setDirty(true), ev = (meta?.events ?? {}) as Record<string, string>;
  const save = useMutation({ mutationFn: () => api(`/workflows/${w.id}`, { method: "PUT", body: { name: name.trim(), description: w.description, trigger_type: trig, trigger_config: cfg, nodes, edges } }), onSuccess: () => { setDirty(false); toast("Design saved"); qc.invalidateQueries({ queryKey: ["workflows"] }); onClose(); } });
  const setNode = (id: string, p: Partial<Node>) => { setNodes((x) => x.map((y) => (y.id === id ? { ...y, ...p } : y))); touch(); };
  const next = (id: string, label: string | undefined) => edges.find((e) => e.from === id && e.label === label)?.to ?? "";
  const link = (id: string, label: string | undefined, to: string) => { setEdges((x) => [...x.filter((e) => !(e.from === id && e.label === label)), ...(to ? [{ from: id, to, ...(label ? { label } : {}) }] : [])]); touch(); };
  const addNode = (type: string) => { const id = "s" + Math.random().toString(36).slice(2, 7); setNodes((x) => [...x, n(id, type, t(KIND.find((k) => k[0] === type)?.[1] ?? type), type === "action" ? { action: "create_task" } : type === "delay" ? { minutes: 60 } : {})]); touch(); };
  const del = (id: string) => { setNodes((x) => x.filter((y) => y.id !== id)); setEdges((x) => x.filter((e) => e.from !== id && e.to !== id)); touch(); };
  const to = (id: string): [string, string][] => [["", "End here"], ...nodes.filter((y) => y.id !== id && y.type !== "trigger").map((y): [string, string] => [y.id, y.label || y.id])];
  const close = () => { if (dirty && !window.confirm(t("Close without saving your changes?"))) return; onClose(); };
  const first = nodes.find((x) => x.type === "trigger")!;
  const row = (x: Node) => {
    const label = x.type === "condition" ? ["yes", "no"] : x.type === "decision" ? [...new Set([...edges.filter((e) => e.from === x.id && e.label && e.label !== "default").map((e) => e.label as string), ...(x.config.values ?? [])])] : [undefined];
    return <li key={x.id} className="panel stack g8" style={{ padding: 12 }}>
      <div className="row"><Field label="Step name"><Input value={x.label} maxLength={80} onChange={(e) => setNode(x.id, { label: e.target.value })} /></Field><Badge>{t(KIND.find((k) => k[0] === x.type)?.[1] ?? words(x.type))}</Badge>{x.type !== "trigger" && <button type="button" className="icon" aria-label={t("Delete step")} onClick={() => del(x.id)}><Trash2 size={14} /></button>}</div>
      {x.type !== "trigger" && <Fields node={x} depts={dopts} set={(c) => setNode(x.id, { config: { ...x.config, ...c } })} />}
      {label.map((l) => <Field key={l ?? "next"} label={x.type === "condition" ? (l === "yes" ? "If yes, go to" : "If no, go to") : l ? `If it is “${l}”, go to` : "Then go to"}><Select value={next(x.id, l)} opts={to(x.id)} onChange={(e) => link(x.id, l, e.target.value)} /></Field>)}
      {x.type === "decision" && <>
        <Field label="Add a value to look for"><Input placeholder="e.g. whatsapp" maxLength={40} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); const v = (e.target as HTMLInputElement).value.trim().toLowerCase(); if (v) { setNode(x.id, { config: { ...x.config, values: [...(x.config.values ?? []), v] } }); (e.target as HTMLInputElement).value = ""; } } }} /></Field>
        <Field label="Any other value, go to"><Select value={next(x.id, "default")} opts={to(x.id)} onChange={(e) => link(x.id, "default", e.target.value)} /></Field></>}
    </li>;
  };
  return (
    <Dialog title={`${t("Design")}: ${name}`} onClose={close} className="studio">
      <div className="db stack g16" style={{ overflow: "auto" }}>
        <div className="grid c2"><Field label="Workflow name"><Input value={name} maxLength={200} onChange={(e) => { setName(e.target.value); touch(); }} /></Field>
          <Field label="Starts"><Select value={trig} opts={TRIGGER} onChange={(e) => { setTrig(e.target.value); setCfg({}); touch(); }} /></Field></div>
        {trig === "event" && <div className="grid c2"><Field label="Which event"><Select value={cfg.event ?? ""} opts={[["", "Choose…"], ...Object.entries(ev).map(([k, v]): [string, string] => [k, t(v)])]} onChange={(e) => { setCfg({ ...cfg, event: e.target.value }); touch(); }} /></Field>
          {cfg.event === "message.unanswered" && <Field label="After how many minutes"><Input type="number" min={1} value={cfg.minutes ?? 15} onChange={(e) => { setCfg({ ...cfg, minutes: Number(e.target.value) }); touch(); }} /></Field>}
          {cfg.event === "appointment.reminder" && <Field label="How many hours before"><Input type="number" min={1} value={cfg.hours_before ?? 24} onChange={(e) => { setCfg({ ...cfg, hours_before: Number(e.target.value) }); touch(); }} /></Field>}</div>}
        {trig === "schedule" && <Field label="Run every (minutes)" hint="From 5 minutes to one week (10080)."><Input type="number" min={5} max={10080} value={cfg.every_minutes ?? ""} onChange={(e) => { setCfg({ ...cfg, every_minutes: Number(e.target.value) }); touch(); }} /></Field>}
        <ol className="stack g8"><li className="panel stack g8" style={{ padding: 12 }}><div className="row"><Zap size={16} aria-hidden="true" /><b className="b">{t("Start")}</b></div><Field label="Then go to"><Select value={next(first.id, undefined)} opts={to(first.id)} onChange={(e) => link(first.id, undefined, e.target.value)} /></Field></li>{nodes.filter((x) => x.type !== "trigger").map(row)}</ol>
        <div className="row"><Select fit label="Add a step" value={add} opts={[["", "Choose…"], ...KIND]} onChange={(e) => setAdd(e.target.value)} /><Button disabled={!add} icon={Plus} onClick={() => { addNode(add); setAdd(""); }}>Add step</Button></div>
        <ErrorNote error={save.error} />
        <div className="row"><Button kind="primary" busy={save.isPending} onClick={() => save.mutate()}>Save design</Button><Button onClick={close}>Close</Button>{dirty && <Badge tone="warn">Unsaved changes</Badge>}</div>
      </div>
    </Dialog>
  );
}

function Log({ r }: { r: any }) {
  const { t } = useApp();
  return <ol className="stack g4 small" style={{ marginTop: 6 }}>{(r.execution_log ?? []).map((s: any, i: number) => <li key={i}><b className="b">{s.step || words(s.type)}</b>: {s.result}{s.error && <span className="sec"> ({s.error})</span>} <span className="mut num">{when(utc(s.at))}</span></li>)}{!r.execution_log?.length && <li className="mut">{t("Nothing was recorded.")}</li>}</ol>;
}

function Runs({ w, onClose }: { w: any; onClose: () => void }) {
  const { t } = useApp(); const qc = useQueryClient();
  const q = useQuery<any>({ queryKey: ["workflows", "runs", w.id], queryFn: () => api(`/workflows/${w.id}/runs?limit=50`) });
  const go = useMutation({ mutationFn: (x: { id: string; to: string }) => api(`/workflow-runs/${x.id}/${x.to}`, { method: "POST" }), onError: failed, onSettled: () => { qc.invalidateQueries({ queryKey: ["workflows"] }); } });
  return <Dialog drawer title="Run history" onClose={onClose}><div className="db stack g16"><QueryState q={q} empty={!!q.data && !q.data.items.length && { icon: History, title: "No runs yet", text: "A run appears when the workflow starts." }}>
    <ul className="stack g16">{(q.data?.items ?? []).map((r: any) => <li key={r.id} className="panel" style={{ padding: 12 }}>
      <div className="row wrap"><Badge tone={STATUS[r.status]}>{t(words(r.status))}</Badge>{r.is_test && <Badge>{t("Test")}</Badge>}<span className="small mut">{t("Version {n}", { n: r.version })} · {when(utc(r.started_at))}</span></div>
      {r.error && <p className="small" role="alert">{r.error}</p>}<Log r={r} />
      <div className="row wrap" style={{ marginTop: 8 }}>
        {r.status === "awaiting_approval" && <><Button sm kind="primary" onClick={() => go.mutate({ id: r.id, to: "approve" })}>Approve</Button><Button sm onClick={() => go.mutate({ id: r.id, to: "reject" })}>Reject</Button></>}
        {r.status === "failed" && <Button sm onClick={() => go.mutate({ id: r.id, to: "retry" })}>Try again</Button>}
        {["waiting", "awaiting_approval", "failed"].includes(r.status) && <Button sm kind="quiet" onClick={() => go.mutate({ id: r.id, to: "cancel" })}>Cancel run</Button>}</div></li>)}</ul></QueryState></div></Dialog>;
}

function TestRun({ w, onClose }: { w: any; onClose: () => void }) {
  const [ctx, setCtx] = useState<Record<string, string>>({ priority: "normal", channel: "whatsapp", language: "en", reason: "pain" });
  const run = useMutation({ mutationFn: () => api(`/workflows/${w.id}/test`, { body: { context: ctx } }) }); const { t } = useApp();
  return <Dialog drawer title="Test this workflow" onClose={onClose}><div className="db stack g16"><Note>{t("A test changes nothing. Nobody is told, nothing is created and no message is sent. Each step says what it would do.")}</Note>
    {(["priority", "channel", "language", "reason"] as const).map((k) => <Field key={k} label={k === "reason" ? "Reason" : words(k)}><Input value={ctx[k]} maxLength={60} onChange={(e) => setCtx({ ...ctx, [k]: e.target.value })} /></Field>)}
    <ErrorNote error={run.error} /><div><Button kind="primary" busy={run.isPending} onClick={() => run.mutate()}>Run the test</Button></div>
    {run.data && <div><Badge tone={STATUS[run.data.status]}>{t(words(run.data.status))}</Badge><Log r={run.data} /></div>}</div></Dialog>;
}

export function WorkflowBuilder() {
  const { t } = useApp(); const qc = useQueryClient(); const [sel, setSel] = useState<string | null>(null), [form, setForm] = useState(false), [runs, setRuns] = useState(false), [edit, setEdit] = useState(false), [test, setTest] = useState(false), [tpl, setTpl] = useState("");
  const q = useQuery<any>({ queryKey: ["workflows"], queryFn: () => api("/workflows") }); const list: any[] = q.data?.items ?? [], w = list.find((x) => x.id === sel) ?? list[0], done = () => qc.invalidateQueries({ queryKey: ["workflows"] });
  const wait = useQuery<any>({ queryKey: ["workflows", "waiting"], queryFn: () => api("/workflow-runs/waiting"), refetchInterval: 30000 });
  const vers = useQuery<any>({ queryKey: ["workflows", "versions", w?.id, w?.published_version], queryFn: () => api(`/workflows/${w.id}/versions`), enabled: !!w });
  const act = useMutation({ mutationFn: (to: string) => api(`/workflows/${w.id}/${to}`, { method: "POST", body: to === "run" ? {} : undefined }), onSuccess: (_, to) => toast(to === "run" ? "Started" : to === "publish" ? "Published" : "Workflow updated"), onError: failed, onSettled: done });
  const back = useMutation({ mutationFn: (no: number) => api(`/workflows/${w.id}/restore/${no}`, { method: "POST" }), onSuccess: () => toast("Copied into the draft. Publish it to use it."), onError: failed, onSettled: done });
  const decide = useMutation({ mutationFn: (x: { id: string; to: string }) => api(`/workflow-runs/${x.id}/${x.to}`, { method: "POST" }), onError: failed, onSettled: () => { done(); } });
  const add = useMutation({ mutationFn: (v: Values) => { const x = TEMPLATES[tpl]; return api("/workflows", { body: { name: v.name.trim(), trigger_type: v.trigger, description: v.text.trim(), ...(x ? { trigger_type: "event", trigger_config: x.trigger, nodes: x.nodes, edges: x.edges } : {}) } }); }, onSuccess: (r) => { toast("Workflow created"); setForm(false); setSel(r.id); setEdit(!tpl); }, onSettled: done });
  const check = w?.check ?? { errors: [], warnings: [] };
  return (
    <>
      <Note tone="warn">{t("Steps are carried out for real once a workflow is published: staff are told and follow-ups are created. Messages to patients are only delivered through connected channels. Use Test first.")}</Note>
      {!!wait.data?.items?.length && <Panel title="Waiting for your approval"><ul className="stack g8">{wait.data.items.map((r: any) => <li key={r.id} className="row wrap"><b className="b grow">{r.workflow}</b><span className="small mut">{when(utc(r.started_at))}</span><Button sm kind="primary" onClick={() => decide.mutate({ id: r.id, to: "approve" })}>Approve</Button><Button sm onClick={() => decide.mutate({ id: r.id, to: "reject" })}>Reject</Button></li>)}</ul></Panel>}
      <PageHead><Button kind="primary" icon={Plus} onClick={() => { add.reset(); setTpl(""); setForm(true); }}>New workflow</Button></PageHead>
      <div className="grid wide-side">
        <Panel title="Workflows" flush q={q} empty={!!q.data && !list.length && { icon: GitBranch, title: "No workflows yet", text: "Create one from a ready-made starting point." }}><Table caption="Workflows" rows={list} rowKey={(x) => x.id} onRow={(x) => setSel(x.id)} isOn={(x) => x.id === w?.id} cols={[
          { h: "Name", c: "main", s: (x) => x.name, v: (x) => <div><b className="b">{x.name}</b><div className="cap mut" style={{ fontWeight: 400 }}>{x.published_version ? t("Live: version {n}", { n: x.published_version }) : t("Not published")}{x.has_unpublished_changes ? ` · ${t("changes not published")}` : ""}</div></div> },
          { h: "Status", s: (x) => x.status, v: (x) => <Badge tone={STATUS[x.status]}>{t(words(x.status))}</Badge> }, { h: "Runs", c: "n", s: (x) => x.total_runs, v: (x) => num(x.total_runs) }]} /></Panel>
        {w && <Panel title={<>{w.name}</>} sub={<>{t(STARTS[w.trigger_type] ?? words(w.trigger_type))}{w.trigger_config?.event ? `: ${t(w.trigger_config.event)}` : ""}</>}><div className="stack g16">
          {w.description && <p className="sec">{w.description}</p>}
          <ol className="flow">{(w.nodes ?? []).map((s: any) => <li key={s.id}>{s.type === "trigger" ? <Zap size={18} aria-hidden="true" /> : <GitBranch size={18} aria-hidden="true" />}<div><span className="cap mut">{t(KIND.find((k) => k[0] === s.type)?.[1] ?? words(s.type))}</span><p>{s.label}</p></div></li>)}</ol>
          {!w.nodes?.length && <p className="sec">{t("No steps yet. Open the design to add them.")}</p>}
          {check.errors.map((e: string, i: number) => <p key={"e" + i} className="small"><Badge tone="bad">Fix</Badge> {e}</p>)}{check.warnings.map((e: string, i: number) => <p key={"w" + i} className="small"><Badge tone="warn">Check</Badge> {e}</p>)}
          <div className="row wrap">
            {w.status !== "archived" && <Button onClick={() => setEdit(true)}>Edit the design</Button>}
            {w.status !== "archived" && <Button onClick={() => setTest(true)} disabled={!!check.errors.length}>Test</Button>}
            {w.status !== "archived" && w.status !== "published" && <Button kind="primary" busy={act.isPending} disabled={!!check.errors.length} onClick={() => act.mutate("publish")}>{w.status === "paused" ? "Publish again" : "Publish"}</Button>}
            {w.status === "published" && w.has_unpublished_changes && <Button kind="primary" busy={act.isPending} disabled={!!check.errors.length} onClick={() => act.mutate("publish")}>Publish the changes</Button>}
            {w.status === "published" && <><Button icon={Pause} disabled={act.isPending} onClick={() => act.mutate("pause")}>Pause</Button><Button icon={Play} disabled={act.isPending} onClick={async () => { if (await ask({ title: "Start it now?", text: "The steps are carried out for real.", yes: "Start" })) act.mutate("run"); }}>Start now</Button></>}
            <Button kind="quiet" icon={History} onClick={() => setRuns(true)}>Run history</Button>
            {w.status !== "archived" && <Button kind="quiet" disabled={act.isPending} onClick={async () => { if (await ask({ title: "Archive this workflow?", text: "An archived workflow cannot be published again.", yes: "Archive", danger: true })) act.mutate("archive"); }}>Archive</Button>}
          </div>
          {!!vers.data?.items?.length && <details><summary className="link" style={{ cursor: "pointer" }}>{t("Published versions")} ({vers.data.items.length})</summary><ul className="stack g4 small" style={{ marginTop: 6 }}>{vers.data.items.map((v: any) => <li key={v.number} className="row wrap"><span>{t("Version {n}", { n: v.number })} · {v.steps} {t("steps")} · {when(utc(v.created_at))}</span>{v.number !== w.published_version && <Button sm kind="quiet" onClick={() => back.mutate(v.number)}>Copy into the draft</Button>}</li>)}</ul></details>}
        </div></Panel>}
      </div>
      {runs && w && <Runs w={w} onClose={() => setRuns(false)} />}
      {test && w && <TestRun w={w} onClose={() => setTest(false)} />}
      {edit && w && <Editor key={w.id + w.version} w={w} onClose={() => { setEdit(false); done(); }} />}
      {form && <FormDrawer title="New workflow" submit="Create workflow" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => add.mutate(v)}>
        <Field label="Start from"><Select name="from" value={tpl} opts={[["", "A blank workflow"], ...Object.entries(TEMPLATES).map(([k, x]): [string, string] => [k, x.name])]} onChange={(e) => setTpl(e.target.value)} /></Field>
        {tpl && <Note>{TEMPLATES[tpl].text}</Note>}
        <Field label="Workflow name"><Input name="name" required maxLength={200} key={tpl} defaultValue={tpl ? TEMPLATES[tpl].name : ""} /></Field>
        {!tpl && <Field label="Starts"><Select name="trigger" opts={TRIGGER} /></Field>}
        {tpl && <input type="hidden" name="trigger" value="event" />}
        <Field label="Description"><Textarea name="text" maxLength={1000} defaultValue={tpl ? TEMPLATES[tpl].text : ""} key={"d" + tpl} /></Field></FormDrawer>}
    </>
  );
}
