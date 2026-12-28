/** Guided WhatsApp setup. It shows what Meta asks for and what the server still lacks. Secrets are never typed, shown or stored here: they live in the server environment. */
import { Check, Copy, KeyRound, Minus, RefreshCw } from "lucide-react";
import { useState } from "react";
import { useApp } from "../lib/app";
import { Button, Panel, toast } from "./ui";

const copy = async (text: string, what: string) => { try { await navigator.clipboard.writeText(text); toast(`${what} copied`); } catch { toast("Could not copy. Select the text and copy it.", true); } };
const newToken = () => Array.from(crypto.getRandomValues(new Uint8Array(24)), (b) => b.toString(16).padStart(2, "0")).join("");

export function WhatsAppSetup({ item, testing, onTest, canTest }: { item?: any; testing: boolean; onTest: () => void; canTest: boolean }) {
  const { t } = useApp(); const [token, setToken] = useState("");
  const hook = `${window.location.origin}/api/v1/webhooks/whatsapp`;
  const needs: any[] = item?.needs ?? [];
  const Row = ({ label, value, what }: { label: string; value: string; what: string }) => (
    <div className="stack g4"><span className="cap mut">{t(label)}</span><div className="row"><code className="mono grow" style={{ overflowWrap: "anywhere" }}>{value}</code><Button sm icon={Copy} onClick={() => copy(value, what)}>{t("Copy")}</Button></div></div>
  );
  return (
    <Panel title="Connect WhatsApp" sub="Step by step. Passwords and tokens are kept on the server, never in this screen.">
      <ol className="stack g16" style={{ margin: 0, paddingLeft: 18 }}>
        <li className="stack g8"><b>{t("In Meta for Developers")}</b><p className="small sec">{t("Create an app with the WhatsApp product. Use the free TEST phone number first, and add only authorised test recipients.")}</p></li>
        <li className="stack g8"><b>{t("Tell Meta where to send messages")}</b><p className="small sec">{t("In WhatsApp, Configuration, paste this callback address. It must be a public https address, so use your hosted address, not localhost.")}</p>
          <Row label="Callback address" value={hook} what="Address" />
          <div className="stack g4"><span className="cap mut">{t("Verify token")}</span>
            {token ? <div className="row"><code className="mono grow" style={{ overflowWrap: "anywhere" }}>{token}</code><Button sm icon={Copy} onClick={() => copy(token, "Token")}>{t("Copy")}</Button></div> : <p className="small sec">{t("Make a random token, paste it in Meta, and give the same value to your IT administrator.")}</p>}
            <div><Button sm icon={KeyRound} onClick={() => setToken(newToken())}>{t(token ? "Make another" : "Make a token")}</Button></div>
            {token && <p className="small sec">{t("This token is shown once and is not saved by this system. Set it on the server as WHATSAPP_VERIFY_TOKEN.")}</p>}</div></li>
        <li className="stack g8"><b>{t("Give the server its settings")}</b><p className="small sec">{t("An IT administrator sets these in the server environment and restarts it. Copy the values from Meta; do not send them by email or chat.")}</p>
          <ul className="stack g4 small">{needs.map((n) => <li key={n.name} className="row">{n.set ? <Check size={14} aria-hidden="true" /> : <Minus size={14} aria-hidden="true" />}<span className="mono">{n.name}</span><span className="mut">{t(n.set ? "Set" : "Not set")}</span></li>)}{!needs.length && <li className="mut">{t("Loading…")}</li>}</ul></li>
        <li className="stack g8"><b>{t("Check the connection")}</b><p className="small sec">{t("The test signs in to Meta and reads the phone number. It sends no message to any patient.")}</p>
          {canTest && <div><Button icon={RefreshCw} busy={testing} onClick={onTest}>{t("Test the connection")}</Button></div>}</li>
        <li className="stack g8"><b>{t("Going live")}</b><p className="small sec">{t("Real messages to patients stay off until the hospital approves and IT switches on WHATSAPP_LIVE_ENABLED. Until then, sends are simulated and nothing reaches a phone.")}</p></li>
      </ol>
    </Panel>
  );
}
