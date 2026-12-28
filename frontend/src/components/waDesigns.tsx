/** Thirty starter designs for WhatsApp messages: six kinds of message in five colour schemes. They are drafts to copy into WhatsApp Manager, where Meta must approve them. Nothing here is sent. */
import { Copy } from "lucide-react";
import { useState } from "react";
import { useApp } from "../lib/app";
import { Select, toast } from "./ui";

const COLOURS: [string, string, string][] = [["ocean", "Ocean blue", "#0B5F80"], ["sunset", "Sunset orange", "#B4440E"], ["forest", "Forest green", "#1B6B4A"], ["violet", "Violet", "#5B3FC4"], ["berry", "Berry rose", "#A3224F"]];
const KINDS: { key: string; name: string; head: string; body: string; foot: string; buttons: string[] }[] = [
  { key: "reminder", name: "Appointment reminder", head: "Your appointment", body: "Hello {{1}}, this is a reminder of your appointment on {{2}} at {{3}} at Magrabi ICO Cameroon Eye Institute. Please arrive 15 minutes early and bring your identity card.", foot: "Reply STOP to stop messages", buttons: ["Confirm", "Reschedule"] },
  { key: "results", name: "Results ready", head: "Your results are ready", body: "Hello {{1}}, your results are ready. Please call us or visit the reception to collect them.", foot: "Magrabi ICO Cameroon Eye Institute", buttons: ["Call us"] },
  { key: "campaign", name: "Free screening day", head: "Free eye screening", body: "Hello {{1}}, join our free eye screening on {{2}}. Places are limited. Tap below to reserve yours.", foot: "Reply STOP to stop messages", buttons: ["Reserve my place"] },
  { key: "followup", name: "Follow-up after a visit", head: "How are your eyes?", body: "Hello {{1}}, thank you for visiting us. How are you feeling after your visit? If you have any concern, reply here and our team will help.", foot: "Magrabi ICO Cameroon Eye Institute", buttons: ["I am fine", "I need help"] },
  { key: "feedback", name: "Share your feedback", head: "Tell us how we did", body: "Hello {{1}}, thank you for choosing us. Please rate your visit from 1 to 5. It takes ten seconds and helps us improve.", foot: "Reply STOP to stop messages", buttons: ["Rate our service"] },
  { key: "announce", name: "Opening hours update", head: "A change to our hours", body: "Hello {{1}}, from {{2}} our clinic hours change. Please check the new hours before your next visit.", foot: "Magrabi ICO Cameroon Eye Institute", buttons: ["See the new hours"] },
];

export function WhatsAppDesigns() {
  const { t } = useApp(); const [kind, setKind] = useState(""); const [colour, setColour] = useState("");
  const list = KINDS.flatMap((k) => COLOURS.map(([ck, cn, hex]) => ({ ...k, id: `${k.key}-${ck}`, colour: cn, hex }))).filter((x) => (!kind || x.key === kind) && (!colour || x.id.endsWith(`-${colour}`)));
  const copy = async (x: (typeof list)[number]) => {
    const text = [x.head, "", x.body, "", x.foot, "", ...x.buttons.map((b) => `[${b}]`)].join("\n");
    try { await navigator.clipboard.writeText(text); toast("Copied. Create it in WhatsApp Manager; Meta must approve it before it can be sent."); } catch { toast("Could not copy. Select the text and copy it.", true); }
  };
  return (
    <section className="stack g16">
      <div className="row wrap">
        <Select fit label="Kind of message" value={kind} opts={[["", "All kinds"], ...KINDS.map((k): [string, string] => [k.key, k.name])]} onChange={(e) => setKind(e.target.value)} />
        <Select fit label="Colours" value={colour} opts={[["", "All colours"], ...COLOURS.map(([k, n]): [string, string] => [k, n])]} onChange={(e) => setColour(e.target.value)} />
        <span className="small sec">{t("{n} designs", { n: list.length })}</span>
      </div>
      <p className="small sec">{t("These are starting points to copy. WhatsApp only delivers templates that Meta has approved, so create the copy in WhatsApp Manager, wait for approval, then update the templates here.")}</p>
      <ul className="tplgrid wa">{list.map((x) => (
        <li key={x.id}><article className="wacard">
          <div className="wabubble"><span className="wabanner" style={{ background: x.hex }}><b>{x.head}</b></span><p>{x.body}</p><small>{x.foot}</small></div>
          {x.buttons.map((b) => <span key={b} className="wabtn" style={{ color: x.hex }}>{b}</span>)}
          <div className="row wa-foot"><span className="small"><b>{x.name}</b><br /><span className="mut">{x.colour}</span></span><button type="button" className="btn sm" onClick={() => copy(x)}><Copy size={14} aria-hidden="true" />{t("Copy")}</button></div>
        </article></li>))}</ul>
    </section>
  );
}
