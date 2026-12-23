/** Themes. A signed-in person's choice is saved with their account; this browser keeps a copy for the sign-in page. */
export const THEMES = [
  { id: "clinical", name: "MICEI Signature", note: "Teal navigation and actions." },
  { id: "blue", name: "MICEI Blue", note: "The default. Hospital blue navigation and actions." },
  { id: "ocean", name: "Ocean", note: "Deep sea blue with cyan." },
  { id: "emerald", name: "Emerald", note: "Calm, natural green." },
  { id: "indigo", name: "Royal Indigo", note: "Indigo navigation and actions." },
  { id: "platinum", name: "Platinum", note: "Cool slate, very restrained." },
  { id: "midnight", name: "Midnight", note: "Deep navy for wall screens and night shifts." },
  { id: "graphite", name: "Graphite", note: "Neutral greys that let the figures stand out." },
  { id: "champagne", name: "Champagne", note: "Warm charcoal with gold." },
  { id: "amethyst", name: "Amethyst", note: "Purple navigation and actions." },
  { id: "contrast", name: "High Contrast", note: "Black borders and stronger text." },
] as const;
export type ThemeId = (typeof THEMES)[number]["id"];
export type Mode = "light" | "dark" | "system";

const get = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
export const set = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* preference not remembered */ } };

export const storedTheme = (): ThemeId => THEMES.find((x) => x.id === get("micei_theme"))?.id ?? "blue";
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
