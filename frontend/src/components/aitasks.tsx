import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { Badge, Button, Dialog, failed, Field, Form, Input, Note, Panel, Select, Table, toast, Toggle } from "./ui";

/** One provider per AI job. A task with no choice uses the default provider. If every provider fails, patients simply wait for staff. */
export function AiTasks({ providers }: { providers: any[] }) {
  const { t, can } = useApp(); const qc = useQueryClient(); const man = can("ai.manage");
  const q = useQuery({ queryKey: ["ai-tasks"], queryFn: () => api("/ai/tasks") });
  const [open, setOpen] = useState<any>(null), [off, setOff] = useState(true), [results, setResults] = useState<Record<string, any[]>>({});
  const save = useMutation({ mutationFn: (b: any) => api(`/ai/tasks/${open.task}`, { method: "PUT", body: b }), onSuccess: () => { toast("AI task saved"); qc.invalidateQueries({ queryKey: ["ai-tasks"] }); setOpen(null); }, onError: failed });
  const test = useMutation({ mutationFn: (task: string) => api(`/ai/tasks/${task}/test`, { method: "POST" }), onSuccess: (r) => setResults((x) => ({ ...x, [r.task]: r.results })), onError: failed });
  const pick = [["", t("The default provider")], ...providers.map((p): [string, string] => [p.id, `${p.name}${p.kind === "mock" ? "" : ` · ${p.model || p.kind}`}`])] as [string, string][];
  const items: any[] = q.data?.items ?? [];
  return (
    <Panel title="AI tasks" sub="Each job can use its own provider, time limit and fallback" q={q}>
      <Note>{t("If an AI provider is slow or down, the conversation goes to staff. The contact centre keeps working without any AI.")}</Note>
      <Table caption="AI tasks" cards={false} filter={false} rows={items} rowKey={(r: any) => r.task} cols={[
        { h: "Task", c: "main", v: (r: any) => <div>{t(r.label)}{!r.feature_uses_model && <div className="cap mut" style={{ fontWeight: 400 }}>{t("No feature calls a model for this yet")}</div>}</div> },
        { h: "Provider", v: (r: any) => (r.chain[0] ? <span>{r.chain[0].name} {r.chain[0].local ? <Badge tone="ok">{t("On this network")}</Badge> : <Badge tone="warn">{t("Outside provider")}</Badge>}</span> : t("Built-in test provider")) },
        { h: "Fallbacks", v: (r: any) => (r.chain.length > 1 ? r.chain.slice(1).map((c: any) => c.name).join(", ") : "–") },
        { h: "Limit", c: "n", v: (r: any) => `${r.timeout_s} s · ${r.retries}×` },
        { h: "State", v: (r: any) => <Badge tone={r.enabled ? "ok" : "warn"}>{t(r.enabled ? "On" : "Off")}</Badge> },
        { h: "Last check", v: (r: any) => { const res = results[r.task]; const h = res ? { ok: res.every((x) => x.ok) } : r.chain[0]?.last_health; return h?.ok === undefined ? "–" : <Badge tone={h.ok ? "ok" : "bad"}>{t(h.ok ? "Answered" : "Failed")}</Badge>; } },
        ...(man ? [{ h: "", v: (r: any) => <div className="acts"><Button sm busy={test.isPending && test.variables === r.task} onClick={() => test.mutate(r.task)}>Test</Button><Button sm onClick={() => { setOff(!r.enabled); setOpen(r); }}>Change</Button></div> }] : [])]} />
      {open && <Dialog title={t(open.label)} onClose={() => setOpen(null)}>
        <Form error={save.error} onSubmit={(v) => save.mutate({ enabled: !off, provider_id: v.provider || null, model: v.model.trim(), timeout_s: Number(v.timeout), retries: Number(v.retries), fallback_ids: [v.fb1, v.fb2].filter(Boolean), allow_external_fallback: v.ext === "on", min_confidence: v.conf === "" ? null : Number(v.conf) })}>
          <Toggle label="This AI task is on" hint="Off means staff do this job themselves." checked={!off} onChange={(e) => setOff(!e.target.checked)} />
          <Field label="Provider"><Select name="provider" raw opts={pick} defaultValue={open.provider_id ?? ""} /></Field>
          <Field label="Model (blank uses the provider's)"><Input name="model" maxLength={160} defaultValue={open.model} /></Field>
          <div className="grid c2"><Field label="Time limit (seconds)"><Input name="timeout" type="number" min={1} max={120} required defaultValue={open.timeout_s} /></Field>
            <Field label="Retries before the fallback"><Input name="retries" type="number" min={0} max={3} required defaultValue={open.retries} /></Field></div>
          <Field label="First fallback"><Select name="fb1" raw opts={[["", t("None")], ...pick.slice(1)]} defaultValue={open.fallback_ids?.[0] ?? ""} /></Field>
          <Field label="Second fallback"><Select name="fb2" raw opts={[["", t("None")], ...pick.slice(1)]} defaultValue={open.fallback_ids?.[1] ?? ""} /></Field>
          <Toggle name="ext" label="A fallback outside this network may be used" hint="Patient text would leave this network. Leave off unless the hospital has authorised it." defaultChecked={open.allow_external_fallback} />
          <Field label="Smallest confidence to answer (0 to 1, blank uses the global setting)"><Input name="conf" type="number" min={0} max={1} step="0.05" defaultValue={open.min_confidence ?? ""} /></Field>
          <div className="row g8"><Button type="submit" kind="primary" busy={save.isPending}>Save</Button><Button onClick={() => setOpen(null)}>Cancel</Button></div>
        </Form>
      </Dialog>}
    </Panel>
  );
}
