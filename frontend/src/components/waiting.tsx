import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, Plus } from "lucide-react";
import { useState } from "react";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, local, num, pct, utc } from "../lib/format";
import { deptName, useDepartments } from "./records";
import { ask, Button, failed, Field, FormDrawer, Input, Panel, Select, Table, toast, Values } from "./ui";

/** Attendance over the last 30 days, shown above the appointment list. */
export function useAttendanceLine() {
  const { t } = useApp();
  const q = useQuery({ queryKey: ["appointments", "attendance-summary"], queryFn: () => api("/appointments/attendance-summary") });
  const d = q.data;
  if (!d || d.no_show_percent == null) return t("Times are in Cameroon local time.");
  return t("Last 30 days: {a} attended, {b} did not ({p}). Times are in Cameroon local time.", { a: num(d.attended), b: num(d.no_show), p: pct(d.no_show_percent) });
}

export function WaitingList() {
  const { t, can, lang } = useApp(); const qc = useQueryClient(); const man = can("appointments.manage");
  const [open, setOpen] = useState(false); const deps = useDepartments();
  const q = useQuery({ queryKey: ["waiting-list"], queryFn: () => api("/waiting-list"), refetchInterval: 30000 });
  const done = () => qc.invalidateQueries({ queryKey: ["waiting-list"] });
  const add = useMutation({ mutationFn: (v: Values) => api("/waiting-list", { body: { department_id: v.department, patient_name: v.name.trim(), phone: v.phone.replace(/\s/g, ""), note: v.note.trim() } }), onSuccess: () => { toast("Added to the waiting list"); setOpen(false); }, onSettled: done });
  const move = useMutation({ mutationFn: (x: { id: string; status: string }) => api(`/waiting-list/${x.id}/status`, { body: { status: x.status } }), onSuccess: () => toast("Waiting list updated"), onError: failed, onSettled: done });
  const rows: any[] = q.data?.items ?? [];
  const dep = (x: any) => deptName({ name_en: x.department, name_fr: x.department_fr }, lang);
  return (
    <>
      <Panel title="Waiting list" sub="Longest wait first. Patients are not messaged automatically: call them, then book under Available times." flush q={q}
        acts={man && <Button icon={Plus} onClick={() => { add.reset(); setOpen(true); }}>Add patient</Button>}
        empty={!!q.data && !rows.length && { icon: CalendarDays, title: "No one is on the waiting list", text: "Add patients who want an earlier appointment." }}>
        <Table<any> caption="Waiting list" rows={rows} rowKey={(x) => x.id} cols={[
          { h: "Patient", c: "main", s: (x) => x.patient_name, v: (x) => <div>{x.patient_name}<div className="cap mut num" style={{ fontWeight: 400 }}>{x.phone}</div></div> },
          { h: "Department", s: dep, v: dep }, { h: "Note", v: (x) => x.note || "–" },
          { h: "Waiting since", s: (x) => x.created_at, v: (x) => date(utc(x.created_at)) },
          { h: "Next free place", s: (x) => x.next_free ?? "", v: (x) => (x.next_free ? date(local(x.next_free)) : <span className="mut">{t("None")}</span>) },
          { h: "", c: "ac", v: (x) => man && <div className="acts"><Button sm disabled={move.isPending} onClick={() => move.mutate({ id: x.id, status: "booked" })}>Mark as booked</Button><Button sm kind="quiet" disabled={move.isPending} onClick={async () => { if (await ask({ title: "Remove from the waiting list?", text: "The patient will no longer be listed.", yes: "Remove", danger: true })) move.mutate({ id: x.id, status: "removed" }); }}>Remove</Button></div> },
        ]} />
      </Panel>
      {open && <FormDrawer title="Add to the waiting list" submit="Add" busy={add.isPending} error={add.error} onClose={() => setOpen(false)} onSubmit={(v) => add.mutate(v)}>
        <Field label="Patient full name"><Input name="name" required minLength={2} maxLength={80} autoComplete="off" autoFocus /></Field>
        <Field label="Phone" hint="Start with the country code."><Input name="phone" type="tel" required pattern="\+?[0-9 ]{8,20}" defaultValue="+237 " /></Field>
        <Field label="Department"><Select name="department" raw required opts={(deps.data?.items ?? []).filter((d: any) => d.is_active).map((d: any): [string, string] => [d.id, deptName(d, lang)])} /></Field>
        <Field label="Note"><Input name="note" maxLength={300} /></Field>
      </FormDrawer>}
    </>
  );
}
