import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Copy, KeyRound, Lock, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { copyText } from "@/components/analysis-ui";
import { apiGet, apiPost } from "@/lib/api";
import { ThemeToggle } from "@/lib/theme";
import type { AuthUser } from "@/lib/auth";

// Mirrors backend/models/admin.py. No conversation content ever arrives here; diagnosis and
// next action arrive only for users who turned on "share analyses with admin".
interface UserRow {
  id: string;
  name: string;
  email: string;
  role: "user" | "admin";
  must_change_password: boolean;
  created_at: string;
  last_seen_at: string | null;
  analyses_today: number;
  analyses_week: number;
  analyses_total: number;
  fallback_count: number;
  feedback_up: number;
  feedback_down: number;
  shares_analyses: boolean;
}

type AnalysisKind = "whatsapp" | "call" | "review" | "reactivate" | "audio";

interface FunctionStat {
  key: string;
  name: string;
  count: number;
  fallback: number;
  feedback_up: number;
  feedback_down: number;
  approval_rate: number | null;
}

interface WeekCount { week_start: string; count: number }

interface Overview {
  period_days: number;
  timezone: string;
  total_users: number;
  analyses_today: number;
  analyses_week: number;
  fallback_week: number;
  feedback_up: number;
  feedback_down: number;
  functions: FunctionStat[];
  weekly: WeekCount[];
  users: UserRow[];
}

interface NamedCount { name: string; count: number }

interface UserDetail {
  user: UserRow;
  daily: { date: string; count: number }[];
  functions: FunctionStat[];
  weekly: WeekCount[];
  hours: number[];
  ai_success: number;
  ai_fallback: number;
  ai_errors: NamedCount[];
  feedback: { analysis_type: AnalysisKind; rating: "up" | "down"; comment: string; used_fallback: boolean; created_at: string }[];
  shares_analyses: boolean;
  analyses: { analysis_type: AnalysisKind; diagnosis: string; next_action: string; created_at: string }[];
}

const ERROR_LABELS: Record<string, string> = {
  sem_chave: "Chave da Groq não configurada",
  timeout: "IA demorou demais (timeout)",
  limite_groq: "Limite de uso da Groq atingido",
  erro_groq: "Groq respondeu com erro",
  conexao: "Falha de conexão com a Groq",
  resposta_invalida: "IA respondeu em formato inválido",
  outro: "Outro erro",
};

const dateTime = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });
// Backend timestamps are UTC without a suffix; add "Z" so the browser converts to local time.
const parseUtc = (value: string) => new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`);
const formatWhen = (value: string | null) => (value ? dateTime.format(parseUtc(value)) : "Nunca");
const TYPE_LABELS: Record<AnalysisKind, string> = { whatsapp: "WhatsApp", audio: "Áudio", call: "Ligação", review: "Revisão", reactivate: "Reativação" };
const typeLabel = (type: AnalysisKind) => TYPE_LABELS[type] ?? type;
const weekLabel = (weekStart: string) => `${weekStart.slice(8)}/${weekStart.slice(5, 7)}`;

function Stat({ label, value, testId }: { label: string; value: string | number; testId: string }) {
  return <div className="rounded-2xl border border-border bg-card p-5"><p className="font-heading text-2xl font-extrabold text-foreground" data-testid={testId}>{value}</p><p className="mt-1 text-xs text-muted-foreground">{label}</p></div>;
}

function Bars({ values, labels, testId }: { values: number[]; labels: string[]; testId: string }) {
  const max = Math.max(1, ...values);
  return (
    <div className="flex h-28 items-end gap-1" data-testid={testId}>
      {values.map((value, index) => (
        <div key={index} className="flex h-full flex-1 flex-col items-center justify-end gap-1" title={`${labels[index]}: ${value}`}>
          <div className={`w-full rounded-t ${value ? "bg-cyan-500" : "bg-muted"}`} style={{ height: value ? `${Math.max(8, (value / max) * 100)}%` : "2px" }} />
          <span className="h-3 whitespace-nowrap text-[9px] leading-3 text-muted-foreground">{labels[index]}</span>
        </div>
      ))}
    </div>
  );
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="rounded-2xl border border-border bg-card p-5"><h3 className="mb-4 text-xs font-bold uppercase tracking-[0.16em] text-muted-foreground">{title}</h3>{children}</section>;
}

function CountList({ items, empty }: { items: NamedCount[]; empty: string }) {
  if (!items.length) return <p className="text-sm text-muted-foreground">{empty}</p>;
  return <ul className="space-y-2">{items.map((item) => <li key={item.name} className="flex items-center justify-between gap-4 text-sm text-foreground"><span>{item.name}</span><span className="font-bold">{item.count}</span></li>)}</ul>;
}

// Usage, fallback and 👍/👎 per function. Numbers only.
function FunctionsTable({ items, testId }: { items: FunctionStat[]; testId: string }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[420px] text-left text-sm" data-testid={testId}>
        <thead><tr className="text-xs uppercase tracking-wider text-muted-foreground"><th className="pb-2 font-bold">Função</th><th className="pb-2 text-right font-bold">Usos</th><th className="pb-2 text-right font-bold">Contingência</th><th className="pb-2 text-right font-bold">👍 / 👎</th><th className="pb-2 text-right font-bold">Aprovação</th></tr></thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.key} className="border-t border-border" data-testid={`${testId}-${item.key}`}>
              <td className="py-2 text-foreground">{item.name}</td>
              <td className="py-2 text-right font-bold">{item.count}</td>
              <td className="py-2 text-right">{item.fallback}</td>
              <td className="py-2 text-right">{item.feedback_up} / {item.feedback_down}</td>
              <td className="py-2 text-right font-bold">{item.approval_rate === null ? <span className="font-normal text-muted-foreground">sem notas</span> : `${item.approval_rate}%`}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// Generates a temporary password. The plain value exists only in this component's memory and
// is gone when the admin closes the box; the server keeps just the bcrypt hash.
function TempPassword({ userId, userLabel }: { userId: string; userLabel: string }) {
  const queryClient = useQueryClient();
  const mutation = useMutation({
    mutationFn: () => apiPost<{ user_id: string; temporary_password: string }>(`/admin/users/${userId}/temp-password`),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["admin"] }),
    onError: () => toast.error("Não foi possível gerar a senha temporária."),
  });
  const generate = () => {
    if (window.confirm(`Gerar uma senha temporária para ${userLabel}?\n\nA senha atual deixa de funcionar e a pessoa é desconectada de todos os aparelhos.`)) mutation.mutate();
  };

  return (
    <div data-testid="admin-temp-password">
      <Button type="button" variant="outline" onClick={generate} disabled={mutation.isPending} className="gap-2" data-testid="admin-temp-password-button"><KeyRound size={15} /> {mutation.isPending ? "Gerando..." : "Gerar senha temporária"}</Button>
      {mutation.data && (
        <div className="mt-3 max-w-md rounded-xl border border-amber-300 dark:border-amber-400/40 bg-amber-50 dark:bg-amber-400/10 p-4" role="status" data-testid="admin-temp-password-result">
          <p className="text-xs font-bold uppercase tracking-wider text-amber-800 dark:text-amber-200">Senha temporária — aparece só agora</p>
          <p className="mt-2 select-all font-mono text-xl font-bold tracking-widest text-foreground" data-testid="admin-temp-password-value">{mutation.data.temporary_password}</p>
          <p className="mt-2 text-xs leading-5 text-amber-900 dark:text-amber-200">Copie e envie para a pessoa. Ela vai ter que criar uma senha nova no primeiro acesso. Se você fechar este aviso, não dá para ver a senha de novo: gere outra.</p>
          <div className="mt-3 flex gap-2"><Button type="button" onClick={() => void copyText(mutation.data.temporary_password, "Senha copiada")} className="h-9 gap-2 bg-primary" data-testid="admin-temp-password-copy"><Copy size={14} /> Copiar</Button><Button type="button" variant="outline" onClick={() => mutation.reset()} className="h-9" data-testid="admin-temp-password-close">Já copiei, fechar</Button></div>
        </div>
      )}
    </div>
  );
}

function UserDetailView({ userId }: { userId: string }) {
  const detailQuery = useQuery({ queryKey: ["admin", "user", userId], queryFn: () => apiGet<UserDetail>(`/admin/users/${userId}`), retry: false });
  if (detailQuery.isPending) return <p className="text-sm text-muted-foreground" data-testid="admin-detail-loading">Carregando…</p>;
  if (detailQuery.isError) return <p className="text-sm text-red-600 dark:text-red-400">Não foi possível carregar este usuário.</p>;
  const detail = detailQuery.data;
  const totalAi = detail.ai_success + detail.ai_fallback;

  return (
    <div className="space-y-5" data-testid="admin-user-detail">
      <div>
        <h2 className="font-heading text-xl font-extrabold text-foreground" data-testid="admin-detail-name">{detail.user.name || detail.user.email}</h2>
        <p className="mt-1 text-sm text-muted-foreground">{detail.user.email} · Último acesso: <span data-testid="admin-detail-last-seen">{formatWhen(detail.user.last_seen_at)}</span></p>
        {detail.user.must_change_password && <p className="mt-2 text-xs font-bold text-amber-700 dark:text-amber-300" data-testid="admin-detail-pending-password">Senha temporária ativa: a pessoa ainda não criou a senha nova.</p>}
        <div className="mt-4"><TempPassword key={userId} userId={userId} userLabel={detail.user.name || detail.user.email} /></div>
      </div>
      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="Análises por dia (últimos 14 dias)">
          <Bars values={detail.daily.map((day) => day.count)} labels={detail.daily.map((day) => day.date.slice(8))} testId="admin-daily-chart" />
          <p className="mt-3 text-sm text-muted-foreground">Hoje: <strong>{detail.user.analyses_today}</strong> · Últimos 7 dias: <strong>{detail.user.analyses_week}</strong></p>
        </Panel>
        <Panel title="Horários de uso">
          <Bars values={detail.hours} labels={detail.hours.map((_, hour) => (hour % 3 === 0 ? `${hour}h` : ""))} testId="admin-hours-chart" />
        </Panel>
        <Panel title="Uso por semana (últimas 8 semanas)">
          <Bars values={detail.weekly.map((week) => week.count)} labels={detail.weekly.map((week) => weekLabel(week.week_start))} testId="admin-weekly-chart" />
        </Panel>
        <Panel title="IA: erros e contingência">
          <p className="text-sm text-muted-foreground">Com IA: <strong data-testid="admin-ai-success">{detail.ai_success}</strong> · Contingência (sem IA): <strong data-testid="admin-ai-fallback">{detail.ai_fallback}</strong>{totalAi > 0 && <> ({Math.round((detail.ai_fallback / totalAi) * 100)}%)</>}</p>
          <div className="mt-3"><CountList items={detail.ai_errors.map((item) => ({ name: ERROR_LABELS[item.name] ?? item.name, count: item.count }))} empty="Nenhum erro da IA." /></div>
        </Panel>
      </div>
      <Panel title="Uso e aprovação por função"><FunctionsTable items={detail.functions} testId="admin-user-functions" /></Panel>
      <Panel title={`Avaliações — 👍 ${detail.user.feedback_up} · 👎 ${detail.user.feedback_down}`}>
        {detail.feedback.length ? <ul className="divide-y divide-border" data-testid="admin-feedback-list">{detail.feedback.map((item, index) => <li key={`${item.created_at}-${index}`} className="py-3 text-sm"><span aria-hidden="true">{item.rating === "up" ? "👍" : "👎"}</span> <span className="font-bold text-foreground">{item.rating === "up" ? "Útil" : "Não útil"}</span> <span className="text-muted-foreground">· {typeLabel(item.analysis_type)}{item.used_fallback ? " · contingência" : ""} · {formatWhen(item.created_at)}</span>{item.comment && <p className="mt-1 text-muted-foreground">“{item.comment}”</p>}</li>)}</ul> : <p className="text-sm text-muted-foreground">Nenhuma avaliação ainda.</p>}
      </Panel>
      <Panel title="Análises compartilhadas">
        {detail.shares_analyses ? (
          detail.analyses.length ? <ul className="space-y-4" data-testid="admin-shared-analyses">{detail.analyses.map((item, index) => <li key={`${item.created_at}-${index}`} className="rounded-xl border border-border p-4"><p className="text-xs text-muted-foreground">{typeLabel(item.analysis_type)} · {formatWhen(item.created_at)}</p><p className="mt-2 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Diagnóstico</p><p className="mt-1 text-sm leading-6 text-muted-foreground">{item.diagnosis}</p><p className="mt-3 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Próxima ação</p><p className="mt-1 text-sm font-bold leading-6 text-foreground">{item.next_action}</p></li>)}</ul> : <p className="text-sm text-muted-foreground">Este usuário permitiu o acesso, mas ainda não tem análises salvas.</p>
        ) : (
          <p className="flex items-center gap-2 text-sm text-muted-foreground" data-testid="admin-sharing-off"><Lock size={15} /> Este usuário não permitiu o acesso às análises. Só números de uso são mostrados.</p>
        )}
      </Panel>
    </div>
  );
}

export default function Admin({ user }: { user: AuthUser }) {
  const [selected, setSelected] = useState<string | null>(null);
  const overviewQuery = useQuery({ queryKey: ["admin", "overview"], queryFn: () => apiGet<Overview>("/admin/overview"), retry: false });
  const overview = overviewQuery.data;

  return (
    <div className="min-h-screen bg-background text-foreground" data-testid="admin-page">
      <header className="flex h-[70px] items-center justify-between border-b border-border bg-card px-5 sm:px-8">
        <div className="flex items-center gap-3"><span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#071525] text-[#24c6e8]"><ShieldCheck size={18} /></span><span className="font-heading text-sm font-extrabold tracking-[0.12em] text-foreground">CLARITY · ADMIN</span></div>
        <div className="flex items-center gap-4"><ThemeToggle /><span className="hidden text-xs text-muted-foreground sm:block">{user.email}</span><Link to="/" className="flex items-center gap-1.5 text-sm font-bold text-brand" data-testid="admin-back-link"><ArrowLeft size={15} /> Voltar ao app</Link></div>
      </header>
      <main className="mx-auto max-w-[1320px] px-5 py-8 sm:px-8">
        <h1 className="font-heading text-3xl font-extrabold tracking-tight text-foreground">Painel do administrador</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">Números de uso dos últimos {overview?.period_days ?? 90} dias. O conteúdo das conversas nunca aparece aqui; diagnóstico e próxima ação só aparecem para quem permitiu.</p>
        {overviewQuery.isPending && <p className="mt-8 text-sm text-muted-foreground">Carregando…</p>}
        {overviewQuery.isError && <p className="mt-8 text-sm text-red-600 dark:text-red-400" data-testid="admin-error">Não foi possível carregar o painel. Confira se sua conta é de administrador.</p>}
        {overview && (
          <>
            <div className="mt-8 grid grid-cols-2 gap-4 lg:grid-cols-5">
              <Stat label="usuários" value={overview.total_users} testId="admin-stat-users" />
              <Stat label="análises hoje" value={overview.analyses_today} testId="admin-stat-today" />
              <Stat label="análises em 7 dias" value={overview.analyses_week} testId="admin-stat-week" />
              <Stat label="contingências em 7 dias" value={overview.fallback_week} testId="admin-stat-fallback" />
              <Stat label="avaliações 👍 / 👎" value={`${overview.feedback_up} / ${overview.feedback_down}`} testId="admin-stat-feedback" />
            </div>
            <div className="mt-8 grid gap-5 lg:grid-cols-2">
              <Panel title="Uso e aprovação por função (todos os usuários)"><FunctionsTable items={overview.functions} testId="admin-functions" /></Panel>
              <Panel title="Análises por semana (últimas 8 semanas)"><Bars values={overview.weekly.map((week) => week.count)} labels={overview.weekly.map((week) => weekLabel(week.week_start))} testId="admin-overview-weekly-chart" /></Panel>
            </div>
            <h2 className="mt-10 font-heading text-lg font-extrabold text-foreground">Por usuário</h2>
            <div className="mt-4 overflow-x-auto rounded-2xl border border-border bg-card">
              <table className="w-full min-w-[760px] text-left text-sm" data-testid="admin-users-table">
                <thead><tr className="border-b border-border text-xs uppercase tracking-wider text-muted-foreground"><th className="px-4 py-3 font-bold">Usuário</th><th className="px-4 py-3 font-bold">Hoje</th><th className="px-4 py-3 font-bold">7 dias</th><th className="px-4 py-3 font-bold">Contingência</th><th className="px-4 py-3 font-bold">👍 / 👎</th><th className="px-4 py-3 font-bold">Último acesso</th><th className="px-4 py-3 font-bold">Compartilha</th></tr></thead>
                <tbody>
                  {overview.users.map((row) => (
                    <tr key={row.id} onClick={() => setSelected(row.id)} className={`cursor-pointer border-b border-border last:border-b-0 hover:bg-muted ${selected === row.id ? "bg-tint" : ""}`} data-testid={`admin-user-row-${row.id}`}>
                      <td className="px-4 py-3"><button type="button" className="text-left" onClick={() => setSelected(row.id)}><span className="block font-bold text-foreground">{row.name || "Sem nome"}{row.role === "admin" && <span className="ml-2 rounded-full bg-primary px-2 py-0.5 text-[10px] font-bold text-primary-foreground">admin</span>}</span><span className="block text-xs text-muted-foreground">{row.email}</span></button></td>
                      <td className="px-4 py-3 font-bold">{row.analyses_today}</td>
                      <td className="px-4 py-3 font-bold">{row.analyses_week}</td>
                      <td className="px-4 py-3">{row.fallback_count}</td>
                      <td className="px-4 py-3">{row.feedback_up} / {row.feedback_down}</td>
                      <td className="px-4 py-3 text-muted-foreground">{formatWhen(row.last_seen_at)}</td>
                      <td className="px-4 py-3">{row.shares_analyses ? <span className="font-bold text-emerald-700 dark:text-emerald-300">Sim</span> : <span className="text-muted-foreground">Não</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="mt-8">{selected ? <UserDetailView key={selected} userId={selected} /> : <p className="text-sm text-muted-foreground" data-testid="admin-select-hint">Clique em um usuário para ver os detalhes.</p>}</div>
          </>
        )}
      </main>
    </div>
  );
}
