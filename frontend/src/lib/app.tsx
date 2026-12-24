import { useQueryClient } from "@tanstack/react-query";
import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, getToken, setToken } from "./api";
import { setLocale } from "./format";
import { applyTheme, Mode, set as remember, storedMode, storedTheme, systemDark, ThemeId, THEMES } from "../theme";

export type User = {
  id: string; email: string; full_name: string; role: string; permissions: string[]; availability: string; mfa_enabled: boolean;
  app_mode: "demo" | "sandbox" | "production"; hospital_name: string; whatsapp_live: boolean;
  theme: string; color_mode: string; default_theme: string; must_change_password?: boolean; patient_scope?: string; pilot?: { enabled: boolean; banner: string };
};

type Lang = "en" | "fr";
type Vars = Record<string, string | number>;
type Dict = Record<string, string>;

// Tests read these to find English text that has no French yet.
const seen = new Set<string>(); const missing = new Set<string>();
if (import.meta.env.DEV) Object.assign(window, { __seen: seen, __missing: missing });

/** "Open#verb" keeps two meanings of one English word apart. */
function translate(dict: Dict | null, s: string, v?: Vars): string {
  let out = s.replace(/#\w+$/, "");
  if (import.meta.env.DEV && s) seen.add(s);
  if (dict) { if (dict[s] != null) out = dict[s]; else if (import.meta.env.DEV && /[a-z]{2}/i.test(s)) missing.add(s); }
  return v ? out.replace(/\{(\w+)\}/g, (_, k) => String(v[k] ?? "")) : out;
}

type Ctx = {
  user: User | null; loading: boolean; live: boolean; lang: Lang; dark: boolean;
  login: (email: string, password: string, otp?: string) => Promise<void>; logout: () => void; refresh: () => Promise<void>;
  can: (...perms: string[]) => boolean; t: (s: string, v?: Vars) => string; setLang: (l: Lang) => void; toggleDark: () => void;
  theme: ThemeId; mode: Mode; setTheme: (t: ThemeId) => void; setMode: (m: Mode) => void;
};
const AppContext = createContext<Ctx | null>(null);

function stored(key: string): string | null {
  try { return localStorage.getItem(key); } catch { return null; }
}
function store(key: string, value: string): void {
  try { localStorage.setItem(key, value); } catch { /* preference simply not remembered */ }
}

export function AppProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [lang, setLangState] = useState<Lang>(stored("micei_lang") === "fr" ? "fr" : "en");
  const [startFr] = useState(lang === "fr"); // wait for French only at the start, never while someone is working
  const [dict, setDict] = useState<Dict | null>(null);
  const [live, setLive] = useState(false);
  const [localTheme, setThemeState] = useState(storedTheme);
  const [localMode, setModeState] = useState(storedMode);
  // Own saved choice first, then the hospital default, then what this browser last used.
  const theme = THEMES.find((x) => x.id === (user?.theme || user?.default_theme))?.id ?? localTheme;
  const mode = (user?.color_mode as Mode) || localMode;
  const saveLook = useCallback((look: { theme?: ThemeId; color_mode?: Mode }) => {
    setUser((u) => u && { ...u, ...look });
    if (getToken()) api("/auth/me/appearance", { method: "PUT", body: look }).catch(() => { /* kept in this browser only */ });
  }, []);
  const [system, setSystem] = useState(systemDark);
  const dark = mode === "dark" || (mode === "system" && system);

  const refresh = useCallback(async () => {
    const session=getToken();
    if (!session) { setUser(null); setLoading(false); return; }
    try {
      const profile=await api<User>("/auth/me");
      if (session===getToken()) setUser(profile);
    } finally { setLoading(false); }
  }, []);

  const logout = useCallback(() => {
    if (getToken()) api("/auth/logout", { method: "POST" }).catch(() => { /* the server forgets it anyway when the token expires */ }).finally(() => setToken(null));
    setUser(null); qc.clear();
  }, [qc]);

  useEffect(() => { refresh().catch(()=>{ if(getToken()) logout(); }); }, [refresh,logout]);
  useEffect(() => {
    window.addEventListener("micei-logout", logout);
    return () => window.removeEventListener("micei-logout", logout);
  }, [logout]);
  useEffect(() => { applyTheme(theme, dark); }, [theme, dark]);
  useEffect(() => {
    const m = matchMedia("(prefers-color-scheme: dark)"), f = () => setSystem(m.matches);
    m.addEventListener("change", f); return () => m.removeEventListener("change", f);
  }, []);
  useEffect(() => { if (lang === "fr" && !dict) import("./fr").then((m) => setDict(m.FR)).catch(() => setLangState("en")); }, [lang, dict]);
  const shown: Lang = lang === "fr" && dict ? "fr" : "en";
  setLocale(shown);
  useEffect(() => { document.documentElement.lang = shown; }, [shown]);

  // Realtime: any server event simply invalidates the relevant cached queries (polling remains as a fallback).
  useEffect(() => {
    if (!user) return;
    let attempts=0;
    let ws: WebSocket | null = null;
    let closed = false;
    let timer: number | undefined;
    let figures: number | undefined;
    // Counts and charts follow the conversations, at most once every 5 seconds.
    const refreshFigures = () => { figures ??= window.setTimeout(() => { figures = undefined; for (const k of ["dashboard", "notif-count", "notifications", "waiting"]) qc.invalidateQueries({ queryKey: [k] }); }, 5000); };
    const retry = () => { if (!closed) timer = window.setTimeout(connect, Math.min(60000,2000*2**attempts++)+Math.random()*1000); };
    const connect = async () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      if(closed || !getToken())return;
      let ticket = "";
      try { ticket = (await api<{ ticket: string }>("/auth/ws-ticket", { method: "POST" })).ticket; } catch { retry(); return; }  // a one-time pass, so the sign-in never appears in the address
      if (closed) return;
      ws = new WebSocket(`${proto}://${location.host}/ws`, ["bearer",ticket]);
      ws.onopen=()=>{attempts=0; setLive(true)};
      ws.onmessage = (ev) => {
        try {
          const type = String(JSON.parse(ev.data).type || "");
          if (type.startsWith("conversation")) { qc.invalidateQueries({ queryKey: ["conversations"] }); qc.invalidateQueries({ queryKey: ["conversation"] }); refreshFigures(); }
          else if (type.startsWith("notification")) refreshFigures();
          else qc.invalidateQueries({ queryKey: ["governance"] });
        } catch { /* ignore malformed events */ }
      };
      ws.onclose = (ev) => {
        setLive(false);
        if (ev.code === 4401) api("/auth/me").catch(() => { /* a revoked session signs the person out here */ });
        retry();
      };
    };
    connect();
    return () => { closed = true; window.clearTimeout(timer); window.clearTimeout(figures); ws?.close(); };
  }, [user?.id, qc]);

  const value = useMemo<Ctx>(() => ({
    user, loading: loading || (startFr && lang === "fr" && !dict), live, lang: shown, dark, refresh, logout,
    login: async (email, password, otp) => {
      const res = await api<{ access_token: string }>("/auth/login", { body: { email, password, otp: otp || null } });
      setToken(res.access_token);
      try { await refresh(); } catch(error) { logout(); throw error; }
    },
    can: (...perms) => !!user && (user.permissions.includes("*") || perms.some((p) => user.permissions.includes(p))),
    t: (s, v) => translate(shown === "fr" ? dict : null, s, v),
    setLang: (l) => { setLangState(l); store("micei_lang", l); },
    theme, mode,
    setTheme: (v) => { setThemeState(v); remember("micei_theme", v); saveLook({ theme: v }); },
    setMode: (v) => { setModeState(v); remember("micei_mode", v); saveLook({ color_mode: v }); },
    toggleDark: () => { const v: Mode = dark ? "light" : "dark"; setModeState(v); remember("micei_mode", v); saveLook({ color_mode: v }); },
  }), [user, loading, live, lang, shown, dict, dark, theme, mode, refresh, logout, saveLook]);

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): Ctx {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
