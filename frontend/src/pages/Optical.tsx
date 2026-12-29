/** Optical shop: glasses ordered, ready for collection, collected. The AI assistant tells patients the status; staff keep it up to date. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Glasses, MessageCircle, Plus } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ContactPicker } from "../components/records";
import { Button, Field, FormDrawer, Input, Note, PageHead, Panel, Status, Table, Tabs, failed, toast } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, utc } from "../lib/format";

const NEXT: Record<string, [string, string]> = { received: ["in_lab", "Sent to the lab"], in_lab: ["ready", "Mark as ready"], ready: ["collected", "Mark as collected"] };

export function Optical() {
  const { t, can } = useApp(); const qc = useQueryClient(); const go = useNavigate(); const man = can("appointments.manage");
  const [view, setView] = useState("open"); const [form, setForm] = useState(false);
  const q = useQuery<any>({ queryKey: ["optical", view], queryFn: () => api(`/optical/orders?limit=200${view === "all" ? "" : `&status=${view === "open" ? "" : view}`}`) });
  const all: any[] = q.data?.items ?? [], rows = view === "open" ? all.filter((o) => ["received", "in_lab", "ready"].includes(o.status)) : all;
  const done = () => qc.invalidateQueries({ queryKey: ["optical"] });
  const move = useMutation({ mutationFn: (x: { id: string; status: string }) => api(`/optical/orders/${x.id}/status`, { body: { status: x.status } }), onSuccess: (_, x) => toast(x.status === "ready" ? "Marked as ready. Now tell the patient." : "Order updated"), onError: failed, onSettled: done });
  const tell = useMutation({ mutationFn: (id: string) => api(`/optical/orders/${id}/notify`, { method: "POST" }), onSuccess: (r) => go(`/inbox?id=${r.conversation_id}`), onError: failed, onSettled: done });
  const add = useMutation({ mutationFn: (v: any) => api("/optical/orders", { body: { contact_id: v.contact, patient_name: v.name.trim(), description: v.what.trim(), expected_on: v.when || null } }), onSuccess: () => { toast("Order added"); setForm(false); }, onError: failed, onSettled: done });
  return (
    <>
      <PageHead left={<Tabs label="Optical orders" value={view} onChange={setView} items={[["open", "Open"], ["ready", "Ready"], ["collected", "Collected"], ["all", "All"]]} />}>{man && <Button kind="primary" icon={Plus} onClick={() => { add.reset(); setForm(true); }}>New order</Button>}</PageHead>
      <Note>{t("When a patient asks the AI assistant whether their glasses are ready, it answers from this list, using the phone number on the order. Mark glasses as ready here, then tell the patient with the approved WhatsApp message.")}</Note>
      <Panel title="Optical orders" flush q={q} empty={!!q.data && !rows.length && { icon: Glasses, title: "No orders here", text: "Add an order when a patient orders glasses, so the assistant can answer and you can tell them when it is ready." }}>
        <Table caption="Optical orders" rows={rows} rowKey={(o) => o.id} cols={[
          { h: "Glasses for", c: "main", s: (o) => o.patient_name, v: (o) => <div>{o.patient_name}<div className="cap mut" style={{ fontWeight: 400 }}>{o.description || o.ref}</div></div> },
          { h: "Phone on the order", s: (o) => o.contact_phone, v: (o) => <span className="num">{o.contact_phone}</span> },
          { h: "Reference", s: (o) => o.ref, v: (o) => <span className="mono">{o.ref}</span> },
          { h: "Expected", s: (o) => o.expected_on ?? "", v: (o) => (o.expected_on ? date(utc(`${o.expected_on}T12:00:00`)) : "–") },
          { h: "Status", c: "st", s: (o) => o.status, v: (o) => <Status value={o.status} /> },
          { h: "", c: "ac", v: (o) => man && <div className="acts">{NEXT[o.status] && <Button sm disabled={move.isPending} onClick={() => move.mutate({ id: o.id, status: NEXT[o.status][0] })}>{NEXT[o.status][1]}</Button>}{o.status === "ready" && can("conversations.reply") && <Button sm icon={MessageCircle} disabled={tell.isPending} onClick={() => tell.mutate(o.id)}>{o.notified_at ? "Tell the patient again" : "Tell the patient"}</Button>}</div> }]} />
      </Panel>
      {form && <FormDrawer title="New optical order" submit="Add order" busy={add.isPending} error={add.error} onClose={() => setForm(false)} onSubmit={(v) => add.mutate(v)}><div className="form">
        <Field label="Patient who will be contacted" wide hint="Search the patients. The glasses status is told to this phone number."><ContactPicker name="contact" required /></Field>
        <Field label="Glasses for" wide hint="The name of the person who will wear them, for example a child."><Input name="name" required minLength={2} maxLength={120} /></Field>
        <Field label="What was ordered" wide><Input name="what" maxLength={300} placeholder="Child glasses, blue frame" /></Field>
        <Field label="Expected on (optional)"><Input name="when" type="date" /></Field>
      </div></FormDrawer>}
    </>
  );
}
