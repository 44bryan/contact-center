/** Quality evaluations: draft, submitted, reviewed, approved. The server applies the same rules as the buttons here. */
import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { Award, Check, Download, Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Bars } from "../components/charts";
import { ConversationPicker, patientName, useOpenConversation, useStaff } from "../components/records";
import { ask, Button, failed, Field, FormDrawer, LinkButton, Kpis, Note, PageHead, Pager, Panel, Select, Status, Table, Textarea, toast, Toggle, Values } from "../components/ui";
import { api, download } from "../lib/api";
import { useApp } from "../lib/app";
import { date, dec, num, pct, utc, when } from "../lib/format";

const DIMS: [string, string][] = [["professionalism", "Professional manner"], ["accuracy", "Correct information"], ["communication", "Clear writing"], ["empathy", "Empathy"], ["timeliness", "Speed"], ["privacy", "Privacy"], ["escalation", "Passing to others"], ["resolution", "Solving the problem"], ["language", "Language"]];
const scores = (v: Values) => Object.fromEntries(DIMS.filter(([k]) => v[k]).map(([k]) => [k, Number(v[k])]));
function Scores({ value, required }: { value?: Record<string, number>; required: boolean }) {
  const { t } = useApp();
  return <>{DIMS.map(([k, l]) => <fieldset key={k} style={{ border: 0, padding: 0, margin: 0 }}><legend className="lab" style={{ marginBottom: 6 }}>{t(l)}</legend><div className="score">{[1, 2, 3, 4, 5].map((n) => <label key={n}><input type="radio" name={k} value={n} required={required} defaultChecked={value?.[k] === n} /><span>{n}</span></label>)}</div></fieldset>)}</>;
}

function Create({ onClose, onDone }: { onClose: () => void; onDone: (id: string) => void }) {
  const { t, can, user } = useApp(); const qc = useQueryClient(); const staff = useStaff(); const [conv, setConv] = useState(""); const now = can("qa.submit", "qa.manage"); const [draft, setDraft] = useState(!now);
  const c = useQuery({ queryKey: ["conversation", conv], queryFn: () => api(`/conversations/${conv}`), enabled: !!conv });
  // Only staff who took part in the conversation can be scored on it, and nobody can score themselves.
  const took = [...new Set<string>([...(c.data?.messages ?? []).filter((m: any) => m.sender_type === "agent").map((m: any) => m.sender_user_id), c.data?.assigned_user_id].filter(Boolean))], people = took.filter((id) => id !== user!.id);
  const save = useMutation({ mutationFn: (v: Values) => api("/qa/scorecards", { body: { conversation_id: v.conv, agent_id: v.staff, scores: scores(v), coaching_notes: v.note.trim(), status: draft ? "draft" : "submitted" } }), onSuccess: (r) => { toast(draft ? "Draft saved" : "Evaluation submitted"); qc.invalidateQueries({ queryKey: ["qa"] }); onDone(r.id); } });
  return (
    <FormDrawer title="New evaluation" submit={draft ? "Save as draft" : "Submit evaluation"} busy={save.isPending} error={save.error} onClose={onClose} onSubmit={(v) => save.mutate(v)}>
      <Field label="Conversation" hint="Search by the name or phone number of the patient."><ConversationPicker name="conv" required onPick={(x) => setConv(x?.id ?? "")} /></Field>
      <Field label="Staff" hint="The staff who took part in this conversation."><Select name="staff" raw required disabled={!conv || c.isLoading || !people.length} key={people.join()} opts={[...(people.length === 1 ? [] : [["", t(!conv ? "Choose a conversation first" : c.isLoading ? "Loading" : people.length ? "Select a person" : "No staff in this conversation")] as [string, string]]), ...people.map((id): [string, string] => [id, staff.name(id)])]} /></Field>
      {!!conv && c.data && !people.length && <Note tone="warn">{took.length ? "Only you answered this conversation. You cannot evaluate yourself." : "No member of staff answered this conversation, so there is nobody to score."}</Note>}
      <Scores required={!draft} />
      <Field label="Advice for this person"><Textarea name="note" maxLength={2000} /></Field>
      {now && <Toggle label="Keep as a draft" hint="You can finish it and submit it later." checked={draft} onChange={(e) => setDraft(e.target.checked)} />}
    </FormDrawer>
  );
}

const NEXT: Record<string, string> = { draft: "Only visible to quality staff. Submit it when every area is scored.", submitted: "A different person must review it.", reviewed: "A manager must approve it.", approved: "Final. The person evaluated can read it." };
const DONE: Record<string, string> = { submit: "Evaluation submitted", review: "Marked as reviewed", return: "Returned to the writer", approve: "Evaluation approved", delete: "Evaluation deleted", edit: "Evaluation saved" };

function Detail({ x, patient, onGone }: { x: any; patient?: boolean; onGone: () => void }) {
  const { t, can, user } = useApp(); const qc = useQueryClient(); const staff = useStaff(); const open = useOpenConversation(); const [form, setForm] = useState<"edit" | "return" | null>(null);
  const me = user!.id, about = x.agent_id === me, mine = x.reviewer_id === me, early = x.status === "draft" || x.status === "submitted", owner = !about && (mine || can("qa.approve")), second = !about && !mine;
  const may = {
    edit: early && mine && !about && can("qa.edit", "qa.manage"), submit: x.status === "draft" && mine && !about && can("qa.submit", "qa.manage"), review: x.status === "submitted" && second && can("qa.review", "qa.manage"),
    back: /submitted|reviewed/.test(x.status) && second && can("qa.review", "qa.manage"), approve: x.status === "reviewed" && second && can("qa.approve"), del: early && owner && can("qa.delete", "qa.manage"),
  };
  const act = useMutation({
    mutationFn: ({ name, body }: { name: string; body?: object }) => api(`/qa/scorecards/${x.id}${/edit|delete/.test(name) ? "" : `/${name}`}`, { method: name === "edit" ? "PUT" : name === "delete" ? "DELETE" : "POST", ...(body ? { body } : {}) }),
    onSuccess: (_, v) => { toast(DONE[v.name]); setForm(null); if (v.name === "delete") onGone(); }, onSettled: () => qc.invalidateQueries({ queryKey: ["qa"] }),
  });
  const run = (name: string) => act.mutate({ name }, { onError: failed }), busy = act.isPending, full = DIMS.every(([k]) => x.scores?.[k]);
  return (
    <Panel title={<>{staff.name(x.agent_id)}</>} sub={t("{a} of {b} points", { a: x.overall_score, b: x.max_score })} acts={<Status value={x.status} />}><div className="stack g16">
      <Bars rows={DIMS.map(([k, l]) => ({ label: l, v: x.scores?.[k] ?? 0 }))} max={5} label="Scores" />
      {x.coaching_notes && <div><h3 style={{ marginBottom: 4 }}>{t("Advice for this person")}</h3><p className="sec" style={{ whiteSpace: "pre-wrap" }}>{x.coaching_notes}</p></div>}
      <ul className="small mut stack g4">
        <li>{t("Scored by {x}, {d}", { x: staff.name(x.reviewer_id), d: when(utc(x.created_at)) })}</li>
        {x.reviewed_by && <li>{t("Reviewed by {x}, {d}", { x: staff.name(x.reviewed_by), d: when(utc(x.reviewed_at)) })}</li>}
        {x.approved_by && <li>{t("Approved by {x}, {d}", { x: staff.name(x.approved_by), d: when(utc(x.approved_at)) })}</li>}
        {NEXT[x.status] && !about && <li>{t(NEXT[x.status])}</li>}
      </ul>
      <div className="row wrap">
        {may.submit && <Button kind="primary" busy={busy} disabled={!full} title={full ? undefined : t("Score every area first")} onClick={() => run("submit")}>Submit evaluation</Button>}
        {may.review && <Button kind="primary" icon={Check} busy={busy} onClick={() => run("review")}>Mark as reviewed</Button>}
        {may.approve && <Button kind="primary" icon={Check} busy={busy} onClick={async () => { if (await ask({ title: "Approve this evaluation?", text: "It becomes final and the person evaluated can read it.", yes: "Approve" })) run("approve"); }}>Approve</Button>}
        {may.edit && <Button icon={Pencil} disabled={busy} onClick={() => { act.reset(); setForm("edit"); }}>Edit</Button>}
        {may.back && <Button disabled={busy} onClick={() => { act.reset(); setForm("return"); }}>Return to the writer</Button>}
        {x.conversation_id && patient && <Button onClick={() => open(x.conversation_id)}>Read the conversation</Button>}
        {may.del && <Button kind="quiet" disabled={busy} onClick={async () => { if (await ask({ title: "Delete this evaluation?", text: "The deletion is recorded in the audit log.", yes: "Delete", danger: true })) run("delete"); }}>Delete</Button>}
      </div></div>
      {form === "edit" && <FormDrawer title="Edit evaluation" busy={busy} error={act.error} onClose={() => setForm(null)} onSubmit={(v) => act.mutate({ name: "edit", body: { scores: scores(v), coaching_notes: v.note.trim() } })}>
        <Scores value={x.scores} required={x.status !== "draft"} /><Field label="Advice for this person"><Textarea name="note" maxLength={2000} defaultValue={x.coaching_notes} /></Field></FormDrawer>}
      {form === "return" && <FormDrawer title="Return to the writer" submit="Return" busy={busy} error={act.error} onClose={() => setForm(null)} onSubmit={(v) => act.mutate({ name: "return", body: { reason: v.reason.trim() } })}>
        <p className="sec">{t("The evaluation becomes a draft again and the writer is told why.")}</p><Field label="Reason"><Textarea name="reason" required minLength={3} maxLength={300} autoFocus /></Field></FormDrawer>}
    </Panel>
  );
}

const STATES: [string, string][] = [["", "All statuses"], ["draft", "Draft"], ["submitted", "Submitted"], ["reviewed", "Reviewed"], ["approved", "Approved"]];
export function QAScorecardsPage() {
  const { t, can } = useApp(); const staff = useStaff(); const [params, setParams] = useSearchParams(); const [form, setForm] = useState(false); const [page, setPage] = useState(0); const [st, setSt] = useState(""); const [busy, setBusy] = useState(false);
  const every = can("qa.view", "qa.manage"), create = can("qa.create", "qa.manage"), see = can("conversations.view"), id = params.get("id"), pick = (x: string | null) => setParams(x ? { id: x } : {}, { replace: true });
  const q = useQuery({ queryKey: ["qa", "list", page, st], queryFn: () => api(`/qa/scorecards?limit=100&offset=${page * 100}${st ? `&status=${st}` : ""}`) });
  const sum = useQuery({ queryKey: ["qa", "summary"], queryFn: () => api("/qa/summary?days=90") });
  const list: any[] = q.data?.items ?? [], listed = list.find((s) => s.id === id);
  // A notification can point to an evaluation that is not on this page of the list.
  const one = useQuery({ queryKey: ["qa", "one", id], queryFn: () => api(`/qa/scorecards/${id}`), enabled: !!id && !!q.data && !listed, retry: false });
  const x = id ? listed ?? one.data : list[0], S = sum.data, n = S?.total_evaluations;
  const convs = [...new Set(list.map((s) => s.conversation_id).filter(Boolean))].slice(0, 40) as string[], who = new Map<string, string>();
  useQueries({ queries: convs.map((c) => ({ queryKey: ["conversation", c], queryFn: () => api(`/conversations/${c}`), staleTime: 60000, enabled: see })) }).forEach((c, i) => { const d = c.data as any; if (d) who.set(convs[i], patientName(d.contact)); });
  const patient = (s: any) => (s.conversation_id ? who.get(s.conversation_id) ?? `${t("Conversation")} ${s.conversation_id.slice(-6)}` : "–");
  const low = S?.by_dimension && n ? DIMS.map(([k, l]) => [l, S.by_dimension[k]] as [string, number]).sort((a, b) => a[1] - b[1])[0] : null;
  const save = async () => { setBusy(true); try { await download("/qa/export?days=365", "micei-quality.csv"); toast("CSV downloaded"); } catch (e) { failed(e); } finally { setBusy(false); } };
  return (
    <>
      <PageHead left={<p className="small">{t(every ? "The figures cover the last 90 days and leave out drafts. The list shows every evaluation." : "Approved evaluations of your own work. You cannot change them.")}</p>}>
        {every && <Select fit label="Status" value={st} opts={STATES} onChange={(e) => { setSt(e.target.value); setPage(0); pick(null); }} />}
        {can("qa.export", "qa.manage") && <Button icon={Download} busy={busy} disabled={!list.length} onClick={save}>Export CSV</Button>}
        {create && <Button kind="primary" icon={Plus} onClick={() => setForm(true)}>New evaluation</Button>}
      </PageHead>
      <Kpis small q={sum} items={[{ label: "Average score", value: n ? pct(S.avg_pct) : "–", sub: n ? t("{a} of {b} points", { a: dec(S.avg_score), b: 45 }) : undefined }, { label: "Evaluations", value: num(n) }, ...(every ? [{ label: "Staff evaluated", value: num(S?.by_agent.length) }] : []), { label: "Lowest area", value: low ? `${dec(low[1])} / 5` : "–", sub: low && t(low[0]) }]} />
      <div className="grid wide-side">
        <Panel title="Evaluations" flush q={q} empty={!!q.data && !list.length && (st ? { icon: Award, title: "Nothing matches", text: "Choose another status." } : { icon: Award, title: "No evaluations yet", text: create ? "Score a conversation to start." : every ? "Evaluations appear here." : "You will see your evaluations here once they are approved." })}>
          <Table caption="Evaluations" rows={list} rowKey={(s) => s.id} onRow={(s) => pick(s.id)} isOn={(s) => s.id === x?.id} cols={[{ h: "Staff", c: "main", s: (s) => staff.name(s.agent_id), v: (s) => <LinkButton onClick={() => pick(s.id)}>{staff.name(s.agent_id)}</LinkButton> }, { h: "Conversation", s: patient, v: patient }, { h: "Score", c: "n", s: (s) => s.overall_score, v: (s) => `${s.overall_score} / ${s.max_score}` }, { h: "Date", s: (s) => s.created_at, v: (s) => date(utc(s.created_at)) }, { h: "Status", c: "st", s: (s) => s.status, v: (s) => <Status value={s.status} /> }]} />
          {(q.data?.total ?? 0) > 100 && <Pager page={page} pages={Math.ceil(q.data.total / 100)} busy={q.isFetching} onPage={setPage} />}
        </Panel>
        {x ? <Detail key={x.id} x={x} patient={see} onGone={() => pick(null)} /> : <Panel title="Scores" q={id ? one : q} empty={{ icon: Award, title: "No evaluation selected", text: "Choose an evaluation to see each score." }} />}
      </div>
      {form && <Create onClose={() => setForm(false)} onDone={(i) => { setForm(false); setPage(0); setSt(""); pick(i); }} />}
    </>
  );
}
