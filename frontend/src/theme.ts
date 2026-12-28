/** Themes. A signed-in person's choice is saved with their account; this browser keeps a copy for the sign-in page. */
export const THEMES = [
  { id: "micei", name: "MICEI Blue", note: "The default. Institutional cerulean on clean white." },
  { id: "graphite", name: "Neutral Graphite", note: "Clean enterprise greys that let the figures stand out." },
  { id: "contrast", name: "High Contrast", note: "Black borders and the strongest text, for low vision." },
] as const;
export type ThemeId = (typeof THEMES)[number]["id"];
export type Mode = "light" | "dark" | "system";

const get = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
export const set = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* preference not remembered */ } };

/** Eleven earlier themes were reduced to three. A saved earlier choice moves to the nearest one; nothing is lost and nobody has to choose again. */
const LEGACY: Record<string, ThemeId> = { clinical: "micei", blue: "micei", ocean: "micei", emerald: "micei", indigo: "micei", midnight: "micei", amethyst: "micei", platinum: "graphite", graphite: "graphite", champagne: "graphite", contrast: "contrast" };
export const migrateTheme = (id?: string | null): ThemeId | undefined => (id ? THEMES.find((x) => x.id === id)?.id ?? LEGACY[id] : undefined);
export const storedTheme = (): ThemeId => migrateTheme(get("micei_theme")) ?? "micei";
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
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", getComputedStyle(root).getPropertyValue("--surface").trim() || "#ffffff");
}
