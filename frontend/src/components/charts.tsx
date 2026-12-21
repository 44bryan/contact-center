/** Charts, built on Recharts and coloured by design tokens. Each has a text alternative for screen readers. */
import { ReactNode } from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, LabelList, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useApp } from "../lib/app";
import { num } from "../lib/format";

const AXIS = { fontSize: 12, fill: "var(--ink-3)" };
export type Part = { key: string; label: string; color: string };
export type Point = { label: string; tip: string; v: number; partial?: boolean; parts?: Record<string, number> };

/** Share of a total. A small amount is never shown as 0%. */
export const share = (v: number, total: number) => (!total ? "0%" : v > 0 && v / total < 0.005 ? "< 1%" : `${Math.round((v / total) * 100)}%`);

/** Amounts over time. An unfinished period has a lighter column. Pass `parts` for stacked columns. */
export function Columns({ data, unit = "conversations", label, height = 262, parts, fmt = (n) => num(n) }: { data: Point[]; unit?: string; label: string; height?: number; parts?: Part[]; fmt?: (n: number) => string }) {
  const { t } = useApp(); const u = unit && t(unit);
  const rows = data.map((d) => ({ ...d, ...d.parts }));
  const total = data.reduce((a, d) => a + d.v, 0), top = data.reduce((a, d) => (d.v > a.v ? d : a), data[0]);
  return (
    <figure>
      <figcaption className="sr">{t(label)}. {t("Total {n}. Highest: {d}, {m}.", { n: fmt(total), d: top?.tip ?? "", m: fmt(top?.v ?? 0) })}</figcaption>
      <div style={{ height }} aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} margin={{ top: 8, right: 4, left: 0, bottom: 0 }} barCategoryGap="18%" accessibilityLayer={false}>
            <CartesianGrid vertical={false} stroke="var(--grid)" />
            <XAxis dataKey="label" tick={AXIS} tickLine={false} axisLine={{ stroke: "var(--grid)" }} minTickGap={36} interval="preserveStartEnd" />
            <YAxis tick={AXIS} tickLine={false} axisLine={false} width={44} allowDecimals={fmt(0.5) !== num(0.5)} tickFormatter={fmt} />
            <Tooltip cursor={{ fill: "var(--sunken)" }} isAnimationActive={false} content={({ active, payload }) => {
              const d = active && (payload?.[0]?.payload as Point | undefined); if (!d) return null;
              return <div className="charttip">{d.tip}<b>{fmt(d.v)} {u}</b>{parts?.map((p) => <span key={p.key} className="row"><span className="sw" style={{ background: p.color }} />{t(p.label)}: {fmt(d.parts?.[p.key] ?? 0)}</span>)}</div>;
            }} />
            {parts
              ? parts.map((p, i) => <Bar key={p.key} dataKey={p.key} stackId="a" fill={p.color} stroke="var(--surface)" strokeWidth={1} maxBarSize={40} radius={i === parts.length - 1 ? [4, 4, 0, 0] : 0} isAnimationActive={false} />)
              : <Bar dataKey="v" maxBarSize={40} radius={[4, 4, 0, 0]} isAnimationActive={false} activeBar={{ fill: "var(--h4)" }}>{data.map((d, i) => <Cell key={i} fill={d.partial ? "var(--h3)" : "var(--h5)"} />)}</Bar>}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}

export type Row = { label: string; v: number; color?: string };
/** Ranked amounts. The value is written beside every bar. */
export function Bars({ rows, label, fmt = (n) => num(n), width = 132, max: top }: { rows: Row[]; label: string; fmt?: (n: number) => string; width?: number; max?: number }) {
  const { t } = useApp();
  const data = rows.map((r) => ({ ...r, name: t(r.label) })); const longest = Math.max(...rows.map((r) => fmt(r.v).length), 1);
  return (
    <figure>
      <figcaption className="sr">{t(label)}: {data.map((r) => `${r.name} ${fmt(r.v)}`).join(", ")}</figcaption>
      <div style={{ height: rows.length * 29 + 4 }} aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart layout="vertical" data={data} margin={{ top: 0, right: longest * 8 + 10, left: 0, bottom: 0 }} accessibilityLayer={false}>
            <XAxis type="number" hide domain={[0, top ?? "dataMax"]} />
            <YAxis type="category" dataKey="name" width={width} interval={0} axisLine={false} tickLine={false} tick={({ y, payload }: any) => {
              const s: string = payload.value, max = Math.floor(width / 6.6);
              return <text x={0} y={y} dy={4} fontSize={13} fill="var(--ink-2)">{s.length > max ? s.slice(0, max - 1) + "…" : s}<title>{s}</title></text>;
            }} />
            <Tooltip cursor={{ fill: "var(--sunken)" }} isAnimationActive={false} content={({ active, payload }) => { const d = active && payload?.[0]?.payload; return d ? <div className="charttip">{d.name}<b>{fmt(d.v)}</b></div> : null; }} />
            <Bar dataKey="v" barSize={10} radius={[0, 4, 4, 0]} minPointSize={2} isAnimationActive={false}>
              {data.map((r, i) => <Cell key={i} fill={r.color ?? "var(--h5)"} />)}
              <LabelList dataKey="v" position="right" formatter={fmt} style={{ fontSize: 13, fontWeight: 600, fill: "var(--ink)" }} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}

/** Parts of a whole, up to five. The legend gives every number and share. */
export function Donut({ rows, centre, label }: { rows: Row[]; centre: string; label: string }) {
  const { t } = useApp(); const total = rows.reduce((a, r) => a + r.v, 0), shown = rows.filter((r) => r.v > 0);
  return (
    <figure className="donut" aria-label={t(label)} role="group">
      <div style={{ width: 140, height: 140, position: "relative" }} aria-hidden="true">
        <PieChart width={140} height={140}>
          <Pie rootTabIndex={-1} data={shown} dataKey="v" nameKey="label" cx="50%" cy="50%" innerRadius={48} outerRadius={68} startAngle={90} endAngle={-270} paddingAngle={shown.length > 1 ? 1.5 : 0} minAngle={3} stroke="none" isAnimationActive={false}>{shown.map((r) => <Cell key={r.label} fill={r.color} />)}</Pie>
          <Tooltip isAnimationActive={false} wrapperStyle={{ zIndex: 5 }} content={({ active, payload }) => { const d = active && (payload?.[0]?.payload as Row | undefined); return d ? <div className="charttip" style={{ whiteSpace: "nowrap" }}>{t(d.label)}<b>{num(d.v)} ({share(d.v, total)})</b></div> : null; }} />
        </PieChart>
        <div style={{ position: "absolute", inset: 0, display: "grid", placeContent: "center", textAlign: "center", pointerEvents: "none" }}><b style={{ fontSize: 22, lineHeight: "26px", fontWeight: 600 }}>{num(total)}</b><span className="cap mut">{t(centre)}</span></div>
      </div>
      <ul>{rows.map((r) => <li key={r.label}><span className="sw" style={{ background: r.color }} /><span><span className="sec small">{t(r.label)}</span><b className="b" style={{ display: "block" }}>{num(r.v)} ({share(r.v, total)})</b></span></li>)}</ul>
    </figure>
  );
}

export function SegBar({ rows }: { rows: Row[] }) {
  const { t } = useApp(); const total = rows.reduce((a, r) => a + r.v, 0);
  return <div className="segbar" role="img" aria-label={rows.map((r) => `${t(r.label)} ${share(r.v, total)}`).join(", ")}>{rows.filter((r) => r.v > 0).map((r) => <i key={r.label} title={`${t(r.label)}: ${num(r.v)}`} style={{ flex: r.v, background: r.color }} />)}</div>;
}
export function Legend({ rows }: { rows: { label: string; color: string }[] }) {
  const { t } = useApp(); return <ul className="legend">{rows.map((r) => <li key={r.label}><span className="sw" style={{ background: r.color }} />{t(r.label)}</li>)}</ul>;
}
export const ChartTable = ({ children }: { children: ReactNode }) => <div style={{ maxHeight: 300, overflow: "auto" }}>{children}</div>;

/** A small trend beside a key figure. Decorative: the figure and its change already say it in words. */
export function Sparkline({ values }: { values: number[] }) {
  const top = Math.max(...values, 1), W = 80, H = 26;
  const pts = values.map((v, i) => `${((i / (values.length - 1)) * W).toFixed(1)},${(H - 2 - (v / top) * (H - 4)).toFixed(1)}`).join(" ");
  return (
    <svg className="spk" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" aria-hidden="true">
      <polygon points={`0,${H} ${pts} ${W},${H}`} fill="var(--h1)" />
      <polyline points={pts} fill="none" stroke="var(--h5)" strokeWidth="2" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
    </svg>
  );
}

export type Trend = { label: string; tip: string; v: number; before?: number };
/** This period as a filled line, the period before as a dashed line, on one axis. */
export function TrendLine({ data, label, height = 262 }: { data: Trend[]; label: string; height?: number }) {
  const { t } = useApp();
  const sum = (k: "v" | "before") => data.reduce((a, d) => a + (d[k] ?? 0), 0), compare = data.some((d) => d.before != null);
  return (
    <figure>
      <figcaption className="sr">{t(label)}. {t("This period: {a}. Period before: {b}.", { a: num(sum("v")), b: compare ? num(sum("before")) : "–" })}</figcaption>
      <div style={{ height }} aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }} accessibilityLayer={false}>
            <CartesianGrid vertical={false} stroke="var(--grid)" />
            <XAxis dataKey="label" tick={AXIS} tickLine={false} axisLine={{ stroke: "var(--grid)" }} minTickGap={36} interval="preserveStartEnd" />
            <YAxis tick={AXIS} tickLine={false} axisLine={false} width={44} allowDecimals={false} />
            <Tooltip cursor={{ stroke: "var(--control)" }} isAnimationActive={false} content={({ active, payload }) => {
              const d = active && (payload?.[0]?.payload as Trend | undefined); if (!d) return null;
              return <div className="charttip">{d.tip}<b>{num(d.v)} {t("conversations")}</b>{d.before != null && <span>{t("Period before")}: {num(d.before)}</span>}</div>;
            }} />
            {compare && <Area type="linear" dataKey="before" stroke="var(--ink-3)" strokeWidth={1.5} strokeDasharray="4 4" fill="none" dot={false} activeDot={false} isAnimationActive={false} />}
            <Area type="linear" dataKey="v" stroke="var(--h5)" strokeWidth={2} fill="var(--h1)" dot={false} activeDot={{ r: 4, stroke: "var(--surface)", strokeWidth: 2 }} isAnimationActive={false} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      {compare && <ul className="legend" style={{ marginTop: 8 }}><li><span className="ln" />{t("This period")}</li><li><span className="ln dash" />{t("Period before")}</li></ul>}
    </figure>
  );
}

/** Calendar heatmap: one square for each day, weeks left to right, Monday at the top. */
export function Heatmap({ days, label }: { days: { date: string; n: number; tip: string }[]; label: string }) {
  const { t, lang } = useApp();
  if (!days.length) return null;
  const top = Math.max(...days.map((d) => d.n), 1);
  const lead = (new Date(days[0].date + "T00:00:00Z").getUTCDay() + 6) % 7;
  const level = (n: number) => (!n ? 0 : Math.min(4, Math.ceil((n / top) * 4)));
  const weekday = (i: number) => new Date(Date.UTC(2026, 0, 5 + i)).toLocaleDateString(lang, { weekday: "short", timeZone: "UTC" });
  const busiest = days.reduce((a, d) => (d.n > a.n ? d : a), days[0]);
  return (
    <figure>
      <figcaption className="sr">{t(label)}. {t("Highest: {d}, {m}.", { d: busiest.tip, m: num(busiest.n) })}</figcaption>
      <div className="calheat" aria-hidden="true">
        <ul>{[0, 1, 2, 3, 4, 5, 6].map((i) => <li key={i}>{i % 2 ? "" : weekday(i)}</li>)}</ul>
        <div>{Array.from({ length: lead }, (_, i) => <i key={`x${i}`} />)}{days.map((d) => <i key={d.date} className={`l${level(d.n)}`} title={`${d.tip}: ${num(d.n)}`} />)}</div>
      </div>
      <p className="row small mut calkey" aria-hidden="true">{t("Fewer")}{[0, 1, 2, 3, 4].map((i) => <i key={i} className={`l${i}`} />)}{t("More#amount")}</p>
    </figure>
  );
}
