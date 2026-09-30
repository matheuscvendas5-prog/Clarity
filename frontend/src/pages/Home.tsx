import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  BarChart3,
  CalendarClock,
  Check,
  ChevronRight,
  CircleDollarSign,
  ClipboardCheck,
  Clock3,
  Copy,
  FileAudio,
  Headphones,
  Image as ImageIcon,
  LayoutDashboard,
  ListTodo,
  LogOut,
  LoaderCircle,
  MessageCircle,
  PhoneCall,
  Plus,
  Sparkles,
  Target,
  TrendingUp,
  Upload,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { apiGet, apiPatch, apiPost, apiPostFormData } from "@/lib/api";
import type { AuthUser } from "@/lib/auth";
import { endSession } from "@/lib/session";

type View = "overview" | "call" | "whatsapp" | "agenda" | "report";
type LogKind = "call" | "sale";
type Priority = "alta" | "media" | "baixa";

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
}

interface Summary {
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

interface DashboardResponse {
  summary: Summary;
  performance: DailyPerformance[];
  upcoming_tasks: Task[];
}

interface CallAnalysis {
  id: string;
  user_id: string;
  summary: string;
  missing_points: string[];
  next_step: string;
  objections: string[];
  interest_level: "alto" | "médio" | "baixo";
  transcript: string;
  analyzed_by: string;
}

interface WhatsAppAnalysis {
  id: string;
  user_id: string;
  key_excerpt: string;
  tactic: string;
  suggested_messages: string[];
  next_step: string;
  analyzed_by: string;
}

const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const dayNames: Record<string, string> = { Mon: "Seg", Tue: "Ter", Wed: "Qua", Thu: "Qui", Fri: "Sex", Sat: "Sáb", Sun: "Dom" };

const navItems: { id: View; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "overview", label: "Visão geral", icon: LayoutDashboard },
  { id: "call", label: "Analisar ligação", icon: Headphones },
  { id: "whatsapp", label: "Follow-up WhatsApp", icon: MessageCircle },
  { id: "agenda", label: "Agenda e tarefas", icon: ListTodo },
  { id: "report", label: "Relatório semanal", icon: BarChart3 },
];

function SectionTitle({ eyebrow, title, description }: { eyebrow: string; title: string; description?: string }) {
  return (
    <div className="mb-7" data-testid={`section-title-${eyebrow.toLowerCase().replaceAll(" ", "-")}`}>
      <p className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-[#0f6976]" data-testid={`${eyebrow.toLowerCase().replaceAll(" ", "-")}-eyebrow`}>{eyebrow}</p>
      <h1 className="font-heading text-3xl font-extrabold tracking-tight text-[#0a3a40]" data-testid={`${title.toLowerCase().replaceAll(" ", "-")}-heading`}>{title}</h1>
      {description && <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500" data-testid={`${title.toLowerCase().replaceAll(" ", "-")}-description`}>{description}</p>}
    </div>
  );
}

function MetricCard({ testId, label, value, helper, icon: Icon, tone = "blue" }: { testId: string; label: string; value: string; helper: string; icon: typeof PhoneCall; tone?: "blue" | "green" | "amber" | "teal" }) {
  const styles = {
    blue: "bg-[#f0f9fa] text-[#0f4c5c]",
    green: "bg-emerald-50 text-emerald-700",
    amber: "bg-amber-50 text-amber-700",
    teal: "bg-[#e6f5f2] text-[#087f6d]",
  };
  return (
    <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_8px_30px_rgba(15,41,47,0.04)] transition-transform duration-200 hover:-translate-y-0.5" data-testid={testId}>
      <div className="flex items-start justify-between gap-3">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500" data-testid={`${testId}-label`}>{label}</p>
        <span className={`flex h-9 w-9 items-center justify-center rounded-xl ${styles[tone]}`} data-testid={`${testId}-icon`}><Icon size={17} /></span>
      </div>
      <p className="mt-5 font-heading text-3xl font-extrabold tracking-tight text-[#0f292f]" data-testid={`${testId}-value`}>{value}</p>
      <p className="mt-1 text-xs text-slate-500" data-testid={`${testId}-helper`}>{helper}</p>
    </div>
  );
}

function PriorityBadge({ priority, testId = "task-priority-badge" }: { priority: Priority; testId?: string }) {
  const labels = { alta: "Alta", media: "Média", baixa: "Baixa" };
  const classes = { alta: "border-red-200 bg-red-50 text-red-700", media: "border-amber-200 bg-amber-50 text-amber-700", baixa: "border-slate-200 bg-slate-50 text-slate-600" };
  return <span className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold ${classes[priority]}`} data-testid={testId}>{labels[priority]}</span>;
}

function TaskCard({ task, onComplete }: { task: Task; onComplete: (task: Task) => void }) {
  return (
    <div className={`group flex items-center gap-3 rounded-xl border p-3.5 transition-all duration-200 hover:border-[#9bcbd0] hover:bg-[#fbfefe] ${task.completed ? "border-slate-100 bg-slate-50/70 opacity-60" : "border-slate-200 bg-white"}`} data-testid={`task-item-card-${task.id}`}>
      <button type="button" onClick={() => onComplete(task)} className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full border transition-colors duration-200 ${task.completed ? "border-emerald-500 bg-emerald-500 text-white" : "border-slate-300 text-transparent hover:border-[#0f6976]"}`} aria-label={task.completed ? "Reabrir tarefa" : "Concluir tarefa"} data-testid={`task-status-checkbox-${task.id}`}>
        <Check size={16} strokeWidth={3} />
      </button>
      <div className="min-w-0 flex-1">
        <p className={`truncate text-sm font-semibold text-[#17383d] ${task.completed ? "line-through" : ""}`} data-testid={`task-item-title-${task.id}`}>{task.title}</p>
        <p className="mt-1 flex items-center gap-1 text-xs text-slate-500" data-testid={`task-item-meta-${task.id}`}><Clock3 size={12} /> {task.time} · {task.contact || "Contato não informado"}</p>
      </div>
      <PriorityBadge priority={task.priority} testId={`task-priority-badge-${task.id}`} />
    </div>
  );
}

export default function Home({ user }: { user: AuthUser }) {
  const queryClient = useQueryClient();
  const [view, setView] = useState<View>("overview");
  const [showLogForm, setShowLogForm] = useState(false);
  const [logKind, setLogKind] = useState<LogKind>("call");
  const [logContact, setLogContact] = useState("");
  const [logAmount, setLogAmount] = useState("");
  const [logNotes, setLogNotes] = useState("");
  const [transcript, setTranscript] = useState("");
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [callResult, setCallResult] = useState<CallAnalysis | null>(null);
  const [whatsappText, setWhatsappText] = useState("");
  const [whatsappImage, setWhatsappImage] = useState<File | null>(null);
  const [whatsappResult, setWhatsappResult] = useState<WhatsAppAnalysis | null>(null);
  const [taskTitle, setTaskTitle] = useState("");
  const [taskContact, setTaskContact] = useState("");
  const [taskDate, setTaskDate] = useState("");
  const [taskTime, setTaskTime] = useState("09:00");
  const [taskPriority, setTaskPriority] = useState<Priority>("media");

  const dashboardQuery = useQuery({ queryKey: ["dashboard"], queryFn: () => apiGet<DashboardResponse>("/dashboard"), retry: false });
  const tasksQuery = useQuery({ queryKey: ["tasks"], queryFn: () => apiGet<Task[]>("/tasks"), retry: false });
  const summary = dashboardQuery.data?.summary;
  const tasks = tasksQuery.data ?? dashboardQuery.data?.upcoming_tasks ?? [];
  const todayTasks = tasks.filter((task) => !task.completed);
  const nextTask = todayTasks[0];

  const refreshDashboard = () => {
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    queryClient.invalidateQueries({ queryKey: ["tasks"] });
  };

  const logMutation = useMutation({
    mutationFn: () => apiPost<{ id: string }>("/logs", { kind: logKind, contact: logContact, amount: Number(logAmount || 0), notes: logNotes }),
    onSuccess: () => { refreshDashboard(); setLogContact(""); setLogAmount(""); setLogNotes(""); setShowLogForm(false); toast.success(logKind === "sale" ? "Venda registrada" : "Ligação registrada", { description: "Os indicadores do painel foram atualizados." }); },
    onError: () => toast.error("Não foi possível salvar o registro."),
  });

  const taskMutation = useMutation({
    mutationFn: () => apiPost<Task>("/tasks", { title: taskTitle, contact: taskContact, date: taskDate || summary?.today, time: taskTime, priority: taskPriority }),
    onSuccess: () => { refreshDashboard(); setTaskTitle(""); setTaskContact(""); toast.success("Tarefa criada", { description: "O próximo passo já está na sua agenda." }); },
    onError: () => toast.error("Preencha o título da tarefa para continuar."),
  });

  const completeMutation = useMutation({
    mutationFn: (task: Task) => apiPatch<Task>(`/tasks/${task.id}`, { completed: !task.completed }),
    onSuccess: (_, task) => { refreshDashboard(); toast.success(task.completed ? "Tarefa reaberta" : "Tarefa concluída"); },
  });

  const callMutation = useMutation({
    mutationFn: () => { const data = new FormData(); if (audioFile) data.append("audio", audioFile); data.append("transcript", transcript); return apiPostFormData<CallAnalysis>("/analysis/call", data); },
    onSuccess: (data) => { setCallResult(data); toast.success("Ligação analisada", { description: "Seu próximo passo está pronto." }); },
    onError: () => toast.error("Não foi possível analisar agora. Tente novamente."),
  });

  const whatsappMutation = useMutation({
    mutationFn: () => { const data = new FormData(); if (whatsappImage) data.append("image", whatsappImage); data.append("conversation_text", whatsappText); return apiPostFormData<WhatsAppAnalysis>("/analysis/whatsapp", data); },
    onSuccess: (data) => { setWhatsappResult(data); toast.success("Follow-up preparado", { description: "Escolha a mensagem que combina com o momento." }); },
    onError: () => toast.error("Não foi possível analisar a conversa agora."),
  });

  const maxCalls = Math.max(...(dashboardQuery.data?.performance ?? []).map((day) => day.calls), 1);
  const dailyProgress = Math.min(((summary?.calls ?? 0) / (summary?.daily_goal || 12)) * 100, 100);
  const weeklyProgress = Math.min(((summary?.week_calls ?? 0) / (summary?.weekly_goal || 60)) * 100, 100);
  const dateLabel = useMemo(() => summary?.today ? new Intl.DateTimeFormat("pt-BR", { weekday: "long", day: "numeric", month: "long" }).format(new Date(`${summary.today}T12:00:00`)) : "seu dia de vendas", [summary?.today]);
  const userInitials = user.name.split(" ").map((part) => part[0]).slice(0, 2).join("").toUpperCase() || user.email.slice(0, 2).toUpperCase();

  const goToLog = (kind: LogKind) => { setLogKind(kind); setShowLogForm(true); setView("overview"); };

  return (
    <div className="min-h-screen bg-[#f8fafc] text-[#0f292f]" data-testid="sales-copilot-app">
      <aside className="fixed inset-y-0 left-0 z-20 hidden w-[252px] flex-col bg-[#072b30] px-5 py-6 text-white lg:flex" data-testid="main-sidebar">
        <div className="flex items-center gap-3 px-2" data-testid="brand-lockup">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#10b981] text-[#052226] shadow-[0_0_0_5px_rgba(16,185,129,0.12)]"><Sparkles size={20} strokeWidth={2.5} /></div>
          <div><p className="font-heading text-lg font-extrabold tracking-tight" data-testid="brand-name">CLARITY</p><p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#8bd5c1]" data-testid="brand-subtitle">Copiloto comercial</p></div>
        </div>
        <div className="my-9 px-2"><p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#77a6aa]" data-testid="nav-label">Seu espaço de vendas</p></div>
        <nav className="space-y-1" aria-label="Navegação principal" data-testid="main-navigation">
          {navItems.map((item) => { const Icon = item.icon; const active = view === item.id; return <button type="button" key={item.id} onClick={() => setView(item.id)} className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-3 text-left text-sm font-medium transition-all duration-200 ${active ? "bg-white/10 text-white shadow-inner" : "text-[#a8c4c5] hover:bg-white/5 hover:text-white"}`} data-testid={`nav-${item.id}-button`}><Icon size={18} className={active ? "text-[#55d5ad]" : "text-[#76a3a5]"} /><span data-testid={`nav-${item.id}-label`}>{item.label}</span>{active && <span className="ml-auto h-1.5 w-1.5 rounded-full bg-[#10b981]" />}</button>; })}
        </nav>
        <div className="mt-auto rounded-2xl border border-white/10 bg-white/[0.06] p-4" data-testid="sidebar-tip-card"><div className="mb-3 flex items-center gap-2 text-[#8be3c9]"><Target size={16} /><span className="text-xs font-bold uppercase tracking-wider" data-testid="sidebar-tip-label">Foco de hoje</span></div><p className="text-sm leading-5 text-[#d5e7e5]" data-testid="sidebar-tip-text">Cada conversa precisa terminar com um próximo passo claro.</p></div>
      </aside>

      <main className="min-h-screen lg:ml-[252px]">
        <header className="flex items-center justify-between border-b border-slate-200/80 bg-white/70 px-5 py-4 backdrop-blur-xl sm:px-8" data-testid="top-header">
          <div className="flex items-center gap-3 lg:hidden"><div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0a3a40] text-[#8be3c9]"><Sparkles size={17} /></div><span className="font-heading font-extrabold text-[#0a3a40]" data-testid="mobile-brand-name">CLARITY</span></div>
          <div className="hidden lg:block"><p className="text-xs font-medium capitalize text-slate-400" data-testid="current-date-label">{dateLabel}</p><p className="mt-0.5 text-sm font-semibold text-[#0f292f]" data-testid="header-context">Painel do vendedor</p></div>
          <div className="flex items-center gap-3"><span className="hidden items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700 sm:flex" data-testid="ai-status"><span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> IA pronta para ajudar</span><span className="hidden text-xs font-semibold text-slate-600 md:inline" data-testid="authenticated-user-name">{user.name}</span><div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#d9eef0] text-xs font-bold text-[#0a3a40]" data-testid="user-avatar">{userInitials}</div><button type="button" onClick={() => void endSession()} className="flex h-9 w-9 items-center justify-center rounded-xl text-slate-500 transition-colors hover:bg-red-50 hover:text-red-600" aria-label="Sair" title="Sair" data-testid="logout-button"><LogOut size={17} /></button></div>
        </header>

        <div className="flex gap-2 overflow-x-auto border-b border-slate-200 bg-white px-5 py-2 lg:hidden" data-testid="mobile-navigation">{navItems.map((item) => { const Icon = item.icon; return <button type="button" key={item.id} onClick={() => setView(item.id)} className={`flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-xs font-semibold ${view === item.id ? "bg-[#e0f2f7] text-[#0f4c5c]" : "text-slate-500"}`} data-testid={`mobile-nav-${item.id}-button`}><Icon size={14} />{item.label}</button>; })}</div>

        <div className="mx-auto max-w-[1440px] p-5 sm:p-7 lg:p-10" data-testid="page-content">
          {view === "overview" && <>
            <SectionTitle eyebrow="Visão geral" title={`Bom dia, ${user.name.split(" ")[0]}.`} description="Tenha clareza do que aconteceu e saia daqui sabendo exatamente quem contatar em seguida." />
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:gap-8">
              <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-[#0a3a40] to-[#0f4c5c] p-6 text-white shadow-[0_18px_45px_rgba(10,58,64,0.18)] sm:p-8 lg:col-span-8" data-testid="priority-action-area">
                <div className="relative z-10 max-w-xl"><div className="mb-7 flex items-center gap-2 text-[#8be3c9]"><span className="flex h-7 w-7 items-center justify-center rounded-lg bg-white/10"><Sparkles size={14} /></span><span className="text-xs font-bold uppercase tracking-[0.17em]" data-testid="priority-eyebrow">Ação prioritária</span></div><h2 className="font-heading text-2xl font-extrabold tracking-tight sm:text-3xl" data-testid="priority-action-heading">A próxima conversa pode destravar seu dia.</h2><p className="mt-3 max-w-md text-sm leading-6 text-[#c4dfde]" data-testid="priority-action-description">Registre o que já aconteceu ou use a IA para transformar uma conversa em um plano de ação.</p><div className="mt-8 flex flex-wrap gap-3"><Button type="button" onClick={() => setView("call")} className="gap-2 bg-[#10b981] text-[#052226] hover:bg-[#34d399]" data-testid="priority-analyze-call-button"><Headphones size={16} /> Analisar ligação <ChevronRight size={15} /></Button><Button type="button" variant="outline" onClick={() => goToLog("call")} className="border-white/20 bg-white/5 text-white hover:bg-white/10 hover:text-white" data-testid="priority-log-call-button"><PhoneCall size={16} /> Registrar agora</Button></div></div><div className="pointer-events-none absolute -right-12 -top-16 h-60 w-60 rounded-full border-[28px] border-white/[0.04]" /><div className="pointer-events-none absolute -bottom-24 right-24 h-64 w-64 rounded-full border-[1px] border-[#7bdac3]/20" /></section>
              <aside className="rounded-3xl border border-slate-200 bg-white p-6 shadow-[0_8px_30px_rgba(15,41,47,0.04)] lg:col-span-4" data-testid="kpi-sidebar"><div className="flex items-center justify-between"><div><p className="text-xs font-semibold uppercase tracking-[0.15em] text-slate-400" data-testid="next-task-eyebrow">Próximo compromisso</p><p className="mt-2 text-lg font-bold text-[#0f292f]" data-testid="next-task-heading">{nextTask ? nextTask.title : "Sua agenda está livre"}</p></div><CalendarClock className="text-[#0f6976]" size={22} /></div>{nextTask ? <div className="mt-6 rounded-2xl bg-[#f0f9fa] p-4" data-testid="next-task-card"><div className="flex items-center justify-between"><span className="flex items-center gap-1.5 text-xs font-semibold text-[#0f6976]" data-testid="next-task-time"><Clock3 size={14} /> {nextTask.time}</span><PriorityBadge priority={nextTask.priority} /></div><p className="mt-3 text-sm font-medium text-[#17383d]" data-testid="next-task-contact">{nextTask.contact || "Contato a definir"}</p></div> : <div className="mt-6 rounded-2xl border border-dashed border-[#a8d8d9] bg-[#f8fdfd] p-4" data-testid="next-task-empty"><p className="text-sm text-slate-500" data-testid="next-task-empty-text">Crie uma tarefa para nunca perder o timing de um follow-up.</p></div>}<button type="button" onClick={() => setView("agenda")} className="mt-5 flex items-center gap-1 text-sm font-bold text-[#0f6976] transition-colors hover:text-[#0a3a40]" data-testid="view-agenda-button">Ver minha agenda <ChevronRight size={15} /></button></aside>
            </div>

            <div className="mt-7 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4" data-testid="kpi-grid"><MetricCard testId="kpi-calls-count-card" label="Ligações hoje" value={String(summary?.calls ?? 0)} helper={`${summary?.daily_goal ?? 12} é sua meta diária`} icon={PhoneCall} /><MetricCard testId="kpi-sales-count-card" label="Vendas fechadas" value={String(summary?.sales ?? 0)} helper={`${summary?.week_sales ?? 0} na semana`} icon={TrendingUp} tone="green" /><MetricCard testId="kpi-conversion-rate-card" label="Conversão" value={`${(summary?.conversion_rate ?? 0).toFixed(1)}%`} helper="Vendas por ligação" icon={Target} tone="amber" /><MetricCard testId="kpi-revenue-total-card" label="Receita hoje" value={money.format(summary?.revenue ?? 0)} helper={`${money.format(summary?.week_revenue ?? 0)} na semana`} icon={CircleDollarSign} tone="teal" /></div>

            <div className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-12 lg:gap-8"><section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-[0_8px_30px_rgba(15,41,47,0.04)] lg:col-span-7" data-testid="daily-progress-card"><div className="flex items-start justify-between"><div><p className="text-xs font-semibold uppercase tracking-[0.15em] text-slate-400" data-testid="daily-progress-label">Ritmo de hoje</p><h2 className="mt-2 font-heading text-xl font-bold text-[#0f292f]" data-testid="daily-progress-heading">Mais uma boa conversa de cada vez</h2></div><span className="rounded-full bg-[#e0f2f7] px-3 py-1 text-xs font-bold text-[#0f4c5c]" data-testid="daily-progress-percent">{Math.round(dailyProgress)}%</span></div><div className="mt-7"><div className="mb-2 flex justify-between text-xs font-semibold text-slate-500"><span data-testid="daily-progress-current">{summary?.calls ?? 0} de {summary?.daily_goal ?? 12} ligações</span><span data-testid="daily-progress-remaining">{Math.max((summary?.daily_goal ?? 12) - (summary?.calls ?? 0), 0)} restantes</span></div><div className="h-3 overflow-hidden rounded-full bg-slate-100" data-testid="daily-progress-bar"><div className="h-full rounded-full bg-gradient-to-r from-[#0f6976] to-[#10b981] transition-all duration-500" style={{ width: `${dailyProgress}%` }} /></div></div><div className="mt-8 grid grid-cols-2 gap-3"><button type="button" onClick={() => goToLog("call")} className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 px-3 py-3 text-sm font-semibold text-[#0f4c5c] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#8ec8cc] hover:bg-[#f7fcfc]" data-testid="open-log-call-modal-button"><Plus size={16} /> Registrar ligação</button><button type="button" onClick={() => goToLog("sale")} className="flex items-center justify-center gap-2 rounded-xl bg-[#0a3a40] px-3 py-3 text-sm font-semibold text-white transition-all duration-200 hover:-translate-y-0.5 hover:bg-[#0f4c5c]" data-testid="open-log-sale-modal-button"><CircleDollarSign size={16} /> Registrar venda</button></div>{showLogForm && <div className="mt-6 rounded-2xl border border-[#b8dfe0] bg-[#f7fcfc] p-4" data-testid="log-entry-form"><div className="mb-4 flex items-center justify-between"><p className="text-sm font-bold text-[#0f292f]" data-testid="log-form-heading">Registro rápido</p><button type="button" onClick={() => setShowLogForm(false)} className="text-xs font-semibold text-slate-400 hover:text-slate-700" data-testid="close-log-form-button">Fechar</button></div><div className="grid gap-3 sm:grid-cols-2"><label className="text-xs font-semibold text-slate-600" data-testid="log-kind-label">Tipo<select value={logKind} onChange={(event) => setLogKind(event.target.value as LogKind)} className="mt-1.5 h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm font-normal text-slate-700 outline-none focus:ring-2 focus:ring-[#13697d]" data-testid="log-kind-select"><option value="call">Ligação</option><option value="sale">Venda</option></select></label><label className="text-xs font-semibold text-slate-600" data-testid="log-contact-label">Contato<input value={logContact} onChange={(event) => setLogContact(event.target.value)} placeholder="Ex.: Mariana, Loja Sol" className="mt-1.5 h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm font-normal text-slate-700 outline-none focus:ring-2 focus:ring-[#13697d]" data-testid="log-contact-input" /></label></div>{logKind === "sale" && <label className="mt-3 block text-xs font-semibold text-slate-600" data-testid="log-amount-label">Valor da venda<input type="number" min="0" value={logAmount} onChange={(event) => setLogAmount(event.target.value)} placeholder="0,00" className="mt-1.5 h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm font-normal text-slate-700 outline-none focus:ring-2 focus:ring-[#13697d]" data-testid="log-amount-input" /></label>}<label className="mt-3 block text-xs font-semibold text-slate-600" data-testid="log-notes-label">Observação<textarea value={logNotes} onChange={(event) => setLogNotes(event.target.value)} placeholder="O que ficou combinado?" className="mt-1.5 min-h-20 w-full resize-none rounded-lg border border-slate-200 bg-white p-3 text-sm font-normal text-slate-700 outline-none focus:ring-2 focus:ring-[#13697d]" data-testid="log-notes-input" /></label><Button type="button" onClick={() => logMutation.mutate()} disabled={logMutation.isPending} className="mt-4 w-full gap-2 bg-[#0a3a40] hover:bg-[#0f4c5c]" data-testid="log-entry-submit-button">{logMutation.isPending ? <LoaderCircle className="animate-spin" size={16} /> : <Check size={16} />}{logMutation.isPending ? "Salvando..." : "Salvar registro"}</Button></div>}</section><section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-[0_8px_30px_rgba(15,41,47,0.04)] lg:col-span-5" data-testid="quick-actions-card"><div className="flex items-center justify-between"><div><p className="text-xs font-semibold uppercase tracking-[0.15em] text-slate-400" data-testid="quick-actions-eyebrow">Atalhos inteligentes</p><h2 className="mt-2 font-heading text-xl font-bold text-[#0f292f]" data-testid="quick-actions-heading">Transforme conversa em ação</h2></div><Sparkles size={20} className="text-[#10b981]" /></div><div className="mt-6 space-y-3"><button type="button" onClick={() => setView("call")} className="flex w-full items-center gap-3 rounded-2xl border border-slate-200 p-3.5 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-[#a9d9db]" data-testid="quick-action-call-button"><span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#e0f2f7] text-[#0f4c5c]"><FileAudio size={17} /></span><span className="flex-1"><span className="block text-sm font-bold text-[#17383d]" data-testid="quick-action-call-title">O que faltou na ligação?</span><span className="block text-xs text-slate-500" data-testid="quick-action-call-description">Descubra seu próximo passo</span></span><ChevronRight size={16} className="text-slate-400" /></button><button type="button" onClick={() => setView("whatsapp")} className="flex w-full items-center gap-3 rounded-2xl border border-slate-200 p-3.5 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-[#a9d9db]" data-testid="quick-action-whatsapp-button"><span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700"><MessageCircle size={17} /></span><span className="flex-1"><span className="block text-sm font-bold text-[#17383d]" data-testid="quick-action-whatsapp-title">Precisa responder no WhatsApp?</span><span className="block text-xs text-slate-500" data-testid="quick-action-whatsapp-description">Receba três sugestões prontas</span></span><ChevronRight size={16} className="text-slate-400" /></button></div><div className="mt-6 flex items-center gap-2 border-t border-slate-100 pt-5 text-xs text-slate-500" data-testid="quick-actions-tip"><ClipboardCheck size={15} className="text-[#0f6976]" /> <span data-testid="quick-actions-tip-text">O foco é sair de cada conversa com clareza.</span></div></section></div>
          </>}

          {view === "call" && <CallView transcript={transcript} setTranscript={setTranscript} audioFile={audioFile} setAudioFile={setAudioFile} result={callResult} mutation={callMutation} onSchedule={() => setView("agenda")} />}
          {view === "whatsapp" && <WhatsAppView text={whatsappText} setText={setWhatsappText} image={whatsappImage} setImage={setWhatsappImage} result={whatsappResult} mutation={whatsappMutation} onSchedule={() => setView("agenda")} />}
          {view === "agenda" && <AgendaView tasks={tasks} summary={summary} title={taskTitle} setTitle={setTaskTitle} contact={taskContact} setContact={setTaskContact} date={taskDate} setDate={setTaskDate} time={taskTime} setTime={setTaskTime} priority={taskPriority} setPriority={setTaskPriority} mutation={taskMutation} onComplete={(task) => completeMutation.mutate(task)} />}
          {view === "report" && <ReportView data={dashboardQuery.data} maxCalls={maxCalls} weeklyProgress={weeklyProgress} />}
        </div>
      </main>
    </div>
  );
}

function CallView({ transcript, setTranscript, audioFile, setAudioFile, result, mutation, onSchedule }: { transcript: string; setTranscript: (value: string) => void; audioFile: File | null; setAudioFile: (file: File | null) => void; result: CallAnalysis | null; mutation: { isPending: boolean; mutate: () => void }; onSchedule: () => void }) {
  return <><SectionTitle eyebrow="Coach de vendas" title="Análise de ligação" description="Envie o áudio ou cole a transcrição. Você recebe clareza sobre o que faltou e um próximo passo prático." /><div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:gap-8"><section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5" data-testid="call-analysis-form"><div className="mb-6 flex items-center gap-3"><span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#e0f2f7] text-[#0f4c5c]"><Headphones size={21} /></span><div><h2 className="font-heading text-lg font-bold text-[#0f292f]" data-testid="call-form-heading">Traga a conversa</h2><p className="text-xs text-slate-500" data-testid="call-form-subheading">MP3, WAV, M4A ou transcrição</p></div></div><label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#a8d8d9] bg-[#f8fdfd] px-5 py-8 text-center transition-colors hover:border-[#0f6976]" data-testid="call-audio-dropzone"><Upload className="mb-3 text-[#0f6976]" size={24} /><span className="text-sm font-semibold text-[#0f4c5c]" data-testid="call-upload-label">{audioFile ? audioFile.name : "Escolher áudio da ligação"}</span><span className="mt-1 text-xs text-slate-500" data-testid="call-upload-help">Clique para procurar no dispositivo</span><input type="file" accept="audio/*" onChange={(event) => setAudioFile(event.target.files?.[0] ?? null)} className="sr-only" data-testid="call-audio-upload-input" /></label><div className="my-5 flex items-center gap-3 text-[11px] font-semibold uppercase tracking-widest text-slate-400"><span className="h-px flex-1 bg-slate-200" /> ou cole o texto <span className="h-px flex-1 bg-slate-200" /></div><textarea value={transcript} onChange={(event) => setTranscript(event.target.value)} placeholder="Ex.: Cliente disse que precisa pensar no investimento..." className="min-h-36 w-full resize-none rounded-2xl border border-slate-200 bg-slate-50/50 p-4 text-sm leading-6 text-slate-700 outline-none transition focus:border-[#70b8be] focus:bg-white focus:ring-2 focus:ring-[#d8f0f1]" data-testid="call-transcript-textarea" /><Button type="button" disabled={mutation.isPending || (!audioFile && !transcript.trim())} onClick={() => mutation.mutate()} className="mt-4 w-full gap-2 bg-[#0a3a40] py-5 hover:bg-[#0f4c5c]" data-testid="call-analyze-submit-button">{mutation.isPending ? <><LoaderCircle className="animate-spin" size={16} /> Analisando fala do cliente...</> : <><Sparkles size={16} /> Analisar com IA</>}</Button></section><section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7" data-testid="call-analysis-result"><div className="flex items-center justify-between"><div><p className="text-xs font-semibold uppercase tracking-[0.15em] text-slate-400" data-testid="call-result-eyebrow">Leitura da conversa</p><h2 className="mt-2 font-heading text-xl font-bold text-[#0f292f]" data-testid="call-result-heading">{result ? "Seu plano de ação" : "O resultado aparece aqui"}</h2></div>{result && <Badge className="border-emerald-200 bg-emerald-50 text-emerald-700" data-testid="call-interest-badge">Interesse {result.interest_level}</Badge>}</div>{!result ? <div className="flex min-h-[390px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-slate-50/60 px-8 text-center"><div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-[#e0f2f7] text-[#0f6976]"><Sparkles size={24} /></div><p className="max-w-xs text-sm leading-6 text-slate-500" data-testid="call-result-empty">Faça o upload de uma ligação para descobrir o que está entre você e o próximo sim.</p></div> : <div className="mt-6 space-y-4"><div className="rounded-2xl bg-[#f8fafc] p-4" data-testid="call-summary-card"><p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-400" data-testid="call-summary-label">Resumo direto</p><p className="text-sm leading-6 text-[#334155]" data-testid="call-summary-text">{result.summary}</p></div><div className="rounded-2xl border border-amber-200 bg-amber-50/60 p-4" data-testid="call-missing-points-card"><p className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-700" data-testid="call-missing-points-label"><Target size={14} /> O que faltou</p><ul className="space-y-2" data-testid="call-missing-points-list">{result.missing_points.map((point) => <li key={point} className="flex gap-2 text-sm leading-5 text-amber-900"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500" />{point}</li>)}</ul></div><div className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4" data-testid="call-next-step-card"><p className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-700" data-testid="call-next-step-label"><TrendingUp size={14} /> Próximo passo recomendado</p><p className="text-sm font-medium leading-6 text-emerald-950" data-testid="call-next-step-text">{result.next_step}</p><Button type="button" variant="outline" onClick={onSchedule} className="mt-4 gap-2 border-emerald-300 bg-white text-emerald-800 hover:bg-emerald-100" data-testid="call-next-step-action-button"><CalendarClock size={15} /> Criar lembrete</Button></div><div className="flex flex-wrap gap-2" data-testid="call-objections-list">{result.objections.map((objection) => <Badge key={objection} variant="outline" data-testid="call-objection-badge">Objeção: {objection}</Badge>)}</div><p className="text-[11px] text-slate-400" data-testid="call-analysis-source">Analisado por {result.analyzed_by}</p></div>}</section></div></>;
}

function WhatsAppView({ text, setText, image, setImage, result, mutation, onSchedule }: { text: string; setText: (value: string) => void; image: File | null; setImage: (file: File | null) => void; result: WhatsAppAnalysis | null; mutation: { isPending: boolean; mutate: () => void }; onSchedule: () => void }) {
  const copyMessage = async (message: string) => {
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
  return <><SectionTitle eyebrow="Comunicação" title="Guia de follow-up WhatsApp" description="Entenda o momento da conversa e escolha uma mensagem que avance sem parecer insistente." /><div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:gap-8"><section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5" data-testid="whatsapp-analysis-form"><div className="mb-6 flex items-center gap-3"><span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700"><MessageCircle size={21} /></span><div><h2 className="font-heading text-lg font-bold text-[#0f292f]" data-testid="whatsapp-form-heading">Mostre a conversa</h2><p className="text-xs text-slate-500" data-testid="whatsapp-form-subheading">Print ou texto copiado do WhatsApp</p></div></div><label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#b7ddce] bg-[#f8fdfb] px-5 py-8 text-center transition-colors hover:border-emerald-500" data-testid="whatsapp-dropzone"><ImageIcon className="mb-3 text-emerald-600" size={24} /><span className="text-sm font-semibold text-emerald-800" data-testid="whatsapp-upload-label">{image ? image.name : "Escolher print da conversa"}</span><span className="mt-1 text-xs text-slate-500" data-testid="whatsapp-upload-help">PNG, JPG ou WEBP</span><input type="file" accept="image/png,image/jpeg,image/webp" onChange={(event) => setImage(event.target.files?.[0] ?? null)} className="sr-only" data-testid="whatsapp-screenshot-upload-input" /></label><div className="my-5 flex items-center gap-3 text-[11px] font-semibold uppercase tracking-widest text-slate-400"><span className="h-px flex-1 bg-slate-200" /> opcional <span className="h-px flex-1 bg-slate-200" /></div><textarea value={text} onChange={(event) => setText(event.target.value)} placeholder="Cole aqui a última mensagem do cliente..." className="min-h-36 w-full resize-none rounded-2xl border border-slate-200 bg-slate-50/50 p-4 text-sm leading-6 text-slate-700 outline-none transition focus:border-[#70b8be] focus:bg-white focus:ring-2 focus:ring-[#d8f0f1]" data-testid="whatsapp-conversation-textarea" /><Button type="button" disabled={mutation.isPending || (!image && !text.trim())} onClick={() => mutation.mutate()} className="mt-4 w-full gap-2 bg-[#0a3a40] py-5 hover:bg-[#0f4c5c]" data-testid="whatsapp-analyze-button">{mutation.isPending ? <><LoaderCircle className="animate-spin" size={16} /> Extraindo contexto...</> : <><Sparkles size={16} /> Criar guia de follow-up</>}</Button></section><section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7" data-testid="whatsapp-analysis-result"><div className="flex items-center justify-between"><div><p className="text-xs font-semibold uppercase tracking-[0.15em] text-slate-400" data-testid="whatsapp-result-eyebrow">Leitura estratégica</p><h2 className="mt-2 font-heading text-xl font-bold text-[#0f292f]" data-testid="whatsapp-result-heading">{result ? "Escolha seu tom" : "Seu guia aparece aqui"}</h2></div>{result && <Badge className="border-[#b7ddce] bg-emerald-50 text-emerald-700" data-testid="whatsapp-tactic-badge">{result.tactic}</Badge>}</div>{!result ? <div className="flex min-h-[390px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-slate-50/60 px-8 text-center"><div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600"><MessageCircle size={24} /></div><p className="max-w-xs text-sm leading-6 text-slate-500" data-testid="whatsapp-result-empty">O melhor follow-up não é o mais longo. É o que respeita o momento e facilita a resposta.</p></div> : <div className="mt-6 space-y-4"><div className="rounded-2xl bg-[#f8fafc] p-4" data-testid="whatsapp-key-excerpt-card"><p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-400" data-testid="whatsapp-key-excerpt-label">Trecho-chave identificado</p><p className="text-sm leading-6 text-[#334155]" data-testid="whatsapp-key-excerpt-text">“{result.key_excerpt}”</p></div><div className="space-y-3" data-testid="whatsapp-suggestions-list">{result.suggested_messages.map((message, index) => <div key={message} className="group rounded-2xl border border-slate-200 p-4 transition-colors hover:border-[#a9d9db]" data-testid="whatsapp-suggestion-card"><div className="mb-2 flex items-center justify-between"><span className="text-xs font-bold uppercase tracking-wider text-[#0f6976]" data-testid={`whatsapp-suggestion-label-${index}`}>{["Direta", "Valor", "Urgência humana"][index] ?? "Sugestão"}</span><button type="button" onClick={() => copyMessage(message)} className="flex items-center gap-1 text-xs font-semibold text-slate-400 opacity-70 transition hover:text-[#0f6976] group-hover:opacity-100" data-testid={index === 0 ? "whatsapp-copy-message-button" : `whatsapp-copy-message-button-${index}`}><Copy size={13} /> Copiar</button></div><p className="text-sm leading-6 text-slate-700" data-testid="whatsapp-suggested-message-text">{message}</p></div>)}</div><div className="flex items-center justify-between rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4"><p className="max-w-md text-sm font-medium leading-5 text-emerald-950" data-testid="whatsapp-next-step-text">{result.next_step}</p><Button type="button" variant="outline" onClick={onSchedule} className="ml-3 shrink-0 gap-2 border-emerald-300 bg-white text-emerald-800 hover:bg-emerald-100" data-testid="whatsapp-create-reminder-button"><CalendarClock size={15} /> Lembrar</Button></div><p className="text-[11px] text-slate-400" data-testid="whatsapp-analysis-source">Analisado por {result.analyzed_by}</p></div>}</section></div></>;
}

function AgendaView({ tasks, summary, title, setTitle, contact, setContact, date, setDate, time, setTime, priority, setPriority, mutation, onComplete }: { tasks: Task[]; summary?: Summary; title: string; setTitle: (value: string) => void; contact: string; setContact: (value: string) => void; date: string; setDate: (value: string) => void; time: string; setTime: (value: string) => void; priority: Priority; setPriority: (value: Priority) => void; mutation: { isPending: boolean; mutate: () => void }; onComplete: (task: Task) => void }) {
  const openTasks = tasks.filter((task) => !task.completed);
  return <><SectionTitle eyebrow="Organização" title="Agenda de follow-ups" description="Tarefas simples, com horário e prioridade, para nenhum cliente esfriar por falta de próximo passo." />{openTasks.length > 0 && <div className="mb-6 flex items-center gap-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900" data-testid="task-reminder-banner"><span className="flex h-8 w-8 items-center justify-center rounded-xl bg-amber-100 text-amber-700"><Clock3 size={16} /></span><p data-testid="task-reminder-banner-text"><strong>Você tem {openTasks.length} tarefa{openTasks.length === 1 ? "" : "s"} em aberto.</strong> Reserve um horário para manter o ritmo.</p></div>}<div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:gap-8"><section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5" data-testid="new-task-form"><div className="mb-6 flex items-center gap-3"><span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#e0f2f7] text-[#0f4c5c]"><CalendarClock size={21} /></span><div><h2 className="font-heading text-lg font-bold text-[#0f292f]" data-testid="new-task-heading">Novo compromisso</h2><p className="text-xs text-slate-500" data-testid="new-task-subheading">Crie o próximo passo antes de encerrar.</p></div></div><label className="block text-xs font-semibold text-slate-600" data-testid="task-title-label">Tarefa<input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Ex.: Retomar proposta" className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal text-slate-700 outline-none focus:border-[#70b8be] focus:bg-white focus:ring-2 focus:ring-[#d8f0f1]" data-testid="task-title-input" /></label><label className="mt-4 block text-xs font-semibold text-slate-600" data-testid="task-contact-label">Contato<input value={contact} onChange={(event) => setContact(event.target.value)} placeholder="Nome ou empresa" className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal text-slate-700 outline-none focus:border-[#70b8be] focus:bg-white focus:ring-2 focus:ring-[#d8f0f1]" data-testid="task-contact-input" /></label><div className="mt-4 grid grid-cols-2 gap-3"><label className="text-xs font-semibold text-slate-600" data-testid="task-date-label">Data<input type="date" value={date || summary?.today || ""} onChange={(event) => setDate(event.target.value)} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal text-slate-700 outline-none focus:ring-2 focus:ring-[#13697d]" data-testid="task-date-input" /></label><label className="text-xs font-semibold text-slate-600" data-testid="task-time-label">Horário<input type="time" value={time} onChange={(event) => setTime(event.target.value)} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal text-slate-700 outline-none focus:ring-2 focus:ring-[#13697d]" data-testid="task-time-input" /></label></div><label className="mt-4 block text-xs font-semibold text-slate-600" data-testid="task-priority-label">Prioridade<select value={priority} onChange={(event) => setPriority(event.target.value as Priority)} className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal text-slate-700 outline-none focus:ring-2 focus:ring-[#13697d]" data-testid="task-priority-select"><option value="alta">Alta — não pode esperar</option><option value="media">Média — importante</option><option value="baixa">Baixa — quando houver espaço</option></select></label><Button type="button" disabled={mutation.isPending || !title.trim()} onClick={() => mutation.mutate()} className="mt-5 w-full gap-2 bg-[#0a3a40] py-5 hover:bg-[#0f4c5c]" data-testid="create-task-submit-button">{mutation.isPending ? <LoaderCircle className="animate-spin" size={16} /> : <Plus size={16} />}{mutation.isPending ? "Criando..." : "Adicionar à agenda"}</Button></section><section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7" data-testid="task-list"><div className="mb-5 flex items-center justify-between"><div><p className="text-xs font-semibold uppercase tracking-[0.15em] text-slate-400" data-testid="task-list-eyebrow">Próximos passos</p><h2 className="mt-2 font-heading text-xl font-bold text-[#0f292f]" data-testid="task-list-heading">Sua agenda</h2></div><span className="rounded-full bg-[#e0f2f7] px-3 py-1 text-xs font-bold text-[#0f4c5c]" data-testid="task-count-badge">{tasks.length} tarefa{tasks.length === 1 ? "" : "s"}</span></div>{tasks.length > 0 ? <div className="space-y-3" data-testid="task-schedule-list">{tasks.map((task) => <TaskCard key={task.id} task={task} onComplete={onComplete} />)}</div> : <div className="flex min-h-64 flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-slate-50/60 px-8 text-center"><CalendarClock className="mb-3 text-[#0f6976]" size={25} /><p className="text-sm font-semibold text-[#17383d]" data-testid="task-empty-heading">Sua agenda está esperando o primeiro próximo passo.</p><p className="mt-1 max-w-xs text-xs leading-5 text-slate-500" data-testid="task-empty-description">Depois de uma análise ou ligação, transforme a recomendação em uma tarefa.</p></div>}</section></div></>;
}

function ReportView({ data, maxCalls, weeklyProgress }: { data?: DashboardResponse; maxCalls: number; weeklyProgress: number }) {
  const summary = data?.summary;
  return <><SectionTitle eyebrow="Performance" title="Relatório semanal" description="Veja a cadência das suas conversas e se a semana está caminhando para a meta." /><div className="grid grid-cols-1 gap-4 sm:grid-cols-3"><div className="rounded-2xl border border-slate-200 bg-white p-5" data-testid="weekly-calls-card"><p className="text-xs font-semibold uppercase tracking-wider text-slate-400" data-testid="weekly-calls-label">Ligações na semana</p><p className="mt-3 font-heading text-3xl font-extrabold text-[#0f292f]" data-testid="weekly-calls-value">{summary?.week_calls ?? 0}</p></div><div className="rounded-2xl border border-slate-200 bg-white p-5" data-testid="weekly-sales-card"><p className="text-xs font-semibold uppercase tracking-wider text-slate-400" data-testid="weekly-sales-label">Vendas na semana</p><p className="mt-3 font-heading text-3xl font-extrabold text-emerald-700" data-testid="weekly-sales-value">{summary?.week_sales ?? 0}</p></div><div className="rounded-2xl border border-slate-200 bg-white p-5" data-testid="weekly-revenue-card"><p className="text-xs font-semibold uppercase tracking-wider text-slate-400" data-testid="weekly-revenue-label">Receita na semana</p><p className="mt-3 font-heading text-3xl font-extrabold text-[#0f6976]" data-testid="weekly-revenue-value">{money.format(summary?.week_revenue ?? 0)}</p></div></div><div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-12 lg:gap-8"><section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-8" data-testid="weekly-performance-chart"><div className="flex items-center justify-between"><div><p className="text-xs font-semibold uppercase tracking-[0.15em] text-slate-400" data-testid="chart-eyebrow">Cadência comercial</p><h2 className="mt-2 font-heading text-xl font-bold text-[#0f292f]" data-testid="chart-heading">Ligações x vendas</h2></div><div className="flex gap-3 text-xs font-semibold text-slate-500"><span className="flex items-center gap-1.5" data-testid="chart-calls-legend"><span className="h-2 w-2 rounded-full bg-[#0f6976]" /> Ligações</span><span className="flex items-center gap-1.5" data-testid="chart-sales-legend"><span className="h-2 w-2 rounded-full bg-[#10b981]" /> Vendas</span></div></div><div className="mt-8 flex h-64 items-end justify-between gap-2 border-b border-slate-100 pb-0" data-testid="weekly-chart-bars">{(data?.performance ?? []).map((day) => <div className="flex h-full flex-1 flex-col items-center justify-end gap-2" key={day.label + day.calls}><div className="flex h-full w-full items-end justify-center gap-1.5"><div className="w-3 rounded-t-md bg-[#0f6976] transition-all duration-500 sm:w-5" style={{ height: `${Math.max((day.calls / maxCalls) * 92, day.calls ? 8 : 2)}%` }} data-testid={`chart-calls-bar-${day.label}`} /><div className="w-3 rounded-t-md bg-[#10b981] transition-all duration-500 sm:w-5" style={{ height: `${Math.max((day.sales / maxCalls) * 92, day.sales ? 8 : 2)}%` }} data-testid={`chart-sales-bar-${day.label}`} /></div><span className="pb-2 text-[11px] font-semibold text-slate-400" data-testid={`chart-day-${day.label}`}>{dayNames[day.label] ?? day.label}</span></div>)}</div></section><section className="rounded-3xl bg-[#0a3a40] p-6 text-white shadow-sm lg:col-span-4" data-testid="weekly-goal-card"><div className="flex items-center gap-2 text-[#8be3c9]"><Target size={18} /><p className="text-xs font-bold uppercase tracking-[0.15em]" data-testid="weekly-goal-eyebrow">Meta da semana</p></div><p className="mt-8 font-heading text-4xl font-extrabold" data-testid="weekly-goal-value">{Math.round(weeklyProgress)}%</p><p className="mt-2 text-sm leading-6 text-[#c4dfde]" data-testid="weekly-goal-description">do volume de ligações planejado para os próximos dias.</p><div className="mt-8 h-2 overflow-hidden rounded-full bg-white/15" data-testid="weekly-goal-progress"><div className="h-full rounded-full bg-[#10b981]" style={{ width: `${weeklyProgress}%` }} /></div><p className="mt-3 text-xs text-[#a8caca]" data-testid="weekly-goal-detail">{summary?.week_calls ?? 0} de {summary?.weekly_goal ?? 60} ligações realizadas</p><div className="mt-8 border-t border-white/10 pt-5 text-sm text-[#d5e7e5]" data-testid="weekly-goal-tip"><TrendingUp size={16} className="mb-2 text-[#8be3c9]" /><p>Consistência ganha de picos de esforço. Proteja seus blocos de ligação.</p></div></section></div></>;
}