/** Wall display for a shared screen in the contact centre. Counts only: no patient names or message text. */
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Info, Maximize2, OctagonAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bars, Columns, Row } from "../components/charts";
import { Mark } from "../components/brand";
import { CHANNELS } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";
import { num } from "../lib/format";

const ZONE = "Africa/Douala";
const LEVEL: Record<string, [typeof Info, string]> = { urgent: [OctagonAlert, "Urgent"], warn: [AlertTriangle, "Attention"], info: [Info, "For information"] };

function Clock() {
  const { lang } = useApp(); const [now, setNow] = useState(new Date());
  useEffect(() => { const x = setInterval(() => setNow(new Date()), 1000); return () => clearInterval(x); }, []);
  const l = lang === "fr" ? "fr-FR" : "en-GB";
  return <div className="wall-clock"><time dateTime={now.toISOString()}>{now.toLocaleTimeString(l, { timeZone: ZONE, hour: "2-digit", minute: "2-digit" })}</time>
    <span>{now.toLocaleDateString(l, { timeZone: ZONE, weekday: "long", day: "numeric", month: "long" })}</span></div>;
}

export function Wallboard() {
  const { t, theme, user } = useApp();
  const q = useQuery({ queryKey: ["wallboard"], queryFn: () => api("/wallboard"), refetchInterval: 10000, refetchIntervalInBackground: true });
  const d = q.data;
  const full = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.();
  const channels: Row[] = Object.entries<number>(d?.waiting_by_channel ?? {}).map(([k, v]) => ({ label: CHANNELS[k]?.label ?? k, v }));
  const hours = (d?.received_by_hour ?? []).map((v: number, h: number) => ({ label: String(h).padStart(2, "0"), tip: `${String(h).padStart(2, "0")}:00`, v }));
  return (
    <main className="dark wall" data-theme={theme} aria-label={t("Contact centre now")}>
      <header className="wall-head">
        <span className="row"><Mark size={34} /><span><b className="wall-title">{t("Contact centre now")}</b><span className="wall-sub">{user?.hospital_name}</span></span></span>
        <span className="row">
          <Clock />
          <span className="wall-tools">
            <button className="btn quiet" onClick={full}><Maximize2 size={18} aria-hidden="true" /> {t("Full screen")}</button>
            <Link className="btn quiet" to="/command">{t("Back to the application")}</Link>
          </span>
        </span>
      </header>
      {q.isError && <p role="alert" className="wall-alert"><OctagonAlert size={22} aria-hidden="true" /> {t("The figures could not be refreshed. The last figures are shown.")}</p>}
      {!d ? <p role="status" className="wall-sub">{t("Loading")}…</p> : <>
        <section className="wall-kpis" aria-label={t("Right now")}>
          <div><span>{t("Patients waiting")}</span><b>{num(d.waiting)}</b></div>
          <div><span>{t("Longest wait")}</span><b>{num(d.longest_wait_min)}<small> min</small></b></div>
          <div><span>{t("Active conversations")}</span><b>{num(d.active)}</b><em>{t("{a} with AI, {b} with staff", { a: num(d.with_ai), b: num(d.with_staff) })}</em></div>
          <div><span>{t("Staff available")}</span><b>{num(d.agents_available)}<small> / {num(d.agents_total)}</small></b>{!d.open_now && <em>{t("Closed now")}</em>}</div>
        </section>
        <section className="wall-grid">
          <div className="wall-card"><h2>{t("Waiting by channel")}</h2>{channels.length ? <Bars rows={channels} label="Waiting by channel" width={150} /> : <p className="wall-sub">{t("Nobody is waiting.")}</p>}</div>
          <div className="wall-card"><h2>{t("Replies within target, today")}</h2>
            {d.targets_met_percent == null ? <p className="wall-sub">{t("No target was measured today.")}</p> : <><b className="wall-big">{d.targets_met_percent}%</b>
              <div className="wall-meter" role="img" aria-label={`${d.targets_met_percent}%`}><i style={{ width: `${d.targets_met_percent}%` }} /></div></>}</div>
          <div className="wall-card"><h2>{t("Service level, today")}</h2><p className="wall-sub">{t("First replies sent within their target time")}</p>
            {d.service_level_percent == null ? <p className="wall-sub">{t("No reply was measured today.")}</p> : <b className="wall-big">{d.service_level_percent}%</b>}</div>
          <div className="wall-card"><h2>{t("Average time to first reply")}</h2><p className="wall-sub">{t("Today, in minutes")}</p>
            {d.average_answer_min == null ? <p className="wall-sub">{t("No reply was measured today.")}</p> : <b className="wall-big">{d.average_answer_min}</b>}</div>
          <div className="wall-card"><h2>{t("Left without a reply")}</h2><p className="wall-sub">{t("Handed to staff today and closed with no staff reply")}</p>
            {d.abandon_rate_percent == null ? <p className="wall-sub">{t("Nobody was handed to staff today.")}</p> : <><b className="wall-big">{d.abandon_rate_percent}%</b><p className="wall-sub">{t("{a} of {h} handovers", { a: d.abandoned, h: d.handovers })}</p></>}</div>
          <div className="wall-card wide"><h2>{t("Messages received today, by hour")}</h2><Columns data={hours} label="Messages received today by hour" unit="messages" height={210} /></div>
          <div className="wall-card"><h2>{t("Alerts")}</h2>
            {d.alerts.length ? <ul className="wall-list">{d.alerts.map((a: any, i: number) => { const [I, name] = LEVEL[a.level] ?? LEVEL.info; return (
              <li key={i}><I size={22} aria-hidden="true" /><span><b>{t(name)}</b> {t(a.text.replace(/^\d+ /, "{n} "), { n: a.text.match(/^\d+/)?.[0] ?? "" })}</span></li>); })}</ul> : <p className="wall-sub">{t("Nothing needs attention.")}</p>}</div>
        </section>
        <p className="wall-foot">{t("Counts only. No patient names or messages are shown on this screen.")}</p>
      </>}
    </main>
  );
}
