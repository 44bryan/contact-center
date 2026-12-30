/** Starting a WhatsApp chat, archiving and blocking, as in the WhatsApp apps. A new chat can only begin with an approved template. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, ArchiveRestore, Ban, MessageSquarePlus, Pin, PinOff, RotateCcw } from "lucide-react";
import { useState } from "react";
import { Button, Dialog, failed, IconButton, Note, SearchBox, ask, toast, useDebounced } from "./ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";

export function NewChat({ onClose, onOpen }: { onClose: () => void; onOpen: (id: string) => void }) {
  const { t } = useApp(); const [raw, setRaw] = useState(""); const find = useDebounced(raw.trim());
  const q = useQuery<any>({ queryKey: ["contacts", "newchat", find], queryFn: () => api(`/contacts?limit=20&segment=opted_in${find ? `&q=${encodeURIComponent(find)}` : ""}`) });
  const start = useMutation({ mutationFn: (contact_id: string) => api("/conversations/start", { body: { contact_id } }), onSuccess: (r) => { onOpen(r.id); onClose(); }, onError: failed });
  const items: any[] = (q.data?.items ?? []).filter((c: any) => c.phone && !/^(web|pg):/.test(c.phone));
  return (
    <Dialog title="Start a WhatsApp chat" onClose={onClose}>
      <div className="stack g12">
        <Note>{t("WhatsApp lets a hospital start a chat only with an approved message template, and only with patients who agreed to receive WhatsApp messages. After you send the template, the patient's reply opens a 24-hour window for normal messages.")}</Note>
        <SearchBox label="Find a patient who agreed to WhatsApp messages" value={raw} onChange={setRaw} />
        {q.isSuccess && !items.length && <p className="small sec">{t("No patient matches. A patient must have a phone number and have agreed to WhatsApp messages (see their record).")}</p>}
        <ul className="divide" style={{ maxHeight: 280, overflow: "auto" }}>{items.map((c) => (
          <li key={c.id} className="row" style={{ padding: "8px 0" }}><span className="grow"><b className="b">{c.display_name || c.phone}</b> <span className="small mut mono">{c.phone}</span></span>
            <Button sm kind="primary" icon={MessageSquarePlus} busy={start.isPending && start.variables === c.id} disabled={start.isPending} onClick={() => start.mutate(c.id)}>{t("Start chat")}</Button></li>))}</ul>
      </div>
    </Dialog>
  );
}

export function ChatActions({ c, done, full }: { c: any; done: () => void; full?: boolean }) {
  const { t, can } = useApp(); const qc = useQueryClient();
  const after = () => { done(); qc.invalidateQueries({ queryKey: ["conversations"] }); };
  const arch = useMutation({ mutationFn: () => api(`/conversations/${c.id}/${c.archived ? "unarchive" : "archive"}`, { method: "POST" }), onSuccess: () => { toast(c.archived ? "Moved back to the inbox" : "Archived"); after(); }, onError: failed });
  const block = useMutation({ mutationFn: (reason: string) => api(`/contacts/${c.contact.id}/${c.blocked ? "unblock" : "block"}`, { method: "POST", body: c.blocked ? undefined : { reason } }), onSuccess: () => { toast(c.blocked ? "Unblocked" : "Blocked"); after(); }, onError: failed });
  const fresh = useMutation({ mutationFn: () => api(`/conversations/${c.id}/fresh`, { method: "POST", body: { forget_memory: false } }), onSuccess: () => { toast("Closed. The patient's next message starts a new conversation."); after(); }, onError: failed });
  const pin = useMutation({ mutationFn: () => api(`/conversations/${c.id}/${c.pinned ? "unpin" : "pin"}`, { method: "POST" }), onSuccess: () => { toast(c.pinned ? "Unpinned" : "Pinned to the top of your list"); after(); }, onError: failed });
  return (
    <>
      {full ? <Button icon={c.pinned ? PinOff : Pin} disabled={pin.isPending} onClick={() => pin.mutate()}>{t(c.pinned ? "Unpin" : "Pin")}</Button> : <IconButton icon={c.pinned ? PinOff : Pin} label={t(c.pinned ? "Unpin" : "Pin")} title={t(c.pinned ? "Unpin" : "Pin")} disabled={pin.isPending} onClick={() => pin.mutate()} />}
      {can("conversations.reply") && (full ? <Button icon={c.archived ? ArchiveRestore : Archive} disabled={arch.isPending} onClick={() => arch.mutate()}>{t(c.archived ? "Unarchive" : "Archive")}</Button> : <IconButton icon={c.archived ? ArchiveRestore : Archive} label={t(c.archived ? "Unarchive" : "Archive")} title={t(c.archived ? "Unarchive" : "Archive")} disabled={arch.isPending} onClick={() => arch.mutate()} />)}
      {can("conversations.reply") && (() => {
        const run = async () => { if (await ask({ title: "Start a new conversation?", text: "This conversation is closed and kept in the history. When the patient writes next, a new conversation starts: the assistant does not see the earlier messages and greets them again.", yes: "Start fresh" })) fresh.mutate(); };
        const label = t("Start fresh");
        return full ? <Button icon={RotateCcw} disabled={fresh.isPending} onClick={run}>{label}</Button> : <IconButton icon={RotateCcw} label={label} title={label} disabled={fresh.isPending} onClick={run} />;
      })()}
      {can("contacts.manage", "sla.supervise") && (() => {
        const run = async () => {
          if (c.blocked) { if (await ask({ title: "Unblock this contact?", text: "You will be able to write to them again.", yes: "Unblock" })) block.mutate(""); }
          else if (await ask({ title: "Block this contact?", text: "Nothing will be sent to them, they get no automatic reply, and what they write is kept quietly in the archive without alerts. You can unblock them at any time. This is written to the audit log.", yes: "Block", danger: true })) block.mutate("blocked by staff");
        };
        const label = t(c.blocked ? "Unblock" : "Block");
        return full ? <Button icon={Ban} disabled={block.isPending} onClick={run}>{label}</Button> : <IconButton icon={Ban} label={label} title={label} disabled={block.isPending} onClick={run} />;
      })()}
    </>
  );
}
