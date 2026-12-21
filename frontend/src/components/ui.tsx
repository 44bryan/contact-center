/**
 * MICEI Design System — UI primitives
 * Premium enterprise component library
 */
import { useApp } from "../lib/app";
import React, {
  Children, isValidElement, useRef,
  ButtonHTMLAttributes, InputHTMLAttributes,
  ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes, useState,
} from "react";

/* ─── Utility ─── */
const cx = (...parts: (string | false | null | undefined)[]) => parts.filter(Boolean).join(" ");

/* ─────────────────────────────────────────────
   Button
───────────────────────────────────────────── */
type BtnVariant = "primary" | "secondary" | "danger" | "ghost";
type BtnSize    = "sm" | "md";
type BtnProps   = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: BtnVariant; size?: BtnSize };

export function Button({ variant = "secondary", size = "md", className, ...rest }: BtnProps) {
  return (
    <button
      type="button"
      className={cx("action", variant, size === "sm" && "small", className)}
      {...rest}
    />
  );
}

/* ─────────────────────────────────────────────
   Form controls
───────────────────────────────────────────── */
export const Input    = ({ className, ...p }: InputHTMLAttributes<HTMLInputElement>) =>
  <input    className={cx("field-base", className)} {...p}/>;

export const Select   = ({ className, ...p }: SelectHTMLAttributes<HTMLSelectElement>) =>
  <select   className={cx("field-base", className)} {...p}/>;

export const Textarea = ({ className, ...p }: TextareaHTMLAttributes<HTMLTextAreaElement>) =>
  <textarea className={cx("field-base", className)} {...p}/>;

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block" style={{ fontSize: 14 }}>
      <span style={{ display:"block", fontSize:12, fontWeight:600, letterSpacing:".02em", color:"var(--ink-2)", marginBottom:5 }}>
        {label}
      </span>
      {children}
      {hint && <span style={{ display:"block", fontSize:12, color:"var(--muted)", marginTop:4 }}>{hint}</span>}
    </label>
  );
}

/* ─────────────────────────────────────────────
   Card / Panel
───────────────────────────────────────────── */
export function Card({
  title, actions, children, className,
}: {
  title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string;
}) {
  return (
    <section className={cx("panel", className)}>
      {(title || actions) && (
        <header>
          <h2>{title}</h2>
          <div className="page-actions">{actions}</div>
        </header>
      )}
      <div className="p-4">{children}</div>
    </section>
  );
}

/* ─────────────────────────────────────────────
   Badge
───────────────────────────────────────────── */
const TONE_STYLES: Record<string, { bg: string; color: string; border: string }> = {
  green:  { bg:"#f0fdf4", color:"#166534", border:"#bbf7d0" },
  red:    { bg:"#fef2f2", color:"#991b1b", border:"#fecaca" },
  amber:  { bg:"#fffbeb", color:"#92400e", border:"#fde68a" },
  blue:   { bg:"#eff6ff", color:"#1e40af", border:"#bfdbfe" },
  slate:  { bg:"#f8fafc", color:"#475569", border:"#e2e8f0" },
  teal:   { bg:"#f0fdfa", color:"#115e59", border:"#99f6e4" },
  purple: { bg:"#faf5ff", color:"#6b21a8", border:"#e9d5ff" },
};
const DARK_TONE: Record<string, { bg: string; color: string; border: string }> = {
  green:  { bg:"rgba(20,83,45,.2)",   color:"#4ade80", border:"rgba(20,83,45,.4)" },
  red:    { bg:"rgba(153,27,27,.2)",  color:"#f87171", border:"rgba(153,27,27,.4)" },
  amber:  { bg:"rgba(146,64,14,.2)",  color:"#fbbf24", border:"rgba(146,64,14,.4)" },
  blue:   { bg:"rgba(30,64,175,.2)",  color:"#93c5fd", border:"rgba(30,64,175,.4)" },
  slate:  { bg:"rgba(71,85,105,.15)", color:"#94a3b8", border:"rgba(71,85,105,.35)" },
  teal:   { bg:"rgba(13,148,136,.2)", color:"#2dd4bf", border:"rgba(13,148,136,.4)" },
  purple: { bg:"rgba(107,33,168,.2)", color:"#c084fc", border:"rgba(107,33,168,.4)" },
};
const STATUS_TONE: Record<string, string> = {
  published:"green", approved:"green", booked:"green", ok:"green", live:"green",
  resolved:"green", available:"green", active:"green",
  escalated:"red", urgent:"red", failed:"red", down:"red", disabled:"red",
  cancelled:"red", locked:"red", high:"red", deactivated:"red",
  awaiting_human:"amber", under_review:"amber", draft:"amber", simulated:"amber",
  open:"amber", in_progress:"amber", human:"amber", unknown:"amber", pending:"amber",
  ai:"blue", estimate:"blue",
  not_implemented:"slate", synthetic:"slate", inactive:"slate", low:"slate",
};

export function Badge({ children, tone }: { children: ReactNode; tone?: string }) {
  const { dark } = useApp();
  const key = tone ?? STATUS_TONE[String(children).toLowerCase().replace(/ /g,"_")] ?? "slate";
  const s   = dark ? (DARK_TONE[key] ?? DARK_TONE.slate) : (TONE_STYLES[key] ?? TONE_STYLES.slate);
  return (
    <span style={{
      display:"inline-flex", alignItems:"center",
      padding:"2px 8px",
      fontSize:11, fontWeight:600, letterSpacing:".025em", lineHeight:1.6,
      borderRadius:20, whiteSpace:"nowrap",
      background: s.bg, color: s.color,
      border:`1px solid ${s.border}`,
    }}>
      {String(children).replace(/_/g," ")}
    </span>
  );
}

/* ─────────────────────────────────────────────
   Page Header
───────────────────────────────────────────── */
export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  const { t } = useApp();
  return (
    <div className="page-hdr">
      <div>
        <h1>{t(title)}</h1>
        {subtitle && <p className="sub">{subtitle}</p>}
      </div>
      <div className="page-actions">{actions}</div>
    </div>
  );
}

/* ─────────────────────────────────────────────
   Stat Card — enterprise neutral, no decorative accents
───────────────────────────────────────────── */
export function Stat({
  label, value, hint, icon: Icon,
}: {
  label: string; value: ReactNode; hint?: string;
  tone?: string; // kept for API compat, ignored visually
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  icon?: React.ComponentType<any>;
}) {
  return (
    <div className="stat-card">
      {Icon && (
        <div className="stat-icon">
          <Icon size={14}/>
        </div>
      )}
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value ?? "—"}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  );
}

/* ─────────────────────────────────────────────
   Notice / Alert banner
───────────────────────────────────────────── */
const NOTICE_CLS: Record<string, string> = {
  amber:"notice-amber", red:"notice-red", blue:"notice-blue", green:"notice-green",
};

export function Notice({ tone = "amber", children }: { tone?: "amber"|"red"|"blue"|"green"; children: ReactNode }) {
  return (
    <div role={tone === "red" ? "alert" : "status"} className={cx("notice", NOTICE_CLS[tone])}>
      {children}
    </div>
  );
}

/* ─────────────────────────────────────────────
   Error text
───────────────────────────────────────────── */
export function ErrorText({ error }: { error: unknown }) {
  return error
    ? <p role="alert" style={{ fontSize:13, color:"var(--danger)", margin:0 }}>{(error as Error).message}</p>
    : null;
}

/* ─────────────────────────────────────────────
   QueryState — loading / error / empty wrapper
───────────────────────────────────────────── */
export function QueryState({
  q, empty, children,
}: {
  q: { isLoading: boolean; error: unknown; refetch?: () => void };
  empty?: boolean;
  children: ReactNode;
}) {
  const { t } = useApp();
  if (q.isLoading) return (
    <div role="status" style={{ padding:"24px 0" }}>
      <p style={{ fontSize:13, color:"var(--muted)", marginBottom:10 }}>{t("Loading…")}</p>
      {[1,2,3].map(i => (
        <div key={i} style={{
          height:11, borderRadius:6, background:"var(--hover)", marginBottom:8,
          animation:"skel-pulse 1.4s ease-in-out infinite", animationDelay:`${i*120}ms`,
        }}/>
      ))}
      <style>{`@keyframes skel-pulse{0%,100%{opacity:.6}50%{opacity:.2}}`}</style>
    </div>
  );
  if (q.error) return (
    <Notice tone="red">
      {(q.error as Error).message}{" "}
      {q.refetch && (
        <button style={{ textDecoration:"underline", marginLeft:6, fontWeight:600 }}
          onClick={() => q.refetch?.()}>
          {t("Retry")}
        </button>
      )}
    </Notice>
  );
  if (empty) return (
    <div role="status" style={{ padding:"40px 0", textAlign:"center", color:"var(--muted)", fontSize:13 }}>
      {t("Nothing here yet.")}
    </div>
  );
  return <>{children}</>;
}

/* ─────────────────────────────────────────────
   Table — sortable, filterable, paginated
───────────────────────────────────────────── */
function displayed(node: ReactNode): string {
  if (typeof node === "number" || typeof node === "string") return String(node);
  if (Array.isArray(node)) return node.map(displayed).join(" ");
  if (!isValidElement<{children?: ReactNode}>(node) ||
      [Button, ConfirmButton, Select, Input, Textarea].some(c => c === node.type)) return "";
  return displayed(node.props.children);
}

export function Table({ head, children }: { head: string[]; children: ReactNode }) {
  const { t, lang } = useApp();
  const [filter, setFilter] = useState("");
  const [page, setPage]     = useState(0);
  const [sort, setSort]     = useState({ index: -1, dir: 1 });
  const scroll = useRef<HTMLDivElement>(null);

  const rows     = Children.toArray(children);
  const limit    = 25;
  const cell     = (row: ReactNode, i: number) =>
    isValidElement<{children?: ReactNode}>(row) ? displayed(Children.toArray(row.props.children)[i]) : "";
  const collator = new Intl.Collator(lang, { numeric:true, sensitivity:"base" });

  const matches = filter
    ? rows.filter(r => displayed(r).toLowerCase().includes(filter.toLowerCase().trim()))
    : [...rows];
  if (sort.index >= 0) matches.sort((a,b) => sort.dir * collator.compare(cell(a,sort.index), cell(b,sort.index)));

  const last    = Math.max(0, Math.ceil(matches.length/limit)-1);
  const current = Math.min(page, last);
  const move    = (n: number) => { setPage(n); scroll.current?.scrollTo(0,0); };

  return <>
    {(rows.length > 8 || filter) && (
      <div style={{ marginBottom:12, display:"flex", flexWrap:"wrap", alignItems:"center", gap:10 }}>
        <Input type="search" style={{ maxWidth:260 }}
          value={filter} aria-label={t("Filter loaded rows")} placeholder={t("Filter loaded rows")}
          onChange={e => { setFilter(e.target.value); move(0); }}/>
        <span role="status" style={{ fontSize:12, color:"var(--muted)" }}>{matches.length} / {rows.length}</span>
      </div>
    )}
    <div className="grid-scroll" ref={scroll} tabIndex={0} role="region" aria-label={head.filter(Boolean).join(", ")}>
      <table style={{ width:"100%", borderCollapse:"collapse" }}>
        <thead>
          <tr>
            {head.map((h,i) => {
              const active   = sort.index === i;
              const sortable = h && rows.length > 1 && rows.some(r => cell(r,i));
              return (
                <th key={i} scope="col" aria-sort={active ? (sort.dir===1?"ascending":"descending") : undefined}>
                  {sortable
                    ? <button type="button"
                        style={{ display:"inline-flex", alignItems:"center", gap:3,
                          fontWeight:"inherit", fontSize:"inherit", letterSpacing:"inherit",
                          textTransform:"inherit", color:"inherit" }}
                        onClick={() => { setSort({ index:i, dir:active?-sort.dir:1 }); move(0); }}>
                        {t(h)} <span aria-hidden="true" style={{ opacity:.6 }}>{active?(sort.dir===1?"↑":"↓"):"↕"}</span>
                      </button>
                    : h ? t(h) : <span className="sr-only">{t("Actions")}</span>}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {matches.slice(current*limit, (current+1)*limit)}
          {!matches.length && (
            <tr>
              <td colSpan={head.length}
                style={{ textAlign:"center", color:"var(--muted)", padding:"32px 0", fontSize:13 }}>
                {t("No matching rows")}
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
    {last > 0 && (
      <div style={{ marginTop:12, display:"flex", alignItems:"center", justifyContent:"flex-end", gap:10, fontSize:13, color:"var(--muted)" }}>
        <Button size="sm" disabled={!current} onClick={() => move(current-1)}>{t("Previous")}</Button>
        <span aria-live="polite">{current+1} / {last+1}</span>
        <Button size="sm" disabled={current===last} onClick={() => move(current+1)}>{t("Next")}</Button>
      </div>
    )}
  </>;
}

/* ─────────────────────────────────────────────
   Tabs
───────────────────────────────────────────── */
export function Tabs<T extends string>({
  tabs, value, onChange,
}: {
  tabs: readonly T[]; value: T; onChange: (t: T) => void;
}) {
  return (
    <div role="group" className="tab-row">
      {tabs.map(tab => (
        <button key={tab} type="button" aria-pressed={tab === value}
          className="tab-btn" onClick={() => onChange(tab)}>
          {tab}
        </button>
      ))}
    </div>
  );
}

/* ─────────────────────────────────────────────
   ConfirmButton — with native dialog
───────────────────────────────────────────── */
export function ConfirmButton({
  label, message, onConfirm, variant = "secondary", size = "sm", disabled,
}: {
  label: string; message: string; onConfirm: () => void;
  variant?: BtnVariant; size?: BtnSize; disabled?: boolean;
}) {
  const modal = useRef<HTMLDialogElement>(null);
  const { t } = useApp();
  return <>
    <Button variant={variant} size={size} disabled={disabled} onClick={() => modal.current?.showModal()}>
      {t(label)}
    </Button>
    <dialog ref={modal} aria-label={t(label)}>
      <h3 style={{ fontSize:16, fontWeight:650, marginBottom:8 }}>{t(label)}</h3>
      <p style={{ fontSize:14, color:"var(--ink-2)", marginBottom:24, lineHeight:1.6 }}>{message}</p>
      <div style={{ display:"flex", justifyContent:"flex-end", gap:8 }}>
        <Button onClick={() => modal.current?.close()}>{t("Cancel")}</Button>
        <Button disabled={disabled} variant={variant === "danger" ? "danger" : "primary"}
          onClick={() => { modal.current?.close(); onConfirm(); }}>
          {t("Confirm")}
        </Button>
      </div>
    </dialog>
  </>;
}
