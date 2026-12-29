// Dates, numbers and money in the selected language.
let locale = "en-GB";
export const setLocale = (lang: string) => { locale = lang === "fr" ? "fr-FR" : "en-GB"; };
export const getLocale = () => locale;

type When = string | Date | null | undefined;
type Opts = Intl.DateTimeFormatOptions;

/** Server timestamps are naive UTC. */
export const utc = (iso: When): Date | null => (!iso ? null : iso instanceof Date ? iso : new Date(/Z|[+-]\d\d:\d\d$/.test(iso) ? iso : iso + "Z"));
/** Appointment times are hospital local time and must be shown exactly as stored. */
export const local = (iso: When): Date | null => (!iso ? null : iso instanceof Date ? iso : new Date(iso));

export const date = (d: Date | null, o: Opts = { day: "numeric", month: "short", year: "numeric" }) => (d ? d.toLocaleDateString(locale, o) : "–");
export const time = (d: Date | null) => (d ? d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" }) : "–");
export const when = (d: Date | null) => {
  if (!d) return "–";
  const o: Opts = { day: "numeric", month: "short" };
  if (d.getFullYear() !== new Date().getFullYear()) o.year = "numeric";
  return `${date(d, o)}, ${time(d)}`;
};
export const isToday = (d: Date | null) => !!d && d.toDateString() === new Date().toDateString();
export const minutesSince = (d: Date | null) => (d ? Math.max(0, Math.round((Date.now() - d.getTime()) / 60000)) : 0);
export const isoDay = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

export const num = (n?: number | null, o?: Intl.NumberFormatOptions) => (n == null ? "–" : n.toLocaleString(locale, o));
export const dec = (n?: number | null, d = 1) => num(n, { minimumFractionDigits: d, maximumFractionDigits: d });
export const pct = (n?: number | null) => (n == null ? "–" : `${num(n, { maximumFractionDigits: 1 })}%`);
export const xaf = (n?: number | null) => (n == null ? "–" : `${n.toLocaleString("fr-FR").replace(/\u202f/g, "\u00a0")}\u00a0FCFA`);
/** Small AI costs need more digits than ordinary money. */
export const usd = (n?: number | null) => (n == null ? "–" : `$${num(n, { minimumFractionDigits: 2, maximumFractionDigits: n !== 0 && Math.abs(n) < 1 ? 4 : 2 })}`);
const SAYS: Record<string, string> = { pilot_human_review: "safety setting, a person answers every patient message", ai_disabled: "AI replies are switched off", ai_error: "the AI had a problem", requested_human: "the patient asked for a person", medical_emergency: "possible medical emergency", media_received: "a file or voice note arrived" };
export const words = (s?: string | null) => { if (s && SAYS[s]) return SAYS[s][0].toUpperCase() + SAYS[s].slice(1); const w = String(s ?? "").replace(/_/g, " ").trim().replace(/\bai\b/gi, "AI"); return w ? w[0].toUpperCase() + w.slice(1) : ""; };
/** "24 min", "3 h", "2 d" */
export const span = (min: number) => (min < 60 ? `${min} min` : min < 1440 ? `${Math.floor(min / 60)} h` : `${Math.floor(min / 1440)} ${locale === "fr-FR" ? "j" : "d"}`);

export function saveFile(name: string, text: string, type = "text/csv;charset=utf-8") {
  const url = URL.createObjectURL(new Blob([type.startsWith("text/csv") ? "\ufeff" + text : text], { type }));
  const a = document.createElement("a");
  a.href = url; a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
/** Quotes every cell and stops a spreadsheet from running a cell as a formula. */
export const csv = (rows: (string | number | null | undefined)[][]) =>
  rows.map((r) => r.map((c) => { const s = String(c ?? ""); return `"${(typeof c === "string" && /^[=+\-@]/.test(s) ? "'" + s : s).replace(/"/g, '""')}"`; }).join(",")).join("\n");

/** Cameroon time (UTC+1, no summer time) in the format of appointment times, so the two can be compared as text. */
export const hospitalNow = () => new Date(Date.now() + 3600000).toISOString().slice(0, 19);
export const hospitalToday = () => hospitalNow().slice(0, 10);
/** Sent with a booking so that a repeated click cannot book twice. */
export const newKey = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
