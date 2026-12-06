import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { apiGet, apiPatch } from "@/lib/api";

interface UserSettings {
  share_analyses_with_admin: boolean;
}

export default function SettingsView() {
  const queryClient = useQueryClient();
  const settingsQuery = useQuery({ queryKey: ["settings"], queryFn: () => apiGet<UserSettings>("/auth/settings"), retry: false });
  const sharing = settingsQuery.data?.share_analyses_with_admin ?? false;

  const mutation = useMutation({
    mutationFn: (next: boolean) => apiPatch<UserSettings>("/auth/settings", { share_analyses_with_admin: next }),
    onSuccess: (saved) => {
      queryClient.setQueryData(["settings"], saved);
      toast.success(saved.share_analyses_with_admin ? "Compartilhamento ligado" : "Compartilhamento desligado");
    },
    onError: () => toast.error("Não foi possível salvar. Tente de novo."),
  });

  return (
    <>
      <div className="mb-8 max-w-3xl" data-testid="page-heading">
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-brand">Configurações</p>
        <h1 className="mt-2 font-heading text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl">Você decide o que é compartilhado.</h1>
        <p className="mt-3 text-sm leading-6 text-muted-foreground sm:text-base">Suas conversas, prints e contatos nunca são mostrados ao administrador.</p>
      </div>
      <section className="max-w-2xl rounded-2xl border border-border bg-card p-6" data-testid="settings-privacy">
        <div className="flex items-start justify-between gap-6">
          <div>
            <p className="text-sm font-bold text-foreground" id="share-label">Permitir que o administrador veja minhas análises para melhorar o app</p>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">Se ligado, o administrador vê somente o <strong>diagnóstico</strong> e a <strong>próxima ação</strong> das suas análises. Ele não vê a conversa, o print nem o nome do contato. Você pode desligar quando quiser.</p>
          </div>
          <button type="button" role="switch" aria-checked={sharing} aria-labelledby="share-label" disabled={settingsQuery.isPending || mutation.isPending} onClick={() => mutation.mutate(!sharing)} className={`relative mt-1 h-7 w-12 shrink-0 rounded-full transition-colors disabled:opacity-50 ${sharing ? "bg-cyan-500" : "bg-input"}`} data-testid="share-analyses-switch">
            <span className={`absolute top-1 h-5 w-5 rounded-full bg-card shadow transition-all ${sharing ? "left-6" : "left-1"}`} />
          </button>
        </div>
        <p className="mt-4 text-xs font-bold text-muted-foreground" data-testid="share-analyses-status">{settingsQuery.isError ? "Não foi possível carregar esta configuração." : sharing ? "Ligado: o administrador pode ver diagnóstico e próxima ação." : "Desligado: o administrador vê apenas números de uso."}</p>
      </section>
    </>
  );
}
