import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileAudio, LoaderCircle, MessageCircleReply, PenLine, UserRoundSearch } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import FeedbackPrompt from "@/components/FeedbackPrompt";
import RefineAnalysis from "@/components/RefineAnalysis";
import { Block, CopyableMessage, Empty, Heading, NextAction, PrivacyNote, ResultHeader, TextList, apiErrorMessage, inputClass, showResult } from "@/components/analysis-ui";
import { apiPostFormData } from "@/lib/api";

// Mirrors backend/models/analyses.py (ReviewAnalysis, ReactivateAnalysis, AudioAnalysis).
interface ReviewAnalysis {
  id: string;
  verdict: string;
  risks: string[];
  missing: string[];
  improved_message: string;
  recommendation: string;
  analyzed_by: string;
  used_fallback: boolean;
}

interface ReactivateAnalysis {
  id: string;
  contact: string;
  diagnosis: string;
  options: { tone: string; message: string }[];
  next_action: string;
  analyzed_by: string;
  used_fallback: boolean;
}

interface AudioAnalysis {
  id: string;
  contact: string;
  summary: string;
  interest_level: "alto" | "médio" | "baixo" | "incerto";
  interest_reason: string;
  next_action: string;
  analyzed_by: string;
  used_fallback: boolean;
}

export const MAX_UPLOAD_BYTES = 4 * 1024 * 1024; // the host refuses bigger uploads
const AUDIO_ACCEPT = ".ogg,.opus,.oga,.mp3,.m4a,audio/ogg,audio/opus,audio/mpeg,audio/mp4,audio/x-m4a";

function useRefreshHistory() {
  const queryClient = useQueryClient();
  return () => void queryClient.invalidateQueries({ queryKey: ["analyses"] });
}

function AnalyzeButton({ pending, disabled, onClick, label, pendingLabel, testId }: { pending: boolean; disabled: boolean; onClick: () => void; label: string; pendingLabel: string; testId: string }) {
  return <Button type="button" onClick={onClick} disabled={pending || disabled} className="mt-5 w-full gap-2 bg-primary py-5 hover:bg-primary/90" data-testid={testId}>{pending ? <><LoaderCircle size={16} className="animate-spin" /> {pendingLabel}</> : label}</Button>;
}

const panelClass = "rounded-2xl border border-border bg-card p-5 sm:p-6";
const areaClass = `${inputClass} resize-y p-3 leading-6`;

export function ReviewView() {
  const refresh = useRefreshHistory();
  const [lead, setLead] = useState("");
  const [draft, setDraft] = useState("");
  const [result, setResult] = useState<ReviewAnalysis | null>(null);
  const mutation = useMutation({
    mutationFn: () => {
      const data = new FormData();
      data.append("lead_message", lead);
      data.append("draft_reply", draft);
      return apiPostFormData<ReviewAnalysis>("/analysis/review", data);
    },
    onSuccess: (analysis) => { setResult(analysis); refresh(); showResult("review-result-panel"); toast.success(analysis.used_fallback ? "Orientação de contingência pronta" : "Resposta revisada"); },
    onError: (error) => toast.error(apiErrorMessage(error, "Não foi possível revisar esta resposta.")),
  });

  return <>
    <Heading eyebrow="Revisar antes de enviar" title="Essa resposta ajuda ou atrapalha a venda?" description="Cole a última mensagem do lead e o que você pretende responder. O CLARITY aponta os riscos, o que falta e devolve uma versão melhor." />
    <div className="grid gap-8 lg:grid-cols-[.78fr_1.22fr]">
      <section className={panelClass} data-testid="review-input-panel">
        <label className="block text-xs font-bold text-muted-foreground">Última mensagem do lead<textarea value={lead} onChange={(event) => setLead(event.target.value)} maxLength={20000} placeholder="Ex.: Achei caro, vou pensar." className={`${areaClass} min-h-28`} data-testid="review-lead-textarea" /></label>
        <label className="mt-5 block text-xs font-bold text-muted-foreground">Resposta que você pretende enviar<textarea value={draft} onChange={(event) => setDraft(event.target.value)} maxLength={20000} placeholder="Escreva do jeito que você mandaria." className={`${areaClass} min-h-36`} data-testid="review-draft-textarea" /></label>
        <AnalyzeButton pending={mutation.isPending} disabled={!lead.trim() || !draft.trim()} onClick={() => mutation.mutate()} label="Revisar resposta" pendingLabel="Revisando..." testId="review-analyze-button" />
        <PrivacyNote text="A conversa não é salva. A versão melhorada fica guardada no histórico." />
      </section>
      <section className="min-w-0 scroll-mt-24" data-testid="review-result-panel">
        {result ? <div>
          <ResultHeader eyebrow="Revisão" title="Antes de apertar enviar" fallback={result.used_fallback} model={result.analyzed_by} />
          <Block label="Avaliação"><p className="text-base leading-7 text-foreground" data-testid="review-verdict">{result.verdict}</p></Block>
          <Block label="Riscos"><div data-testid="review-risks"><TextList items={result.risks} empty="Nenhum risco evidente nesta resposta." /></div></Block>
          <Block label="O que falta" accent><div data-testid="review-missing"><TextList items={result.missing} empty="Não falta nada importante." /></div></Block>
          <Block label="Versão melhorada"><CopyableMessage text={result.improved_message} testId="review-improved-message" /></Block>
          <Block label="Próxima ação"><NextAction text={result.recommendation} testId="review-recommendation" /></Block>
          {!result.used_fallback && <RefineAnalysis key={`refine-${result.id}`} analysisId={result.id} />}
          <FeedbackPrompt key={result.id} analysisId={result.id} analysisType="review" usedFallback={result.used_fallback} />
        </div> : <Empty icon={PenLine} title="Uma segunda leitura antes de enviar" description="A mesma resposta pode abrir ou fechar uma conversa. Veja o que o lead vai ler nas entrelinhas." />}
      </section>
    </div>
  </>;
}

export function ReactivateView() {
  const refresh = useRefreshHistory();
  const [contact, setContact] = useState("");
  const [conversation, setConversation] = useState("");
  const [result, setResult] = useState<ReactivateAnalysis | null>(null);
  const mutation = useMutation({
    mutationFn: () => {
      const data = new FormData();
      data.append("contact", contact);
      data.append("conversation_text", conversation);
      return apiPostFormData<ReactivateAnalysis>("/analysis/reactivate", data);
    },
    onSuccess: (analysis) => { setResult(analysis); refresh(); showResult("reactivate-result-panel"); toast.success(analysis.used_fallback ? "Opções de contingência prontas" : "Três caminhos para retomar"); },
    onError: (error) => toast.error(apiErrorMessage(error, "Não foi possível analisar esta conversa.")),
  });

  return <>
    <Heading eyebrow="Reativar lead" title="O lead sumiu. E agora?" description="Cole a conversa. O CLARITY devolve três formas de retomar o contato como gente, não como cobrança." />
    <div className="grid gap-8 lg:grid-cols-[.78fr_1.22fr]">
      <section className={panelClass} data-testid="reactivate-input-panel">
        <label className="block text-xs font-bold text-muted-foreground">Contato ou oportunidade <span className="font-normal text-muted-foreground">(opcional)</span><input value={contact} onChange={(event) => setContact(event.target.value)} maxLength={120} placeholder="Ex.: Rafael · Plano anual" className={`${inputClass} h-11`} data-testid="reactivate-contact-input" /></label>
        <label className="mt-5 block text-xs font-bold text-muted-foreground">Conversa com o lead<textarea value={conversation} onChange={(event) => setConversation(event.target.value)} maxLength={20000} placeholder="Cole a conversa até a última mensagem sem resposta." className={`${areaClass} min-h-52`} data-testid="reactivate-textarea" /></label>
        <AnalyzeButton pending={mutation.isPending} disabled={!conversation.trim()} onClick={() => mutation.mutate()} label="Gerar 3 opções de retomada" pendingLabel="Lendo a conversa..." testId="reactivate-analyze-button" />
        <PrivacyNote text="A conversa não é salva. As mensagens sugeridas ficam guardadas no histórico." />
      </section>
      <section className="min-w-0 scroll-mt-24" data-testid="reactivate-result-panel">
        {result ? <div>
          <ResultHeader eyebrow="Retomada" title="Três jeitos de voltar a falar" fallback={result.used_fallback} model={result.analyzed_by} />
          <Block label="Por que provavelmente sumiu"><p className="text-base leading-7 text-foreground" data-testid="reactivate-diagnosis">{result.diagnosis}</p></Block>
          <Block label="Opções de follow-up" accent><div className="space-y-3" data-testid="reactivate-options">{result.options.map((option, index) => <CopyableMessage key={`${option.tone}-${index}`} label={option.tone} text={option.message} testId={`reactivate-option-${index}`} />)}</div></Block>
          <Block label="Próxima ação"><NextAction text={result.next_action} testId="reactivate-next-action" /></Block>
          {!result.used_fallback && <RefineAnalysis key={`refine-${result.id}`} analysisId={result.id} />}
          <FeedbackPrompt key={result.id} analysisId={result.id} analysisType="reactivate" usedFallback={result.used_fallback} />
        </div> : <Empty icon={UserRoundSearch} title="Silêncio não é um não" description="Quase sempre o lead sumiu por um motivo que está na própria conversa. Vamos achar o gancho certo." />}
      </section>
    </div>
  </>;
}

const interestStyle: Record<AudioAnalysis["interest_level"], string> = {
  alto: "bg-emerald-50 dark:bg-emerald-400/10 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-400/30",
  médio: "bg-amber-50 dark:bg-amber-400/10 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-400/30",
  baixo: "bg-red-50 dark:bg-red-400/10 text-red-700 dark:text-red-300 border-red-200 dark:border-red-400/30",
  incerto: "bg-muted text-muted-foreground border-border",
};

// `initialFile` arrives when the user shared a voice note from WhatsApp to the installed app.
export function AudioView({ initialFile }: { initialFile: File | null }) {
  const refresh = useRefreshHistory();
  const [contact, setContact] = useState("");
  const [audio, setAudio] = useState<File | null>(initialFile);
  const [result, setResult] = useState<AudioAnalysis | null>(null);
  const tooBig = audio !== null && audio.size > MAX_UPLOAD_BYTES;
  const mutation = useMutation({
    mutationFn: () => {
      const data = new FormData();
      data.append("contact", contact);
      if (audio) data.append("audio", audio);
      return apiPostFormData<AudioAnalysis>("/analysis/audio", data);
    },
    onSuccess: (analysis) => { setResult(analysis); refresh(); showResult("audio-result-panel"); toast.success(analysis.used_fallback ? "Orientação de contingência pronta" : "Áudio transformado em ação"); },
    onError: (error) => toast.error(apiErrorMessage(error, "Não foi possível analisar este áudio.")),
  });

  return <>
    <Heading eyebrow="Áudio do WhatsApp" title="O que esse áudio quer dizer?" description="Envie o áudio que você recebeu ou gravou. O CLARITY ouve, resume e diz o próximo passo." />
    <div className="grid gap-8 lg:grid-cols-[.78fr_1.22fr]">
      <section className={panelClass} data-testid="audio-input-panel">
        <label className="block text-xs font-bold text-muted-foreground">Contato ou oportunidade <span className="font-normal text-muted-foreground">(opcional)</span><input value={contact} onChange={(event) => setContact(event.target.value)} maxLength={120} placeholder="Ex.: Camila · Orçamento" className={`${inputClass} h-11`} data-testid="audio-contact-input" /></label>
        <label className="mt-5 flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-border bg-tint px-5 py-7 text-center transition-colors hover:border-[#24c6e8]" data-testid="audio-dropzone">
          <FileAudio size={23} className="text-brand" />
          <span className="mt-3 break-all text-sm font-bold text-brand" data-testid="audio-file-name">{audio ? audio.name : "Enviar áudio"}</span>
          <span className="mt-1 text-xs text-muted-foreground">OGG, OPUS, MP3 ou M4A · até 4 MB</span>
          <input type="file" accept={AUDIO_ACCEPT} onChange={(event) => setAudio(event.target.files?.[0] ?? null)} className="sr-only" data-testid="audio-file-input" />
        </label>
        {tooBig && <p className="mt-3 text-xs font-semibold text-red-600 dark:text-red-400" role="alert" data-testid="audio-too-big">Este áudio tem mais de 4 MB. Envie um áudio mais curto.</p>}
        <AnalyzeButton pending={mutation.isPending} disabled={!audio || tooBig} onClick={() => mutation.mutate()} label="Ouvir e analisar" pendingLabel="Ouvindo o áudio..." testId="audio-analyze-button" />
        <PrivacyNote text="O áudio e a transcrição não são salvos." />
      </section>
      <section className="min-w-0 scroll-mt-24" data-testid="audio-result-panel">
        {result ? <div>
          <ResultHeader eyebrow="Leitura do áudio" title="O que foi dito, em resumo" fallback={result.used_fallback} model={result.analyzed_by} />
          <Block label="Resumo"><p className="text-base leading-7 text-foreground" data-testid="audio-summary">{result.summary}</p></Block>
          <Block label="Interesse"><div className="flex flex-wrap items-center gap-3"><span className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-bold ${interestStyle[result.interest_level]}`} data-testid="audio-interest-level">Interesse {result.interest_level}</span><p className="text-sm leading-6 text-muted-foreground" data-testid="audio-interest-reason">{result.interest_reason}</p></div></Block>
          <Block label="Próxima ação"><NextAction text={result.next_action} testId="audio-next-action" /></Block>
          {!result.used_fallback && <RefineAnalysis key={`refine-${result.id}`} analysisId={result.id} />}
          <FeedbackPrompt key={result.id} analysisId={result.id} analysisType="audio" usedFallback={result.used_fallback} />
        </div> : <Empty icon={MessageCircleReply} title="Áudio longo, resposta curta" description="Você não precisa ouvir três vezes para decidir o que fazer. Envie o áudio e receba o essencial." />}
      </section>
    </div>
  </>;
}
