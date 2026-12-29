/** Staff-only extras on a patient record: VIP care and what the assistant remembers. Never shown to the patient. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Brain, Star } from "lucide-react";
import { Badge, Button, Panel, failed, toast } from "./ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";

export function VipMemory({ id }: { id: string }) {
  const { t, can } = useApp(); const qc = useQueryClient(); const man = can("contacts.manage");
  const vip = useQuery<any>({ queryKey: ["vip"], queryFn: () => api("/vip"), staleTime: 30000 });
  const mem = useQuery<any>({ queryKey: ["memory", id], queryFn: () => api(`/contacts/${id}/memory`) });
  const mine = (vip.data?.items ?? []).find((v: any) => v.contact_id === id);
  const toggle = useMutation({ mutationFn: () => (mine ? api(`/contacts/${id}/vip`, { method: "DELETE" }) : api(`/contacts/${id}/vip`, { method: "PUT", body: { note: "" } })),
    onSuccess: () => toast(mine ? "VIP removed" : "Marked as VIP"), onError: failed, onSettled: () => qc.invalidateQueries({ queryKey: ["vip"] }) });
  const erase = useMutation({ mutationFn: () => api(`/contacts/${id}/memory`, { method: "DELETE" }), onSuccess: () => toast("Memory erased"), onError: failed, onSettled: () => qc.invalidateQueries({ queryKey: ["memory", id] }) });
  const f = mem.data?.facts ?? {}; const empty = !Object.keys(f).length;
  return (
    <Panel title="Personal attention" sub="Staff only. Never shown to the patient.">
      <div className="stack g12">
        <div className="row wrap"><Star size={16} aria-hidden="true" /><span className="b">{t("VIP patient")}</span>{mine ? <Badge tone="ok">{t("Yes")}</Badge> : <Badge>{t("No")}</Badge>}
          {man && <Button sm busy={toggle.isPending} onClick={() => toggle.mutate()}>{t(mine ? "Remove VIP" : "Mark as VIP")}</Button>}</div>
        <p className="small sec">{t("A VIP's messages are marked high priority and the care coordinator is told when they write.")}</p>
        <div className="row wrap"><Brain size={16} aria-hidden="true" /><span className="b">{t("What the assistant remembers")}</span></div>
        {empty ? <p className="small sec">{t("Nothing remembered yet.")}</p> : <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>
          {f.name && <li>{t("Name used")}: {f.name}</li>}{f.language && <li>{t("Language")}: {f.language.toUpperCase()}</li>}
          {!!f.relatives?.length && <li>{t("Asked about")}: {f.relatives.map((r: any) => r.name).join(", ")}</li>}
          {!!f.topics?.length && <li>{t("Recent topics")}: {f.topics.map((x: any) => x.intent.replace(/_/g, " ")).join(", ")}</li>}</ul>}
        {man && !empty && <Button sm kind="quiet" busy={erase.isPending} onClick={() => erase.mutate()}>{t("Erase memory")}</Button>}
      </div>
    </Panel>
  );
}
