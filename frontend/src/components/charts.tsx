/** Charts, built on Recharts and coloured by design tokens. Each has a text alternative for screen readers. */
import { ReactNode } from "react";
import { Area, Bar, BarChart, CartesianGrid, Cell, ComposedChart, LabelList, Pie, PieChart, ReferenceDot, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useApp } from "../lib/app";
import { num } from "../lib/format";

const AXIS = { fontSize: 12, fill: "var(--ink-3)" };
export type Part = { key: string; label: string; color: string };
export type Point = { label: string; tip: string; v: number; partial?: boolean; weekend?: boolean; parts?: Record<string, number> };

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
          <BarChart data={rows} margin={{ top: 8, right: 4, left: 0, bottom: 0 }} barCategoryGap="22%" accessibilityLayer={false}>
            <CartesianGrid vertical={false} stroke="var(--grid)" />
            <XAxis dataKey="label" tick={AXIS} tickLine={false} axisLine={{ stroke: "var(--line-strong)" }} minTickGap={32} interval="preserveStartEnd" />
            <YAxis tick={AXIS} tickLine={false} axisLine={false} width={34} tickCount={5} allowDecimals={fmt(0.5) !== num(0.5)} tickFormatter={fmt} domain={[0, (m: number) => Math.max(4, Math.ceil(m / 4) * 4)]} />
            <Tooltip cursor={{ fill: "var(--sunken)" }} isAnimationActive={false} content={({ active, payload }) => {
              const d = active && (payload?.[0]?.payload as Point | undefined); if (!d) return null;
              return <div className="charttip"><span className="tt">{d.tip}</span>{parts ? parts.map((p) => <span key={p.key} className="tr"><span className="sw" style={{ background: p.color }} /><span>{t(p.label)}</span><b>{fmt(d.parts?.[p.key] ?? 0)}</b></span>) : null}<span className="tr tot"><span>{parts ? t("Total") : u}</span><b>{fmt(d.v)}</b></span></div>;
            }} />
            {parts
              ? parts.map((p, i) => <Bar key={p.key} dataKey={p.key} stackId="a" fill={p.color} stroke="var(--surface)" strokeWidth={1} maxBarSize={26} radius={i === parts.length - 1 ? [3, 3, 0, 0] : 0} isAnimationActive={false} />)
              : <Bar dataKey="v" maxBarSize={26} radius={[3, 3, 0, 0]} isAnimationActive={false} activeBar={{ fill: "var(--h4)" }}>{data.map((d, i) => <Cell key={i} fill={d.partial ? "var(--h3)" : "var(--h5)"} />)}</Bar>}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}

export type Row = { label: string; v: number; color?: string };
/** Categorical colour by position, from the active theme (`--cat-1` to `--cat-7`). Rows that name their own colour keep it. */
export const catColor = (r: Row, i: number) => r.color ?? `var(--cat-${(i % 7) + 1})`;
/** Ranked amounts. The value is written beside every bar. */
export function Bars({ rows, label, fmt = (n) => num(n), width = 156, max: top, colorful }: { rows: Row[]; label: string; fmt?: (n: number) => string; width?: number; max?: number; colorful?: boolean }) {
  const { t } = useApp();
  const data = rows.map((r) => ({ ...r, name: t(r.label) })); const longest = Math.max(...rows.map((r) => fmt(r.v).length), 1);
  return (
    <figure>
      <figcaption className="sr">{t(label)}: {data.map((r) => `${r.name} ${fmt(r.v)}`).join(", ")}</figcaption>
      <div style={{ height: rows.length * 38 + 4 }} aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart layout="vertical" data={data} margin={{ top: 0, right: longest * 8 + 10, left: 0, bottom: 0 }} accessibilityLayer={false}>
            <XAxis type="number" hide domain={[0, top ?? "dataMax"]} />
            <YAxis type="category" dataKey="name" width={width} interval={0} axisLine={false} tickLine={false} tick={({ y, payload }: any) => {
              // Long labels (and French ones) wrap onto a second line instead of being cut off.
              const s: string = payload.value, max = Math.floor(width / 6.6); const words = s.split(" "); let a = "", b = "";
              for (const w of words) { if (!b && (a + " " + w).trim().length <= max) a = (a + " " + w).trim(); else b = (b + " " + w).trim(); }
              if (!a) { a = s.slice(0, max); b = s.slice(max); } if (b.length > max) b = b.slice(0, max - 1) + "…";
              return <text x={0} y={y} fontSize={13} fill="var(--ink)"><tspan x={0} dy={b ? -2 : 4}>{a}</tspan>{b && <tspan x={0} dy={15}>{b}</tspan>}<title>{s}</title></text>;
            }} />
            <Tooltip cursor={{ fill: "var(--sunken)" }} isAnimationActive={false} content={({ active, payload }) => { const d = active && payload?.[0]?.payload; return d ? <div className="charttip">{d.name}<b>{fmt(d.v)}</b></div> : null; }} />
            <Bar dataKey="v" barSize={colorful ? 12 : 8} radius={[0, 6, 6, 0]} minPointSize={2} isAnimationActive={false} background={{ fill: "var(--sunken)", radius: 4 }}>
              {data.map((r, i) => <Cell key={i} fill={colorful ? catColor(r, i) : r.color ?? "var(--h5)"} />)}
              <LabelList dataKey="v" position="right" formatter={fmt} style={{ fontSize: 13, fontWeight: 600, fill: "var(--ink)", fontVariantNumeric: "tabular-nums" }} />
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
      <div style={{ width: 148, height: 148, position: "relative" }} aria-hidden="true">
        <PieChart width={148} height={148}>
          <Pie rootTabIndex={-1} data={shown} dataKey="v" nameKey="label" cx="50%" cy="50%" innerRadius={58} outerRadius={70} startAngle={90} endAngle={-270} paddingAngle={shown.length > 1 ? 1.5 : 0} minAngle={3} stroke="none" isAnimationActive={false}>{shown.map((r, i) => <Cell key={r.label} fill={catColor(r, rows.indexOf(r))} />)}</Pie>
          <Tooltip isAnimationActive={false} wrapperStyle={{ zIndex: 5 }} content={({ active, payload }) => { const d = active && (payload?.[0]?.payload as Row | undefined); return d ? <div className="charttip" style={{ whiteSpace: "nowrap" }}>{t(d.label)}<b>{num(d.v)} ({share(d.v, total)})</b></div> : null; }} />
        </PieChart>
        <div style={{ position: "absolute", inset: 0, display: "grid", placeContent: "center", textAlign: "center", pointerEvents: "none" }}><b style={{ fontSize: 24, lineHeight: "28px", fontWeight: 600, letterSpacing: "-.02em" }}>{num(total)}</b><span className="cap mut">{t(centre)}</span></div>
      </div>
      <ul>{rows.map((r, i) => <li key={r.label}><span className="sw" style={{ background: catColor(r, i) }} /><span className="sec small grow">{t(r.label)}</span><b className="b num">{num(r.v)}</b><span className="mut small num pct">{share(r.v, total)}</span></li>)}</ul>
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
  const top = Math.max(...values, 1), W = 120, H = 32;
  const pts = values.map((v, i) => `${((i / (values.length - 1)) * W).toFixed(1)},${(H - 3 - (v / top) * (H - 6)).toFixed(1)}`).join(" ");
  const last = pts.split(" ").at(-1)!.split(",");
  return (
    <svg className="spk" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" aria-hidden="true">
      <polygon points={`0,${H} ${pts} ${W},${H}`} fill="var(--h1)" opacity=".7" />
      <polyline points={pts} fill="none" stroke="var(--h5)" strokeWidth="1.5" vectorEffect="non-scaling-stroke" strokeLinejoin="round" strokeLinecap="round" />
      <circle cx={last[0]} cy={last[1]} r="0" />
    </svg>
  );
}

export type Trend = { label: string; tip: string; v: number; before?: number; weekend?: boolean };
/** This period as a thin line with a soft fill, the period before as a dashed line, on one axis. Weekends are shaded and the peak is named. */
export function TrendLine({ data, label, height = 262 }: { data: Trend[]; label: string; height?: number }) {
  const { t } = useApp();
  const sum = (k: "v" | "before") => data.reduce((a, d) => a + (d[k] ?? 0), 0), compare = data.some((d) => (d.before ?? 0) > 0), sparse = data.filter((d) => d.v > 0).length <= 3 && data.length > 7;
  const top = Math.max(...data.map((d) => Math.max(d.v, d.before ?? 0)), 1), peak = data.reduce((a, d) => (d.v > a.v ? d : a), data[0]);
  const rows = data.map((d) => ({ ...d, wk: d.weekend ? top : undefined })), hasWeekend = data.some((d) => d.weekend);
  return (
    <figure>
      <figcaption className="sr">{t(label)}. {t("This period: {a}. Period before: {b}.", { a: num(sum("v")), b: compare ? num(sum("before")) : "–" })}</figcaption>
      <ul className="legend chartkey" aria-hidden="true"><li><span className="ln" />{t("This period")} <b className="num">{num(sum("v"))}</b></li>{compare && <li><span className="ln dash" />{t("Period before")} <b className="num">{num(sum("before"))}</b></li>}{hasWeekend && <li><span className="sw wk" />{t("Weekends")}</li>}</ul>
      {sparse && <p className="small mut" style={{ margin: "0 0 4px" }}>{t("Conversations fall on {n} of the {m} days shown, so each day is a column.", { n: num(data.filter((d) => d.v > 0).length), m: num(data.length) })}</p>}
      <div style={{ height: sparse ? Math.min(height, 220) : height }} aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={rows} margin={{ top: 22, right: 12, left: 0, bottom: 0 }} barCategoryGap={0} accessibilityLayer={false}>
            <defs><linearGradient id="trendfill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="var(--h5)" stopOpacity=".22" /><stop offset="100%" stopColor="var(--h5)" stopOpacity="0" /></linearGradient></defs>
            <CartesianGrid vertical={false} stroke="var(--grid)" />
            <XAxis dataKey="label" tick={AXIS} tickLine={false} axisLine={{ stroke: "var(--line-strong)" }} minTickGap={32} interval="preserveStartEnd" />
            <YAxis tick={AXIS} tickLine={false} axisLine={false} width={34} tickCount={5} allowDecimals={false} domain={[0, (m: number) => Math.max(4, Math.ceil(m / 4) * 4)]} />
            <Tooltip cursor={{ stroke: "var(--ink-3)", strokeWidth: 1, strokeDasharray: "3 3" }} isAnimationActive={false} content={({ active, payload }) => {
              const d = active && (payload?.[0]?.payload as Trend | undefined); if (!d) return null;
              const diff = d.before != null ? d.v - d.before : null;
              return <div className="charttip"><span className="tt">{d.tip}</span>
                <span className="tr"><span className="ln" /><span>{t("This period")}</span><b>{num(d.v)}</b></span>
                {d.before != null && <span className="tr"><span className="ln dash" /><span>{t("Period before")}</span><b>{num(d.before)}</b></span>}
                {diff != null && <span className={`tr tot ${diff > 0 ? "up" : diff < 0 ? "dn" : ""}`}><span>{t("Difference")}</span><b>{diff > 0 ? "+" : ""}{num(diff)}</b></span>}</div>;
            }} />
            {hasWeekend && <Bar dataKey="wk" fill="var(--ink)" fillOpacity={0.05} isAnimationActive={false} legendType="none" tooltipType="none" activeBar={false} />}
            {compare && <Area type="linear" dataKey="before" stroke="var(--ink-3)" strokeWidth={1.25} strokeDasharray="4 4" fill="none" dot={false} activeDot={false} isAnimationActive={false} />}
            {sparse
              ? <Bar dataKey="v" fill="var(--h5)" radius={[3, 3, 0, 0]} maxBarSize={22} isAnimationActive={false} activeBar={{ fill: "var(--primary-hover)" }} />
              : <Area type="linear" dataKey="v" stroke="var(--h5)" strokeWidth={1.75} fill="url(#trendfill)" dot={false} activeDot={{ r: 4, stroke: "var(--surface)", strokeWidth: 2, fill: "var(--h5)" }} isAnimationActive={false} />}
            {data.length > 7 && peak.v > 0 && !sparse && <ReferenceDot x={peak.label} y={peak.v} r={3.5} fill="var(--h5)" stroke="var(--surface)" strokeWidth={2} ifOverflow="visible" label={{ value: t("{n} peak", { n: num(peak.v) }), position: data.indexOf(peak) > data.length * 0.85 ? "left" : "top", fill: "var(--ink)", fontSize: 12, fontWeight: 600 }} />}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}

/** Parts of a whole as one bar and a list: name, count, share. The bar alone never carries the numbers. */
export function Mix({ rows, label }: { rows: Row[]; label: string }) {
  const { t } = useApp(); const total = rows.reduce((a, r) => a + r.v, 0);
  return (
    <figure className="mix">
      <figcaption className="sr">{t(label)}: {rows.map((r) => `${t(r.label)} ${num(r.v)} (${share(r.v, total)})`).join(", ")}</figcaption>
      <SegBar rows={rows} />
      <ul>{rows.map((r) => <li key={r.label}><span className="sw" style={{ background: r.color }} /><span className="grow">{t(r.label)}</span><span className="num mut">{num(r.v)}</span><b className="num pct">{share(r.v, total)}</b></li>)}</ul>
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
