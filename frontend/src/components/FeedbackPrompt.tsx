import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { apiPost } from "@/lib/api";

type Rating = "up" | "down";

interface Props {
  analysisId: string;
  analysisType: "whatsapp" | "call" | "review" | "reactivate" | "audio";
  usedFallback: boolean;
}

// "Foi útil?" after an analysis. Sends only the rating, the analysis type and an optional
// comment — never the conversation. Render with key={analysisId} so it resets per analysis.
export default function FeedbackPrompt({ analysisId, analysisType, usedFallback }: Props) {
  const [rating, setRating] = useState<Rating | null>(null);
  const [comment, setComment] = useState("");
  const [commentSent, setCommentSent] = useState(false);

  const mutation = useMutation({
    mutationFn: (payload: { rating: Rating; comment: string }) =>
      apiPost("/feedback", { analysis_id: analysisId, analysis_type: analysisType, used_fallback: usedFallback, ...payload }),
    onError: () => toast.error("Não foi possível salvar sua avaliação."),
  });

  const choose = (next: Rating) => {
    setRating(next);
    setCommentSent(false);
    mutation.mutate({ rating: next, comment: comment.trim() });
  };

  const sendComment = () => {
    if (!rating) return;
    mutation.mutate({ rating, comment: comment.trim() }, { onSuccess: () => { setCommentSent(true); toast.success("Obrigado pelo comentário"); } });
  };

  const optionClass = (active: boolean) =>
    `flex h-10 items-center gap-2 rounded-xl border px-4 text-sm font-bold transition-colors ${active ? "border-cyan-500 bg-tint text-brand" : "border-border bg-card text-muted-foreground hover:border-border"}`;

  return (
    <section className="mt-6 rounded-2xl border border-border bg-card p-5" data-testid="feedback-prompt">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm font-bold text-foreground">Foi útil?</p>
        <div className="flex gap-2">
          <button type="button" onClick={() => choose("up")} className={optionClass(rating === "up")} aria-pressed={rating === "up"} data-testid="feedback-up-button"><span aria-hidden="true">👍</span> Sim</button>
          <button type="button" onClick={() => choose("down")} className={optionClass(rating === "down")} aria-pressed={rating === "down"} data-testid="feedback-down-button"><span aria-hidden="true">👎</span> Não</button>
        </div>
      </div>
      {rating && (
        <div className="mt-4 border-t border-border pt-4">
          <label className="block text-xs font-bold text-muted-foreground" htmlFor={`feedback-comment-${analysisId}`}>Quer contar o motivo? <span className="font-normal text-muted-foreground">(opcional)</span></label>
          <textarea id={`feedback-comment-${analysisId}`} value={comment} onChange={(event) => { setComment(event.target.value.slice(0, 500)); setCommentSent(false); }} rows={2} className="mt-2 w-full rounded-xl border border-border px-3 py-2 text-sm" placeholder="Ex.: a próxima ação ficou genérica" data-testid="feedback-comment-input" />
          <p className="mt-1 text-xs text-muted-foreground">Não cole a conversa aqui — escreva só sua opinião sobre a análise.</p>
          <div className="mt-3 flex items-center gap-3">
            <Button type="button" onClick={sendComment} disabled={mutation.isPending || !comment.trim() || commentSent} variant="outline" className="h-9" data-testid="feedback-comment-submit">{commentSent ? "Comentário enviado" : "Enviar comentário"}</Button>
            <span className="text-xs text-muted-foreground" data-testid="feedback-saved-message">Avaliação salva. Obrigado!</span>
          </div>
        </div>
      )}
    </section>
  );
}
