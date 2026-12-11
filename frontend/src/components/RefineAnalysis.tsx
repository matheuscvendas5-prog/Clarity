import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { LoaderCircle, Plus } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { CopyableMessage, apiErrorMessage, inputClass } from "@/components/analysis-ui";
import { ApiError, apiPost } from "@/lib/api";

// Mirrors backend/models/analyses.py — AnalysisRefinement / RefineResponse.
export interface AnalysisRefinement {
  id: string;
  context: string;
  approach: string;
  next_action: string;
  suggested_messages: string[];
  created_at: string;
}

interface RefineResponse {
  analysis_id: string;
  refinement: AnalysisRefinement;
  remaining: number;
}

export const MAX_REFINEMENTS = 3;
const MAX_CONTEXT = 1000;

function RefinementCard({ refinement, index }: { refinement: AnalysisRefinement; index: number }) {
  return (
    <div className="rounded-2xl border border-border bg-tint p-4 sm:p-5" data-testid={`refinement-${index}`}>
      <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-brand">Nova abordagem {index + 1}</p>
      <p className="mt-2 border-l-2 border-border pl-3 text-xs italic leading-5 text-muted-foreground" data-testid={`refinement-context-${index}`}>“{refinement.context}”</p>
      <p className="mt-3 text-sm leading-6 text-foreground" data-testid={`refinement-approach-${index}`}>{refinement.approach}</p>
      <p className="mt-3 text-[11px] font-bold uppercase tracking-[0.18em] text-muted-foreground">Próxima ação</p>
      <p className="mt-1 text-sm font-bold leading-6 text-foreground" data-testid={`refinement-next-action-${index}`}>{refinement.next_action}</p>
      <div className="mt-4 space-y-3">
        {refinement.suggested_messages.map((message, messageIndex) => <CopyableMessage key={`${message}-${messageIndex}`} text={message} testId={`refinement-message-${index}-${messageIndex}`} />)}
      </div>
    </div>
  );
}

/**
 * "Carta na manga": after an analysis, the seller adds a goal or context the conversation
 * didn't show and gets a new approach — built from the saved analysis, never the original
 * conversation. Collapsed by default. Render with key={analysisId} so it resets per analysis.
 */
export default function RefineAnalysis({ analysisId, initialRefinements = [] }: { analysisId: string; initialRefinements?: AnalysisRefinement[] }) {
  const queryClient = useQueryClient();
  const [refinements, setRefinements] = useState<AnalysisRefinement[]>(initialRefinements);
  const [open, setOpen] = useState(false);
  const [context, setContext] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [limitReached, setLimitReached] = useState(initialRefinements.length >= MAX_REFINEMENTS);

  const mutation = useMutation({
    mutationFn: (text: string) => apiPost<RefineResponse>(`/analyses/${encodeURIComponent(analysisId)}/refine`, { context: text }),
    onSuccess: (response) => {
      setRefinements((current) => [...current, response.refinement]);
      setLimitReached(response.remaining <= 0);
      setContext("");
      setOpen(false);
      setError(null);
      void queryClient.invalidateQueries({ queryKey: ["analyses"] });
      toast.success("Nova abordagem pronta");
    },
    onError: (failure) => {
      const message = apiErrorMessage(failure, "Não foi possível gerar a nova abordagem. Seu texto continua aqui: tente de novo.");
      if (failure instanceof ApiError && failure.status === 429 && message.includes("refinamentos")) setLimitReached(true);
      setError(message);
    },
  });

  const used = refinements.length;
  const trimmed = context.trim();

  return (
    <div className="mt-6 space-y-4" data-testid="refine-section">
      {refinements.map((refinement, index) => <RefinementCard key={refinement.id} refinement={refinement} index={index} />)}

      {limitReached ? (
        <p className="text-xs leading-5 text-muted-foreground" data-testid="refine-limit-note">Você usou os {MAX_REFINEMENTS} refinamentos desta análise. Para uma nova leitura, faça uma nova análise.</p>
      ) : !open ? (
        <button type="button" onClick={() => { setOpen(true); setError(null); }} className="inline-flex items-center gap-1.5 rounded-lg px-1 py-1 text-sm font-semibold text-muted-foreground transition-colors hover:text-brand" aria-expanded={false} data-testid="refine-toggle">
          <Plus size={15} /> Adicionar contexto
          {used > 0 && <span className="text-xs font-normal">· {used}/{MAX_REFINEMENTS}</span>}
        </button>
      ) : (
        <div className="rounded-2xl border border-border bg-card p-4 sm:p-5" data-testid="refine-form">
          <label className="block text-xs font-bold text-muted-foreground" htmlFor={`refine-context-${analysisId}`}>
            O que a conversa não mostra?
            <span className="mt-1 block font-normal leading-5">Seu objetivo real ou um detalhe que mudaria a abordagem. O CLARITY usa a análise salva — sem refazer a leitura.</span>
          </label>
          <textarea
            id={`refine-context-${analysisId}`}
            value={context}
            onChange={(event) => { setContext(event.target.value); if (error) setError(null); }}
            maxLength={MAX_CONTEXT}
            autoFocus
            disabled={mutation.isPending}
            placeholder="Ex.: O objetivo é que ele entre para a Nova Aliança, mas, do jeito que foi, ele vai ser perdido."
            className={`${inputClass} min-h-24 resize-y bg-transparent p-3 leading-6`}
            data-testid="refine-context-input"
          />
          <div className="mt-1 flex justify-between text-[11px] text-muted-foreground">
            <span>{MAX_REFINEMENTS - used} de {MAX_REFINEMENTS} restantes</span>
            <span>{context.length}/{MAX_CONTEXT}</span>
          </div>
          {error && <p className="mt-3 rounded-xl border border-red-200 bg-red-50 p-3 text-sm leading-5 text-red-700 dark:border-red-400/30 dark:bg-red-400/10 dark:text-red-300" role="alert" data-testid="refine-error">{error}</p>}
          <div className="mt-4 flex flex-wrap gap-2">
            <Button type="button" onClick={() => mutation.mutate(trimmed)} disabled={mutation.isPending || !trimmed} className="gap-2 bg-primary hover:bg-primary/90" data-testid="refine-submit">
              {mutation.isPending ? <><LoaderCircle size={15} className="animate-spin" /> Repensando a abordagem...</> : error ? "Tentar de novo" : "Gerar nova abordagem"}
            </Button>
            <Button type="button" variant="ghost" onClick={() => { setOpen(false); setError(null); }} disabled={mutation.isPending} data-testid="refine-cancel">Cancelar</Button>
          </div>
        </div>
      )}
    </div>
  );
}
