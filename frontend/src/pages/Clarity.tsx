import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  BarChart3,
  CalendarCheck,
  Check,
  ChevronDown,
  ChevronRight,
  ClipboardCheck,
  CircleDollarSign,
  Copy,
  Eye,
  FileAudio,
  History,
  Image as ImageIcon,
  Lightbulb,
  ListChecks,
  LoaderCircle,
  LogOut,
  Menu,
  PenLine,
  UserRoundSearch,
  MessageCircle,
  PhoneCall,
  Plus,
  ScanEye,
  Settings,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { Link } from "react-router-dom";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ApiError, apiGet, apiPatch, apiPost, apiPostFormData } from "@/lib/api";
import type { AuthUser } from "@/lib/auth";
import { endSession } from "@/lib/session";
import FeedbackPrompt from "@/components/FeedbackPrompt";
import RefineAnalysis, { type AnalysisRefinement } from "@/components/RefineAnalysis";
import SettingsView from "@/components/SettingsView";
import { AudioView, ReactivateView, ReviewView } from "@/components/ExtraViews";
import { consumeSharedContent } from "@/lib/share";
import BreezeImport from "@/components/BreezeImport";
import CallReportView from "@/components/CallReport";
import { copyText, showResult } from "@/components/analysis-ui";
import { ThemeToggle } from "@/lib/theme";

type View = "home" | "whatsapp" | "audio" | "call" | "report" | "review" | "reactivate" | "actions" | "history" | "performance" | "settings";
type AnalysisKind = "whatsapp" | "call" | "review" | "reactivate" | "audio";
type Priority = "alta" | "media" | "baixa";
type InterestLevel = "alto" | "médio" | "baixo" | "incerto";

interface Task {
  id: string;
  user_id: string;
  title: string;
  contact: string;
  date: string;
  time: string;
  priority: Priority;
  notes: string;
  completed: boolean;
  created_at: string;
}

interface DashboardSummary {
  today: string;
  calls: number;
  sales: number;
  revenue: number;
  conversion_rate: number;
  daily_goal: number;
  weekly_goal: number;
  week_calls: number;
  week_sales: number;
  week_revenue: number;
}

interface DailyPerformance {
  label: string;
  calls: number;
  sales: number;
  revenue: number;
}

interface WeeklyInsights {
  analysis_count: number;
  sufficient_data: boolean;
  blind_spots: string[];
  next_priority: string | null;
}

interface DashboardResponse {
  summary: DashboardSummary;
  performance: DailyPerformance[];
  upcoming_tasks: Task[];
  insights: WeeklyInsights;
}

interface AnalysisHistory {
  id: string;
  user_id: string;
  analysis_type: AnalysisKind;
  contact: string;
  diagnosis: string;
  blind_spot: string;
  next_action: string;
  suggested_messages?: string[];
  refinements?: AnalysisRefinement[];
  created_at: string;
}

interface WhatsAppAnalysis {
  id: string;
  user_id: string;
  contact: string;
  diagnosis: string;
  interest_level: InterestLevel;
  interest_reason: string;
  blocker: string;
  blind_spot: string;
  next_action: string;
  suggested_messages: string[];
  analyzed_by: string;
  used_fallback: boolean;
  ai_calls: number;
}

interface CallAnalysis {
  id: string;
  user_id: string;
  contact: string;
  diagnosis: string;
  summary: string;
  interest_level: InterestLevel;
  interest_reason: string;
  needs: string[];
  objections: string[];
  missing_questions: string[];
  strengths: string[];
  blind_spots: string[];
  loss_risk: "alto" | "médio" | "baixo";
  next_action: string;
  suggested_script: string;
  analyzed_by: string;
  used_fallback: boolean;
  ai_calls: number;
}

interface SalesLog {
  id: string;
  user_id: string;
  kind: "call" | "sale";
  contact: string;
  amount: number;
  notes: string;
  logged_at: string;
  date: string;
}

const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const dayNames: Record<string, string> = { Mon: "Seg", Tue: "Ter", Wed: "Qua", Thu: "Qui", Fri: "Sex", Sat: "Sáb", Sun: "Dom" };
// Product focus: conversation analyses, history and the "Clareza" screen with the quick log + KPIs
// are shown. The agenda (next actions) and the weekly report stay hidden but are kept in code and backend.
// To bring them back, set SHOW_EXTRA_FEATURES to true.
const SHOW_EXTRA_FEATURES = false;
const MVP_VIEWS: View[] = ["home", "whatsapp", "audio", "call", "report", "review", "reactivate", "history", "settings"];

const allNavItems: { id: View; label: string; icon: typeof ScanEye }[] = [
  { id: "home", label: "Clareza", icon: ScanEye },
  { id: "whatsapp", label: "WhatsApp", icon: MessageCircle },
  { id: "audio", label: "Áudio do WhatsApp", icon: FileAudio },
  { id: "call", label: "Ligação", icon: PhoneCall },
  { id: "report", label: "Relatório da call", icon: ClipboardCheck },
  { id: "review", label: "Revisar antes de enviar", icon: PenLine },
  { id: "reactivate", label: "Reativar lead", icon: UserRoundSearch },
  { id: "actions", label: "Próximas ações", icon: ListChecks },
  { id: "history", label: "Minhas análises", icon: History },
  { id: "performance", label: "Semana", icon: BarChart3 },
  { id: "settings", label: "Configurações", icon: Settings },
];
const historyKinds: Record<AnalysisKind, { label: string; icon: typeof ScanEye }> = {
  whatsapp: { label: "WhatsApp", icon: MessageCircle },
  audio: { label: "Áudio", icon: FileAudio },
  call: { label: "Ligação", icon: PhoneCall },
  review: { label: "Revisão", icon: PenLine },
  reactivate: { label: "Reativação", icon: UserRoundSearch },
};

// "Ver exemplo": a made-up conversation, already analyzed. Fixed text — it uses no AI and saves nothing.
const EXAMPLE_ID = "exemplo";
const EXAMPLE_CONVERSATION = `Vendedor: Oi, Marina! Segue a proposta do plano anual, como combinamos.
Marina: Recebi, obrigada! Gostei bastante, só achei o valor um pouco acima do que eu esperava.
Vendedor: Entendo! Qualquer dúvida estou à disposição.
Marina: Vou conversar com meu sócio e te falo.`;
const EXAMPLE_ANALYSIS: WhatsAppAnalysis = {
  id: EXAMPLE_ID,
  user_id: "",
  contact: "Marina · Plano anual (exemplo)",
  diagnosis: "Marina gostou da proposta, mas travou no preço e levou a decisão para o sócio. O vendedor respondeu com \"estou à disposição\" e a conversa ficou sem próximo passo.",
  interest_level: "médio",
  interest_reason: "Disse que gostou bastante, mas não confirmou nenhum próximo passo.",
  blocker: "Preço acima do esperado e uma segunda pessoa na decisão (o sócio).",
  blind_spot: "Ninguém perguntou quanto ela esperava pagar, nem o que o sócio precisa ver para decidir. Sem isso, o \"vou pensar\" tende a virar silêncio.",
  next_action: "Pergunte qual valor ela tinha em mente e ofereça um resumo de uma página para ela mostrar ao sócio.",
  suggested_messages: [
    "Marina, para eu te ajudar nessa conversa com seu sócio: qual valor vocês tinham em mente?",
    "Quer que eu monte um resumo de uma página com o que muda para vocês no plano anual? Fica mais fácil de mostrar para ele.",
  ],
  analyzed_by: "Exemplo — conversa fictícia",
  used_fallback: false,
  ai_calls: 0,
};

const navItems = SHOW_EXTRA_FEATURES ? allNavItems : allNavItems.filter((item) => MVP_VIEWS.includes(item.id));

function errorMessage(error: unknown, fallback: string) {
  if (error instanceof ApiError && error.body && typeof error.body === "object" && "detail" in error.body) {
    const detail = (error.body as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
  }
  return fallback;
}

async function copyNextAction(text: string) {
  try {
    await navigator.clipboard.writeText(text);
    toast.success("Próxima ação copiada");
  } catch {
    toast.error("Não foi possível copiar. Selecione o texto e copie manualmente.");
  }
}

function Wordmark() {
  return <div className="flex items-center gap-3" data-testid="clarity-wordmark"><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#24c6e8] text-[#071525] shadow-[0_0_0_5px_rgba(36,198,232,0.10)]"><ScanEye size={21} /></span><span><span className="block font-heading text-lg font-extrabold tracking-[0.14em] text-white" data-testid="clarity-brand-name">CLARITY</span><span className="block text-[9px] font-semibold uppercase tracking-[0.2em] text-[#80dff1]" data-testid="clarity-brand-tagline">Seu copiloto comercial</span></span></div>;
}

// Discreet "clarity signal": three bars lit by how complete the latest
// analysis is (diagnosis + next action + suggested messages). It only reads
// fields already saved in the history — no new data, no new backend.
function ClaritySignal({ analysis }: { analysis?: AnalysisHistory }) {
  const filled = analysis ? [analysis.diagnosis, analysis.next_action, (analysis.suggested_messages?.length ?? 0) > 0 ? "mensagens" : ""].filter(Boolean).length : 0;
  const label = filled === 3 ? "Sinal forte" : filled === 2 ? "Sinal em construção" : filled === 1 ? "Sinal inicial" : "Sem análise ainda";
  return <span className="flex items-center gap-2" title={label} data-testid="clarity-signal"><span className="flex items-end gap-0.5" aria-hidden="true">{[0, 1, 2].map((index) => <span key={index} className={`w-1 rounded-full ${index < filled ? "bg-brand" : "bg-muted"}`} style={{ height: `${8 + index * 4}px` }} />)}</span><span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">{label}</span></span>;
}

function PageHeading({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return <div className="mb-8 max-w-3xl" data-testid="page-heading"><p className="text-xs font-bold uppercase tracking-[0.2em] text-brand" data-testid="page-eyebrow">{eyebrow}</p><h1 className="mt-2 font-heading text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl" data-testid="page-title">{title}</h1><p className="mt-3 text-sm leading-6 text-muted-foreground sm:text-base" data-testid="page-description">{description}</p></div>;
}

function SourceBadge({ fallback, model }: { fallback: boolean; model: string }) {
  return <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-bold ${fallback ? "border-amber-300 dark:border-amber-400/40 bg-amber-50 dark:bg-amber-400/10 text-amber-800 dark:text-amber-200" : "border-border bg-tint text-brand"}`} data-testid="analysis-source-badge"><span className={`h-1.5 w-1.5 rounded-full ${fallback ? "bg-amber-50 dark:bg-amber-400/100" : "bg-cyan-500"}`} />{fallback ? "Contingência — sem IA" : model}</span>;
}

function InterestBadge({ level }: { level: InterestLevel }) {
  const style = level === "alto" ? "bg-emerald-50 dark:bg-emerald-400/10 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-400/30" : level === "baixo" ? "bg-red-50 dark:bg-red-400/10 text-red-700 dark:text-red-300 border-red-200 dark:border-red-400/30" : level === "incerto" ? "bg-muted text-muted-foreground border-border" : "bg-amber-50 dark:bg-amber-400/10 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-400/30";
  return <Badge variant="outline" className={style} data-testid="interest-level-badge">Interesse {level}</Badge>;
}

function EmptyState({ icon: Icon, title, description }: { icon: typeof Eye; title: string; description: string }) {
  return <div className="flex min-h-80 flex-col items-center justify-center border-y border-dashed border-border px-6 text-center" data-testid="analysis-empty-state"><span className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-tint text-brand"><Icon size={25} /></span><p className="font-heading text-lg font-bold text-foreground" data-testid="empty-state-title">{title}</p><p className="mt-2 max-w-sm text-sm leading-6 text-muted-foreground" data-testid="empty-state-description">{description}</p></div>;
}

function ResultSection({ label, children, accent = false }: { label: string; children: React.ReactNode; accent?: boolean }) {
  return <section className={`border-t py-5 first:border-t-0 first:pt-0 ${accent ? "border-border" : "border-border"}`} data-testid={`result-${label.toLowerCase().replaceAll(" ", "-")}`}><p className={`mb-2 text-[11px] font-bold uppercase tracking-[0.18em] ${accent ? "text-brand" : "text-muted-foreground"}`}>{label}</p>{children}</section>;
}

export default function Clarity({ user }: { user: AuthUser }) {
  const queryClient = useQueryClient();
  const [view, setView] = useState<View>(SHOW_EXTRA_FEATURES ? "home" : "whatsapp");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [contact, setContact] = useState("");
  const [conversation, setConversation] = useState("");
  const [image, setImage] = useState<File | null>(null);
  const [whatsappResult, setWhatsappResult] = useState<WhatsAppAnalysis | null>(null);
  const [transcript, setTranscript] = useState("");
  const [audio, setAudio] = useState<File | null>(null);
  const [callResult, setCallResult] = useState<CallAnalysis | null>(null);
  const [sharedAudio, setSharedAudio] = useState<File | null>(null);

  // Android "Share → Clarity": open the right analysis with the shared content already filled in.
  useEffect(() => {
    let active = true;
    void consumeSharedContent().then((shared) => {
      if (!active || !shared) return;
      if (shared.kind === "audio" && shared.file) {
        setSharedAudio(shared.file);
        setView("audio");
        toast.success("Áudio recebido. Toque em “Ouvir e analisar”.");
      } else {
        if (shared.kind === "image" && shared.file) setImage(shared.file);
        if (shared.text) setConversation(shared.text);
        setWhatsappResult(null);
        setView("whatsapp");
        toast.success(shared.kind === "image" ? "Print recebido. Toque em “Transformar em clareza”." : "Conversa recebida. Toque em “Transformar em clareza”.");
      }
      if (window.location.search) window.history.replaceState(null, "", "/");
    });
    return () => { active = false; };
  }, []);
  const [taskTitle, setTaskTitle] = useState("");
  const [taskContact, setTaskContact] = useState("");
  const [taskTime, setTaskTime] = useState("09:00");
  const [taskPriority, setTaskPriority] = useState<Priority>("media");
  const [taskDate, setTaskDate] = useState(() => {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
});
  const [logKind, setLogKind] = useState<"call" | "sale">("call");
  const [logAmount, setLogAmount] = useState("");
  const [logContact, setLogContact] = useState("");

  const dashboardQuery = useQuery({ queryKey: ["dashboard"], queryFn: () => apiGet<DashboardResponse>("/dashboard"), retry: false, enabled: SHOW_EXTRA_FEATURES || MVP_VIEWS.includes("home") });
  const tasksQuery = useQuery({ queryKey: ["tasks"], queryFn: () => apiGet<Task[]>("/tasks"), retry: false, enabled: SHOW_EXTRA_FEATURES });
  const historyQuery = useQuery({ queryKey: ["analyses"], queryFn: () => apiGet<AnalysisHistory[]>("/analyses"), retry: false });
  const dashboard = dashboardQuery.data;
  const tasks = tasksQuery.data ?? [];
  const analyses = historyQuery.data ?? [];
  const firstName = user.name.split(" ")[0] || "vendedor";
  const initials = user.name.split(" ").map((part) => part[0]).slice(0, 2).join("").toUpperCase() || "CL";

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    void queryClient.invalidateQueries({ queryKey: ["tasks"] });
    void queryClient.invalidateQueries({ queryKey: ["analyses"] });
  };

  const whatsappMutation = useMutation({
    mutationFn: () => {
      const data = new FormData();
      data.append("contact", contact);
      data.append("conversation_text", conversation);
      if (image) data.append("image", image);
      return apiPostFormData<WhatsAppAnalysis>("/analysis/whatsapp", data);
    },
    onSuccess: (result) => { setWhatsappResult(result); refresh(); showResult("whatsapp-result-panel"); toast.success(result.used_fallback ? "Orientação de contingência pronta" : "Conversa transformada em ação"); },
    onError: (error) => toast.error(errorMessage(error, "Não foi possível analisar esta conversa.")),
  });

  const callMutation = useMutation({
    mutationFn: () => {
      const data = new FormData();
      data.append("contact", contact);
      data.append("transcript", transcript);
      if (audio) data.append("audio", audio);
      return apiPostFormData<CallAnalysis>("/analysis/call", data);
    },
    onSuccess: (result) => { setCallResult(result); refresh(); showResult("call-result-panel"); toast.success(result.used_fallback ? "Orientação de contingência pronta" : "Ligação transformada em ação"); },
    onError: (error) => toast.error(errorMessage(error, "Não foi possível analisar esta ligação.")),
  });

  const taskMutation = useMutation({
    mutationFn: (payload?: { title: string; contact: string }) => apiPost<Task>("/tasks", {
      title: payload?.title ?? taskTitle,
      contact: payload?.contact ?? taskContact,
      date: taskDate,      
      time: taskTime,
      priority: taskPriority,
    }),
    onSuccess: () => { refresh(); setTaskTitle(""); setTaskContact(""); toast.success("Próxima ação salva"); },
    onError: () => toast.error("Não foi possível salvar esta ação."),
  });

  const completeMutation = useMutation({
    mutationFn: (task: Task) => apiPatch<Task>(`/tasks/${task.id}`, { completed: !task.completed }),
    onSuccess: () => { refresh(); toast.success("Ação atualizada"); },
  });

  const logMutation = useMutation({
    mutationFn: () => apiPost<SalesLog>("/logs", { kind: logKind, contact: logContact, amount: Number(logAmount || 0), notes: "" }),
    onSuccess: () => { refresh(); setLogContact(""); setLogAmount(""); toast.success(logKind === "sale" ? "Venda registrada" : "Conversa registrada"); },
  });

  const showExample = () => { setContact(""); setImage(null); setConversation(EXAMPLE_CONVERSATION); setWhatsappResult(EXAMPLE_ANALYSIS); setView("whatsapp"); setMobileOpen(false); showResult("whatsapp-result-panel"); };
  const startFirstAnalysis = () => { setConversation(""); setImage(null); setWhatsappResult(null); setView("whatsapp"); setMobileOpen(false); window.setTimeout(() => document.querySelector<HTMLTextAreaElement>('[data-testid="whatsapp-textarea"]')?.focus(), 50); };
  const isNewUser = historyQuery.isSuccess && analyses.length === 0;

  const navigate = (next: View) => { setView(next); setMobileOpen(false); if (next !== "whatsapp" && next !== "call") setContact(""); };
  const saveAsAction = (title: string, actionContact: string) => taskMutation.mutate({ title, contact: actionContact });

  return <div className="min-h-screen bg-background text-foreground" data-testid="clarity-app">
    <aside className="fixed inset-y-0 left-0 z-30 hidden w-[248px] flex-col bg-[#071525] px-5 py-6 lg:flex" data-testid="clarity-sidebar">
      <Wordmark />
      <p className="mb-4 mt-10 px-3 text-[10px] font-bold uppercase tracking-[0.2em] text-muted-foreground" data-testid="nav-section-label">Enxergar melhor</p>
      <nav className="space-y-1" data-testid="clarity-navigation">{navItems.map((item) => { const Icon = item.icon; const active = view === item.id; return <button key={item.id} type="button" onClick={() => navigate(item.id)} className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-semibold transition-colors ${active ? "bg-white/10 text-white" : "text-muted-foreground hover:bg-white/5 hover:text-white"}`} data-testid={`nav-${item.id}-button`}><Icon size={17} className={active ? "text-[#24c6e8]" : "text-muted-foreground"} /><span>{item.label}</span>{active && <span className="ml-auto h-1.5 w-1.5 rounded-full bg-[#24c6e8]" />}</button>; })}</nav>
      {user.role === "admin" && <Link to="/admin" className="mt-1 flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-semibold text-muted-foreground transition-colors hover:bg-white/5 hover:text-white" data-testid="nav-admin-link"><ShieldCheck size={17} className="text-muted-foreground" /><span>Painel admin</span></Link>}
      <div className="mt-auto border-t border-white/10 pt-5" data-testid="clarity-principle"><p className="text-xs font-bold uppercase tracking-[0.16em] text-[#58d5ee]">Conversa → ação</p><p className="mt-2 text-sm leading-5 text-muted-foreground">Você não precisa fazer mais. Precisa enxergar melhor.</p></div>
    </aside>

    {mobileOpen && <div className="fixed inset-0 z-40 bg-[#071525]/50 backdrop-blur-sm lg:hidden" data-testid="mobile-menu-overlay"><div className="h-full w-[82%] max-w-xs bg-[#071525] p-5"><div className="flex items-center justify-between"><Wordmark /><button type="button" onClick={() => setMobileOpen(false)} className="rounded-lg p-2 text-white" data-testid="close-mobile-menu-button"><X size={20} /></button></div><nav className="mt-9 space-y-1">{navItems.map((item) => { const Icon = item.icon; return <button key={item.id} type="button" onClick={() => navigate(item.id)} className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-semibold ${view === item.id ? "bg-white/10 text-white" : "text-muted-foreground"}`} data-testid={`mobile-nav-${item.id}-button`}><Icon size={17} />{item.label}</button>; })}</nav>{user.role === "admin" && <Link to="/admin" className="mt-1 flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-semibold text-muted-foreground transition-colors hover:bg-white/5 hover:text-white" data-testid="nav-admin-link"><ShieldCheck size={17} className="text-muted-foreground" /><span>Painel admin</span></Link>}</div></div>}

    <main className="min-h-screen lg:ml-[248px]">
      <header className="sticky top-0 z-20 flex h-[70px] items-center justify-between border-b border-border/80 bg-background/90 px-5 backdrop-blur-xl sm:px-8" data-testid="clarity-header"><div className="flex items-center gap-3"><button type="button" onClick={() => setMobileOpen(true)} className="rounded-lg p-2 text-foreground lg:hidden" data-testid="open-mobile-menu-button"><Menu size={21} /></button><div className="lg:hidden"><span className="font-heading text-sm font-extrabold tracking-[0.12em] text-foreground">CLARITY</span></div><p className="hidden text-sm text-muted-foreground lg:block" data-testid="header-message">Olá, <strong className="text-foreground">{firstName}</strong>. Qual conversa precisa de clareza?</p></div><div className="flex items-center gap-3"><span className="hidden text-xs font-semibold text-muted-foreground sm:block" data-testid="authenticated-user-name">{user.name}</span><span className="flex h-9 w-9 items-center justify-center rounded-full bg-tint text-xs font-extrabold text-brand" data-testid="user-avatar">{initials}</span><ThemeToggle /><button type="button" onClick={() => void endSession()} className="rounded-lg p-2 text-muted-foreground transition-colors hover:bg-red-50 dark:hover:bg-red-400/10 dark:bg-red-400/10 hover:text-red-600 dark:hover:text-red-400 dark:text-red-400" aria-label="Sair" data-testid="logout-button"><LogOut size={17} /></button></div><div aria-hidden="true" className="absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-[#24c6e8] via-[#24c6e8]/40 to-transparent" /></header>

      <div className="mx-auto max-w-[1320px] px-5 py-8 sm:px-8 lg:px-10 lg:py-10">
        {view === "home" && <HomeView dashboard={dashboard} analyses={analyses} tasks={tasks} onNavigate={navigate} logKind={logKind} setLogKind={setLogKind} logContact={logContact} setLogContact={setLogContact} logAmount={logAmount} setLogAmount={setLogAmount} logPending={logMutation.isPending} onLog={() => logMutation.mutate()} onLogsChanged={refresh} />}
        {view === "whatsapp" && isNewUser && whatsappResult?.id !== EXAMPLE_ID && <FirstSteps onExample={showExample} onStart={startFirstAnalysis} />}
        {view === "whatsapp" && <WhatsAppView contact={contact} setContact={setContact} conversation={conversation} setConversation={setConversation} image={image} setImage={setImage} result={whatsappResult} pending={whatsappMutation.isPending} onAnalyze={() => whatsappMutation.mutate()} onSaveAction={saveAsAction} />}
        {view === "audio" && <AudioView key={sharedAudio ? `${sharedAudio.name}-${sharedAudio.size}` : "audio"} initialFile={sharedAudio} />}
        {view === "report" && <CallReportView />}
        {view === "review" && <ReviewView />}
        {view === "reactivate" && <ReactivateView />}
        {view === "call" && <CallView contact={contact} setContact={setContact} transcript={transcript} setTranscript={setTranscript} audio={audio} setAudio={setAudio} result={callResult} pending={callMutation.isPending} onAnalyze={() => callMutation.mutate()} onSaveAction={saveAsAction} />}
        {SHOW_EXTRA_FEATURES && view === "actions" && <ActionsView tasks={tasks} date={taskDate} setDate={setTaskDate} title={taskTitle} setTitle={setTaskTitle} contact={taskContact} setContact={setTaskContact} time={taskTime} setTime={setTaskTime} priority={taskPriority} setPriority={setTaskPriority} pending={taskMutation.isPending} onCreate={() => taskMutation.mutate(undefined)} onComplete={(task) => completeMutation.mutate(task)} />}
        {view === "settings" && <SettingsView />}
        {view === "history" && <HistoryView analyses={analyses} onExample={showExample} onStart={startFirstAnalysis} />}
        {SHOW_EXTRA_FEATURES && view === "performance" && <PerformanceView dashboard={dashboard} />}
      </div>
    </main>
  </div>;
}

function HomeView({ dashboard, analyses, tasks, onNavigate, logKind, setLogKind, logContact, setLogContact, logAmount, setLogAmount, logPending, onLog, onLogsChanged }: { dashboard?: DashboardResponse; analyses: AnalysisHistory[]; tasks: Task[]; onNavigate: (view: View) => void; logKind: "call" | "sale"; setLogKind: (value: "call" | "sale") => void; logContact: string; setLogContact: (value: string) => void; logAmount: string; setLogAmount: (value: string) => void; logPending: boolean; onLog: () => void; onLogsChanged: () => void }) {
  const latest = analyses[0];
  const openTasks = tasks.filter((task) => !task.completed).slice(0, 3);
  return <>
    <section className="relative overflow-hidden rounded-[28px] bg-[#071525] px-6 py-9 text-white sm:px-10 sm:py-12" data-testid="clarity-hero"><div className="relative z-10 max-w-3xl"><p className="text-xs font-bold uppercase tracking-[0.22em] text-[#5edaf1]" data-testid="hero-eyebrow">Conversa → Clareza → Próxima ação</p><h1 className="mt-4 font-heading text-4xl font-extrabold leading-[1.08] tracking-tight sm:text-5xl" data-testid="hero-title">Coloque uma conversa aqui.<br /><span className="text-[#65dff5]">Descubra o que fazer.</span></h1><p className="mt-5 max-w-2xl text-base leading-7 text-slate-300" data-testid="hero-description">O CLARITY encontra a leitura comercial, o ponto cego e a próxima ação — sem transformar seu trabalho em mais um CRM.</p><div className="mt-8 flex flex-col gap-3 sm:flex-row"><Button type="button" onClick={() => onNavigate("whatsapp")} className="gap-2 bg-[#24c6e8] text-[#071525] hover:bg-[#65dff5]" data-testid="hero-whatsapp-button"><MessageCircle size={17} /> Analisar WhatsApp <ArrowRight size={16} /></Button><Button type="button" variant="outline" onClick={() => onNavigate("call")} className="gap-2 border-white/20 bg-white/5 text-white hover:bg-white/10 hover:text-white" data-testid="hero-call-button"><PhoneCall size={17} /> Analisar ligação</Button></div></div><div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full border border-[#24c6e8]/20" /><div className="pointer-events-none absolute -bottom-40 right-32 h-80 w-80 rounded-full border-[36px] border-white/[0.025]" /></section>

    <div className={`mt-9 grid gap-8 ${SHOW_EXTRA_FEATURES ? "lg:grid-cols-[1.35fr_.65fr]" : ""}`}>
      {SHOW_EXTRA_FEATURES && <section data-testid="home-next-actions"><div className="mb-4 flex items-end justify-between"><div><p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">O que precisa acontecer</p><h2 className="mt-1 font-heading text-2xl font-extrabold text-foreground" data-testid="home-actions-title">Próximas ações</h2></div><button type="button" onClick={() => onNavigate("actions")} className="flex items-center gap-1 text-sm font-bold text-brand" data-testid="view-all-actions-button">Ver agenda <ChevronRight size={15} /></button></div>{openTasks.length ? <div className="divide-y divide-border border-y border-border">{openTasks.map((task) => <div key={task.id} className="flex items-center gap-3 py-4" data-testid={`home-task-${task.id}`}><span className="flex h-9 w-9 items-center justify-center rounded-xl bg-card text-brand shadow-sm"><CalendarCheck size={17} /></span><div className="min-w-0 flex-1"><p className="truncate text-sm font-bold text-foreground">{task.title}</p><p className="mt-1 text-xs text-muted-foreground">{task.time} · {task.contact || "Sem contato"}</p></div><Badge variant="outline">{task.priority}</Badge></div>)}</div> : <div className="border-y border-dashed border-border py-8 text-center"><p className="text-sm text-muted-foreground">Nenhuma ação aberta. Analise uma conversa para encontrar a próxima.</p></div>}</section>}

      <section className={SHOW_EXTRA_FEATURES ? "border-l-0 border-border lg:border-l lg:pl-8" : ""} data-testid="home-latest-analysis"><div className="flex items-center justify-between gap-3"><p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Última clareza</p><ClaritySignal analysis={latest} /></div>{latest ? <div className="mt-4"><div className="flex items-center gap-2 text-xs font-semibold text-muted-foreground"><span className="rounded-full bg-tint p-2 text-brand">{(() => { const KindIcon = (historyKinds[latest.analysis_type] ?? historyKinds.whatsapp).icon; return <KindIcon size={14} />; })()}</span>{latest.contact || "Conversa sem nome"}</div><p className="mt-4 text-sm leading-6 text-muted-foreground" data-testid="latest-diagnosis">{latest.diagnosis}</p><div className="mt-4 border-l-2 border-[#24c6e8] pl-4"><p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Próxima ação</p><p className="mt-1 text-sm font-bold leading-5 text-foreground">{latest.next_action}</p></div><button type="button" onClick={() => onNavigate("history")} className="mt-5 text-sm font-bold text-brand" data-testid="view-history-button">Abrir minhas análises →</button></div> : <div className="mt-5 py-8"><Eye className="text-[#24c6e8]" size={24} /><p className="mt-3 text-sm leading-6 text-muted-foreground">Sua primeira análise vai aparecer aqui — sem guardar o print, o áudio ou a conversa original.</p></div>}</section>
    </div>

    <section className="mt-10 border-t border-border pt-7" data-testid="daily-snapshot"><div className="flex flex-col gap-6 xl:flex-row xl:items-end xl:justify-between"><div><p className="text-xs font-bold uppercase tracking-[0.18em] text-muted-foreground">Pulso comercial</p><div className="mt-3 flex flex-wrap gap-x-8 gap-y-4"><div><p className="font-heading text-2xl font-extrabold text-foreground" data-testid="kpi-calls">{dashboard?.summary.calls ?? 0}</p><p className="text-xs text-muted-foreground">conversas hoje</p></div><div><p className="font-heading text-2xl font-extrabold text-foreground" data-testid="kpi-sales">{dashboard?.summary.sales ?? 0}</p><p className="text-xs text-muted-foreground">vendas</p></div><div><p className="font-heading text-2xl font-extrabold text-foreground" data-testid="kpi-conversion">{(dashboard?.summary.conversion_rate ?? 0).toFixed(1)}%</p><p className="text-xs text-muted-foreground">conversão</p></div><div><p className="font-heading text-2xl font-extrabold text-foreground" data-testid="kpi-revenue">{money.format(dashboard?.summary.revenue ?? 0)}</p><p className="text-xs text-muted-foreground">em vendas hoje</p></div></div></div><div className="flex flex-col gap-3 rounded-2xl border border-border bg-card p-4 sm:flex-row sm:items-end" data-testid="quick-log-form"><label className="text-xs font-bold text-muted-foreground">Resultado<select value={logKind} onChange={(event) => setLogKind(event.target.value as "call" | "sale")} className="mt-1 block h-10 rounded-lg border border-border bg-card px-3 text-sm text-foreground" data-testid="quick-log-kind"><option value="call">Conversa</option><option value="sale">Venda</option></select></label><label className="text-xs font-bold text-muted-foreground">Contato<input value={logContact} onChange={(event) => setLogContact(event.target.value)} className="mt-1 block h-10 rounded-lg border border-border px-3 text-sm font-normal" placeholder="Opcional" data-testid="quick-log-contact" /></label>{logKind === "sale" && <label className="text-xs font-bold text-muted-foreground">Valor<input type="number" min="0" value={logAmount} onChange={(event) => setLogAmount(event.target.value)} className="mt-1 block h-10 w-28 rounded-lg border border-border px-3 text-sm font-normal" data-testid="quick-log-amount" /></label>}<Button type="button" onClick={onLog} disabled={logPending} className="h-10 bg-primary" data-testid="quick-log-submit">{logPending ? <LoaderCircle className="animate-spin" size={15} /> : <Plus size={15} />} Registrar</Button></div></div><div className="mt-4 flex flex-col"><BreezeImport todayIso={dashboard?.summary.today} todayCalls={dashboard?.summary.calls ?? 0} todaySales={dashboard?.summary.sales ?? 0} onSaved={onLogsChanged} /></div></section>
  </>;
}

function WhatsAppView({ contact, setContact, conversation, setConversation, image, setImage, result, pending, onAnalyze, onSaveAction }: { contact: string; setContact: (value: string) => void; conversation: string; setConversation: (value: string) => void; image: File | null; setImage: (file: File | null) => void; result: WhatsAppAnalysis | null; pending: boolean; onAnalyze: () => void; onSaveAction: (title: string, contact: string) => void }) {
  const copy = async (message: string) => {
    try {
      await navigator.clipboard.writeText(message);
    } catch {
      const helper = document.createElement("textarea");
      helper.value = message;
      helper.setAttribute("readonly", "true");
      helper.style.position = "fixed";
      helper.style.opacity = "0";
      document.body.appendChild(helper);
      helper.select();
      document.execCommand("copy");
      helper.remove();
    }
    toast.success("Mensagem copiada");
  };
  return <><PageHeading eyebrow="WhatsApp" title="O que está acontecendo nesta conversa?" description="Envie um print, cole o texto ou use os dois. O CLARITY encontra o que importa e o que fazer agora." /><div className="grid gap-8 lg:grid-cols-[.78fr_1.22fr]"><section className="rounded-2xl border border-border bg-card p-5 sm:p-6" data-testid="whatsapp-input-panel"><label className="block text-xs font-bold text-muted-foreground">Contato ou oportunidade <span className="font-normal text-muted-foreground">(opcional)</span><input value={contact} onChange={(event) => setContact(event.target.value)} maxLength={120} placeholder="Ex.: Mariana · Proposta Q4" className="mt-2 h-11 w-full rounded-xl border border-border px-3 text-sm font-normal outline-none focus:border-[#24c6e8] focus:ring-2 focus:ring-border" data-testid="whatsapp-contact-input" /></label><label className="mt-5 flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-border bg-tint px-5 py-7 text-center transition-colors hover:border-[#24c6e8]" data-testid="whatsapp-dropzone"><ImageIcon size={23} className="text-brand" /><span className="mt-3 text-sm font-bold text-brand">{image ? image.name : "Enviar captura da conversa"}</span><span className="mt-1 text-xs text-muted-foreground">PNG, JPG ou WEBP · até 4 MB</span><input type="file" accept="image/png,image/jpeg,image/webp" onChange={(event) => setImage(event.target.files?.[0] ?? null)} className="sr-only" data-testid="whatsapp-image-input" /></label><div className="my-5 flex items-center gap-3 text-[10px] font-bold uppercase tracking-widest text-slate-300"><span className="h-px flex-1 bg-muted" /> e/ou <span className="h-px flex-1 bg-muted" /></div><label className="block text-xs font-bold text-muted-foreground">Texto da conversa<textarea value={conversation} onChange={(event) => setConversation(event.target.value)} maxLength={20000} placeholder="Cole aqui a conversa. Quanto mais contexto real, melhor a leitura." className="mt-2 min-h-52 w-full resize-y rounded-xl border border-border p-3 text-sm font-normal leading-6 outline-none focus:border-[#24c6e8] focus:ring-2 focus:ring-border" data-testid="whatsapp-textarea" /></label><Button type="button" onClick={onAnalyze} disabled={pending || (!image && !conversation.trim())} className="mt-5 w-full gap-2 bg-primary py-5 hover:bg-primary/90" data-testid="whatsapp-analyze-button">{pending ? <><LoaderCircle size={16} className="animate-spin" /> Lendo contexto...</> : <><ScanEye size={16} /> Transformar em clareza</>}</Button><p className="mt-3 flex items-center gap-2 text-[11px] leading-4 text-muted-foreground" data-testid="privacy-note"><Eye size={13} /> O print e a conversa não são salvos no histórico.</p></section><section className="min-w-0 scroll-mt-24" data-testid="whatsapp-result-panel">{result ? <div><div className="mb-6 flex flex-wrap items-center justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Leitura comercial</p><h2 className="mt-1 font-heading text-2xl font-extrabold text-foreground">Onde esta conversa está</h2></div><SourceBadge fallback={result.used_fallback} model={result.analyzed_by} /></div>{result.used_fallback && <div className="mb-5 rounded-xl border border-amber-300 dark:border-amber-400/40 bg-amber-50 dark:bg-amber-400/10 p-4 text-sm leading-6 text-amber-900 dark:text-amber-200" data-testid="fallback-warning"><strong>Esta não é uma análise de IA.</strong> O modelo ficou indisponível e mostramos apenas uma orientação geral. Ela não foi salva no histórico.</div>}<ResultSection label="Diagnóstico"><p className="text-base leading-7 text-foreground" data-testid="whatsapp-diagnosis">{result.diagnosis}</p></ResultSection><ResultSection label="Leitura do lead"><div className="flex flex-wrap items-center gap-3"><InterestBadge level={result.interest_level} /><p className="text-sm leading-6 text-muted-foreground" data-testid="whatsapp-interest-reason">{result.interest_reason}</p></div></ResultSection><ResultSection label="Trava / objeção"><p className="text-sm leading-6 text-muted-foreground" data-testid="whatsapp-blocker">{result.blocker}</p></ResultSection><ResultSection label="Ponto cego" accent><div className="flex gap-3 rounded-xl bg-tint p-4"><Lightbulb size={20} className="mt-0.5 shrink-0 text-brand" /><p className="text-sm font-semibold leading-6 text-foreground" data-testid="whatsapp-blind-spot">{result.blind_spot}</p></div></ResultSection><ResultSection label="Próxima ação"><div className="rounded-2xl bg-[#071525] p-5 text-white"><p className="text-base font-bold leading-7" data-testid="whatsapp-next-action">{result.next_action}</p>{SHOW_EXTRA_FEATURES ? <Button type="button" onClick={() => onSaveAction(result.next_action, result.contact)} variant="outline" className="mt-4 gap-2 border-white/20 bg-white/5 text-white hover:bg-white/10 hover:text-white" data-testid="whatsapp-save-action-button"><CalendarCheck size={15} /> Salvar como próxima ação</Button> : <Button type="button" onClick={() => void copyNextAction(result.next_action)} variant="outline" className="mt-4 gap-2 border-white/20 bg-white/5 text-white hover:bg-white/10 hover:text-white" data-testid="whatsapp-copy-action-button"><Copy size={15} /> Copiar próxima ação</Button>}</div></ResultSection><ResultSection label="Mensagens sugeridas"><div className="space-y-3">{result.suggested_messages.map((message, index) => <div key={`${message}-${index}`} className="rounded-xl border border-border bg-card p-4" data-testid={`suggested-message-${index}`}><p className="text-sm leading-6 text-foreground">{message}</p><button type="button" onClick={() => void copy(message)} className="mt-3 flex items-center gap-1.5 text-xs font-bold text-brand" data-testid={`copy-message-${index}`}><Copy size={13} /> Copiar mensagem</button></div>)}</div></ResultSection>{result.id === EXAMPLE_ID ? <p className="mt-6 rounded-xl border border-border bg-tint p-4 text-sm leading-6 text-brand" data-testid="example-note">Este é um <strong>exemplo com uma conversa fictícia</strong>. Apague o texto ao lado, cole uma conversa sua e toque em “Transformar em clareza”.</p> : <>{!result.used_fallback && <RefineAnalysis key={`refine-${result.id}`} analysisId={result.id} />}<FeedbackPrompt key={result.id} analysisId={result.id} analysisType="whatsapp" usedFallback={result.used_fallback} /></>}</div> : <EmptyState icon={MessageCircle} title="A próxima ação começa com contexto" description="Traga a conversa real. O CLARITY não julga o vendedor — mostra o que pode estar passando despercebido." />}</section></div></>;
}

function CallView({ contact, setContact, transcript, setTranscript, audio, setAudio, result, pending, onAnalyze, onSaveAction }: { contact: string; setContact: (value: string) => void; transcript: string; setTranscript: (value: string) => void; audio: File | null; setAudio: (file: File | null) => void; result: CallAnalysis | null; pending: boolean; onAnalyze: () => void; onSaveAction: (title: string, contact: string) => void }) {
  return <><PageHeading eyebrow="Ligação" title="Onde esta venda está?" description="Mais do que transcrever: entenda interesse, risco, perguntas ausentes, ponto cego e próxima ação." /><div className="grid gap-8 lg:grid-cols-[.78fr_1.22fr]"><section className="rounded-2xl border border-border bg-card p-5 sm:p-6" data-testid="call-input-panel"><label className="block text-xs font-bold text-muted-foreground">Contato ou oportunidade <span className="font-normal text-muted-foreground">(opcional)</span><input value={contact} onChange={(event) => setContact(event.target.value)} maxLength={120} placeholder="Ex.: Carlos · Renovação" className="mt-2 h-11 w-full rounded-xl border border-border px-3 text-sm font-normal outline-none focus:border-[#24c6e8] focus:ring-2 focus:ring-border" data-testid="call-contact-input" /></label><label className="mt-5 flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-border bg-tint px-5 py-7 text-center transition-colors hover:border-[#24c6e8]" data-testid="call-dropzone"><FileAudio size={23} className="text-brand" /><span className="mt-3 text-sm font-bold text-brand">{audio ? audio.name : "Enviar áudio da ligação"}</span><span className="mt-1 text-xs text-muted-foreground">MP3, WAV, M4A ou OGG · até 4 MB</span><input type="file" accept=".mp3,.wav,.m4a,.ogg,.opus,audio/mpeg,audio/wav,audio/mp4,audio/x-m4a,audio/ogg" onChange={(event) => setAudio(event.target.files?.[0] ?? null)} className="sr-only" data-testid="call-audio-input" /></label><div className="my-5 flex items-center gap-3 text-[10px] font-bold uppercase tracking-widest text-slate-300"><span className="h-px flex-1 bg-muted" /> e/ou <span className="h-px flex-1 bg-muted" /></div><label className="block text-xs font-bold text-muted-foreground">Transcrição<textarea value={transcript} onChange={(event) => setTranscript(event.target.value)} maxLength={20000} placeholder="Cole a transcrição ou suas anotações da ligação." className="mt-2 min-h-52 w-full resize-y rounded-xl border border-border p-3 text-sm font-normal leading-6 outline-none focus:border-[#24c6e8] focus:ring-2 focus:ring-border" data-testid="call-transcript-textarea" /></label><Button type="button" onClick={onAnalyze} disabled={pending || (!audio && !transcript.trim())} className="mt-5 w-full gap-2 bg-primary py-5 hover:bg-primary/90" data-testid="call-analyze-button">{pending ? <><LoaderCircle size={16} className="animate-spin" /> Ouvindo sinais...</> : <><ScanEye size={16} /> Encontrar a próxima ação</>}</Button><p className="mt-3 flex items-center gap-2 text-[11px] leading-4 text-muted-foreground"><Eye size={13} /> O áudio e a transcrição não são salvos no histórico.</p></section><section className="min-w-0 scroll-mt-24" data-testid="call-result-panel">{result ? <div><div className="mb-6 flex flex-wrap items-center justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Leitura da ligação</p><h2 className="mt-1 font-heading text-2xl font-extrabold text-foreground">Onde esta venda está</h2></div><SourceBadge fallback={result.used_fallback} model={result.analyzed_by} /></div>{result.used_fallback && <div className="mb-5 rounded-xl border border-amber-300 dark:border-amber-400/40 bg-amber-50 dark:bg-amber-400/10 p-4 text-sm leading-6 text-amber-900 dark:text-amber-200" data-testid="fallback-warning"><strong>Esta não é uma análise de IA.</strong> O modelo ficou indisponível e mostramos apenas orientação geral, sem salvar no histórico.</div>}<ResultSection label="Diagnóstico"><p className="text-base leading-7 text-foreground" data-testid="call-diagnosis">{result.diagnosis}</p><p className="mt-2 text-sm leading-6 text-muted-foreground">{result.summary}</p></ResultSection><ResultSection label="Leitura do lead"><div className="flex flex-wrap items-center gap-3"><InterestBadge level={result.interest_level} /><Badge variant="outline" data-testid="loss-risk-badge">Risco {result.loss_risk}</Badge><p className="w-full text-sm leading-6 text-muted-foreground">{result.interest_reason}</p></div></ResultSection><div className="grid gap-5 sm:grid-cols-2"><ResultSection label="Necessidades"><ListItems items={result.needs} empty="Não identificadas" /></ResultSection><ResultSection label="Objeções"><ListItems items={result.objections} empty="Não identificadas" /></ResultSection><ResultSection label="Perguntas que faltaram"><ListItems items={result.missing_questions} empty="Nenhuma evidente" /></ResultSection><ResultSection label="Pontos fortes"><ListItems items={result.strengths} empty="Sem evidência suficiente" /></ResultSection></div><ResultSection label="Ponto cego" accent><div className="space-y-2">{result.blind_spots.map((spot, index) => <div key={`${spot}-${index}`} className="flex gap-3 rounded-xl bg-tint p-4"><Lightbulb size={19} className="mt-0.5 shrink-0 text-brand" /><p className="text-sm font-semibold leading-6 text-foreground" data-testid={`call-blind-spot-${index}`}>{spot}</p></div>)}</div></ResultSection><ResultSection label="Próxima ação"><div className="rounded-2xl bg-[#071525] p-5 text-white"><p className="text-base font-bold leading-7" data-testid="call-next-action">{result.next_action}</p><div className="mt-4 border-l-2 border-[#24c6e8] pl-4"><p className="text-[10px] font-bold uppercase tracking-wider text-[#80dff1]">O que dizer</p><p className="mt-1 text-sm leading-6 text-slate-200" data-testid="call-suggested-script">{result.suggested_script}</p></div>{SHOW_EXTRA_FEATURES ? <Button type="button" onClick={() => onSaveAction(result.next_action, result.contact)} variant="outline" className="mt-4 gap-2 border-white/20 bg-white/5 text-white hover:bg-white/10 hover:text-white" data-testid="call-save-action-button"><CalendarCheck size={15} /> Salvar como próxima ação</Button> : <Button type="button" onClick={() => void copyNextAction(result.next_action)} variant="outline" className="mt-4 gap-2 border-white/20 bg-white/5 text-white hover:bg-white/10 hover:text-white" data-testid="call-copy-action-button"><Copy size={15} /> Copiar próxima ação</Button>}</div></ResultSection>{!result.used_fallback && <RefineAnalysis key={`refine-${result.id}`} analysisId={result.id} />}<FeedbackPrompt key={result.id} analysisId={result.id} analysisType="call" usedFallback={result.used_fallback} /></div> : <EmptyState icon={PhoneCall} title="Uma ligação pode esconder sinais importantes" description="Envie o áudio ou a transcrição. O CLARITY ajuda a enxergar a venda como um professor de campo." />}</section></div></>;
}

function ListItems({ items, empty }: { items: string[]; empty: string }) {
  return items.length ? <ul className="space-y-2">{items.map((item, index) => <li key={`${item}-${index}`} className="flex gap-2 text-sm leading-5 text-muted-foreground"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#24c6e8]" />{item}</li>)}</ul> : <p className="text-sm text-muted-foreground">{empty}</p>;
}

function ActionsView({ tasks, date, setDate, title, setTitle, contact, setContact, time, setTime, priority, setPriority, pending, onCreate, onComplete }: { tasks: Task[]; date: string; setDate: (value: string) => void; title: string; setTitle: (value: string) => void; contact: string; setContact: (value: string) => void; time: string; setTime: (value: string) => void; priority: Priority; setPriority: (value: Priority) => void; pending: boolean; onCreate: () => void; onComplete: (task: Task) => void }) {  return <><PageHeading eyebrow="Próximas ações" title="Clareza só vale quando vira movimento." description="Uma lista simples do que fazer depois — sem pipeline, sem complexidade de CRM." /><div className="grid gap-8 lg:grid-cols-[.7fr_1.3fr]"><section className="rounded-2xl border border-border bg-card p-5 sm:p-6" data-testid="action-form"><h2 className="font-heading text-lg font-extrabold text-foreground">Nova ação</h2><label className="mt-5 block text-xs font-bold text-muted-foreground">O que precisa acontecer?<input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Ex.: Confirmar a trava de orçamento" className="mt-2 h-11 w-full rounded-xl border border-border px-3 text-sm font-normal outline-none focus:border-[#24c6e8]" data-testid="task-title-input" /></label><label className="mt-4 block text-xs font-bold text-muted-foreground">Contato<input value={contact} onChange={(event) => setContact(event.target.value)} placeholder="Opcional" className="mt-2 h-11 w-full rounded-xl border border-border px-3 text-sm font-normal outline-none focus:border-[#24c6e8]" data-testid="task-contact-input" /></label><div className="mt-4 grid grid-cols-2 gap-3"><label className="text-xs font-bold text-muted-foreground">Data<input
  type="date"
  value={date}
  onChange={(event) => setDate(event.target.value)}
  className="mt-2 h-11 w-full rounded-xl border border-border px-3 text-sm font-normal"
  data-testid="task-date-input"
/></label><label className="text-xs font-bold text-muted-foreground">Horário<input type="time" value={time} onChange={(event) => setTime(event.target.value)} className="mt-2 h-11 w-full rounded-xl border border-border px-3 text-sm font-normal" data-testid="task-time-input" /></label></div><label className="mt-4 block text-xs font-bold text-muted-foreground">Prioridade<select value={priority} onChange={(event) => setPriority(event.target.value as Priority)} className="mt-2 h-11 w-full rounded-xl border border-border bg-card px-3 text-sm font-normal" data-testid="task-priority-select"><option value="alta">Alta</option><option value="media">Média</option><option value="baixa">Baixa</option></select></label><Button type="button" onClick={onCreate} disabled={pending || !title.trim()} className="mt-5 w-full gap-2 bg-primary" data-testid="create-task-button">{pending ? <LoaderCircle size={15} className="animate-spin" /> : <Plus size={15} />} Salvar ação</Button></section><section data-testid="actions-list"><div className="mb-4 flex items-center justify-between"><h2 className="font-heading text-xl font-extrabold text-foreground">Sua lista</h2><span className="text-xs font-bold text-muted-foreground">{tasks.filter((task) => !task.completed).length} abertas</span></div>{tasks.length ? <div className="divide-y divide-border border-y border-border">{tasks.map((task) => <div key={task.id} className={`flex items-center gap-3 py-4 ${task.completed ? "opacity-50" : ""}`} data-testid={`task-item-${task.id}`}><button type="button" onClick={() => onComplete(task)} className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full border ${task.completed ? "border-cyan-500 bg-cyan-500 text-foreground" : "border-border text-transparent hover:border-cyan-500"}`} data-testid={`task-toggle-${task.id}`}><Check size={15} /></button><div className="min-w-0 flex-1"><p className={`text-sm font-bold text-foreground ${task.completed ? "line-through" : ""}`}>{task.title}</p><p className="mt-1 text-xs text-muted-foreground">{task.time} · {task.contact || "Sem contato"}</p></div><Badge variant="outline">{task.priority}</Badge></div>)}</div> : <EmptyState icon={ListChecks} title="Nenhuma ação salva" description="Depois de uma análise, salve a próxima ação para voltar sabendo o que fazer." />}</section></div></>;
}

function FirstSteps({ onExample, onStart }: { onExample: () => void; onStart: () => void }) {
  return <section className="mb-8 flex flex-col gap-4 rounded-2xl border border-border bg-tint p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6" data-testid="first-steps"><div><p className="font-heading text-lg font-extrabold text-foreground">Primeira vez por aqui?</p><p className="mt-1 text-sm leading-6 text-muted-foreground">Veja uma conversa fictícia já analisada ou comece direto pela sua.</p></div><div className="flex flex-col gap-2 sm:flex-row"><Button type="button" variant="outline" onClick={onExample} className="gap-2" data-testid="first-steps-example-button"><Eye size={15} /> Ver exemplo</Button><Button type="button" onClick={onStart} className="gap-2 bg-primary hover:bg-primary/90" data-testid="first-steps-start-button"><ArrowRight size={15} /> Analisar minha primeira conversa</Button></div></section>;
}

function HistoryItem({ analysis }: { analysis: AnalysisHistory }) {
  // Messages, new approaches and "Adicionar contexto" stay hidden until the seller opens one
  // analysis: the list itself keeps showing only contact, date, diagnosis, blind spot and next action.
  const [open, setOpen] = useState(false);
  const messages = analysis.suggested_messages ?? [];
  const refinements = analysis.refinements ?? [];
  return (
    <article className="rounded-2xl border border-border bg-card p-5 sm:p-6" data-testid={`history-item-${analysis.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-tint text-brand">
            {(() => { const KindIcon = (historyKinds[analysis.analysis_type] ?? historyKinds.whatsapp).icon; return <KindIcon size={16} />; })()}
          </span>
          <div>
            <p className="text-sm font-bold text-foreground" data-testid={`history-contact-${analysis.id}`}>{analysis.contact || "Conversa sem nome"}</p>
            <p className="text-xs text-muted-foreground">{new Intl.DateTimeFormat("pt-BR", { dateStyle: "medium", timeStyle: "short" }).format(new Date(analysis.created_at))}</p>
          </div>
        </div>
        <Badge variant="outline">{(historyKinds[analysis.analysis_type] ?? historyKinds.whatsapp).label}</Badge>
      </div>
      <div className="mt-5 grid gap-5 border-t border-border pt-5 md:grid-cols-3">
        <div className={analysis.blind_spot ? "" : "md:col-span-2"}>
          <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Diagnóstico</p>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">{analysis.diagnosis}</p>
        </div>
        {analysis.blind_spot && <div>
          <p className="text-[10px] font-bold uppercase tracking-wider text-brand">Ponto de atenção</p>
          <p className="mt-2 text-sm font-semibold leading-6 text-foreground">{analysis.blind_spot}</p>
        </div>}
        <div>
          <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Próxima ação</p>
          <p className="mt-2 text-sm font-bold leading-6 text-foreground">{analysis.next_action}</p>
        </div>
      </div>
      <div className="mt-5 border-t border-border pt-4">
        <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="flex items-center gap-1.5 text-sm font-bold text-brand" data-testid={`history-messages-toggle-${analysis.id}`}>
          {open ? "Fechar análise" : messages.length > 0 ? `Ver mensagens sugeridas (${messages.length})` : "Abrir análise"}
          {!open && refinements.length > 0 && <span className="text-xs font-semibold text-muted-foreground">· {refinements.length} {refinements.length === 1 ? "nova abordagem" : "novas abordagens"}</span>}
          <ChevronDown size={15} className={open ? "rotate-180" : ""} />
        </button>
        {open && <div className="mt-4">
          {messages.length > 0 && <div className="space-y-4">
            {messages.map((message, index) => <div key={`${message}-${index}`} className="border-t border-border pt-4 first:border-t-0 first:pt-0">
              <p className="text-sm leading-6 text-foreground" data-testid={`history-suggested-message-${analysis.id}-${index}`}>{message}</p>
              <button type="button" onClick={() => void copyText(message)} className="mt-2 flex items-center gap-1.5 text-xs font-bold text-brand" data-testid={`history-copy-message-${analysis.id}-${index}`}><Copy size={13} /> Copiar mensagem</button>
            </div>)}
          </div>}
          <RefineAnalysis key={`refine-${analysis.id}`} analysisId={analysis.id} initialRefinements={refinements} />
        </div>}
      </div>
    </article>
  );
}

function HistoryView({ analyses, onExample, onStart }: { analyses: AnalysisHistory[]; onExample: () => void; onStart: () => void }) {
  return <><PageHeading eyebrow="Minhas análises" title="Clareza que não se perde." description="Guardamos diagnóstico, ponto de atenção, próxima ação, as mensagens sugeridas e o contexto que você adicionar. Nunca o print, o áudio ou a conversa original." />{analyses.length ? <div className="space-y-4" data-testid="analysis-history-list">{analyses.map((analysis) => <HistoryItem key={analysis.id} analysis={analysis} />)}</div> : <div className="rounded-2xl border border-border bg-card"><EmptyState icon={History} title="Sua história de clareza começa aqui" description="Faça sua primeira análise. Só o essencial será salvo." /><div className="flex flex-col items-center justify-center gap-3 px-6 pb-8 sm:flex-row"><Button type="button" variant="outline" onClick={onExample} className="gap-2" data-testid="history-example-button"><Eye size={15} /> Ver exemplo</Button><Button type="button" onClick={onStart} className="gap-2 bg-primary" data-testid="history-start-whatsapp"><ArrowRight size={15} /> Analisar minha primeira conversa</Button></div></div>}</>;
}

function PerformanceView({ dashboard }: { dashboard?: DashboardResponse }) {
  const maxCalls = Math.max(...(dashboard?.performance ?? []).map((day) => day.calls), 1);
  return <><PageHeading eyebrow="Semana" title="O que aconteceu. O que importa. O que fazer." description="Números suficientes para orientar — sem transformar o CLARITY em um dashboard corporativo." /><div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4" data-testid="weekly-metrics"><Metric label="Conversas" value={String(dashboard?.summary.week_calls ?? 0)} icon={MessageCircle} /><Metric label="Vendas" value={String(dashboard?.summary.week_sales ?? 0)} icon={TrendingUp} /><Metric label="Conversão" value={`${dashboard?.summary.week_calls ? ((dashboard.summary.week_sales / dashboard.summary.week_calls) * 100).toFixed(1) : "0.0"}%`} icon={Target} /><Metric label="Receita" value={money.format(dashboard?.summary.week_revenue ?? 0)} icon={CircleDollarSign} /></div><div className="mt-8 grid gap-8 lg:grid-cols-[1.25fr_.75fr]"><section className="rounded-2xl border border-border bg-card p-5 sm:p-6" data-testid="weekly-chart"><div className="flex items-center justify-between"><h2 className="font-heading text-lg font-extrabold text-foreground">Ritmo da semana</h2><span className="text-xs text-muted-foreground">Conversas / vendas</span></div><div className="mt-8 flex h-56 items-end gap-3 border-b border-border">{(dashboard?.performance ?? []).map((day) => <div key={day.label} className="flex h-full flex-1 flex-col items-center justify-end"><div className="flex h-full items-end gap-1"><span className="w-3 rounded-t bg-brand" style={{ height: `${Math.max((day.calls / maxCalls) * 88, 2)}%` }} /><span className="w-3 rounded-t bg-[#24c6e8]" style={{ height: `${Math.max((day.sales / maxCalls) * 88, 2)}%` }} /></div><span className="py-2 text-[10px] font-bold text-muted-foreground">{dayNames[day.label] ?? day.label}</span></div>)}</div></section><section className="rounded-2xl bg-[#071525] p-6 text-white" data-testid="weekly-insights"><p className="text-xs font-bold uppercase tracking-[0.18em] text-[#65dff5]">Leitura da semana</p>{dashboard?.insights.sufficient_data ? <div className="mt-5"><p className="text-sm text-slate-300">Com {dashboard.insights.analysis_count} conversas analisadas, estes pontos merecem atenção:</p><ul className="mt-4 space-y-3">{dashboard.insights.blind_spots.map((spot, index) => <li key={`${spot}-${index}`} className="flex gap-2 text-sm leading-5 text-slate-200"><Eye size={15} className="mt-0.5 shrink-0 text-[#24c6e8]" />{spot}</li>)}</ul>{dashboard.insights.next_priority && <div className="mt-6 border-t border-white/10 pt-5"><p className="text-[10px] font-bold uppercase tracking-wider text-[#65dff5]">Próxima prioridade</p><p className="mt-2 text-sm font-bold leading-6">{dashboard.insights.next_priority}</p></div>}</div> : <div className="mt-8"><Sparkles size={23} className="text-[#24c6e8]" /><p className="mt-4 text-lg font-bold">Ainda é cedo para concluir.</p><p className="mt-2 text-sm leading-6 text-muted-foreground">Analise pelo menos 3 conversas nesta semana. O CLARITY só mostra padrões quando há informação suficiente.</p><p className="mt-4 text-xs font-bold text-[#65dff5]">{dashboard?.insights.analysis_count ?? 0} de 3 análises</p></div>}</section></div></>;
}

function Metric({ label, value, icon: Icon }: { label: string; value: string; icon: typeof MessageCircle }) {
  return <div className="border-l-2 border-[#24c6e8] pl-4" data-testid={`metric-${label.toLowerCase()}`}><div className="flex items-center gap-2 text-muted-foreground"><Icon size={14} /><span className="text-[10px] font-bold uppercase tracking-wider">{label}</span></div><p className="mt-2 font-heading text-2xl font-extrabold text-foreground">{value}</p></div>;
}
