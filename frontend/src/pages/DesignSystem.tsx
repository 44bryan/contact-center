/** Design system reference: the real components in the active appearance, plus the contrast ratios the browser actually computes.
 *  For administrators and designers (needs settings.manage). It shows no patient data and calls no API. */
import { Check, Download, Plus, Search } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Badge, Button, CheckBox, Field, Input, Note, Panel, Select, Tabs, toast } from "../components/ui";
import { useApp } from "../lib/app";
import { THEMES } from "../theme";

const TOKENS = ["--ground", "--surface", "--sunken", "--ink", "--ink-2", "--ink-3", "--primary", "--primary-hover", "--primary-soft", "--primary-ink", "--brand", "--control", "--line", "--staff", "--staff-soft", "--ai-soft", "--wait", "--wait-soft", "--urgent", "--urgent-soft", "--focus"];
const PAIRS: [string, string, string, number][] = [
  ["Text on page", "--ink", "--ground", 4.5], ["Text on surface", "--ink", "--surface", 4.5], ["Secondary text on surface", "--ink-2", "--surface", 4.5],
  ["Muted text on page", "--ink-3", "--ground", 4.5], ["Button label on primary", "--on-primary", "--primary", 4.5], ["Link / active tab on surface", "--primary-ink", "--surface", 4.5],
  ["Input border on surface", "--control", "--surface", 3], ["Focus ring on surface", "--focus", "--surface", 3], ["Primary mark on surface", "--primary", "--surface", 3],
  ["Staff label", "--staff-ink", "--staff-soft", 4.5], ["AI label", "--ai-ink", "--ai-soft", 4.5], ["Waiting label", "--wait-ink", "--wait-soft", 4.5], ["Urgent label", "--urgent-ink", "--urgent-soft", 4.5],
];

function rgbOf(v: string): [number, number, number] {
  const probe = document.createElement("i"); probe.style.color = `var(${v})`; document.body.appendChild(probe);
  const c = getComputedStyle(probe).color; probe.remove();
  const m = c.match(/color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)/);
  if (m) return [+m[1] * 255, +m[2] * 255, +m[3] * 255];
  const n = c.match(/[\d.]+/g)!.map(Number); return [n[0], n[1], n[2]];
}
const lum = ([r, g, b]: number[]) => { const f = (x: number) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
const ratio = (a: string, b: string) => { const x = lum(rgbOf(a)), y = lum(rgbOf(b)); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
const hex = ([r, g, b]: number[]) => "#" + [r, g, b].map((x) => Math.round(x).toString(16).padStart(2, "0")).join("").toUpperCase();

export function DesignSystem() {
  const { t, theme, setTheme, mode, setMode, dark } = useApp();
  const [tab, setTab] = useState("one"); const [seg, setSeg] = useState(false); const [open, setOpen] = useState(false);
  const dlg = useRef<HTMLDialogElement>(null); const [rows, setRows] = useState<{ k: string; a: string; b: string; r: number; min: number }[]>([]); const [sw, setSw] = useState<Record<string, string>>({});
  useEffect(() => { // after the theme change has been painted
    const id = requestAnimationFrame(() => {
      setRows(PAIRS.map(([k, a, b, min]) => ({ k, a, b, r: ratio(a, b), min })));
      setSw(Object.fromEntries(TOKENS.map((v) => [v, hex(rgbOf(v))])));
    });
    return () => cancelAnimationFrame(id);
  }, [theme, dark]);
  useEffect(() => { if (open) dlg.current?.showModal(); else dlg.current?.close(); }, [open]);
  const failing = rows.filter((x) => x.r < x.min).length;
  return (
    <div className="ds" data-ds style={{ display: "contents" }}>
      <div className="pagehead"><div className="grow"><p className="small">{t("The real components in the active appearance. Switch theme and mode to check every one of the six appearances.")}</p></div></div>

      <Panel title="Appearance" sub="Three themes, each in light and dark.">
        <div className="row wrap g16">
          <div className="tabs" role="group" aria-label={t("Theme")}>{THEMES.map((x) => <button key={x.id} type="button" className="tab" aria-pressed={theme === x.id} onClick={() => setTheme(x.id)}>{t(x.name)}</button>)}</div>
          <div className="tabs" role="group" aria-label={t("Mode")}>{(["light", "dark", "system"] as const).map((m) => <button key={m} type="button" className="tab" aria-pressed={mode === m} onClick={() => setMode(m)}>{t(m[0].toUpperCase() + m.slice(1))}</button>)}</div>
          <Badge tone={failing ? "bad" : "ok"}>{failing ? t("{n} pairs below the minimum", { n: failing }) : t("All {n} pairs pass", { n: rows.length })}</Badge>
        </div>
      </Panel>

      <div className="grid c2 eq">
        <Panel title="Colour" sub="Seed colours of the active appearance, as the browser computes them.">
          <div className="dsw">{TOKENS.map((v) => <div key={v}><i style={{ background: `var(${v})` }} /><b className="cap">{v.slice(2)}</b><span className="cap mut mono">{sw[v]}</span></div>)}</div>
        </Panel>
        <Panel title="Contrast" sub="WCAG 2.2 AA: 4.5:1 for text, 3:1 for borders, focus and graphics.">
          <div className="tw"><table><thead><tr><th>{t("Pair")}</th><th style={{ textAlign: "right" }}>{t("Ratio")}</th><th>{t("Needs")}</th><th>{t("Result")}</th></tr></thead>
            <tbody>{rows.map((x) => <tr key={x.k} data-pair={x.k}><td>{t(x.k)}</td><td className="num" style={{ textAlign: "right" }}>{x.r.toFixed(2)}</td><td className="num">{x.min}:1</td><td>{x.r >= x.min ? <Badge tone="ok">{t("Pass")}</Badge> : <Badge tone="bad">{t("Fail")}</Badge>}</td></tr>)}</tbody></table></div>
        </Panel>
      </div>

      <Panel title="Typography" sub="Inter. Tabular figures wherever numbers line up.">
        <div className="stack g8">
          <div className="row top"><span className="cap mut dslab">Page title 22/28</span><h1>Overview</h1></div>
          <div className="row top"><span className="cap mut dslab">Section 16/24</span><h2>Waiting for staff</h2></div>
          <div className="row top"><span className="cap mut dslab">Card / body 14/20</span><p>Conversations that need a person are listed first, oldest at the top.</p></div>
          <div className="row top"><span className="cap mut dslab">Table / label 13/18</span><p className="small">Patient, channel, waiting time and assigned agent.</p></div>
          <div className="row top"><span className="cap mut dslab">Metadata 12/16</span><p className="cap mut">Updated 10:42, times shown in Cameroon time (WAT)</p></div>
          <div className="row top"><span className="cap mut dslab">KPI 30/36</span><b className="num" style={{ fontSize: "var(--t-kpi)", lineHeight: "var(--t-kpi-lh)", fontWeight: 600, letterSpacing: "-.022em" }}>1,284</b></div>
          <div className="row top"><span className="cap mut dslab">Français</span><p>Rendez-vous de consultation, réclamation, déclaré résolu après vérification de l’identité.</p></div>
        </div>
      </Panel>

      <div className="grid c2 eq">
        <Panel title="Buttons" sub="36 px on desktop, 44 px on touch. Never pills.">
          <div className="row wrap g8">
            <Button kind="primary" icon={Plus}>New</Button><Button>Secondary</Button><Button kind="quiet">Quiet</Button><Button kind="danger">Delete</Button><Button disabled>Disabled</Button><Button busy>Saving</Button><Button sm icon={Download}>Small</Button>
          </div>
          <div className="row wrap g8" style={{ marginTop: 12 }}><Button onClick={() => toast("Saved")}>Show a toast</Button><Button onClick={() => setOpen(true)}>Open a dialog</Button></div>
        </Panel>
        <Panel title="Fields" sub="Labels above, one control height, a visible focus ring.">
          <div className="form">
            <Field label="Name"><Input placeholder="Search a patient" /></Field>
            <Field label="Channel"><Select opts={[["", "All channels"], ["wa", "WhatsApp"]]} /></Field>
            <Field label="With an error"><Input aria-invalid="true" defaultValue="+237" /></Field>
            <Field label="Disabled"><Input disabled defaultValue="Read only" /></Field>
            <div className="w2"><CheckBox label="Send a reminder the day before" /></div>
          </div>
        </Panel>
      </div>

      <div className="grid c2 eq">
        <Panel title="Tabs" sub="Underlined for sections of a page; a segmented control for modes.">
          <div className="stack g16">
            <Tabs label="Example" value={tab} onChange={setTab} items={[["one", "Open", 14], ["two", "Waiting", 4], ["three", "Mine", 0], ["four", "Resolved"]]} />
            <div className="tabs" role="group" aria-label={t("Message type")}>{[false, true].map((n) => <button key={String(n)} type="button" className="tab" aria-pressed={seg === n} onClick={() => setSeg(n)}>{t(n ? "Internal note" : "Reply to patient")}</button>)}</div>
          </div>
        </Panel>
        <Panel title="Status and notes" sub="Colour always comes with a word.">
          <div className="stack g12">
            <div className="row wrap g8"><Badge tone="ok">Staff</Badge><Badge tone="ai">AI assistant</Badge><Badge tone="warn">Waiting 04:52</Badge><Badge tone="bad">Overdue</Badge><Badge>Closed</Badge></div>
            <Note tone="warn">The 24-hour WhatsApp window is closed. Send an approved template instead.</Note>
            <Note icon={Check} tone="ok">Delivered to the provider. Delivery to the patient is not confirmed.</Note>
          </div>
        </Panel>
      </div>

      <div className="strip" style={{ gridAutoColumns: "minmax(0,1fr)" }}>
        {[["Conversations", "1,284", "+8.2%", true], ["Waiting for staff", "7", "2 past SLA", false], ["First reply", "1m 42s", "−12%", true], ["Handled by AI alone", "62%", "+3 pts", true], ["Appointments booked", "214", "−2.1%", false]].map(([l, v, c, good]) => (
          <div className="kpi" key={String(l)}><span>{l}</span><div className="v"><b>{v}</b></div><span className={`chg ${good ? "good" : "bad"}`}>{c}</span></div>
        ))}
      </div>

      <Panel title="Table" flush>
        <div className="tw"><table><thead><tr><th>Patient</th><th>Channel</th><th style={{ textAlign: "right" }}>Waiting</th><th>Status</th></tr></thead>
          <tbody>{[["Test Patient 0142", "WhatsApp", "03:12", "warn", "Needs staff"], ["Test Patient 0187", "Web chat", "00:41", "ai", "AI assistant"], ["Test Patient 0203", "SMS", "11:40", "ok", "Resolved"]].map((r) => <tr key={r[0]}><td className="b">{r[0]}</td><td>{r[1]}</td><td className="num" style={{ textAlign: "right" }}>{r[2]}</td><td><Badge tone={r[3] as "warn"}>{r[4]}</Badge></td></tr>)}</tbody></table></div>
      </Panel>

      <dialog ref={dlg} onClose={() => setOpen(false)} aria-labelledby="ds-dlg">
        <div className="dh"><h2 id="ds-dlg">{t("Return this patient to the AI assistant?")}</h2></div>
        <div className="db"><p>{t("The AI assistant will answer the next message.")}</p></div>
        <div className="df"><Button onClick={() => setOpen(false)}>{t("Cancel")}</Button><Button kind="primary" onClick={() => setOpen(false)}>{t("Return to AI")}</Button></div>
      </dialog>
      <p className="cap mut"><Search size={12} aria-hidden="true" style={{ display: "inline", verticalAlign: "-2px" }} /> {t("Reference only. No patient data and no API calls.")}</p>
    </div>
  );
}
