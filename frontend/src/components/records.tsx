/** Links to records and searchable pickers, so that nobody has to type an internal ID. */
import { useQuery } from "@tanstack/react-query";
import { Timer } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, span, utc, when, words } from "../lib/format";
import { Badge, channelLabel, Choice, Picker, useDebounced } from "./ui";

export const patientName = (c?: { display_name?: string; phone?: string } | null) => c?.display_name || c?.phone || "–";

export function useOpenConversation() {
  const go = useNavigate();
  return (id: string) => go(`/inbox?id=${id}`);
}

type Aria = { id?: string; "aria-describedby"?: string; "aria-invalid"?: boolean };
type P = Aria & { name: string; required?: boolean; onPick?: (c: Choice | null) => void };
export function ContactPicker(p: P) {
  const [text, setText] = useState(""); const q = useDebounced(text.trim());
  const list = useQuery({ queryKey: ["pick-contacts", q], queryFn: ({ signal }) => api(`/contacts?limit=20${q ? `&q=${encodeURIComponent(q)}` : ""}`, { signal }) });
  const options: Choice[] = (list.data?.items ?? []).map((c: any) => ({ id: c.id, label: patientName(c), sub: c.phone }));
  return <Picker {...p} placeholder="Name or phone" options={options} onSearch={setText} loading={list.isFetching} />;
}
export function ConversationPicker(p: P) {
  const { t } = useApp();
  const [text, setText] = useState(""); const q = useDebounced(text.trim());
  const list = useQuery({ queryKey: ["pick-conversations", q], queryFn: ({ signal }) => api(`/conversations?limit=20${q ? `&q=${encodeURIComponent(q)}` : ""}`, { signal }) });
  const options: Choice[] = (list.data?.items ?? []).map((c: any) => ({ id: c.id, label: patientName(c.contact), sub: [t(channelLabel(c.channel)), date(utc(c.updated_at)), c.last_intent && t(words(c.last_intent))].filter(Boolean).join(", ") }));
  return <Picker {...p} placeholder="Name or phone" options={options} onSearch={setText} loading={list.isFetching} />;
}

/** Staff names. Only people who manage users can read the staff list. Other roles see their own name and "Staff member". */
/** Names of staff. The server gives names only, to every role that works with these records. */
export function useStaff() {
  const { user, can, t } = useApp(); const all = can("conversations.view", "tickets.view", "qa.view", "qa.view_own", "users.manage");
  const q = useQuery({ queryKey: ["staff"], queryFn: () => api("/staff"), enabled: all, staleTime: 60000 });
  const users: any[] = q.data?.items ?? [];
  const name = (id?: string | null) => (!id ? "–" : id === user?.id ? user.full_name : users.find((u) => u.id === id)?.full_name ?? `${t("Staff member")} ${id.slice(-4)}`);
  return { all, users, name, q };
}
/** Time left before a reply or a resolution is due. Shows nothing once both targets are finished. */
export function SlaChip({ sla }: { sla?: any }) {
  const { t } = useApp(); const [, tick] = useState(0);
  useEffect(() => { const i = window.setInterval(() => tick((n) => n + 1), 30000); return () => window.clearInterval(i); }, []);
  const reply = sla?.first_response && !sla.first_response.done, c = reply ? sla.first_response : sla?.resolution && !sla.resolution.done ? sla.resolution : null;
  if (!c) return null;
  const left = Math.ceil((utc(c.due_at)!.getTime() - Date.now()) / 60000), late = left <= 0, x = span(Math.abs(left) || 1);
  return <span title={t("Due {d}", { d: when(utc(c.due_at)) })}><Badge tone={late ? "bad" : c.state === "warning" ? "warn" : ""} icon={Timer}><>{t(late ? (reply ? "Reply late by {x}" : "Resolution late by {x}") : reply ? "Reply due in {x}" : "Resolve in {x}", { x })}</></Badge></span>;
}
export const useDepartments = (on = true) => useQuery({ queryKey: ["departments"], queryFn: () => api("/departments"), staleTime: 300000, enabled: on });
export const deptName = (d: any, lang: string) => (lang === "fr" && d.name_fr ? d.name_fr : d.name_en);
