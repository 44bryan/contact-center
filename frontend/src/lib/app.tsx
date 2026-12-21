import { useQueryClient } from "@tanstack/react-query";
import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, getToken, setToken } from "./api";

export type User = {
  id: string; email: string; full_name: string; role: string; permissions: string[]; availability: string; mfa_enabled: boolean;
  app_mode: "demo" | "sandbox" | "production"; hospital_name: string; whatsapp_live: boolean;
};

type Lang = "en" | "fr";
const FR: Record<string, string> = {
  "Main menu":"Menu principal","Close":"Fermer","Next":"Suivant","Previous":"Précédent","Filter loaded rows":"Filtrer les lignes chargées",
  "No matching rows":"Aucun résultat","Search pages":"Rechercher une page","No matching pages":"Aucune page correspondante",
  "Show password":"Afficher le mot de passe","Hide password":"Masquer le mot de passe","Availability":"Disponibilité",
  "Collapse menu":"Réduire le menu","Expand menu":"Afficher le menu","Toggle sidebar":"Afficher ou réduire le menu","Notifications":"Notifications",
  "Dark mode":"Mode sombre","Light mode":"Mode clair","Skip to content":"Aller au contenu","Retry":"Réessayer",
  "available":"disponible","busy":"occupé","away":"absent","in call":"en appel","offline":"hors ligne",
  "AI status unavailable":"État de l’IA indisponible","Offline. Check your connection.":"Hors ligne. Vérifiez votre connexion.",
  "Page unavailable for this account.":"Page indisponible pour ce compte.",
  "Overview": "Vue d'ensemble", "Executive Dashboard": "Tableau de bord", "Contact Centre": "Centre de contact",
  "Unified Inbox": "Boîte de réception", "Contact Directory": "Répertoire des contacts", "Tickets and Complaints": "Tickets et réclamations",
  "AI Management": "Gestion de l'IA", "AI Agents": "Agents IA", "AI Playground": "Bac à sable IA", "Cloud Providers": "Fournisseurs cloud",
  "AI Governance": "Gouvernance IA", "Knowledge Management": "Gestion des connaissances", "Knowledge Base": "Base de connaissances",
  "Hospital Operations": "Opérations hospitalières", "Appointments": "Rendez-vous", "Services and Pricing": "Services et tarifs",
  "Analytics and Finance": "Analyses et finances", "Cost Management": "Gestion des coûts", "Administration": "Administration",
  "Users": "Utilisateurs", "Live Calls": "Appels", "Automated Workflows": "Automatisations", "Website Chat": "Chat du site web",
  "Contact Centre Reports": "Rapports", "Backups": "Sauvegardes", "My Account": "Mon compte", "Communication": "Communication",
  "Authentication code": "Code d'authentification", "Audit Logs": "Journaux d'audit", "System Health": "État du système", "System Settings": "Paramètres",
  "Sign out": "Déconnexion", "Sign in": "Connexion", "Email": "E-mail", "Password": "Mot de passe", "Save": "Enregistrer",
  "Cancel": "Annuler", "Search": "Rechercher", "Status": "Statut", "Actions": "Actions", "Loading…": "Chargement…",
  "Nothing here yet.": "Rien à afficher pour le moment.", "Send": "Envoyer", "Take over": "Prendre en charge",
  "Return to AI": "Rendre à l'IA", "Resolve": "Résoudre", "Confirm": "Confirmer", "Refresh": "Actualiser",
  "DEMONSTRATION MODE — synthetic data, simulated integrations": "MODE DÉMONSTRATION — données synthétiques, intégrations simulées",
  "SANDBOX MODE — test traffic only": "MODE BAC À SABLE — trafic de test uniquement", "PRODUCTION": "PRODUCTION",
  "AI responses are disabled ? human agents only": "Réponses IA désactivées — agents humains uniquement",
  "AI responses are disabled — human agents only": "Réponses IA désactivées — agents humains uniquement",
  "6-digit code from your authenticator app": "Code à 6 chiffres de votre application d'authentification",
  "Your session expired. Sign in to continue.": "Votre session a expiré. Reconnectez-vous pour continuer.",
  "Français": "Français", "English": "English",
  "in_call": "en appel",
};

type Ctx = {
  user: User | null; loading: boolean; lang: Lang; dark: boolean;
  login: (email: string, password: string, otp?: string) => Promise<void>; logout: () => void; refresh: () => Promise<void>;
  can: (...perms: string[]) => boolean; t: (s: string) => string; setLang: (l: Lang) => void; toggleDark: () => void;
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
  const [dark, setDark] = useState(stored("micei_dark") === "1");

  const refresh = useCallback(async () => {
    const session=getToken();
    if (!session) { setUser(null); setLoading(false); return; }
    try {
      const profile=await api<User>("/auth/me");
      if (session===getToken()) setUser(profile);
    } finally { setLoading(false); }
  }, []);

  const logout = useCallback(() => { setToken(null); setUser(null); qc.clear(); }, [qc]);

  useEffect(() => { refresh().catch(()=>{ if(getToken()) logout(); }); }, [refresh,logout]);
  useEffect(() => {
    window.addEventListener("micei-logout", logout);
    return () => window.removeEventListener("micei-logout", logout);
  }, [logout]);
  useEffect(() => { document.documentElement.classList.toggle("dark", dark); }, [dark]);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);

  // Realtime: any server event simply invalidates the relevant cached queries (polling remains as a fallback).
  useEffect(() => {
    if (!user) return;
    let attempts=0;
    let ws: WebSocket | null = null;
    let closed = false;
    let timer: number | undefined;
    const connect = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      const session=getToken();
      if(closed || !session)return;
      ws = new WebSocket(`${proto}://${location.host}/ws`, ["bearer",session]);
      ws.onopen=()=>{attempts=0};
      ws.onmessage = (ev) => {
        try {
          const type = String(JSON.parse(ev.data).type || "");
          if (type.startsWith("conversation")) { qc.invalidateQueries({ queryKey: ["conversations"] }); qc.invalidateQueries({ queryKey: ["conversation"] }); }
          else qc.invalidateQueries({ queryKey: ["governance"] });
        } catch { /* ignore malformed events */ }
      };
      ws.onclose = () => { if (!closed) timer = window.setTimeout(connect, Math.min(60000,2000*2**attempts++)+Math.random()*1000); };
    };
    connect();
    return () => { closed = true; window.clearTimeout(timer); ws?.close(); };
  }, [user?.id, qc]);

  const value = useMemo<Ctx>(() => ({
    user, loading, lang, dark, refresh, logout,
    login: async (email, password, otp) => {
      const res = await api<{ access_token: string }>("/auth/login", { body: { email, password, otp: otp || null } });
      setToken(res.access_token);
      try { await refresh(); } catch(error) { logout(); throw error; }
    },
    can: (...perms) => !!user && (user.permissions.includes("*") || perms.some((p) => user.permissions.includes(p))),
    t: (s) => (lang === "fr" ? FR[s] ?? s : s),
    setLang: (l) => { setLangState(l); store("micei_lang", l); },
    toggleDark: () => setDark((d) => { store("micei_dark", d ? "0" : "1"); return !d; }),
  }), [user, loading, lang, dark, refresh, logout]);

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): Ctx {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
