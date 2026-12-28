/** MICEI design system: shared components. Strings passed as labels and titles are translated here. */
import {
  AlertTriangle, ArrowDownRight, ArrowUpRight, Bot, Check, ChevronDown, ChevronsUpDown, ChevronUp, CircleCheck, CircleX, Clock,
  Info, Lock, LucideIcon, Mail, MessageCircle, MessageSquare, Minus, Phone, RefreshCw, Search, SlidersHorizontal, Smartphone, Star, User, X,
} from "lucide-react";
import React, {
  ButtonHTMLAttributes, cloneElement, createContext, FormEvent, forwardRef, InputHTMLAttributes, isValidElement, ReactElement, ReactNode,
  SelectHTMLAttributes, TextareaHTMLAttributes, useContext, useEffect, useId, useLayoutEffect, useRef, useState,
} from "react";
import { useBlocker } from "react-router-dom";
import { ApiError } from "../lib/api";
import { useApp } from "../lib/app";
import { num, words } from "../lib/format";
import { Sparkline } from "./charts";

export const cx = (...p: (string | false | null | undefined)[]) => p.filter(Boolean).join(" ");
export type Tone = "" | "ok" | "warn" | "bad" | "ai";
const useTx = () => { const { t } = useApp(); return (n: ReactNode) => (typeof n === "string" ? t(n) : n); };

/* ---------- Buttons ---------- */
type BtnProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, "title"> & { kind?: "primary" | "danger" | "quiet"; sm?: boolean; block?: boolean; icon?: LucideIcon; busy?: boolean; title?: string };
export function Button({ kind, sm, block, icon: I, busy, className, children, disabled, title, ...rest }: BtnProps) {
  const tx = useTx();
  return (
    <button type="button" className={cx("btn", kind, sm && "sm", block && "block", className)} disabled={disabled || busy} aria-busy={busy || undefined} title={title && (tx(title) as string)} {...rest}>
      {busy ? <span className="spin" aria-hidden="true" /> : I && <I size={16} aria-hidden="true" />}
      {React.Children.map(children, tx)}
    </button>
  );
}
export function IconButton({ icon: I, label, size = 20, className, children, ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { icon: LucideIcon; label: string; size?: number }) {
  const { t } = useApp();
  return <button type="button" className={cx("iconbtn", className)} aria-label={t(label)} title={t(label)} {...rest}><I size={size} strokeWidth={1.75} aria-hidden="true" />{children}</button>;
}

/* ---------- Badges. Colour always comes with an icon and words. ---------- */
const TONE_ICON: Partial<Record<Tone, LucideIcon>> = { ai: Bot, ok: Check, warn: Clock, bad: AlertTriangle };
export function Badge({ tone = "", icon, children }: { tone?: Tone; icon?: LucideIcon | null; children: ReactNode }) {
  const tx = useTx(); const I = icon === null ? null : icon ?? TONE_ICON[tone];
  return <span className={cx("badge", tone)}>{I && <I size={12} aria-hidden="true" />}{tx(children)}</span>;
}
const STATES: Record<Exclude<Tone, "" | "ai">, string> = {
  ok: "resolved completed approved published active available verified ok sent delivered read attended confirmed opted_in healthy enabled configured booked reviewed claimed positive accepted success live finished",
  warn: "open in_progress awaiting_human pending pending_approval under_review review scheduled planned needs_template degraded busy received contacted submitted paused running mixed away synthetic simulated mock illustrative not_configured warning in_call sending queued acknowledged",
  bad: "failed escalated cancelled urgent high overdue lost no_show rejected down disputed negative disabled opted_out blocked declined error exceeded",
};
const TONES: Record<string, Tone> = {};
for (const k of ["ok", "warn", "bad"] as const) STATES[k].split(" ").forEach((s) => { TONES[s] = k; });
export function Status({ value }: { value?: string | null }) {
  if (!value) return <>–</>;
  const tone = TONES[value] ?? "";
  return <Badge tone={tone} icon={tone === "bad" && /cancel|lost|disabled|show|out|reject|declin/.test(value) ? CircleX : undefined}>{words(value)}</Badge>;
}

export const CHANNELS: Record<string, { label: string; icon: LucideIcon }> = {
  whatsapp: { label: "WhatsApp", icon: MessageCircle }, webchat: { label: "Web chat", icon: MessageSquare },
  voice: { label: "Voice", icon: Phone }, sms: { label: "SMS", icon: Smartphone }, email: { label: "Email", icon: Mail },
};
export const channelLabel = (c?: string | null) => (c ? CHANNELS[c]?.label ?? words(c) : "–");
export function Channel({ value }: { value: string }) {
  const { t } = useApp(); const I = CHANNELS[value]?.icon ?? MessageCircle;
  return <span className="row g8"><I size={16} aria-hidden="true" />{t(channelLabel(value))}</span>;
}
/** Who holds a conversation. */
export function Holder({ c, me }: { c: any; me?: string }) {
  if (c.status === "resolved" || c.status === "closed") return <Badge icon={Check}>Resolved</Badge>;
  if (c.control === "human" && c.assigned_user_id) return <Badge tone="ok" icon={User}>{c.assigned_user_id === me ? "With you" : "Staff"}</Badge>;
  if (c.control === "human" || c.status === "awaiting_human" || c.status === "escalated") return <Badge tone="warn">Waiting</Badge>;
  return <Badge tone="ai">AI assistant</Badge>;
}

/* ---------- Messages ---------- */
export function Note({ tone = "", icon, children, action }: { tone?: Tone; icon?: LucideIcon; children: ReactNode; action?: ReactNode }) {
  const tx = useTx(); const I = icon ?? (tone === "ok" ? CircleCheck : tone ? AlertTriangle : Info);
  return <div className={cx("note", tone)} role={tone === "bad" ? "alert" : undefined}><I size={18} aria-hidden="true" /><div className="grow">{tx(children)}</div>{action}</div>;
}
export const ErrorNote = ({ error }: { error: unknown }) => (error ? <Note tone="bad">{(error as Error).message}</Note> : null);

export function State({ icon: I, title, text, action, color }: { icon: LucideIcon; title: string; text: string; action?: ReactNode; color?: string }) {
  const { t } = useApp();
  return <div className="state"><span style={{ color: color ?? "var(--ink-3)" }}><I size={26} strokeWidth={1.75} aria-hidden="true" /></span><h3>{t(title)}</h3><p>{t(text)}</p>{action}</div>;
}
export type Empty = { icon: LucideIcon; title: string; text: string; action?: ReactNode };
export function Skeleton({ n = 6 }: { n?: number }) {
  const { t } = useApp();
  return <div style={{ padding: "18px 20px" }}><span className="sr" role="status">{t("Loading")}</span><div className="stack g16" aria-hidden="true">{Array.from({ length: n }, (_, i) => <span key={i} className="sk" style={{ width: `${[92, 70, 84, 58, 76][i % 5]}%` }} />)}</div></div>;
}
type Q = { isLoading: boolean; isPending?: boolean; error: unknown; data?: unknown; refetch?: () => unknown; isFetching?: boolean };
export function LoadError({ q }: { q: Q }) {
  const denied = q.error instanceof ApiError && q.error.status === 403;
  return denied
    ? <State icon={Lock} title="Your role cannot see this" text="Ask an administrator if you need access." />
    : <State icon={AlertTriangle} color="var(--urgent-ink)" title="This did not load" text={q.error instanceof ApiError && q.error.status >= 500 ? q.error.message : "Check the connection, then try again."} action={q.refetch && <Button icon={RefreshCw} busy={q.isFetching} onClick={() => q.refetch?.()}>Try again</Button>} />;
}
/** The loading, error and empty states shared by every data view. Data already on screen stays there if a refresh fails. */
export function QueryState({ q, empty, n, children }: { q: Q; empty?: Empty | false; n?: number; children: ReactNode }) {
  if (q.isLoading) return <Skeleton n={n} />;
  if (q.error && q.data === undefined) return <LoadError q={q} />;
  if (empty) return <State {...empty} />;
  return <>{children}</>;
}

/* ---------- Layout ---------- */
export function Panel({ title, sub, acts, flush, className, q, empty, n, children, id }: {
  title?: ReactNode; sub?: ReactNode; acts?: ReactNode; flush?: boolean; className?: string; q?: Q; empty?: Empty | false; n?: number; children?: ReactNode; id?: string;
}) {
  const tx = useTx();
  const state = !!q && (q.isLoading || (!!q.error && q.data === undefined)) || !!empty;
  return (
    <section className={cx("panel", className)} id={id}>
      {title && <div className="phead"><div><h2>{tx(title)}</h2>{sub && <p>{tx(sub)}</p>}</div>{acts && <div className="row wrap">{acts}</div>}</div>}
      <div className={cx("pbody", (flush || state) && "flush")}>{q ? <QueryState q={q} empty={empty} n={n}>{children}</QueryState> : empty ? <State {...empty} /> : children}</div>
    </section>
  );
}
/** Filters: inline on a laptop, one "Filters" button that opens a bottom sheet on a phone. */
export function FilterSheet({ children, active = 0, clear }: { children: ReactNode; active?: number; clear?: () => void }) {
  const { t } = useApp(); const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" className="btn fbtn" aria-expanded={open} onClick={() => setOpen(true)}><SlidersHorizontal size={16} aria-hidden="true" />{t("Filters")}{active > 0 && <span className="fcount" aria-label={t("{n} active", { n: active })}>{active}</span>}</button>
      {open && <div className="fback" onClick={() => setOpen(false)} aria-hidden="true" />}
      <div className={cx("row wrap fpanel", open && "open")} role={open ? "dialog" : undefined} aria-label={t("Filters")}>
        <div className="fhead"><b>{t("Filters")}</b>{clear && <button type="button" className="btn sm" disabled={!active} onClick={clear}>{t("Clear")}</button>}<button type="button" className="btn sm primary" onClick={() => setOpen(false)}>{t("Done")}</button></div>
        {children}
      </div>
    </>
  );
}
/** `sheet` holds the filters (see FilterSheet). `children` stay visible: the actions. */
export function PageHead({ left, children, sheet, active = 0 }: { left?: ReactNode; children?: ReactNode; sheet?: ReactNode; active?: number }) {
  return (
    <div className="pagehead">{left && <div className="grow">{left}</div>}
      {(sheet || children) && <div className="row wrap end">{sheet && <FilterSheet active={active}>{sheet}</FilterSheet>}{children}</div>}
    </div>
  );
}
export function KV({ rows, right }: { rows: (false | null | undefined | [string, ReactNode])[]; right?: boolean }) {
  const { t } = useApp();
  return <dl className={cx("kv", right && "r")}>{rows.map((r) => r && <React.Fragment key={r[0]}><dt>{t(r[0])}</dt><dd>{r[1] === "" || r[1] == null ? "–" : r[1]}</dd></React.Fragment>)}</dl>;
}
export function Tabs<K extends string>({ items, value, onChange, label }: { items: [K, string, (number | null)?][]; value: K; onChange: (k: K) => void; label: string }) {
  const { t } = useApp();
  const keys = (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    const all = items.map((i) => i[0]); const n = (all.indexOf(value) + (e.key === "ArrowRight" ? 1 : -1) + all.length) % all.length;
    onChange(all[n]); (e.currentTarget.children[n] as HTMLElement).focus();
  };
  return (
    <div className="tabs" role="tablist" aria-label={t(label)} onKeyDown={keys}>
      {items.map(([k, l, c]) => <button key={k} type="button" role="tab" className="tab" tabIndex={k === value ? 0 : -1} aria-selected={k === value} onClick={() => onChange(k)}>{t(l)}{c != null && <b>{num(c)}</b>}</button>)}
    </div>
  );
}

/* ---------- Key figures ---------- */
/** Change on the period before. Rates change in points, not in percent of a percent. */
export function Change({ now, before, goodUp = true, points, vs }: { now?: number | null; before?: number | null; goodUp?: boolean; points?: boolean; vs?: boolean }) {
  const { t } = useApp();
  if (now == null || !before) return null;
  const p = Math.round(points ? now - before : ((now - before) / before) * 100); const I = p > 0 ? ArrowUpRight : p < 0 ? ArrowDownRight : Minus;
  return <span className={cx("chg", p !== 0 && ((p > 0) === goodUp ? "good" : "bad"))}><I size={14} aria-hidden="true" />{Math.abs(p)}{points ? " pts" : "%"}<span className="sr"> {t(p >= 0 ? "up on the previous period" : "down on the previous period")}</span>{vs && <span className="vs" aria-hidden="true">{t("vs period before")}</span>}</span>;
}
export type Kpi = { label: string; value: ReactNode; sub?: ReactNode; change?: ReactNode; spark?: number[] | null };
export function Kpis({ items, small, q, hide }: { items: Kpi[]; small?: boolean; q?: Q; hide?: boolean }) {
  const { t } = useApp(); if (hide) return null; const failed = !!q?.error && q.data === undefined;
  return (
    <section className="strip" aria-label={t("Key figures")}>
      {items.map((k) => {
        const ready = !q?.isLoading && !failed;
        return (
          <div key={k.label} className={cx("kpi", small && "sm")}>
            <span className="kl">{t(k.label)}</span>
            <div className="v"><b className="num">{q?.isLoading ? <i className="sk" style={{ width: 80, height: 24, display: "inline-block" }} /> : failed ? <><span aria-hidden="true">–</span><span className="sr">{t("Not available")}</span></> : k.value}</b></div>
            {ready && (k.change || k.sub) && <div className="kd">{k.change}{k.sub && <small>{k.sub}</small>}</div>}
            {ready && k.spark && k.spark.length > 1 && <Sparkline values={k.spark} />}
          </div>
        );
      })}
    </section>
  );
}
/** A compact choice between a few values, as a row of buttons (a toolbar control, not a page tab). */
export function Segmented<K extends string | number>({ items, value, onChange, label, disabled }: { items: [K, string][]; value: K; onChange: (k: K) => void; label: string; disabled?: boolean }) {
  const { t } = useApp();
  return (
    <div className="tabs seg" role="group" aria-label={t(label)}>
      {items.map(([k, l]) => <button key={String(k)} type="button" className="tab" aria-pressed={k === value && !disabled} disabled={disabled} onClick={() => onChange(k)}>{t(l)}</button>)}
    </div>
  );
}
export function Stars({ n }: { n: number }) {
  const { t } = useApp();
  return <span className="stars" role="img" aria-label={t("{n} out of 5", { n })}>{[1, 2, 3, 4, 5].map((i) => <span key={i} className={i <= Math.round(n) ? "f" : ""}><Star size={15} /></span>)}</span>;
}

/* ---------- Tables: sort, filter, 25 rows a page, cards on a phone ---------- */
export type Col<T> = { h: string; c?: "main" | "n" | "st" | "ac"; v: (r: T) => ReactNode; s?: (r: T) => string | number | null | undefined };
export function Table<T>({ cols, rows, rowKey, caption, cards = true, onRow, isOn, filter = true, size = 25 }: {
  cols: Col<T>[]; rows: T[]; rowKey: (r: T) => string; caption: string; cards?: boolean; onRow?: (r: T) => void; isOn?: (r: T) => boolean; filter?: boolean; size?: number;
}) {
  const { t, lang } = useApp();
  const [find, setFind] = useState(""); const [page, setPage] = useState(0); const [sort, setSort] = useState({ i: -1, d: 1 });
  const collator = new Intl.Collator(lang, { numeric: true, sensitivity: "base" });
  const q = find.trim().toLowerCase();
  const list = q ? rows.filter((r) => cols.some((c) => c.s && String(c.s(r) ?? "").toLowerCase().includes(q))) : [...rows];
  const by = cols[sort.i]?.s;
  if (by) list.sort((a, b) => { const x = by(a), y = by(b); return sort.d * (typeof x === "number" && typeof y === "number" ? x - y : collator.compare(String(x ?? ""), String(y ?? ""))); });
  const last = Math.max(0, Math.ceil(list.length / size) - 1), cur = Math.min(page, last);
  return (
    <>
      {filter && (rows.length > 8 || find) && <div className="filterrow"><SearchBox label="Filter these rows" value={find} onChange={(v) => { setFind(v); setPage(0); }} /><span className="small mut" role="status">{t("{a} of {b}", { a: list.length, b: rows.length })}</span></div>}
      <div className={cx("tw", cards && "cards")} {...(cards ? {} : { tabIndex: 0, role: "region", "aria-label": t(caption) })}>
        <table>
          <caption className="sr">{t(caption)}</caption>
          <thead><tr>{cols.map((c, i) => {
            const on = sort.i === i; const I = on ? (sort.d === 1 ? ChevronUp : ChevronDown) : ChevronsUpDown;
            return <th key={i} scope="col" className={c.c === "n" ? "n" : ""} aria-sort={on ? (sort.d === 1 ? "ascending" : "descending") : undefined}>
              {!c.h ? <span className="sr">{t("Actions")}</span> : c.s && rows.length > 1 ? <button type="button" onClick={() => { setSort({ i, d: on ? -sort.d : 1 }); setPage(0); }}>{t(c.h)}<I size={12} aria-hidden="true" /></button> : t(c.h)}</th>;
          })}</tr></thead>
          <tbody>
            {list.slice(cur * size, (cur + 1) * size).map((r) => (
              <tr key={rowKey(r)} className={cx(onRow && "click", isOn?.(r) && "on")} onClick={onRow && ((e) => { if (!(e.target as HTMLElement).closest("button,a,input,select,label")) onRow(r); })}>
                {cols.map((c, i) => <td key={i} className={c.c} data-l={c.h && t(c.h)}>{c.v(r)}</td>)}
              </tr>
            ))}
            {!list.length && <tr><td colSpan={cols.length} className="main sec">{t("No rows match this filter.")}</td></tr>}
          </tbody>
        </table>
      </div>
      {last > 0 && <Pager page={cur} pages={last + 1} onPage={setPage} />}
    </>
  );
}
/** pages is unknown for lists where the server gives no total: pass `more` instead. */
export function Pager({ page, pages, more, onPage, busy }: { page: number; pages?: number; more?: boolean; onPage: (n: number) => void; busy?: boolean }) {
  const { t } = useApp();
  return <div className="pager"><span role="status">{pages ? t("Page {a} of {b}", { a: page + 1, b: pages }) : t("Page {a}", { a: page + 1 })}</span><Button sm disabled={!page || busy} onClick={() => onPage(page - 1)}>Previous</Button><Button sm disabled={busy || (pages ? page + 1 >= pages : !more)} onClick={() => onPage(page + 1)}>Next</Button></div>;
}
export const LinkButton = ({ className, ...p }: ButtonHTMLAttributes<HTMLButtonElement>) => <button type="button" className={cx("link", className)} {...p} />;

/* ---------- Forms ---------- */
const FormErrors = createContext<Record<string, string>>({});
export type Values = Record<string, any>;
type FormProps = { onSubmit: (v: Values, submitter: string) => unknown; children: ReactNode; className?: string; guard?: boolean; error?: unknown; style?: React.CSSProperties; onEdit?: () => void };
/** Shows one message beside each wrong field and moves to the first. `guard` asks before unsaved changes are lost. */
export function Form({ onSubmit, children, className = "stack g16", guard, error, style, onEdit }: FormProps) {
  const [errors, setErrors] = useState<Record<string, string>>({}); const [dirty, setDirty] = useState(false);
  useLeaveGuard(!!guard && dirty);
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); e.stopPropagation();
    const f = e.currentTarget, bad: Record<string, string> = {}; let first: HTMLElement | null = null;
    for (const el of Array.from(f.elements) as HTMLInputElement[]) {
      if (!el.name || el.disabled || bad[el.name] || !el.willValidate && el.type !== "hidden") continue;
      const blank = el.required && el.type !== "radio" && el.type !== "checkbox" && !String(el.value).trim();
      const hiddenBlank = el.type === "hidden" && el.dataset.required === "true" && !el.value;
      if (el.checkValidity() && !blank && !hiddenBlank) continue;
      const v = el.validity;
      bad[el.name] = hiddenBlank ? "Choose one from the list." : v.valueMissing || blank ? (el.tagName === "SELECT" || el.type === "radio" ? "Choose one." : "Enter a value.") : v.rangeUnderflow || v.rangeOverflow ? "Enter a number in the allowed range." : v.tooShort ? "Enter more characters." : "Check the format.";
      first ??= el.type === "hidden" ? (el.parentElement?.querySelector("input:not([type=hidden])") as HTMLElement) : el;
    }
    setErrors(bad);
    if (first) { first.focus(); return; }
    const values: Values = Object.fromEntries(new FormData(f));
    f.querySelectorAll<HTMLInputElement>("input[type=checkbox][name]").forEach((c) => { values[c.name] = c.checked; });
    setDirty(false);
    onSubmit(values, ((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null)?.value ?? "");
  };
  return (
    <FormErrors.Provider value={errors}>
      <form noValidate className={className} style={style} onSubmit={submit} onChange={() => { setDirty(true); onEdit?.(); }}>
        {children}
        {error ? <div className="w2"><ErrorNote error={error} /></div> : null}
      </form>
    </FormErrors.Provider>
  );
}
export function useLeaveGuard(on: boolean) {
  const blocker = useBlocker(({ currentLocation, nextLocation }) => on && currentLocation.pathname !== nextLocation.pathname);
  useEffect(() => {
    if (blocker.state !== "blocked") return;
    ask({ title: "Leave without saving?", text: "The changes on this page will be lost.", yes: "Leave page", danger: true }).then((ok) => (ok ? blocker.proceed() : blocker.reset()));
  }, [blocker.state]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!on) return;
    const f = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", f); return () => window.removeEventListener("beforeunload", f);
  }, [on]);
}
export function Field({ label, hint, wide, children }: { label: string; hint?: string; wide?: boolean; children: ReactNode }) {
  const { t } = useApp(); const errors = useContext(FormErrors); const id = useId();
  const child = isValidElement(children) ? (children as ReactElement<any>) : null;
  const err = child?.props.name ? errors[child.props.name] : undefined;
  const by = [hint && `${id}h`, err && `${id}e`].filter(Boolean).join(" ") || undefined;
  return (
    <div className={cx("field", wide && "w2")}>
      <label htmlFor={id}>{t(label)}</label>
      {child ? cloneElement(child, { id, "aria-describedby": by, "aria-invalid": err ? true : undefined }) : children}
      {err && <small className="err" id={`${id}e`}><AlertTriangle size={12} aria-hidden="true" />{t(err)}</small>}
      {hint && <small id={`${id}h`}>{t(hint)}</small>}
    </div>
  );
}
export function Input({ className, placeholder, ...p }: InputHTMLAttributes<HTMLInputElement>) {
  const { t } = useApp(); return <input className={cx("in", className)} placeholder={placeholder && t(placeholder)} {...p} />;
}
export const Textarea = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement>>(function Textarea({ className, placeholder, ...p }, ref) {
  const { t } = useApp(); return <textarea ref={ref} rows={3} className={cx("in", className)} placeholder={placeholder && t(placeholder)} {...p} />;
});
/** Progress through fixed stages. */
export function Steps({ list, at }: { list: string[]; at: number }) {
  const { t } = useApp();
  return <ol className="steps">{list.map((s, i) => <li key={s} className={i < at ? "done" : ""} aria-current={i === at ? "step" : undefined}>{t(s)}</li>)}</ol>;
}
export type Opt = string | number | [string | number, string];
/** Options are translated. Use `raw` for names and other data. */
export function Select({ opts, raw, label, fit, className, ...p }: SelectHTMLAttributes<HTMLSelectElement> & { opts: readonly Opt[]; raw?: boolean; label?: string; fit?: boolean }) {
  const { t } = useApp();
  return <select className={cx("in", fit && "sel", className)} aria-label={label && t(label)} {...p}>{opts.map((o) => { const [v, l] = Array.isArray(o) ? o : [o, words(String(o))]; return <option key={v} value={v}>{raw ? l : t(l)}</option>; })}</select>;
}
export function Toggle({ label, hint, ...p }: InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  const { t } = useApp();
  return <label className="switch"><input type="checkbox" role="switch" {...p} /><span><b>{t(label)}</b>{hint && <small>{t(hint)}</small>}</span></label>;
}
export function CheckBox({ label, ...p }: InputHTMLAttributes<HTMLInputElement> & { label: ReactNode }) {
  const tx = useTx(); return <label className="check"><input type="checkbox" {...p} /><span>{tx(label)}</span></label>;
}
export function SearchBox({ value, onChange, label }: { value: string; onChange: (v: string) => void; label: string }) {
  const { t } = useApp();
  return <div className="withicon grow"><Search size={16} aria-hidden="true" /><input className="in" type="search" maxLength={100} value={value} placeholder={t(label)} aria-label={t(label)} onChange={(e) => onChange(e.target.value)} /></div>;
}
export function useDebounced<T>(value: T, ms = 300): T {
  const [v, set] = useState(value);
  useEffect(() => { const id = window.setTimeout(() => set(value), ms); return () => clearTimeout(id); }, [value, ms]);
  return v;
}
export type Choice = { id: string; label: string; sub?: string };
/** Searchable single choice. With `onSearch` the caller fetches the matches; without it the options are filtered here. */
export function Picker({ name, options, onSearch, loading, required, placeholder = "Search by name", id, onPick, initial, ...aria }: {
  name: string; options: Choice[]; onSearch?: (q: string) => void; loading?: boolean; required?: boolean; placeholder?: string; id?: string; onPick?: (c: Choice | null) => void; initial?: Choice | null;
  "aria-describedby"?: string; "aria-invalid"?: boolean;
}) {
  const { t } = useApp(); const list = useId();
  const [picked, setPicked] = useState<Choice | null>(initial ?? null); const [text, setText] = useState(initial?.label ?? ""); const [open, setOpen] = useState(false); const [at, setAt] = useState(0);
  const q = text.trim().toLowerCase();
  const show = (onSearch || picked ? options : options.filter((o) => `${o.label} ${o.sub ?? ""}`.toLowerCase().includes(q))).slice(0, 30);
  const pick = (c: Choice) => { setPicked(c); setText(c.label); setOpen(false); onPick?.(c); };
  const type = (v: string) => { setText(v); setOpen(true); setAt(0); if (picked) { setPicked(null); onPick?.(null); } onSearch?.(v); };
  const keys = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); setOpen(true); setAt((a) => Math.max(0, Math.min(show.length - 1, a + (e.key === "ArrowDown" ? (open ? 1 : 0) : -1)))); }
    else if (e.key === "Enter" && open && show[at]) { e.preventDefault(); pick(show[at]); }
    else if (e.key === "Escape" && open) { e.preventDefault(); e.stopPropagation(); setOpen(false); }
  };
  return (
    <div className="picker" onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) { setOpen(false); if (!picked) setText(""); } }}>
      <input type="hidden" name={name} value={picked?.id ?? ""} data-required={required || undefined} />
      <input id={id} className="in" role="combobox" autoComplete="off" aria-expanded={open} aria-controls={list} aria-autocomplete="list" aria-required={required} aria-activedescendant={open && show[at] ? `${list}-${at}` : undefined}
        placeholder={t(placeholder)} value={text} onFocus={() => { setOpen(true); setAt(0); }} onChange={(e) => type(e.target.value)} onKeyDown={keys} {...aria} />
      {open && <ul id={list} role="listbox" aria-label={t("Matches")}>
        {show.map((o, i) => <li key={o.id} id={`${list}-${i}`} role="option" aria-selected={i === at} onMouseDown={(e) => { e.preventDefault(); pick(o); }}>{o.label}{o.sub && <small>{o.sub}</small>}</li>)}
        {!show.length && <li role="option" aria-selected={false} aria-disabled="true" className="sec">{t(loading ? "Loading" : "Nothing matches your search.")}</li>}
      </ul>}
    </div>
  );
}

/* ---------- Dialogs. The native element keeps focus inside, closes on Escape and gives focus back. ---------- */
export function Dialog({ title, onClose, children, drawer, className, labelHidden, foot }: { title: ReactNode; onClose: () => void; children: ReactNode; drawer?: boolean; className?: string; labelHidden?: boolean; foot?: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null); const id = useId(); const tx = useTx();
  useLayoutEffect(() => { const d = ref.current!; if (!d.open) d.showModal(); return () => d.close(); }, []);
  return (
    <dialog ref={ref} className={cx(drawer && "drawer", className)} aria-labelledby={id} onCancel={(e) => { e.preventDefault(); if (e.target === ref.current) onClose(); }} onMouseDown={(e) => { if (e.target === ref.current) onClose(); }}>
      {labelHidden ? <div className="dh"><h2 className="sr" id={id}>{tx(title)}</h2><span className="grow" /><IconButton icon={X} label="Close" onClick={onClose} /></div> : <div className="dh"><h2 id={id}>{tx(title)}</h2><IconButton icon={X} label="Close" onClick={onClose} /></div>}
      {children}{foot && <div className="df">{foot}</div>}
    </dialog>
  );
}
/** A form in a side panel. Stays open and shows the message if the server refuses. */
export function FormDrawer({ title, onClose, submit = "Save", busy, error, onSubmit, children }: { title: ReactNode; onClose: () => void; submit?: string; busy?: boolean; error?: unknown; onSubmit: FormProps["onSubmit"]; children: ReactNode }) {
  return (
    <Dialog drawer title={title} onClose={onClose}>
      <Form className="" onSubmit={onSubmit}>
        <div className="db stack g16">{children}<ErrorNote error={error} /></div>
        <div className="df"><Button onClick={onClose}>Cancel</Button><Button type="submit" kind="primary" busy={busy}>{submit}</Button></div>
      </Form>
    </Dialog>
  );
}
type Ask = { title: string; text: string; yes: string; danger?: boolean };
let pushAsk: (a: Ask & { done: (ok: boolean) => void }) => void = () => undefined;
let pushToast: (s: string, bad?: boolean) => void = () => undefined;
/** Asks for confirmation. Resolves to true only when the user agrees. */
export const ask = (a: Ask) => new Promise<boolean>((done) => pushAsk({ ...a, done }));
export const toast = (s: string, bad?: boolean) => pushToast(s, bad);
export function Overlays() {
  const { t } = useApp();
  const [q, setQ] = useState<(Ask & { done: (ok: boolean) => void }) | null>(null); const [list, setList] = useState<{ id: number; s: string; bad?: boolean }[]>([]);
  useEffect(() => {
    let n = 0;
    pushAsk = setQ; pushToast = (s, bad) => { const id = ++n; setList((l) => [...l, { id, s, bad }]); window.setTimeout(() => setList((l) => l.filter((x) => x.id !== id)), bad ? 8000 : 4000); };
  }, []);
  const end = (ok: boolean) => { q?.done(ok); setQ(null); };
  return (
    <>
      {q && <Dialog title={q.title} onClose={() => end(false)} foot={<><Button onClick={() => end(false)}>Cancel</Button><Button kind={q.danger ? "danger" : "primary"} onClick={() => end(true)}>{q.yes}</Button></>}><div className="db"><p className="sec">{t(q.text)}</p></div></Dialog>}
      <div className="toasts" role="status" aria-live="polite">{list.map((x) => { const I = x.bad ? AlertTriangle : CircleCheck; return <div key={x.id} className="toast"><I size={18} aria-hidden="true" /><span>{t(x.s)}</span></div>; })}</div>
    </>
  );
}
/** Reports a failed action that has no form of its own. */
export const failed = (e: unknown) => toast((e as Error).message, true);

/** A section of a side panel that can be folded away; the choice is remembered per title. A disclosure button, so it works from the keyboard and with screen readers. */
export function Sect({ title, action, open = true, label, children }: { title: ReactNode; action?: ReactNode; open?: boolean; label?: string; children: ReactNode }) {
  const key = `micei_sect_${typeof title === "string" ? title : ""}`; const id = useId();
  const [isOpen, setOpen] = useState(() => { try { const v = localStorage.getItem(key); return v === null ? open : v === "1"; } catch { return open; } });
  const flip = () => setOpen((o) => { try { localStorage.setItem(key, o ? "0" : "1"); } catch { /* not remembered */ } return !o; });
  return (
    <section className="sect fold" aria-label={label} data-open={isOpen}>
      <button type="button" className="foldhead" aria-expanded={isOpen} aria-controls={id} onClick={flip}><h3>{title}</h3><ChevronDown size={16} aria-hidden="true" /></button>
      {action && <div className="fold-action">{action}</div>}
      <div className="fold-body" id={id} hidden={!isOpen}>{children}</div>
    </section>
  );
}
