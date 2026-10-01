import { useState, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  BarChart3,
  CalendarCheck,
  Check,
  ChevronRight,
  CircleDollarSign,
  Eye,
  FileAudio,
  History,
  Image as ImageIcon,
  Lightbulb,
  ListChecks,
  LoaderCircle,
  LogOut,
  Menu,
  MessageCircle,
  PhoneCall,
  Plus,
  ScanEye,
  Sparkles,
  Target,
  TrendingUp,
  Copy,
  X,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  ApiError,
  apiGet,
  apiPatch,
  apiPost,
  apiPostFormData,
} from "@/lib/api";
import type { AuthUser } from "@/lib/auth";
import { endSession } from "@/lib/session";

type View =
  | "home"
  | "whatsapp"
  | "call"
  | "actions"
  | "history"
  | "performance";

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
  analysis_type: "whatsapp" | "call";
  contact: string;
  diagnosis: string;
  blind_spot: string;
  next_action: string;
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

const money = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
});

const dayNames: Record<string, string> = {
  Mon: "Seg",
  Tue: "Ter",
  Wed: "Qua",
  Thu: "Qui",
  Fri: "Sex",
  Sat: "Sáb",
  Sun: "Dom",
};

const navItems: {
  id: View;
  label: string;
  icon: typeof ScanEye;
}[] = [
  { id: "home", label: "Clareza", icon: ScanEye },
  { id: "whatsapp", label: "WhatsApp", icon: MessageCircle },
  { id: "call", label: "Ligação", icon: PhoneCall },
  { id: "actions", label: "Próximas ações", icon: ListChecks },
  { id: "history", label: "Minhas análises", icon: History },
  { id: "performance", label: "Semana", icon: BarChart3 },
];

function errorMessage(error: unknown, fallback: string) {
  if (
    error instanceof ApiError &&
    error.body &&
    typeof error.body === "object" &&
    "detail" in error.body
  ) {
    const detail = (error.body as { detail?: unknown }).detail;

    if (typeof detail === "string") {
      return detail;
    }
  }

  return fallback;
}

function Wordmark() {
  return (
    <div
      className="flex items-center gap-3"
      data-testid="clarity-wordmark"
    >
      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#24c6e8] text-[#071525] shadow-[0_0_0_5px_rgba(36,198,232,0.10)]">
        <ScanEye size={21} />
      </span>

      <span>
        <span
          className="block font-heading text-lg font-extrabold tracking-[0.14em] text-white"
          data-testid="clarity-brand-name"
        >
          CLARITY
        </span>

        <span
          className="block text-[9px] font-semibold uppercase tracking-[0.2em] text-[#80dff1]"
          data-testid="clarity-brand-tagline"
        >
          Seu copiloto comercial
        </span>
      </span>
    </div>
  );
}

function PageHeading({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <div
      className="mb-8 max-w-3xl"
      data-testid="page-heading"
    >
      <p
        className="text-xs font-bold uppercase tracking-[0.2em] text-[#167c9a]"
        data-testid="page-eyebrow"
      >
        {eyebrow}
      </p>

      <h1
        className="mt-2 font-heading text-3xl font-extrabold tracking-tight text-[#071525] sm:text-4xl"
        data-testid="page-title"
      >
        {title}
      </h1>

      <p
        className="mt-3 text-sm leading-6 text-slate-500 sm:text-base"
        data-testid="page-description"
      >
        {description}
      </p>
    </div>
  );
}

function SourceBadge({
  fallback,
  model,
}: {
  fallback: boolean;
  model: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-bold ${
        fallback
          ? "border-amber-300 bg-amber-50 text-amber-800"
          : "border-cyan-200 bg-cyan-50 text-[#126982]"
      }`}
      data-testid="analysis-source-badge"
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          fallback ? "bg-amber-500" : "bg-cyan-500"
        }`}
      />

      {fallback ? "Contingência — sem IA" : model}
    </span>
  );
}

function InterestBadge({ level }: { level: InterestLevel }) {
  const style =
    level === "alto"
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : level === "baixo"
        ? "bg-red-50 text-red-700 border-red-200"
        : level === "incerto"
          ? "bg-slate-50 text-slate-600 border-slate-200"
          : "bg-amber-50 text-amber-700 border-amber-200";

  return (
    <Badge
      variant="outline"
      className={style}
      data-testid="interest-level-badge"
    >
      Interesse {level}
    </Badge>
  );
}

function EmptyState({
  icon: Icon,
  title,
  description,
}: {
  icon: typeof Eye;
  title: string;
  description: string;
}) {
  return (
    <div
      className="flex min-h-80 flex-col items-center justify-center border-y border-dashed border-slate-200 px-6 text-center"
      data-testid="analysis-empty-state"
    >
      <span className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-[#e9f9fc] text-[#1683a0]">
        <Icon size={25} />
      </span>

      <p
        className="font-heading text-lg font-bold text-[#10263c]"
        data-testid="empty-state-title"
      >
        {title}
      </p>

      <p
        className="mt-2 max-w-sm text-sm leading-6 text-slate-500"
        data-testid="empty-state-description"
      >
        {description}
      </p>
    </div>
  );
}

function ResultSection({
  label,
  children,
  accent = false,
}: {
  label: string;
  children: ReactNode;
  accent?: boolean;
}) {
  return (
    <section
      className={`border-t py-5 first:border-t-0 first:pt-0 ${
        accent ? "border-cyan-200" : "border-slate-200"
      }`}
      data-testid={`result-${label.toLowerCase().replaceAll(" ", "-")}`}
    >
      <p
        className={`mb-2 text-[11px] font-bold uppercase tracking-[0.18em] ${
          accent ? "text-[#0d809f]" : "text-slate-400"
        }`}
      >
        {label}
      </p>

      {children}
    </section>
  );
}

export default function Clarity({ user }: { user: AuthUser }) {
  const queryClient = useQueryClient();

  const [view, setView] = useState<View>("home");
  const [mobileOpen, setMobileOpen] = useState(false);

  const [contact, setContact] = useState("");
  const [conversation, setConversation] = useState("");
  const [image, setImage] = useState<File | null>(null);
  const [whatsappResult, setWhatsappResult] =
    useState<WhatsAppAnalysis | null>(null);

  const [transcript, setTranscript] = useState("");
  const [audio, setAudio] = useState<File | null>(null);
  const [callResult, setCallResult] = useState<CallAnalysis | null>(null);

  const [taskTitle, setTaskTitle] = useState("");
  const [taskContact, setTaskContact] = useState("");
  const [taskTime, setTaskTime] = useState("09:00");
  const [taskDate, setTaskDate] = useState("");
  const [taskPriority, setTaskPriority] =
    useState<Priority>("media");

  const [logKind, setLogKind] =
    useState<"call" | "sale">("call");
  const [logAmount, setLogAmount] = useState("");
  const [logContact, setLogContact] = useState("");

  const dashboardQuery = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => apiGet<DashboardResponse>("/dashboard"),
    retry: false,
  });

  const tasksQuery = useQuery({
    queryKey: ["tasks"],
    queryFn: () => apiGet<Task[]>("/tasks"),
    retry: false,
  });

  const historyQuery = useQuery({
    queryKey: ["analyses"],
    queryFn: () => apiGet<AnalysisHistory[]>("/analyses"),
    retry: false,
  });

  const dashboard = dashboardQuery.data;
  const tasks = tasksQuery.data ?? [];
  const analyses = historyQuery.data ?? [];

  const firstName =
    user.name.split(" ")[0] || "vendedor";

  const initials =
    user.name
      .split(" ")
      .map((part) => part[0])
      .slice(0, 2)
      .join("")
      .toUpperCase() || "CL";

  const today =
    dashboard?.summary.today?.slice(
