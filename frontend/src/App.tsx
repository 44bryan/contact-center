import { useQuery } from "@tanstack/react-query";
import {
  Activity, ClipboardCheck, ClipboardList, Palette, RadioTower, ArrowRightLeft, Award, BarChart3, Bell, BookOpen, Bot, Briefcase, CalendarDays, Check, ChevronDown, Cloud, DatabaseBackup, Eye, EyeOff, Glasses,
  FlaskConical, GitBranch, Globe, HeartPulse, Inbox as InboxIcon, LayoutDashboard, Link2, Lock, LogOut, LucideIcon, Mail, Megaphone, Menu, MessageCircle, Moon,
  PanelLeft, Phone, RefreshCw, FileLock2, ScrollText, Search, Send, Settings as SettingsIcon, ShieldCheck, Sparkles, Star, Stethoscope, Sun, Ticket, Timer, User, UserCircle,
  UserCog, Users as UsersIcon, Wallet, WifiOff, Workflow, AlertTriangle, FileText,
} from "lucide-react";
import { ChangePasswordForm } from "./components/password";
import { Component, lazy, ReactNode, Suspense, useEffect, useRef, useState } from "react";
import { createBrowserRouter, Link, Navigate, NavLink, Route, RouterProvider, Routes, useLocation, useNavigate } from "react-router-dom";
import { Badge, Button, Dialog, failed, Field, Form, IconButton, Input, Note, Overlays, Select, Skeleton, State, toast, useDebounced, Values } from "./components/ui";
import { Institution, Mark, Wordmark } from "./components/brand";
import { api } from "./lib/api";
import { useApp } from "./lib/app";

/* ── Lazy page chunks ── */
const DesignSystemPage   = lazy(() => import("./pages/DesignSystem").then(m => ({ default: m.DesignSystem })));
const Appearance         = lazy(() => import("./pages/Appearance").then(m => ({ default: m.Appearance })));
const Wallboard         = lazy(() => import("./pages/Wallboard").then(m => ({ default: m.Wallboard })));
const CommandCentre      = lazy(() => import("./pages/Command").then(m => ({ default: m.CommandCentre })));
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
const Tasks              = lazy(() => import("./pages/Tasks").then(m => ({ default: m.Tasks })));
const Contacts           = lazy(() => import("./pages/Inbox").then(m => ({ default: m.Contacts })));
const EmailPage          = lazy(() => import("./pages/Email").then(m => ({ default: m.EmailPage })));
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
const WhatsAppTemplatesPage=lazy(()=> import("./pages/WhatsAppTemplates").then(m => ({ default: m.WhatsAppTemplates })));
const WhatsAppBroadcastPage=lazy(()=> import("./pages/Extras").then(m => ({ default: m.WhatsAppBroadcasts })));
const Appointments       = lazy(() => import("./pages/Operations").then(m => ({ default: m.Appointments })));
const Services           = lazy(() => import("./pages/Operations").then(m => ({ default: m.Services })));
const Tickets            = lazy(() => import("./pages/Operations").then(m => ({ default: m.Tickets })));
const SurveysPage = lazy(() => import("./pages/Surveys").then(m => ({ default: m.Surveys })));
const PatientFeedbackPage= lazy(() => import("./pages/Operations").then(m => ({ default: m.PatientFeedback })));
const OutreachPage       = lazy(() => import("./pages/Operations").then(m => ({ default: m.Outreach })));
const CalendarPage       = lazy(() => import("./pages/Calendar").then(m => ({ default: m.MessageCalendar })));
const SurgeryPage        = lazy(() => import("./pages/Surgery").then(m => ({ default: m.Surgery })));
const OpticalPage        = lazy(() => import("./pages/Optical").then(m => ({ default: m.Optical })));
const ReferralsPage      = lazy(() => import("./pages/Engagement").then(m => ({ default: m.Referrals })));
const QAScorecardsPage   = lazy(() => import("./pages/Quality").then(m => ({ default: m.QAScorecardsPage })));
const MySchedulePage    = lazy(() => import("./pages/Workforce").then(m => ({ default: m.MySchedule })));
const GovernancePage     = lazy(() => import("./pages/Governance").then(m => ({ default: m.Governance })));
const WorkforcePage      = lazy(() => import("./pages/Workforce").then(m => ({ default: m.WorkforceManagement })));
const WorkflowBuilderPage= lazy(() => import("./pages/Workflows").then(m => ({ default: m.WorkflowBuilder })));
const IntegrationsPage   = lazy(() => import("./pages/Engagement").then(m => ({ default: m.Integrations })));
const SLAPoliciesPage    = lazy(() => import("./pages/Targets").then(m => ({ default: m.SLAPolicies })));

/* ── Route / nav definition ── */
/** Needs one of `perms`. `also` lists a second group when the page API asks for another permission. */
type NavItem = { path: string; label: string; icon: LucideIcon; perms: string[]; also?: string[]; element: JSX.Element };
const NAV: { section: string; items: NavItem[] }[] = [
  { section: "Workspace", items: [
    { path: "/",               label: "Overview",            icon: LayoutDashboard, perms: ["dashboard.view"],              element: <Dashboard /> },
    { path: "/command",        label: "Command Centre",      icon: RadioTower,      perms: ["conversations.view"], element: <CommandCentre /> },
    { path: "/inbox",          label: "Inbox",               icon: InboxIcon,       perms: ["conversations.view"],          element: <Inbox /> },
    { path: "/email",          label: "Email",               icon: Mail,            perms: ["conversations.reply"],         element: <EmailPage /> },
    { path: "/calls",          label: "Calls",               icon: Phone,           perms: ["conversations.view"],          element: <Calls /> },
    { path: "/tickets",        label: "Tickets",             icon: Ticket,          perms: ["tickets.view"],                element: <Tickets /> },
    { path: "/tasks",          label: "Follow-ups",          icon: ClipboardCheck,  perms: ["tasks.view"],                  element: <Tasks /> },
    { path: "/notifications",  label: "Notifications",       icon: Bell,            perms: [],          element: <NotificationsPage /> }] },
  { section: "Patient Engagement", items: [
    { path: "/contacts",       label: "Contacts",            icon: UsersIcon,       perms: ["contacts.view"],               element: <Contacts /> },
    { path: "/appointments",   label: "Appointments",        icon: CalendarDays,    perms: ["appointments.view"],           element: <Appointments /> },
    { path: "/feedback",       label: "Feedback",            icon: Star,            perms: ["dashboard.view","tickets.view"],element: <PatientFeedbackPage /> },
    { path: "/surgery",        label: "Surgery status",      icon: ClipboardList,   perms: ["appointments.view"],           element: <SurgeryPage /> },
    { path: "/optical",        label: "Optical shop",        icon: Glasses,         perms: ["appointments.view"],           element: <OpticalPage /> },
    { path: "/referrals",      label: "Referrals",           icon: ArrowRightLeft,  perms: ["appointments.view"],           element: <ReferralsPage /> },
    { path: "/outreach",       label: "Outreach",            icon: Globe,           perms: ["appointments.view"], also: ["dashboard.view","settings.manage"],           element: <OutreachPage /> }] },
  { section: "Marketing", items: [
    { path: "/calendar",       label: "Message calendar",    icon: CalendarDays,    perms: ["campaigns.view"],              element: <CalendarPage /> },
    { path: "/campaigns",      label: "Campaigns",           icon: Megaphone,       perms: ["settings.manage"],             element: <CampaignsPage /> },
    { path: "/surveys",        label: "Surveys",             icon: ClipboardList,   perms: ["campaigns.view","campaigns.manage","settings.manage"], element: <SurveysPage /> },
    { path: "/newsletters/email",label:"Newsletters",        icon: Mail,            perms: ["settings.manage"],             element: <EmailNewsletterPage /> },
    { path: "/newsletters/whatsapp",label:"WhatsApp",        icon:Send,             perms: ["settings.manage"],             element: <WhatsAppBroadcastPage /> },
    { path: "/whatsapp-templates", label: "WhatsApp Templates", icon: FileText, perms: ["whatsapp_templates.view","whatsapp_templates.manage","settings.manage"], element: <WhatsAppTemplatesPage /> },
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
    { path: "/workforce",      label: "Workforce",           icon: Briefcase,       perms: ["workforce.view"],              element: <WorkforcePage /> },
    { path: "/my-schedule",   label: "My schedule",         icon: CalendarDays,    perms: ["conversations.reply"],         element: <MySchedulePage /> },
    { path: "/qa",             label: "QA",                  icon: Award,           perms: ["qa.view","qa.view_own","qa.manage"], element: <QAScorecardsPage /> },
    { path: "/bi-assistant",   label: "BI Assistant",        icon: Sparkles,        perms: ["dashboard.view"],              element: <BIAssistantPage /> }] },
  { section: "Administration", items: [
    { path: "/services",       label: "Services & Pricing",  icon: Stethoscope,     perms: ["services.view"],               element: <Services /> },
    { path: "/sla",            label: "SLA Policies",        icon: Timer,           perms: ["settings.manage","sla.supervise","dashboard.view"], element: <SLAPoliciesPage /> },
    { path: "/users",          label: "Users & Roles",       icon: UserCog,         perms: ["users.manage"],                element: <Users /> },
    { path: "/integrations",   label: "Integrations",        icon: Link2,           perms: ["settings.manage"],             element: <IntegrationsPage /> },
    { path: "/data-governance", label: "Data governance",   icon: FileLock2,       perms: ["governance.manage"],           element: <GovernancePage /> },
    { path: "/audit",          label: "Audit Logs",          icon: ScrollText,      perms: ["audit.view"],                  element: <AuditLogs /> },
    { path: "/health",         label: "System Health",       icon: Activity,        perms: ["health.view"],                 element: <Health /> },
    { path: "/backups",        label: "Backups",             icon: DatabaseBackup,  perms: ["settings.manage"],             element: <Backups /> },
    { path: "/settings",       label: "Settings",            icon: SettingsIcon,    perms: ["settings.manage"],             element: <SettingsPage /> },
    { path: "/design-system", label: "Design system",     icon: Palette,         perms: ["settings.manage"],             element: <DesignSystemPage /> },
    { path: "/appearance",     label: "Appearance",          icon: Palette,         perms: [],                              element: <Appearance /> },
    { path: "/account",        label: "My Account",          icon: UserCircle,      perms: [],                              element: <Account /> }] },
];

/* ── Shell ── */
const FLAT = NAV.flatMap((s) => s.items.map((i) => ({ ...i, section: s.section })));
const read = (k: string) => { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch { return null; } };
const write = (k: string, v: unknown) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* preference not remembered */ } };
const initials = (n: string) => { const p = n.split(" ").filter(Boolean); return [p[0], p.length > 1 ? p[p.length - 1] : ""].map((x) => x?.[0] ?? "").join("").toUpperCase(); };

class RouteBoundary extends Component<{ children: ReactNode }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    if (!this.state.failed) return this.props.children;
    return <div className="page"><section className="panel"><State icon={AlertTriangle} color="var(--urgent-ink)" title="This page stopped working" text="Reload the page. If it happens again, tell your administrator." action={<Button icon={RefreshCw} onClick={() => location.reload()}>Reload</Button>} /></section></div>;
  }
}

type Counts = Record<string, number | undefined>;
function Rail({ counts, sections, onNavigate, extra }: { counts: Counts; sections: typeof NAV; onNavigate?: () => void; extra?: React.ReactNode }) {
  const { t } = useApp(); const { pathname } = useLocation(); const nav = useRef<HTMLElement>(null);
  const [closed, setClosed] = useState<Record<string, boolean>>(() => read("micei_nav") ?? {});
  // Tooltip for the collapsed rail. The rail clips its overflow, so it is positioned with fixed coordinates.
  const [tip, setTip] = useState<{ label: string; top: number; left: number } | null>(null); const tipTimer = useRef(0);
  const showTip = (e: React.SyntheticEvent<HTMLElement>, label: string) => { window.clearTimeout(tipTimer.current); const r = e.currentTarget.getBoundingClientRect(); setTip({ label, top: r.top + r.height / 2, left: r.right }); };
  const hideTip = () => { tipTimer.current = window.setTimeout(() => setTip(null), 120); };
  useEffect(() => { if (!tip) return; const k = (e: KeyboardEvent) => { if (e.key === "Escape") setTip(null); }; document.addEventListener("keydown", k); return () => document.removeEventListener("keydown", k); }, [!!tip]);
  const active = sections.find((s) => s.items.some((i) => i.path === pathname))?.section;
  const shut = (s: string) => (closed[s] ?? NAV.findIndex((n) => n.section === s) > 1) && s !== active;
  // Bring the current page into view. Set scrollTop directly so nothing else moves.
  useEffect(() => { const n = nav.current, c = n?.querySelector<HTMLElement>("[aria-current]"); if (n && c && c.getBoundingClientRect().bottom > n.getBoundingClientRect().bottom) n.scrollTop = c.offsetTop - n.clientHeight / 2; }, [pathname]);
  return (
    <div className="rail">
      <div className="brand"><Mark /><span><Wordmark /><small>{t("Contact Centre")}</small></span></div>
      <nav ref={nav} aria-label={t("Main")} onScroll={() => setTip(null)}>
        {sections.map((s) => (
          <div key={s.section} className="navgroup">
            <button type="button" className="navhead" aria-expanded={!shut(s.section)} onClick={() => { const next = { ...closed, [s.section]: !shut(s.section) }; setClosed(next); write("micei_nav", next); }}>{t(s.section)}<ChevronDown size={14} aria-hidden="true" /></button>
            <ul style={shut(s.section) ? { display: "none" } : undefined}>
              {s.items.map((i) => (
                <li key={i.path}><NavLink to={i.path} end className="navlink" onClick={onNavigate} onMouseEnter={(e) => showTip(e, t(i.label))} onFocus={(e) => showTip(e, t(i.label))} onMouseLeave={hideTip} onBlur={hideTip}>
                  <i.icon size={18} strokeWidth={1.75} aria-hidden="true" /><span>{t(i.label)}</span>
                  {!!counts[i.path] && <span className="count">{counts[i.path]}<span className="sr"> {t(i.path === "/inbox" ? "waiting" : "unread")}</span></span>}
                </NavLink></li>
              ))}
            </ul>
          </div>
        ))}
      </nav>
      <div className="railfoot">{extra}<Institution /></div>
      {tip && <div className="railtip" aria-hidden="true" style={{ top: tip.top, left: tip.left }} onMouseEnter={() => window.clearTimeout(tipTimer.current)} onMouseLeave={hideTip}><span>{tip.label}</span></div>}
    </div>
  );
}

function Finder({ allowed, onClose }: { allowed: typeof FLAT; onClose: () => void }) {
  const { t, can } = useApp(); const go = useNavigate();
  const [text, setText] = useState(""); const q = useDebounced(text.trim(), 250);
  const people = useQuery({ queryKey: ["find-contacts", q], queryFn: () => api(`/contacts?limit=5&q=${encodeURIComponent(q)}`), enabled: q.length > 1 && can("contacts.view") });
  const pages = allowed.filter((i) => [i.label, t(i.label)].some((l) => l.toLowerCase().includes(text.trim().toLowerCase()))).slice(0, 6);
  const found = q && text.trim() ? people.data?.items ?? [] : [];
  const open = (to: string) => { onClose(); go(to); };
  return (
    <Dialog title="Search" labelHidden className="cmd" onClose={onClose}>
      <form role="search" onSubmit={(e) => { e.preventDefault(); if (pages[0]) open(pages[0].path); else if (found[0]) open(`/contacts?id=${found[0].id}`); }}>
        <div className="withicon"><Search size={20} aria-hidden="true" /><input autoFocus className="in" type="search" maxLength={100} value={text} aria-label={t("Search patients or pages")} placeholder={t("Search patients or pages")} onChange={(e) => setText(e.target.value)} /></div>
      </form>
      <ul>
        {pages.map((i) => <li key={i.path}><button type="button" onClick={() => open(i.path)}><i.icon size={18} strokeWidth={1.75} aria-hidden="true" /><span>{t(i.label)}</span><span className="end mut small">{t(i.section)}</span></button></li>)}
        {found.map((c: any) => <li key={c.id}><button type="button" onClick={() => open(`/contacts?id=${c.id}`)}><User size={18} strokeWidth={1.75} aria-hidden="true" /><span>{c.display_name || c.phone}</span><span className="end mut small num">{c.phone}</span></button></li>)}
        {!pages.length && !found.length && <li className="mut" style={{ padding: 14 }}>{t(people.isFetching ? "Loading" : "Nothing matches your search.")}</li>}
      </ul>
    </Dialog>
  );
}

const AVAILABILITY: [string, string][] = [["available", "Available"], ["busy", "Busy"], ["away", "Away"], ["in_call", "In a call"], ["offline", "Offline"]];

function Shell() {
  const { user, can, t, lang, setLang, dark, toggleDark, logout, refresh, live } = useApp();
  const location = useLocation(); const go = useNavigate(); const main = useRef<HTMLElement>(null); const first = useRef(true);
  const [compact, setCompact] = useState(() => { try { return localStorage.getItem("micei_sidebar") === "0"; } catch { return false; } });
  // The inbox needs the width: on screens under 1700 px the menu starts collapsed there, as an icon rail. One click opens it.
  // iOS Safari keeps the layout viewport full height while the keyboard is open; follow the visual viewport so the reply box stays visible.
  useEffect(() => {
    const v = window.visualViewport; if (!v) return;
    const f = () => {
      const root = document.documentElement;
      root.style.setProperty("--vvh", `${Math.round(v.height)}px`);
      // Where the visible part starts. A phone browser may slide the visible area down when the keyboard opens; the app follows it,
      // so the reply box stays directly above the keyboard instead of at the top of the screen.
      root.style.setProperty("--vvt", `${Math.round(v.offsetTop)}px`);
      const el = document.activeElement as HTMLElement | null;
      const typing = !!el && (el.tagName === "TEXTAREA" || (el.tagName === "INPUT" && !["checkbox", "radio", "button", "submit", "file"].includes((el as HTMLInputElement).type)) || el.isContentEditable);
      const isKbd = window.innerWidth <= 720 && typing && (v.height < screen.height - 120 || v.height < window.innerHeight - 120 || v.offsetTop > 0 || window.innerHeight < screen.height * 0.75);
      root.classList.toggle("kbd", isKbd);
      if (isKbd) {
        // Scroll messages to the bottom so the latest text is visible above the composer
        const log = document.querySelector(".pane.thread .log");
        if (log) requestAnimationFrame(() => log.scrollTo(0, log.scrollHeight));
      }
    };
    const onFocus = () => setTimeout(f, 120);
    document.addEventListener("focusin", onFocus); document.addEventListener("focusout", onFocus);
    f(); v.addEventListener("resize", f); v.addEventListener("scroll", f);
    return () => { v.removeEventListener("resize", f); v.removeEventListener("scroll", f); document.removeEventListener("focusin", onFocus); document.removeEventListener("focusout", onFocus); };
  }, []);
  const [wide, setWide] = useState(false); const [narrow, setNarrow] = useState(() => window.innerWidth < 1700);
  useEffect(() => { const f = () => setNarrow(window.innerWidth < 1700); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  const [panel, setPanel] = useState<"" | "nav" | "find">(""); const [menu, setMenu] = useState(false); const pop = useRef<HTMLSpanElement>(null);
  const [online, setOnline] = useState(navigator.onLine); const [saving, setSaving] = useState(false);

  const restricted = !!user?.patient_scope && !["all", "demo"].includes(user.patient_scope);
  const inScope = (path: string) => !restricted || ["/", "/inbox", "/account", "/appearance"].includes(path);
  const gov = useQuery({ queryKey: ["governance"], queryFn: () => api("/ai/governance"), enabled: can("ai.view", "governance.manage"), refetchInterval: 30000 });
  const notif = useQuery({ queryKey: ["notif-count"], queryFn: () => api("/notifications?limit=1&unread_only=true"), enabled: !!user && !restricted, refetchInterval: 30000 });
  const waiting = useQuery({ queryKey: ["waiting", "count"], queryFn: () => api("/conversations?status=needs_human&limit=1"), enabled: can("conversations.view"), refetchInterval: 30000 });
  const counts: Counts = { "/inbox": waiting.data?.total, "/notifications": notif.data?.unread };

  const sections = NAV.map((s) => ({ ...s, items: s.items.filter((i) => inScope(i.path) && (!i.perms.length || can(...i.perms)) && (!i.also || can(...i.also))) })).filter((s) => s.items.length);
  const allowed = FLAT.filter((i) => inScope(i.path) && (!i.perms.length || can(...i.perms)) && (!i.also || can(...i.also)));
  const known = FLAT.find((i) => i.path === location.pathname), current = allowed.find((i) => i.path === location.pathname);
  const title = t(known?.label ?? "Page not found");
  const autoCompact = location.pathname === "/inbox" && narrow && !wide, isCompact = autoCompact || (compact && !(location.pathname === "/inbox" && wide));

  useEffect(() => { document.title = `${title} · MICEI Connect AI`; }, [title]);
  useEffect(() => {
    setPanel(""); setMenu(false);
    if (first.current) { first.current = false; return; }
    main.current?.scrollTo(0, 0); main.current?.focus({ preventScroll: true });
  }, [location.pathname]);
  useEffect(() => {
    const net = () => setOnline(navigator.onLine);
    const key = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && !document.querySelector("dialog[open]")) { e.preventDefault(); setPanel("find"); }
      if (e.key === "Escape") setMenu(false);
    };
    const away = (e: MouseEvent) => { if (!pop.current?.contains(e.target as Node)) setMenu(false); };
    window.addEventListener("online", net); window.addEventListener("offline", net); window.addEventListener("keydown", key); window.addEventListener("mousedown", away);
    return () => { window.removeEventListener("online", net); window.removeEventListener("offline", net); window.removeEventListener("keydown", key); window.removeEventListener("mousedown", away); };
  }, []);
  if (!user) return null;

  const setAvailability = async (availability: string) => {
    setSaving(true);
    try { await api("/auth/me/availability", { method: "PUT", body: { availability } }); await refresh(); toast("Availability updated"); } catch (e) { failed(e); } finally { setSaving(false); }
  };
  const tabs = ["/", "/inbox", "/calls", "/tickets"].map((p) => allowed.find((i) => i.path === p)).filter((x) => !!x);
  return (
    <>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); main.current?.focus(); }}>{t("Skip to content")}</a>
      <div className={isCompact ? "app compact" : "app"}>
        <Rail counts={counts} sections={sections} />
        <div className="col">
          {user.pilot?.enabled && <div className="pilotbar" role="status">{user.pilot.banner}</div>}
          <header className="bar">
            <span className="only-m"><IconButton icon={Menu} label="Open menu" onClick={() => setPanel("nav")} /></span>
            <span className="hide-m"><IconButton icon={PanelLeft} label={isCompact ? "Expand menu" : "Collapse menu"} onClick={() => { if (location.pathname === "/inbox" && narrow) { setWide(isCompact); return; } const c = !compact; setCompact(c); try { localStorage.setItem("micei_sidebar", c ? "0" : "1"); } catch { /* not remembered */ } }} /></span>
            <h1 className="trunc">{title}</h1><span className="conn" role="status">{online && live ? <span className="sr">{t("Connected")}</span> : online ? <span className="row g4 small sec"><RefreshCw size={14} aria-hidden="true" />{t("Connecting")}</span> : <span className="row g4 small sec"><WifiOff size={14} aria-hidden="true" />{t("Offline")}</span>}</span>
            {user.app_mode !== "production" && <span className="hide-m"><Badge tone="warn">{user.app_mode === "demo" ? "Demo data" : "Test mode"}</Badge></span>}
            <span className="row end">
              <button type="button" className="searchbtn hide-m" onClick={() => setPanel("find")}><Search size={16} aria-hidden="true" /><span className="trunc">{t("Search patients or pages")}</span><kbd>Ctrl K</kbd></button>
              <span className="only-m"><IconButton icon={Search} label="Search patients or pages" onClick={() => setPanel("find")} /></span>
              <IconButton icon={Bell} label="Notifications" onClick={() => go("/notifications")}>{!!notif.data?.unread && <i />}</IconButton>
              <span className="pop" ref={pop}>
                <button type="button" className="row" aria-expanded={menu} onClick={() => setMenu(!menu)}><span className="avatar" aria-hidden="true">{initials(user.full_name)}<i className={`pres ${user.availability}`} /></span><span className="sr">{t("Your account")}, {t(AVAILABILITY.find((a) => a[0] === user.availability)?.[1] ?? "Available")}</span><ChevronDown size={14} aria-hidden="true" className="hide-m" /></button>
                {menu && <div className="popbox down acct" role="group" aria-label={t("Your account")}>
                  <div className="who"><b className="trunc">{user.full_name}</b><span className="small sec trunc">{user.email}</span></div>
                  <p className="grp">{t("Your availability")}</p>
                  {AVAILABILITY.map(([v, l]) => <button key={v} type="button" aria-pressed={user.availability === v} disabled={saving || !online} onClick={() => { setAvailability(v); }}><i className={`pres ${v}`} aria-hidden="true" />{t(l)}{user.availability === v && <Check size={14} aria-hidden="true" className="tick" />}</button>)}
                  <hr />
                  <p className="grp">{t("Language")}</p>
                  {(["en", "fr"] as const).map((l) => <button key={l} type="button" lang={l} aria-pressed={lang === l} onClick={() => setLang(l)}>{l === "en" ? "English" : "Français"}{lang === l && <Check size={14} aria-hidden="true" className="tick" />}</button>)}
                  <hr />
                  <button type="button" onClick={() => go("/account")}><User size={16} aria-hidden="true" />{t("My Account")}</button>
                  <button type="button" onClick={() => go("/appearance")}><Palette size={16} aria-hidden="true" />{t("Appearance")}</button>
                  <button type="button" onClick={() => { toggleDark(); setMenu(false); }}>{dark ? <Sun size={16} aria-hidden="true" /> : <Moon size={16} aria-hidden="true" />}{t(dark ? "Use light theme" : "Use dark theme")}</button>
                  <button type="button" onClick={logout}><LogOut size={16} aria-hidden="true" />{t("Sign out")}</button></div>}
              </span>
            </span>
          </header>
          {!online && <div className="banner" role="alert" style={{ background: "var(--urgent-soft)", color: "var(--urgent-ink)" }}><WifiOff size={18} aria-hidden="true" />{t("You are offline. Changes are not saved until the connection returns.")}</div>}
          {gov.data?.ai_enabled === false && <div className="banner" role="status" style={{ background: "var(--wait-soft)", color: "var(--wait-ink)" }}><Bot size={18} aria-hidden="true" />{t("AI replies are off. Staff must answer every new conversation.")}</div>}
          <main className="content" id="main" ref={main} tabIndex={-1}>
            <RouteBoundary key={location.pathname}>
              <Suspense fallback={<div className="page"><section className="panel"><Skeleton /></section></div>}>
                <Routes>
                  {allowed.map((i) => <Route key={i.path} path={i.path} element={<div className={i.path === "/inbox" ? "page full" : "page"}>{i.element}</div>} />)}
                  <Route path="*" element={!current && location.pathname === "/" ? <Navigate to={allowed[0].path} replace /> : (
                    <div className="page"><section className="panel">{known
                      ? <State icon={Lock} title="You cannot open this page" text="Ask an administrator if you need access." action={<Link className="btn" to="/account">{t("Go to My Account")}</Link>} />
                      : <State icon={Search} title="Page not found" text="Check the address, or choose a page from the menu." action={<Link className="btn" to={allowed[0].path}>{t(allowed[0].label)}</Link>} />}</section></div>)} />
                </Routes>
              </Suspense>
            </RouteBoundary>
          </main>
          <nav className="tabbar" aria-label={t("Quick links")}>
            {tabs.map((f) => <NavLink key={f.path} to={f.path} end><f.icon size={20} strokeWidth={1.75} aria-hidden="true" />{t(f.path === "/" ? "Overview#tab" : f.label)}{f.path === "/inbox" && !!counts["/inbox"] && <span className="sr"> {counts["/inbox"]} {t("waiting")}</span>}</NavLink>)}
            <button type="button" onClick={() => setPanel("nav")}><Menu size={20} strokeWidth={1.75} aria-hidden="true" />{t("More")}</button>
          </nav>
        </div>
      </div>
      {panel === "find" && <Finder allowed={allowed} onClose={() => setPanel("")} />}
      {panel === "nav" && <Dialog title="Menu" labelHidden className="navd" onClose={() => setPanel("")}>
        <Rail counts={counts} sections={sections} onNavigate={() => setPanel("")} extra={<div className="row g8 railtools"><Button sm lang={lang === "en" ? "fr" : "en"} onClick={() => setLang(lang === "en" ? "fr" : "en")}>{lang === "en" ? <>Français</> : <>English</>}</Button><Button sm onClick={toggleDark}>{dark ? "Light" : "Dark"}</Button></div>} />
      </Dialog>}
    </>
  );
}

/* ── Sign in ── */
const SHOW_DEMO = import.meta.env.DEV || import.meta.env.VITE_SHOW_DEMO_LOGIN === "true";
function Login() {
  const { login, t, lang, setLang } = useApp();
  const [creds, setCreds] = useState<{ email: string; password: string } | null>(null); const [show, setShow] = useState(false);
  const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  const [expired, setExpired] = useState(() => { try { return sessionStorage.getItem("micei_expired") === "1"; } catch { return false; } });
  useEffect(() => { document.title = `${t("Sign in")} · MICEI Connect AI`; }, [t]);
  const submit = async (v: Values) => {
    const c = creds ?? { email: v.email, password: v.password };
    setBusy(true); setError(""); setExpired(false);
    try { sessionStorage.removeItem("micei_expired"); } catch { /* storage blocked */ }
    try { await login(c.email, c.password, creds ? v.code : undefined); }
    catch (e) { if ((e as Error).message === "mfa_required") setCreds(c); else setError((e as Error).message); }
    finally { setBusy(false); }
  };
  return (
    <main className="login">
      <section className="lbrand">
        <div className="row brand" style={{ padding: 0, gap: 12, height: "auto" }}><Mark size={44} /><div><Wordmark /><span style={{ color: "var(--rail-ink)" }}>{t("Contact Centre")}</span></div></div>
        <div className="chart" aria-hidden="true">{([["E", 104], ["F P", 74], ["T O Z", 54], ["L P E D", 39], ["P E C F D", 28], ["E D F C Z P", 20]] as const).map(([s, n]) => <span key={s} style={{ fontSize: n }}>{s}</span>)}</div>
        <div className="lfoot" style={{ color: "var(--rail-ink)" }}><Institution /></div>
      </section>
      <section className="lform"><div className="stack g20">
        <div className="row"><h1 className="grow" style={{ fontSize: 28, lineHeight: "34px" }}>{t(creds ? "Enter your code" : "Sign in")}</h1><Button sm kind="quiet" lang={lang === "en" ? "fr" : "en"} onClick={() => setLang(lang === "en" ? "fr" : "en")}>{lang === "en" ? <>Français</> : <>English</>}</Button></div>
        {expired && <Note tone="warn">Your session expired. Sign in to continue.</Note>}
        {error && <Note tone="bad">{error}</Note>}
        <Form key={creds ? "code" : "password"} onSubmit={submit}>
          {creds ? <>
            <p className="sec">{t("Open your authenticator app and enter the 6-digit code for MICEI.")}</p>
            <Field label="Code"><Input name="code" required autoFocus pattern="[0-9]{6}" maxLength={6} inputMode="numeric" autoComplete="one-time-code" /></Field>
          </> : <>
            <Field label="Email"><Input name="email" type="email" required autoComplete="username" /></Field>
            <div style={{ position: "relative" }}>
              <Field label="Password"><Input name="password" type={show ? "text" : "password"} required autoComplete="current-password" style={{ paddingRight: 48 }} /></Field>
              <IconButton icon={show ? EyeOff : Eye} size={18} label="Show password" aria-pressed={show} style={{ position: "absolute", right: 0, top: 23 }} onClick={() => setShow(!show)} />
            </div>
          </>}
          <Button type="submit" kind="primary" block busy={busy}>{creds ? "Continue" : "Sign in"}</Button>
          {creds && <Button kind="quiet" block onClick={() => { setCreds(null); setError(""); }}>Back</Button>}
        </Form>
        {SHOW_DEMO && !creds && <p className="small mut">{t("Demonstration account")}: <span className="mono">admin@micei.local</span> / <span className="mono">ChangeMe-Demo-2026</span></p>}
      </div></section>
    </main>
  );
}

function ForcedPassword() {
  const { t, logout } = useApp();
  return (
    <main className="login" id="main"><section className="lform"><div style={{ maxWidth: 420, margin: "auto", padding: 24 }} className="stack g16">
      <h1>{t("Choose your own password")}</h1>
      <p className="sec">{t("An administrator gave you a temporary password. Choose a new one to continue. Nobody else will know it.")}</p>
      <ChangePasswordForm forced />
      <Button kind="quiet" onClick={logout}>Sign out</Button>
    </div></section></main>
  );
}

function Root() {
  const { user, loading, can } = useApp(); const here = useLocation();
  if (user && here.pathname === "/wallboard" && can("sla.supervise", "dashboard.view")) return <Suspense fallback={null}><Wallboard /></Suspense>;
  if (user?.must_change_password) return <><ForcedPassword /><Overlays /></>;
  if (loading) return <div className="boot" role="status"><Mark /> MICEI Connect AI</div>;
  return <>{user ? <Shell /> : <Login />}<Overlays /></>;
}
// A data router is needed to ask before unsaved changes are lost. The paths are unchanged.
const router = createBrowserRouter([{ path: "*", element: <Root /> }]);
export default function App() { return <RouterProvider router={router} />; }
