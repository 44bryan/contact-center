import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { num } from "../lib/format";
import { Button, failed, Field, Form, Input, KV, LoadError, Note, Select, Skeleton, toast } from "./ui";

const WHY: Record<string, string> = { no_address: "No number or address", opted_out: "Refused messages", no_consent: "Not asked yet" };
const RESULT: [string, string][] = [["pending", "Waiting to be sent"], ["sending", "Being sent"], ["simulated", "Simulated"], ["sent", "Sent"], ["failed", "Failed"], ["skipped", "Skipped"]];
export const LANGUAGES: [string, string][] = [["", "Everyone who agreed"], ["en", "English speakers"], ["fr", "French speakers"]];

/** Who would receive an item, why others would not, and what happened. Numbers only, no names. */
export function Delivery({ base, id }: { base: string; id: string }) {
  const { t, can } = useApp(); const qc = useQueryClient(); const key = ["delivery", base, id];
  const q = useQuery({ queryKey: key, queryFn: () => api(`${base}/${id}/delivery`), refetchInterval: 15000 });
  const retry = useMutation({ mutationFn: () => api(`${base}/${id}/retry`, { method: "POST" }), onSuccess: () => toast("Queued to be tried again"), onError: failed, onSettled: () => qc.invalidateQueries({ queryKey: key }) });
  if (q.isLoading) return <Skeleton n={3} />;
  if (q.error || !q.data) return <LoadError q={q} />;
  const d = q.data, started = RESULT.filter(([k]) => d.results[k]);
  return (
    <div className="stack g8">
      {!d.live && <Note tone="warn">Sending is simulated. Nothing leaves this computer.</Note>}
      <KV rows={started.length ? started.map(([k, label]) => [label, num(d.results[k])]) : [["Would receive it now", num(d.eligible)], ...Object.entries(d.excluded as Record<string, number>).map(([k, v]): [string, string] => [WHY[k] ?? k, num(v)])]} />
      {!!d.results.failed && can("settings.manage") && d.status !== "cancelled" && <div><Button sm busy={retry.isPending} onClick={() => retry.mutate()}>{t("Try the failed ones again")}</Button></div>}
    </div>
  );
}

const CHOICE: [string, string][] = [["unknown", "Not asked yet"], ["opted_in", "Given"], ["opted_out", "Refused"]];

/** What the patient agreed to receive. A new email address needs a new agreement. */
export function Subscription({ id }: { id: string }) {
  const { t, can } = useApp(); const qc = useQueryClient(); const [open, setOpen] = useState(false); const key = ["subscription", id];
  const q = useQuery({ queryKey: key, queryFn: () => api(`/contacts/${id}/subscription`) });
  const save = useMutation({ mutationFn: (v: Record<string, string>) => api(`/contacts/${id}/subscription`, { method: "PUT", body: v }), onSuccess: () => { toast("Saved"); setOpen(false); }, onSettled: () => { qc.invalidateQueries({ queryKey: key }); qc.invalidateQueries({ queryKey: ["contact"] }); } });
  const s = q.data, label = (v: string) => t(CHOICE.find((c) => c[0] === v)?.[1] ?? v);
  if (!s) return q.error ? <LoadError q={q} /> : <Skeleton n={2} />;
  return (
    <section className="stack g8"><h3>{t("Messages the patient agreed to")}</h3>
      {!open ? <><KV rows={[["Email address", s.email || "–"], ["News by email", label(s.email_consent)], ["WhatsApp and SMS", label(s.consent_status)]]} />
        {can("conversations.reply", "appointments.manage") && <div><Button sm onClick={() => { save.reset(); setOpen(true); }}>Change</Button></div>}</>
        : <Form className="form" guard error={save.error} onSubmit={(v) => save.mutate({ email: v.email.trim(), ...(v.email.trim().toLowerCase() === (s.email ?? "") ? { email_consent: v.mail } : {}), consent_status: v.phone })}>
          <Field label="Email address" wide hint="After changing the address, record the patient's agreement again."><Input name="email" type="email" maxLength={200} defaultValue={s.email ?? ""} /></Field>
          <Field label="News by email"><Select name="mail" opts={CHOICE} defaultValue={s.email_consent} /></Field><Field label="WhatsApp and SMS"><Select name="phone" opts={CHOICE} defaultValue={s.consent_status} /></Field>
          <div className="row wrap w2"><Button type="submit" kind="primary" busy={save.isPending}>Save</Button><Button kind="quiet" onClick={() => setOpen(false)}>Cancel</Button></div></Form>}
    </section>
  );
}
