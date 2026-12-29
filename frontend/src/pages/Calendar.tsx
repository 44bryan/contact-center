/** The yearly message calendar and feedback requests. Nothing is sent from here: an entry becomes a draft campaign that still needs approval. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, Plus, Star } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Badge, Button, Field, FormDrawer, Input, Note, PageHead, Panel, Select, Table, Tabs, Textarea, failed, toast } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";

const KIND: Record<string, string> = { holiday: "Greeting", tip: "Eye-health tip", awareness: "Awareness day", custom: "Custom" };

function Entries() {
  const { t, can, lang } = useApp(); const qc = useQueryClient(); const go = useNavigate(); const man = can("campaigns.manage");
  const [year, setYear] = useState(new Date().getFullYear()); const [form, setForm] = useState<any>(null);
  const q = useQuery<any>({ queryKey: ["calendar", year], queryFn: () => api(`/calendar?year=${year}`) }); const rows: any[] = q.data?.items ?? [];
  const inv = () => qc.invalidateQueries({ queryKey: ["calendar"] });
  const seed = useMutation({ mutationFn: () => api(`/calendar/seed?year=${year}`, { method: "POST" }), onSuccess: (r) => toast(r.added ? "Calendar filled in" : "Already up to date"), onError: failed, onSettled: inv });
  const make = useMutation({ mutationFn: (id: string) => api(`/calendar/${id}/campaign`, { body: { channel: "whatsapp" } }), onSuccess: () => { toast("Draft campaign created. It still needs approval before anything is sent."); go("/campaigns"); }, onError: failed, onSettled: inv });
  const skip = useMutation({ mutationFn: (x: { id: string; status: string }) => api(`/calendar/${x.id}/status`, { body: { status: x.status } }), onError: failed, onSettled: inv });
  const save = useMutation({ mutationFn: (v: any) => { const body = { occasion_date: v.date, kind: v.kind, title_en: v.te.trim(), title_fr: v.tf.trim(), text_en: v.xe.trim(), text_fr: v.xf.trim() }; return form?.id ? api(`/calendar/${form.id}`, { method: "PUT", body }) : api("/calendar", { body }); },
    onSuccess: () => { toast("Saved"); setForm(null); }, onError: failed, onSettled: inv });
  const f = form ?? {}; const fr = lang === "fr";
  return (
    <>
      <Note>{t("Greetings, eye-health tips and awareness days for the year. Edit the wording, then create a draft campaign. The campaign goes through the usual approval, and only patients who agreed to messages receive it. Nothing is sent from this page.")}</Note>
      <Panel title="Message calendar" flush q={q} acts={<div className="row"><Select fit label="Year" value={String(year)} opts={[0, 1, 2].map((i): [string, string] => [String(new Date().getFullYear() + i), String(new Date().getFullYear() + i)])} onChange={(e) => setYear(Number(e.target.value))} />
        {man && <><Button sm busy={seed.isPending} onClick={() => seed.mutate()}>Fill in the year</Button><Button sm kind="primary" icon={Plus} onClick={() => { save.reset(); setForm({}); }}>Add</Button></>}</div>}
        empty={!!q.data && !rows.length && { icon: CalendarDays, title: "Nothing planned for this year", text: "Press Fill in the year to add the usual greetings, tips and awareness days." }}>
        <Table caption="Message calendar" rows={rows} rowKey={(o) => o.id} cols={[
          { h: "Date", s: (o) => o.date, v: (o) => new Date(o.date + "T00:00:00").toLocaleDateString(fr ? "fr-FR" : "en-GB", { day: "numeric", month: "short" }) },
          { h: "Message", c: "main", s: (o) => o.title_en, v: (o) => <div>{fr && o.title_fr ? o.title_fr : o.title_en}<div className="cap mut" style={{ fontWeight: 400 }}>{t(KIND[o.kind])}</div></div> },
          { h: "Wording", s: (o) => o.text_en, v: (o) => <span className="small">{fr && o.text_fr ? o.text_fr : o.text_en}</span> },
          { h: "Status", c: "st", s: (o) => o.status, v: (o) => <Badge tone={o.status === "campaign" ? "ok" : undefined}>{t(o.status === "campaign" ? "Campaign made" : o.status === "skipped" ? "Skipped" : "Planned")}</Badge> },
          { h: "", c: "ac", v: (o) => man && o.status !== "campaign" && <div className="acts"><Button sm onClick={() => { save.reset(); setForm(o); }}>{t("Edit")}</Button><Button sm kind="primary" busy={make.isPending} onClick={() => make.mutate(o.id)}>{t("Make campaign")}</Button><Button sm kind="quiet" onClick={() => skip.mutate({ id: o.id, status: o.status === "skipped" ? "planned" : "skipped" })}>{t(o.status === "skipped" ? "Restore" : "Skip")}</Button></div> }]} />
      </Panel>
      {form && <FormDrawer title={form.id ? "Edit entry" : "New entry"} busy={save.isPending} error={save.error} onClose={() => setForm(null)} onSubmit={(v) => save.mutate(v)}><div className="form">
        <Field label="Date"><Input name="date" type="date" required defaultValue={f.date ?? `${year}-01-01`} /></Field>
        <Field label="Type"><Select name="kind" defaultValue={f.kind ?? "custom"} opts={Object.entries(KIND).map(([k, v]): [string, string] => [k, t(v)])} /></Field>
        <Field label="Title (English)" wide><Input name="te" required minLength={2} defaultValue={f.title_en ?? ""} /></Field>
        <Field label="Title (French)" wide><Input name="tf" defaultValue={f.title_fr ?? ""} /></Field>
        <Field label="Message (English)" wide><Textarea name="xe" required minLength={5} maxLength={900} defaultValue={f.text_en ?? ""} /></Field>
        <Field label="Message (French)" wide><Textarea name="xf" maxLength={900} defaultValue={f.text_fr ?? ""} /></Field>
      </div></FormDrawer>}
    </>
  );
}

function Feedback() {
  const { t, can } = useApp(); const qc = useQueryClient(); const go = useNavigate(); const [open, setOpen] = useState(false);
  const q = useQuery<any>({ queryKey: ["fbcamp"], queryFn: () => api("/feedback/campaigns") }); const rows: any[] = q.data?.items ?? [];
  const save = useMutation({ mutationFn: (v: any) => api("/feedback/campaigns", { body: { name: v.name.trim(), channel: v.channel } }), onSuccess: () => { toast("Draft created. Add the audience and send it for approval in Campaigns."); setOpen(false); go("/campaigns"); }, onError: failed, onSettled: () => qc.invalidateQueries({ queryKey: ["fbcamp"] }) });
  return (
    <>
      <Note>{t("Ask patients how their visit was for a chosen period. Create the request, choose the audience and send it for approval in Campaigns. A patient's reply of 1 to 5 is counted in the Feedback page automatically.")}</Note>
      <Panel title="Feedback requests" flush q={q} acts={can("campaigns.manage") && <Button sm kind="primary" icon={Plus} onClick={() => { save.reset(); setOpen(true); }}>New request</Button>}
        empty={!!q.data && !rows.length && { icon: Star, title: "No feedback requests yet", text: "Create one to ask patients to rate their visit." }}>
        <Table caption="Feedback requests" rows={rows} rowKey={(c) => c.id} cols={[
          { h: "Name", c: "main", s: (c) => c.name, v: (c) => c.name }, { h: "Status", c: "st", s: (c) => c.status, v: (c) => <Badge>{t(c.status)}</Badge> },
          { h: "Asked", s: (c) => c.asked, v: (c) => c.asked }, { h: "Answered", s: (c) => c.answered, v: (c) => c.answered },
          { h: "Average", s: (c) => c.average ?? 0, v: (c) => (c.average ? `${c.average} / 5` : "–") }]} />
      </Panel>
      {open && <FormDrawer title="New feedback request" busy={save.isPending} error={save.error} onClose={() => setOpen(false)} onSubmit={(v) => save.mutate(v)}><div className="form">
        <Field label="Name" wide hint="For example: December visits"><Input name="name" required minLength={2} /></Field>
        <Field label="Channel"><Select name="channel" defaultValue="whatsapp" opts={[["whatsapp", "WhatsApp"], ["email", "Email"]]} /></Field>
      </div></FormDrawer>}
    </>
  );
}

export function MessageCalendar() {
  const [tab, setTab] = useState("calendar");
  return (<><PageHead left={<Tabs label="Message calendar" value={tab} onChange={setTab} items={[["calendar", "Calendar"], ["feedback", "Feedback requests"]]} />} />{tab === "calendar" ? <Entries /> : <Feedback />}</>);
}
