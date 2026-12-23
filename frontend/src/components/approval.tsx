/** Two-person approval for bulk messages: who prepared, reviewed, approved and scheduled it, what happened, and the steps this person may take. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, X } from "lucide-react";
import { useState } from "react";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { when, utc } from "../lib/format";
import { Button, failed, KV, Note, Textarea, toast } from "./ui";

const LABEL: Record<string, string> = { submit: "Submitted", review: "Reviewed", approve: "Approved", reject: "Returned", schedule: "Scheduled", invalidate: "Approval cancelled", publish: "Published", cancel: "Cancelled" };

export function ApprovalPanel({ base, id, status, refresh }: { base: string; id: string; status: string; refresh: () => void }) {
  const { t } = useApp(); const qc = useQueryClient(); const [why, setWhy] = useState("");
  const q = useQuery({ queryKey: ["approval", base, id, status], queryFn: () => api(`${base}/${id}/approval`) });
  const act = useMutation({ mutationFn: (x: { to: string; comment?: string }) => api(`${base}/${id}/${x.to}`, { method: "POST", body: { comment: x.comment ?? "" } }),
    onSuccess: (_, x) => { toast(x.to === "reject" ? "Returned to the writer" : x.to === "review" ? "Marked as reviewed" : "Approved"); setWhy(""); qc.invalidateQueries({ queryKey: ["approval"] }); refresh(); }, onError: failed });
  const v = q.data; if (!v) return null;
  const p = v.people as Record<string, string | null>, rows: [string, string][] = ([["Prepared by", p.created], ["Submitted by", p.submitted], ["Reviewed by", p.reviewed], ["Approved by", p.approved], ["Scheduled by", p.scheduled]] as [string, string | null][]).filter((r): r is [string, string] => !!r[1]);
  const m = v.may as Record<string, boolean>;
  return (
    <div className="stack g8">
      {status === "draft" && v.rejection_comment && <Note tone="warn">{t("Returned with this comment:")} {v.rejection_comment}</Note>}
      {!!rows.length && <KV rows={rows.map(([k, n]) => [k, n])} />}
      {m.own_item && ["pending_approval", "reviewed"].includes(status) && <Note>{t("You prepared this, so someone else must review and approve it.")}</Note>}
      {(m.review || m.approve || m.reject) && <div className="stack g8">
        {m.reject && <Textarea aria-label={t("Comment")} placeholder={t("Comment (required to send it back)")} value={why} onChange={(e) => setWhy(e.target.value)} rows={2} />}
        <div className="row wrap">
          {m.review && <Button kind="primary" icon={Check} busy={act.isPending} onClick={() => act.mutate({ to: "review", comment: why })}>{t("Mark as reviewed")}</Button>}
          {m.approve && <Button kind="primary" icon={Check} busy={act.isPending} onClick={() => act.mutate({ to: "approve", comment: why })}>{t("Approve")}</Button>}
          {m.reject && <Button icon={X} disabled={why.trim().length < 3 || act.isPending} onClick={() => act.mutate({ to: "reject", comment: why })}>{t("Send back")}</Button>}
        </div></div>}
      {!!v.history.length && <details><summary>{t("Approval history")}</summary><ul className="stack g4">{(v.history as any[]).map((h, i) => <li key={i}><b>{t(LABEL[h.action] ?? h.action)}</b> · {h.actor} · {when(utc(h.at))}{h.comment ? ` — ${h.comment}` : ""}</li>)}</ul></details>}
    </div>
  );
}
