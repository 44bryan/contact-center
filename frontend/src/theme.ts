/** Theme preferences. Stored in this browser only; nothing is sent to the server. */
export const THEMES = [
  { id: "clinical", name: "Clinical Teal", note: "The default. Navy navigation with teal actions." },
  { id: "blue", name: "Enterprise Blue", note: "A familiar corporate blue." },
  { id: "midnight", name: "Midnight Command", note: "Deep navy for wall screens and night shifts." },
  { id: "indigo", name: "Royal Indigo", note: "Indigo navigation and actions." },
  { id: "graphite", name: "Executive Graphite", note: "Neutral greys that let the figures stand out." },
  { id: "contrast", name: "High Contrast", note: "Black borders and stronger text." },
] as const;
export type ThemeId = (typeof THEMES)[number]["id"];
export type Mode = "light" | "dark" | "system";

const get = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
export const set = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* preference not remembered */ } };

export const storedTheme = (): ThemeId => THEMES.find((x) => x.id === get("micei_theme"))?.id ?? "clinical";
/** `micei_dark` is the key used before themes existed. */
export const storedMode = (): Mode => {
  const m = get("micei_mode"); if (m === "light" || m === "dark" || m === "system") return m;
  const old = get("micei_dark"); return old === "1" ? "dark" : old === "0" ? "light" : "system";
};
export const systemDark = () => typeof matchMedia === "function" && matchMedia("(prefers-color-scheme: dark)").matches;

export function applyTheme(theme: ThemeId, dark: boolean) {
  const root = document.documentElement;
  root.dataset.theme = theme;
  root.classList.toggle("dark", dark);
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", getComputedStyle(root).getPropertyValue("--rail").trim() || "#102a43");
}
