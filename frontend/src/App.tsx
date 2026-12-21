import { useQuery } from "@tanstack/react-query";
import {
  Search, Bell, X, ChevronDown, Eye, EyeOff, LucideIcon,
  Activity, BarChart3, DatabaseBackup, Globe, Phone, UserCircle,
  Workflow, BookOpen, Bot, CalendarDays, Cloud, FlaskConical,
  Inbox as InboxIcon, LayoutDashboard, LogOut, Menu, Moon,
  ScrollText, Settings as SettingsIcon, ShieldCheck, Stethoscope,
  Sun, Ticket, UserCog, Users as UsersIcon, Wallet, MessageCircle,
  Megaphone, Mail, Send, Star, HeartPulse, BellRing,
  GitBranch, Award, Briefcase, Link2, ArrowRightLeft, Sparkles, Timer,
} from "lucide-react";
import {
  Component, ReactNode, lazy, Suspense,
  useRef, useEffect, FormEvent, useState,
} from "react";
import {
  BrowserRouter, Link, Navigate, NavLink,
  Route, Routes, useLocation,
} from "react-router-dom";
import { Button, ErrorText, Field, Input, Notice, Select } from "./components/ui";
import { api } from "./lib/api";
import { useApp } from "./lib/app";

/* ── Lazy page chunks ── */
const Agents             = lazy(() => import("./pages/AI").then(m => ({ default: m.Agents })));
const Governance         = lazy(() => import("./pages/AI").then(m => ({ default: m.Governance })));
const Playground         = lazy(() => import("./pages/AI").then(m => ({ default: m.Playground })));
const Providers          = lazy(() => import("./pages/AI").then(m => ({ default: m.Providers })));
const AuditLogs          = lazy(() => import("./pages/Admin").then(m => ({ default: m.AuditLogs })));
const Health             = lazy(() => import("./pages/Admin").then(m => ({ default: m.Health })));
const SettingsPage       = lazy(() => import("./pages/Admin").then(m => ({ default: m.SettingsPage })));
const Users              = lazy(() => import("./pages/Admin").then(m => ({ default: m.Users })));
const Costs              = lazy(() => import("./pages/Analytics").then(m => ({ default: m.Costs })));
const Dashboard          = lazy(() => import("./pages/Analytics").then(m => ({ default: m.Dashboard })));
const SentimentPage      = lazy(() => import("./pages/Analytics").then(m => ({ default: m.Sentiment })));
const BIAssistantPage    = lazy(() => import("./pages/Analytics").then(m => ({ default: m.BIAssistant })));
const Contacts           = lazy(() => import("./pages/Inbox").then(m => ({ default: m.Contacts })));
const Inbox              = lazy(() => import("./pages/Inbox").then(m => ({ default: m.Inbox })));
const Knowledge          = lazy(() => import("./pages/Knowledge").then(m => ({ default: m.Knowledge })));
const Account            = lazy(() => import("./pages/Extras").then(m => ({ default: m.Account })));
const Automation         = lazy(() => import("./pages/Extras").then(m => ({ default: m.Automation })));
const Backups            = lazy(() => import("./pages/Extras").then(m => ({ default: m.Backups })));
const Calls              = lazy(() => import("./pages/Extras").then(m => ({ default: m.Calls })));
const Reports            = lazy(() => import("./pages/Extras").then(m => ({ default: m.Reports })));
const WebChat            = lazy(() => import("./pages/Extras").then(m => ({ default: m.WebChat })));
const NotificationsPage  = lazy(() => import("./pages/Extras").then(m => ({ default: m.Notifications })));
const CampaignsPage      = lazy(() => import("./pages/Extras").then(m => ({ default: m.Campaigns })));
const EmailNewsletterPage= lazy(() => import("./pages/Extras").then(m => ({ default: m.EmailNewsletter })));
const WhatsAppBroadcastPage=lazy(()=> import("./pages/Extras").then(m => ({ default: m.WhatsAppBroadcasts })));
const Appointments       = lazy(() => import("./pages/Operations").then(m => ({ default: m.Appointments })));
const Services           = lazy(() => import("./pages/Operations").then(m => ({ default: m.Services })));
const Tickets            = lazy(() => import("./pages/Operations").then(m => ({ default: m.Tickets })));
const PatientFeedbackPage= lazy(() => import("./pages/Operations").then(m => ({ default: m.PatientFeedback })));
const OutreachPage       = lazy(() => import("./pages/Operations").then(m => ({ default: m.Outreach })));
const ReferralsPage      = lazy(() => import("./pages/Engagement").then(m => ({ default: m.Referrals })));
const QAScorecardsPage   = lazy(() => import("./pages/Engagement").then(m => ({ default: m.QAScorecardsPage })));
const WorkforcePage      = lazy(() => import("./pages/Engagement").then(m => ({ default: m.WorkforceManagement })));
const WorkflowBuilderPage= lazy(() => import("./pages/Engagement").then(m => ({ default: m.WorkflowBuilder })));
const IntegrationsPage   = lazy(() => import("./pages/Engagement").then(m => ({ default: m.Integrations })));
const SLAPoliciesPage    = lazy(() => import("./pages/Engagement").then(m => ({ default: m.SLAPolicies })));

/* ── Route / nav definition ── */
type NavItem = { path: string; label: string; icon: LucideIcon; perms: string[]; element: JSX.Element };
const NAV: { section: string; items: NavItem[] }[] = [
  { section: "Workspace", items: [
    { path: "/",               label: "Overview",            icon: LayoutDashboard, perms: ["dashboard.view"],              element: <Dashboard /> },
    { path: "/inbox",          label: "Inbox",               icon: InboxIcon,       perms: ["conversations.view"],          element: <Inbox /> },
    { path: "/calls",          label: "Calls",               icon: Phone,           perms: ["conversations.view"],          element: <Calls /> },
    { path: "/tickets",        label: "Tickets",             icon: Ticket,          perms: ["tickets.view"],                element: <Tickets /> },
    { path: "/notifications",  label: "Notifications",       icon: BellRing,        perms: ["conversations.view"],          element: <NotificationsPage /> }] },
  { section: "Patient Engagement", items: [
    { path: "/contacts",       label: "Contacts",            icon: UsersIcon,       perms: ["contacts.view"],               element: <Contacts /> },
    { path: "/appointments",   label: "Appointments",        icon: CalendarDays,    perms: ["appointments.view"],           element: <Appointments /> },
    { path: "/feedback",       label: "Feedback",            icon: Star,            perms: ["dashboard.view","tickets.view"],element: <PatientFeedbackPage /> },
    { path: "/referrals",      label: "Referrals",           icon: ArrowRightLeft,  perms: ["appointments.view"],           element: <ReferralsPage /> },
    { path: "/outreach",       label: "Outreach",            icon: Globe,           perms: ["appointments.view"],           element: <OutreachPage /> }] },
  { section: "Marketing", items: [
    { path: "/campaigns",      label: "Campaigns",           icon: Megaphone,       perms: ["settings.manage"],             element: <CampaignsPage /> },
    { path: "/newsletters/email",label:"Newsletters",        icon: Mail,            perms: ["settings.manage"],             element: <EmailNewsletterPage /> },
    { path: "/newsletters/whatsapp",label:"WhatsApp",        icon:Send,             perms: ["settings.manage"],             element: <WhatsAppBroadcastPage /> },
    { path: "/webchat",        label: "Web Chat",            icon: MessageCircle,   perms: ["settings.manage"],             element: <WebChat /> }] },
  { section: "AI & Automation", items: [
    { path: "/ai/agents",      label: "AI Agents",           icon: Bot,             perms: ["ai.view"],                     element: <Agents /> },
    { path: "/knowledge",      label: "Knowledge Base",      icon: BookOpen,        perms: ["knowledge.view"],              element: <Knowledge /> },
    { path: "/automation",     label: "Automation",          icon: Workflow,        perms: ["settings.manage"],             element: <Automation /> },
    { path: "/workflows",      label: "Workflows",           icon: GitBranch,       perms: ["settings.manage"],             element: <WorkflowBuilderPage /> },
    { path: "/ai/playground",  label: "Playground",          icon: FlaskConical,    perms: ["ai.playground"],               element: <Playground /> },
    { path: "/ai/providers",   label: "Providers",           icon: Cloud,           perms: ["ai.view"],                     element: <Providers /> },
    { path: "/ai/governance",  label: "Governance",          icon: ShieldCheck,     perms: ["governance.manage","ai.view"], element: <Governance /> }] },
  { section: "Analytics", items: [
    { path: "/reports",        label: "Reports",             icon: BarChart3,       perms: ["dashboard.view"],              element: <Reports /> },
    { path: "/costs",          label: "Costs",               icon: Wallet,          perms: ["costs.view"],                  element: <Costs /> },
    { path: "/sentiment",      label: "Sentiment",           icon: HeartPulse,      perms: ["dashboard.view"],              element: <SentimentPage /> },
    { path: "/workforce",      label: "Workforce",           icon: Briefcase,       perms: ["users.manage"],                element: <WorkforcePage /> },
    { path: "/qa",             label: "QA",                  icon: Award,           perms: ["dashboard.view"],              element: <QAScorecardsPage /> },
    { path: "/bi-assistant",   label: "BI Assistant",        icon: Sparkles,        perms: ["dashboard.view"],              element: <BIAssistantPage /> }] },
  { section: "Administration", items: [
    { path: "/services",       label: "Services & Pricing",  icon: Stethoscope,     perms: ["services.view"],               element: <Services /> },
    { path: "/sla",            label: "SLA Policies",        icon: Timer,           perms: ["settings.manage"],             element: <SLAPoliciesPage /> },
    { path: "/users",          label: "Users & Roles",       icon: UserCog,         perms: ["users.manage"],                element: <Users /> },
    { path: "/integrations",   label: "Integrations",        icon: Link2,           perms: ["settings.manage"],             element: <IntegrationsPage /> },
    { path: "/audit",          label: "Audit Logs",          icon: ScrollText,      perms: ["audit.view"],                  element: <AuditLogs /> },
    { path: "/health",         label: "System Health",       icon: Activity,        perms: ["health.view"],                 element: <Health /> },
    { path: "/backups",        label: "Backups",             icon: DatabaseBackup,  perms: ["settings.manage"],             element: <Backups /> },
    { path: "/settings",       label: "Settings",            icon: SettingsIcon,    perms: ["settings.manage"],             element: <SettingsPage /> },
    { path: "/account",        label: "My Account",          icon: UserCircle,      perms: [],                              element: <Account /> }] },
];

/* ── MICEI brand mark ── */
function Mark({ size = 32 }: { size?: number }) {
  const r = size / 40;
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true" style={{ flexShrink: 0, display: "block" }}>
      {/* Background tile */}
      <rect width="40" height="40" rx="10" fill="#0d9488"/>
      {/* Eye outline */}
      <path d="M6 20 C10 11, 30 11, 34 20 C30 29, 10 29, 6 20Z"
        fill="none" stroke="white" strokeWidth="2.2" strokeLinecap="round"/>
      {/* Iris */}
      <circle cx="20" cy="20" r="6.5" fill="white"/>
      {/* Pupil */}
      <circle cx="20" cy="20" r="3.8" fill="#0d9488"/>
      {/* Highlight */}
      <circle cx="22.2" cy="17.8" r="1.5" fill="white" opacity=".9"/>
      {/* Medical plus — top right corner */}
      <rect x="27" y="7"   width="2.4" height="7.5" rx="1.2" fill="white"/>
      <rect x="24.3" y="9.6" width="7.5" height="2.4" rx="1.2" fill="white"/>
    </svg>
  );
}

/* ── Error boundary ── */
class RouteBoundary extends Component<{ children: ReactNode }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    if (this.state.failed) return (
      <div style={{ padding: 32 }}>
        <Notice tone="red">Unable to display this page. <Button onClick={() => location.reload()}>Reload</Button></Notice>
      </div>
    );
    return this.props.children;
  }
}

/* ═══════════════════════════════════════════════════════════
   SHELL — authenticated app layout
   ═══════════════════════════════════════════════════════════ */
function Shell() {
  const { user, can, t, lang, setLang, dark, toggleDark, logout, refresh } = useApp();

  /* Sidebar collapsed state — persisted in localStorage */
  const [sidebarOpen, setSidebarOpen] = useState(() => {
    try { return localStorage.getItem("micei_sidebar") !== "0"; } catch { return true; }
  });
  const toggleSidebar = () => {
    const next = !sidebarOpen;
    try { localStorage.setItem("micei_sidebar", next ? "1" : "0"); } catch { /* ok */ }
    setSidebarOpen(next);
  };

  const location  = useLocation();
  const modal     = useRef<HTMLDialogElement>(null);
  const main      = useRef<HTMLElement>(null);
  const [panel, setPanel]     = useState("");
  const [search, setSearch]   = useState("");
  const [online, setOnline]   = useState(navigator.onLine);
  const [saving, setSaving]   = useState(false);
  const [failure,setFailure]  = useState<Error | null>(null);

  const gov = useQuery({
    queryKey: ["governance"],
    queryFn: () => api("/ai/governance"),
    enabled: can("ai.view","governance.manage"),
    refetchInterval: 30000,
  });
  const notifQ = useQuery({
    queryKey: ["notif-count"],
    queryFn: () => api("/notifications?limit=0&unread_only=true"),
    enabled: can("conversations.view"),
    refetchInterval: 30000,
  });
  const unreadNotifs = notifQ.data?.unread || 0;

  const openPanel = (name: string) => { setSearch(""); setPanel(name); };

  useEffect(() => { if (panel) modal.current?.showModal(); }, [panel]);
  useEffect(() => {
    modal.current?.close();
    main.current?.scrollTo(0, 0);
    main.current?.focus({ preventScroll: true });
  }, [location.key]);
  useEffect(() => {
    const up = () => setOnline(navigator.onLine);
    const kb = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && !document.querySelector("dialog[open]")) {
        e.preventDefault(); openPanel("Search");
      }
    };
    window.addEventListener("online", up); window.addEventListener("offline", up);
    window.addEventListener("keydown", kb);
    return () => {
      window.removeEventListener("online", up); window.removeEventListener("offline", up);
      window.removeEventListener("keydown", kb);
    };
  }, []);

  if (!user) return null;

  const sections = NAV
    .map(s => ({ ...s, items: s.items.filter(i => !i.perms.length || can(...i.perms)) }))
    .filter(s => s.items.length);
  const allowed  = sections.flatMap(s => s.items);
  const current  = allowed.find(i => i.path === location.pathname);
  const hasAlert = !online || gov.isError || gov.data?.ai_enabled === false;

  const setAvailability = async (av: string) => {
    setFailure(null); setSaving(true);
    try { await api("/auth/me/availability", { method: "PUT", body: { availability: av } }); await refresh(); }
    catch (err) { setFailure(err as Error); }
    finally { setSaving(false); }
  };

  /* Nav tree rendered inside sidebar or mobile drawer */
  const navTree = (
    <nav className="app-nav" aria-label={t("Main navigation")}>
      {sections.map(s => (
        <div key={s.section} className="nav-group">
          {sidebarOpen && <span className="nav-group-label">{t(s.section)}</span>}
          {s.items.map(i => (
            <NavLink key={i.path} to={i.path} end
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
              title={!sidebarOpen ? t(i.label) : undefined}
              onClick={() => modal.current?.close()}>
              <i.icon className="nav-icon" aria-hidden="true"/>
              {sidebarOpen && <span className="nav-label">{t(i.label)}</span>}
              {i.path === "/notifications" && unreadNotifs > 0 && (
                <span style={{
                  marginLeft:"auto", minWidth:18, height:18, borderRadius:9,
                  background:"var(--danger)", color:"#fff", fontSize:10, fontWeight:700,
                  display:"inline-flex", alignItems:"center", justifyContent:"center",
                  padding:"0 5px", lineHeight:1,
                }}>{unreadNotifs > 99 ? "99+" : unreadNotifs}</span>
              )}
            </NavLink>
          ))}
        </div>
      ))}
    </nav>
  );

  /* Search results */
  const results = allowed.filter(i =>
    [i.label, t(i.label)].some(l => l.toLowerCase().includes(search.trim().toLowerCase()))
  );

  const modeBanner = {
    demo:       { text: t("DEMONSTRATION MODE — synthetic data, simulated integrations"), cls: "mode-demo" },
    sandbox:    { text: t("SANDBOX MODE — test traffic only"),                            cls: "mode-sandbox" },
    production: { text: t("PRODUCTION"),                                                  cls: "mode-prod" },
  }[user.app_mode];

  return (
    <div className="app-shell">
      {/* ── Skip link ── */}
      <a className="skip-link" href="#main-content">{t("Skip to content")}</a>

      {/* ════════════════════════════════
          LEFT SIDEBAR
          ════════════════════════════════ */}
      <aside
        id="app-sidebar"
        className={`app-sidebar${sidebarOpen ? "" : " collapsed"}`}
        aria-label={t("Main navigation")}
      >
        {/* Logo — no hamburger here */}
        <div className="sidebar-brand">
          <Mark size={30}/>
          {sidebarOpen && (
            <div className="sidebar-brand-text">
              <strong>MICEI</strong>
              <span>{t("Contact Centre")}</span>
            </div>
          )}
        </div>

        {/* Navigation */}
        {navTree}
      </aside>

      {/* ════════════════════════════════
          RIGHT — topbar + page content
          ════════════════════════════════ */}
      <div className="app-body">

        {/* ── TOPBAR ── */}
        <header className="app-topbar" role="banner">

          {/* Hamburger — ALWAYS in topbar, opens/closes sidebar */}
          <button
            className="topbar-icon-btn"
            onClick={toggleSidebar}
            aria-label={t(sidebarOpen ? "Collapse menu" : "Expand menu")}
            aria-expanded={sidebarOpen}
            aria-controls="app-sidebar"
          >
            <Menu size={20}/>
          </button>

          {/* Mobile drawer trigger (shown only on small screens) */}
          <button
            className="topbar-icon-btn mobile-only"
            aria-label={t("Main menu")}
            onClick={() => openPanel("Main menu")}
          >
            <Menu size={20}/>
          </button>

          {/* Breadcrumb */}
          <nav aria-label="Breadcrumb" className="topbar-breadcrumb">
            <Link to={allowed[0].path} className="bc-root">{user.hospital_name}</Link>
            <span className="bc-sep" aria-hidden="true">/</span>
            <span className="bc-current">{current ? t(current.label) : ""}</span>
          </nav>

          <div className="topbar-spacer"/>

          {/* Global search */}
          <button
            className="topbar-search"
            onClick={() => openPanel("Search")}
            aria-label={t("Search")}
          >
            <Search size={15}/>
            <span className="ts-placeholder">{t("Search pages…")}</span>
            <kbd>⌘K</kbd>
          </button>

          {/* Agent availability */}
          <Select
            aria-label={t("Availability")}
            disabled={saving}
            className="topbar-availability"
            value={user.availability}
            onChange={e => setAvailability(e.target.value)}
          >
            {["available","busy","away","in_call","offline"].map(a =>
              <option key={a} value={a}>{t(a.replace("_"," "))}</option>
            )}
          </Select>

          {/* Notifications */}
          <button
            className="topbar-icon-btn"
            aria-label={t("Notifications")}
            onClick={() => openPanel("Notifications")}
          >
            <Bell size={18}/>
            {(hasAlert || unreadNotifs > 0) && <span className="topbar-dot" aria-hidden="true"/>}
            {unreadNotifs > 0 && <span className="sr-only">{unreadNotifs} unread</span>}
          </button>

          {/* Dark mode */}
          <button
            className="topbar-icon-btn"
            onClick={toggleDark}
            aria-label={t(dark ? "Light mode" : "Dark mode")}
          >
            {dark ? <Sun size={17}/> : <Moon size={17}/>}
          </button>

          {/* User profile */}
          <button
            className="topbar-user"
            aria-label={t("My Account")}
            onClick={() => openPanel("My Account")}
          >
            <span className="user-avatar" aria-hidden="true">
              {user.full_name.split(" ").slice(0,2).map(n => n[0]).join("")}
            </span>
            <span className="user-info">
              <span className="user-name">{user.full_name}</span>
              <span className="user-role">{user.role}</span>
            </span>
            <ChevronDown size={13} className="user-caret"/>
          </button>
        </header>

        {/* Mode banner */}
        {modeBanner && <div className={`mode-banner ${modeBanner.cls}`}>{modeBanner.text}</div>}

        {/* System alerts */}
        {!online         && <div role="alert" className="system-alert alert-red">{t("Offline. Check your connection.")}</div>}
        {gov.data?.ai_enabled === false && <div role="status" className="system-alert alert-amber">{t("AI responses are disabled — human agents only")}</div>}
        {failure         && <div role="alert" className="system-alert alert-red">{failure.message}</div>}

        {/* ── Page content ── */}
        <main
          id="main-content"
          ref={main}
          tabIndex={-1}
          className="app-content"
        >
          <RouteBoundary key={location.pathname}>
            <Suspense fallback={<PageLoading/>}>
              <Routes>
                {allowed.map(i => <Route key={i.path} path={i.path} element={i.element}/>)}
                <Route path="*" element={
                  location.pathname === "/"
                    ? <Navigate to={allowed[0].path} replace/>
                    : <div style={{ padding: 32 }}>
                        <Notice tone="amber">
                          {t("Page unavailable for this account.")}{" "}
                          <Link style={{ textDecoration:"underline" }} to={allowed[0].path}>
                            {t(allowed[0].label)}
                          </Link>
                        </Notice>
                      </div>
                }/>
              </Routes>
            </Suspense>
          </RouteBoundary>
        </main>
      </div>

      {/* ════════════════════════════════
          DIALOGS (search, notifications, account, mobile menu)
          ════════════════════════════════ */}
      <dialog
        ref={modal}
        aria-label={t(panel)}
        onClose={() => setPanel("")}
        className={panel === "Main menu" ? "mobile-nav-drawer" : "app-dialog"}
      >
        <div className="dialog-header">
          <h2>{t(panel)}</h2>
          <button className="dialog-close" aria-label={t("Close")} onClick={() => modal.current?.close()}>
            <X size={18}/>
          </button>
        </div>

        {panel === "Main menu" && (
          <nav aria-label={t("Main menu")} className="app-nav drawer-nav">
            {sections.map(s => (
              <div key={s.section} className="nav-group">
                <span className="nav-group-label">{t(s.section)}</span>
                {s.items.map(i => (
                  <NavLink key={i.path} to={i.path} end
                    className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
                    onClick={() => modal.current?.close()}>
                    <i.icon className="nav-icon" aria-hidden="true"/>
                    <span className="nav-label">{t(i.label)}</span>
                  </NavLink>
                ))}
              </div>
            ))}
          </nav>
        )}

        {panel === "Search" && (
          <div role="search">
            <Input
              autoFocus type="search"
              aria-label={t("Search pages")}
              placeholder={t("Search pages")}
              value={search}
              onChange={e => setSearch(e.target.value)}
              onKeyDown={e => { if (e.key === "Enter") modal.current?.querySelector("a")?.click(); }}
            />
            <div className="search-results">
              {results.map(i => (
                <Link key={i.path} to={i.path} className="search-result-item"
                  onClick={() => modal.current?.close()}>
                  <i.icon size={15} className="sr-icon"/>
                  {t(i.label)}
                </Link>
              ))}
              {!results.length && (
                <p className="search-empty">{t("No matching pages")}</p>
              )}
            </div>
          </div>
        )}

        {panel === "Notifications" && (
          <div className="notif-body">
            {!online && <Notice tone="red">{t("Offline. Check your connection.")}</Notice>}
            {gov.isError && <Notice tone="amber">{t("AI status unavailable")} <Button size="sm" onClick={() => gov.refetch()}>{t("Refresh")}</Button></Notice>}
            {gov.data?.ai_enabled === false && <Notice tone="red">{t("AI responses are disabled")}</Notice>}
            {online && !gov.isError && gov.data?.ai_enabled !== false && (
              <p className="notif-empty">No new notifications.</p>
            )}
          </div>
        )}

        {panel === "My Account" && (
          <div className="account-menu">
            <div className="account-identity">
              <span className="user-avatar lg">{user.full_name.split(" ").slice(0,2).map(n=>n[0]).join("")}</span>
              <div>
                <div className="account-name">{user.full_name}</div>
                <div className="account-meta">{user.role} · {user.email}</div>
              </div>
            </div>
            <Link to="/account" className="account-link" onClick={() => modal.current?.close()}>{t("My Account")}</Link>
            <button className="account-action" onClick={() => setLang(lang === "en" ? "fr" : "en")}>
              {lang === "en" ? "Français" : "English"}
            </button>
            <button className="account-action" onClick={toggleDark}>
              {dark ? <Sun size={14}/> : <Moon size={14}/>}
              {t(dark ? "Light mode" : "Dark mode")}
            </button>
            <button className="account-action danger" onClick={logout}>
              <LogOut size={14}/>
              {t("Sign out")}
            </button>
          </div>
        )}
      </dialog>
    </div>
  );
}

function PageLoading() {
  return (
    <div style={{ padding: 32, display:"flex", alignItems:"center", gap: 10, color:"var(--muted)", fontSize: 13 }}>
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
        style={{ animation:"spin .8s linear infinite" }}>
        <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/>
      </svg>
      Loading…
      <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════
   LOGIN PAGE
   ═══════════════════════════════════════════════════════════ */
function Login() {
  const [visible, setVisible]   = useState(false);
  const { login, t, lang, setLang } = useApp();
  const [email, setEmail]       = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp]           = useState("");
  const [needOtp, setNeedOtp]   = useState(false);
  const [error, setError]       = useState<Error | null>(null);
  const [expired, setExpired]   = useState(() => {
    try { return sessionStorage.getItem("micei_expired") === "1"; } catch { return false; }
  });
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setExpired(false); setError(null);
    try { sessionStorage.removeItem("micei_expired"); } catch { /* ok */ }
    try { await login(email, password, needOtp ? otp : undefined); }
    catch (err) {
      if ((err as Error).message === "mfa_required") setNeedOtp(true);
      else setError(err as Error);
    } finally { setBusy(false); }
  };

  return (
    <div className="login-shell">
      {/* ── Brand panel (left) ── */}
      <div className="login-brand-panel">
        <div className="lbp-logo">
          <Mark size={44}/>
          <div>
            <div className="lbp-name">MICEI</div>
            <div className="lbp-sub">Intelligent Contact Centre</div>
          </div>
        </div>

        <div className="lbp-art" aria-hidden="true">
          <svg viewBox="0 0 480 300" fill="none">
            {/* Concentric eye rings */}
            {Array.from({length:18},(_,i)=>(
              <ellipse key={i} cx="240" cy="150" rx={190-i*7} ry={55+i*2}
                transform={`rotate(${i*3-27} 240 150)`}
                stroke="currentColor" strokeWidth=".8" opacity={.07+i*.025}/>
            ))}
            <ellipse cx="240" cy="150" rx="78" ry="46" stroke="currentColor" strokeWidth="2" opacity=".5"/>
            <circle cx="240" cy="150" r="20" fill="currentColor" opacity=".25"/>
            <circle cx="248" cy="142" r="7" fill="currentColor" opacity=".5"/>
          </svg>
        </div>

        <div className="lbp-footer">
          <div className="lbp-hospital">Magrabi ICO Cameroon Eye Institute</div>
          <div className="lbp-desc">
            Patient communication · Appointment management · Service excellence
          </div>
        </div>
      </div>

      {/* ── Login form (right) ── */}
      <div className="login-form-panel">
        <div className="lfp-inner">
          <div className="lfp-header">
            <div>
              <div className="lfp-eyebrow">{t("Contact Centre")}</div>
              <h1 className="lfp-title">{t("Sign in")}</h1>
            </div>
            <button
              type="button"
              className="lang-toggle"
              onClick={() => setLang(lang === "en" ? "fr" : "en")}
            >
              {lang === "en" ? "Français" : "English"}
            </button>
          </div>

          <form onSubmit={submit} className="lfp-form">
            <Field label={t("Email")}>
              <Input
                type="email" autoComplete="username" required
                value={email} onChange={e => setEmail(e.target.value)}
              />
            </Field>

            <div style={{ position:"relative" }}>
              <Field label={t("Password")}>
                <Input
                  type={visible ? "text" : "password"}
                  autoComplete="current-password" required
                  style={{ paddingRight: 44 }}
                  value={password} onChange={e => setPassword(e.target.value)}
                />
              </Field>
              <button
                type="button"
                aria-label={t(visible ? "Hide password" : "Show password")}
                onClick={() => setVisible(!visible)}
                style={{
                  position:"absolute", bottom:0, right:0,
                  width:40, height:36, display:"grid", placeItems:"center",
                  color:"var(--muted)",
                }}
              >
                {visible ? <EyeOff size={15}/> : <Eye size={15}/>}
              </button>
            </div>

            {needOtp && (
              <Field label={t("Authentication code")} hint={t("6-digit code from your authenticator app")}>
                <Input
                  inputMode="numeric" autoComplete="one-time-code" autoFocus
                  pattern="[0-9]{6}" maxLength={6}
                  value={otp} onChange={e => setOtp(e.target.value)}
                />
              </Field>
            )}

            {expired && (
              <Notice tone="amber">{t("Your session expired. Sign in to continue.")}</Notice>
            )}
            {error && (
              <div role="alert" className="form-error">{error.message}</div>
            )}

            <button type="submit" className="login-btn" disabled={busy}>
              {busy ? <><Spinner/> {t("Loading…")}</> : t("Sign in")}
            </button>
          </form>

          <p className="lfp-hint">
            Demo: <code>admin@micei.local</code> / <code>ChangeMe-Demo-2026</code>
          </p>
        </div>
      </div>
    </div>
  );
}

function Spinner() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
      style={{ animation:"spin .7s linear infinite", flexShrink:0 }}>
      <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/>
    </svg>
  );
}

export default function App() {
  const { user, loading } = useApp();
  if (loading) return (
    <div style={{
      display:"flex", alignItems:"center", justifyContent:"center", height:"100vh",
      gap:12, color:"var(--muted)", fontSize:14,
    }}>
      <Mark size={28}/> Loading…
    </div>
  );
  return <BrowserRouter>{user ? <Shell/> : <Login/>}</BrowserRouter>;
}
