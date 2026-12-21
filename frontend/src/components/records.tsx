/** Links to records and searchable pickers, so that nobody has to type an internal ID. */
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { date, utc, words } from "../lib/format";
import { channelLabel, Choice, Picker, useDebounced } from "./ui";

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
export function useStaff() {
  const { user, can, t } = useApp(); const all = can("users.manage");
  const q = useQuery({ queryKey: ["users"], queryFn: () => api("/users?limit=200"), enabled: all, staleTime: 60000 });
  const users: any[] = q.data?.items ?? [];
  const name = (id?: string | null) => (!id ? "–" : id === user?.id ? user.full_name : users.find((u) => u.id === id)?.full_name ?? `${t("Staff member")} ${id.slice(-4)}`);
  return { all, users, name, q };
}
export const useDepartments = (on = true) => useQuery({ queryKey: ["departments"], queryFn: () => api("/departments"), staleTime: 300000, enabled: on });
export const deptName = (d: any, lang: string) => (lang === "fr" && d.name_fr ? d.name_fr : d.name_en);
