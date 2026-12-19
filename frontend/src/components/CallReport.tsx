import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardCheck, Copy, LoaderCircle, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Empty, Heading, PrivacyNote, apiErrorMessage, copyText, inputClass, showResult } from "@/components/analysis-ui";
import { apiGet, apiPost, apiPut } from "@/lib/api";

// Mirrors backend/models/call_report.py — keep the two in sync.
interface RubricCriterion { name: string; description: string }
interface RubricPillar { key: string; name: string; criteria: RubricCriterion[] }
interface Rubric { name: string; pillars: RubricPillar[] }
interface Product { id: string; name: string; price: string; audience: string; promise: string; guarantee: string; proof: string; common_objections: string }
interface CallSetup { rubric: Rubric; products: Product[]; is_default_rubric: boolean }
interface Moment { text: string; quote: string; time: string }
interface ObjectionItem { objection: string; quote: string; time: string; how_handled: string; handling: "bem" | "parcial" | "mal" | "não tratada"; better: string }
interface Improvement { title: string; quote: string; time: string; what_happened: string; say_instead: string }
interface CallReport {
  id: string;
  contact: string;
  product_name: string;
  rubric_name: string;
  headline: string;
  verdict: string;
  overall_score: number;
  pillars: { key: string; name: string; score: number; criteria: { name: string; score: number | null; evidence: string }[] }[];
  client_wants: string;
  blockers: string;
  interest_level: "alto" | "médio" | "baixo" | "incerto";
  interest_reason: string;
  close_risk: "alto" | "médio" | "baixo";
  close_risk_reason: string;
  strengths: Moment[];
  blind_spots: string[];
  objections: ObjectionItem[];
  improvements: Improvement[];
  follow_up_message: string;
  crm_note: { context: string; interpretation: string; action: string; next_step: string; due: string };
  manager_note: string;
  seller_name: string;
  seller_talk_share: number | null;
  analyzed_by: string;
}

type Tab = "resumo" | "rubrica" | "objecoes" | "melhorias" | "proximo" | "transcricao";
const TABS: { id: Tab; label: string }[] = [
  { id: "resumo", label: "Resumo" },
  { id: "rubrica", label: "Rubrica" },
  { id: "objecoes", label: "Objeções" },
  { id: "melhorias", label: "Melhorias" },
  { id: "proximo", label: "Próximo passo" },
  { id: "transcricao", label: "Transcrição" },
];

// Exemplo fictício para demonstração: pessoas, produto e call inventados.
const EXAMPLE_TRANSCRIPT = `[00:00] Rafael: Oi Juliana, tudo bem? Aqui é o Rafael, da Vitrine Viva. Consegue me ouvir?
[00:06] Juliana: Oi, tudo. Consigo sim.
[00:10] Rafael: Vi que você preencheu o formulário falando da agenda. Me conta, como está o estúdio hoje?
[00:18] Juliana: Eu atendo sozinha. Faço limpeza de pele, sobrancelha e drenagem. Tenho clientes fixas, mas a agenda tem buraco toda semana, principalmente terça e quarta.
[00:35] Rafael: Quantos horários mais ou menos ficam vazios numa semana?
[00:40] Juliana: Uns oito, dez.
[00:44] Rafael: E cada atendimento dá quanto, em média?
[00:48] Juliana: Uns 120 reais.
[00:52] Rafael: Então são uns mil, mil e duzentos por semana parados. Uns quatro mil por mês.
[01:00] Juliana: Nunca tinha feito essa conta. É bastante.
[01:05] Rafael: E hoje, o que você faz pra trazer cliente nova?
[01:10] Juliana: Posto no Instagram quando dá. Já paguei impulsionamento, mas veio muita gente perguntando preço e sumindo.
[01:25] Rafael: E se nada mudar nos próximos seis meses, como você imagina o estúdio?
[01:32] Juliana: Sinceramente, penso em voltar a trabalhar em clínica de outra pessoa. Tô cansada de não saber quanto vou ganhar no mês.
[01:42] Rafael: Isso pesa. Bom, deixa eu te mostrar como funciona o programa.
[01:46] Rafael: (apresenta o programa por cerca de 13 minutos: 3 meses, aulas gravadas, encontro ao vivo semanal, modelos de post, roteiro de WhatsApp e grupo de alunas)
[14:31] Rafael: Faz sentido pra você até aqui?
[14:34] Juliana: Faz. A parte do WhatsApp me interessou, acho que perco cliente ali.
[14:40] Rafael: Show. A gente tem várias alunas de estética que lotaram a agenda.
[15:10] Juliana: E quanto custa?
[15:13] Rafael: O investimento é 4.997 à vista ou 12 de 497.
[15:20] Juliana: Nossa. É mais do que eu imaginava.
[15:24] Rafael: Entendo, mas pensa que você tá perdendo uns quatro mil por mês.
[15:30] Juliana: É verdade... mas não sei se consigo aplicar tudo, atendendo sozinha.
[15:38] Rafael: O programa foi feito pra quem atende sozinha, as aulas são curtas.
[15:45] Juliana: E se eu não tiver resultado?
[15:49] Rafael: Tem garantia de 7 dias.
[28:05] Rafael: Então, Juliana, bora começar?
[28:08] Juliana: Preciso ver com meu marido, a gente divide as contas de casa.
[28:14] Rafael: Tranquilo. Ele não pode entrar agora na call?
[28:18] Juliana: Agora não, ele tá trabalhando.
[28:22] Rafael: Beleza, então conversa com ele e me dá um retorno.
[28:27] Juliana: Combinado, te chamo no WhatsApp.
[28:30] Rafael: Fechado. Qualquer dúvida me chama. Tchau!`;

const EXAMPLE_PRODUCT: Product = {
  id: "exemplo-vitrine-viva",
  name: "Programa Vitrine Viva (exemplo)",
  price: "R$ 4.997 à vista ou 12x de R$ 497",
  audience: "Donas de estúdio de estética que atendem sozinhas",
  promise: "Encher a agenda com clientes vindas do Instagram e do WhatsApp em 3 meses",
  guarantee: "7 dias",
  proof: "",
  common_objections: "Preço, falta de tempo, decisão com o cônjuge",
};

const LINE = /^\s*(?:\[?\(?(\d{1,2}:\d{2}(?::\d{2})?)\)?\]?\s*[-–]?\s*)?([^:\n]{1,40}?)\s*:\s*(.+)$/;

function parseTranscript(text: string) {
  const turns: { time: string; speaker: string; text: string }[] = [];
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    const match = LINE.exec(line);
    if (match && !/^\d+$/.test(match[2].trim())) turns.push({ time: match[1] ?? "", speaker: match[2].trim(), text: match[3].trim() });
    else if (turns.length) turns[turns.length - 1].text += ` ${line}`;
    else turns.push({ time: "", speaker: "", text: line });
  }
  return turns;
}

const normalize = (value: string) => value.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9 ]/g, " ").replace(/\s+/g, " ").trim();

function findTurn(turns: { time: string; text: string }[], time: string, quote: string) {
  if (time) {
    const byTime = turns.findIndex((turn) => turn.time === time);
    if (byTime >= 0) return byTime;
  }
  const needle = normalize(quote).split(" ").slice(0, 6).join(" ");
  if (!needle) return -1;
  return turns.findIndex((turn) => normalize(turn.text).includes(needle));
}

const fmt = (score: number) => score.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const scoreColor = (score: number | null) => (score === null ? "text-muted-foreground" : score >= 7 ? "text-emerald-600 dark:text-emerald-400" : score >= 5 ? "text-amber-600 dark:text-amber-400" : "text-red-600 dark:text-red-400");
const barColor = (score: number) => (score >= 7 ? "bg-emerald-500" : score >= 5 ? "bg-amber-500" : "bg-red-500");
const handlingStyle: Record<ObjectionItem["handling"], string> = {
  bem: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  parcial: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  mal: "bg-red-500/15 text-red-700 dark:text-red-300",
  "não tratada": "bg-red-500/15 text-red-700 dark:text-red-300",
};
const handlingLabel: Record<ObjectionItem["handling"], string> = { bem: "Bem tratada", parcial: "Parcial", mal: "Mal tratada", "não tratada": "Não tratada" };
const riskStyle = { alto: "bg-red-500/15 text-red-700 dark:text-red-300", médio: "bg-amber-500/15 text-amber-700 dark:text-amber-300", baixo: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300" };

const panel = "rounded-2xl border border-border bg-card p-5 sm:p-6";
const area = `${inputClass} resize-y p-3 leading-6`;
const field = `${inputClass} h-11`;

export default function CallReportView() {
  const [mode, setMode] = useState<"analyze" | "setup">("analyze");
  const setupQuery = useQuery({ queryKey: ["call-setup"], queryFn: () => apiGet<CallSetup>("/call-report/setup") });
  return (
    <>
      <Heading eyebrow="Relatório da call" title="Avalie cada call com a sua rubrica." description="Cole a transcrição e o Clarity dá a nota por critério, as objeções, o que melhorar e o próximo passo pronto." />
      <div className="mb-6 flex flex-wrap gap-2" data-testid="call-report-mode">
        {([["analyze", "Nova análise"], ["setup", "Rubrica e produtos"]] as const).map(([id, label]) => (
          <button key={id} type="button" onClick={() => setMode(id)} className={`h-11 rounded-full border px-4 text-sm font-semibold ${mode === id ? "border-[#071525] bg-[#071525] text-white dark:border-[#24c6e8] dark:bg-[#24c6e8] dark:text-[#071525]" : "border-border bg-card text-foreground"}`} data-testid={`call-report-mode-${id}`}>{label}</button>
        ))}
      </div>
      {setupQuery.isLoading && <p className="text-sm text-muted-foreground">Carregando a rubrica...</p>}
      {setupQuery.isError && <p className="text-sm text-red-600">Não consegui carregar a rubrica. Recarregue a página.</p>}
      {setupQuery.data && (mode === "analyze" ? <AnalyzePanel setup={setupQuery.data} onEditSetup={() => setMode("setup")} /> : <SetupEditor setup={setupQuery.data} onSaved={() => setMode("analyze")} />)}
    </>
  );
}

function AnalyzePanel({ setup, onEditSetup }: { setup: CallSetup; onEditSetup: () => void }) {
  const queryClient = useQueryClient();
  const [contact, setContact] = useState("");
  const [productId, setProductId] = useState(setup.products[0]?.id ?? "");
  const [transcript, setTranscript] = useState("");
  const [report, setReport] = useState<{ data: CallReport; transcript: string } | null>(null);

  const mutation = useMutation({
    mutationFn: () => apiPost<CallReport>("/call-report", { transcript, contact, product_id: productId }),
    onSuccess: (data) => {
      setReport({ data, transcript });
      void queryClient.invalidateQueries({ queryKey: ["analyses"] });
      showResult("call-report-result");
    },
    onError: (error) => toast.error(apiErrorMessage(error, "Não consegui gerar o relatório agora.")),
  });

  const fillExample = async () => {
    setContact("Juliana (exemplo)");
    setTranscript(EXAMPLE_TRANSCRIPT);
    if (!setup.products.some((p) => p.id === EXAMPLE_PRODUCT.id)) {
      try {
        const saved = await apiPut<CallSetup>("/call-report/setup", { rubric: setup.rubric, products: [...setup.products, EXAMPLE_PRODUCT] });
        queryClient.setQueryData(["call-setup"], saved);
      } catch {
        toast.error("Não consegui adicionar o produto de exemplo.");
      }
    }
    setProductId(EXAMPLE_PRODUCT.id);
  };

  return (
    <div className="grid gap-8 xl:grid-cols-[.8fr_1.2fr]">
      <section className={panel} data-testid="call-report-form">
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-tint px-3 py-2 text-sm text-brand">
          <span>Rubrica <b>{setup.rubric.name || "da empresa"}</b>{setup.is_default_rubric ? " (proposta padrão)" : ""}: {setup.rubric.pillars.map((p) => p.name).join(", ")}</span>
          <button type="button" onClick={onEditSetup} className="font-semibold underline" data-testid="call-report-edit-setup">Ajustar</button>
        </div>
        <label className="mt-5 block text-xs font-bold text-muted-foreground">Cliente<input value={contact} onChange={(e) => setContact(e.target.value)} placeholder="Opcional" className={field} maxLength={120} data-testid="call-report-contact" /></label>
        <label className="mt-4 block text-xs font-bold text-muted-foreground">Produto
          <select value={productId} onChange={(e) => setProductId(e.target.value)} className={field} data-testid="call-report-product">
            <option value="">Sem produto cadastrado</option>
            {setup.products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </label>
        <label className="mt-4 block text-xs font-bold text-muted-foreground">Transcrição da call
          <textarea value={transcript} onChange={(e) => setTranscript(e.target.value)} rows={12} maxLength={40000} placeholder={"[00:00] Vendedor: Oi, tudo bem?\n[00:05] Cliente: Tudo, e você?"} className={area} data-testid="call-report-transcript" />
        </label>
        <p className="mt-1 text-xs text-muted-foreground">Uma fala por linha, no formato "Nome: fala". O horário no começo é opcional. {transcript.length.toLocaleString("pt-BR")} de 40.000 caracteres.</p>
        <Button type="button" onClick={() => mutation.mutate()} disabled={mutation.isPending || transcript.trim().length < 20} className="mt-5 w-full gap-2 bg-primary py-5 hover:bg-primary/90" data-testid="call-report-submit">
          {mutation.isPending ? <><LoaderCircle size={16} className="animate-spin" /> Gerando o relatório...</> : "Gerar relatório"}
        </Button>
        <button type="button" onClick={() => void fillExample()} className="mt-3 w-full text-sm font-semibold text-brand" data-testid="call-report-example">Usar uma call de exemplo</button>
        <PrivacyNote text="A transcrição não é salva. Só o resumo do relatório vai para Minhas análises." />
      </section>
      <section data-testid="call-report-result">
        {report ? <ReportView report={report.data} transcript={report.transcript} /> : <Empty icon={ClipboardCheck} title="O relatório aparece aqui" description="Nota por critério da rubrica, objeções, melhorias com o trecho da call, follow-up e nota de CRM." />}
      </section>
    </div>
  );
}

function ReportView({ report, transcript }: { report: CallReport; transcript: string }) {
  const [tab, setTab] = useState<Tab>("resumo");
  const [highlight, setHighlight] = useState(-1);
  const turns = useMemo(() => parseTranscript(transcript), [transcript]);

  const jump = (time: string, quote: string) => {
    const index = findTurn(turns, time, quote);
    setTab("transcricao");
    setHighlight(index);
    if (index >= 0) window.setTimeout(() => document.getElementById(`turn-${index}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 60);
  };

  const Chip = ({ time, quote }: { time: string; quote: string }) => (time || quote ? <button type="button" onClick={() => jump(time, quote)} className="ml-1 rounded-md bg-tint px-2 py-0.5 text-xs font-bold text-brand" data-testid="call-report-jump">{time || "ver trecho"}</button> : null);

  const crmText = [["CONTEXTO", report.crm_note.context], ["INTERPRETAÇÃO", report.crm_note.interpretation], ["AÇÃO", report.crm_note.action], ["PRÓXIMO PASSO", report.crm_note.next_step], ["DATA/TAREFA", report.crm_note.due]] as const;

  return (
    <div className="space-y-5">
      <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
        <div className={panel}>
          <p className="text-xs font-bold text-brand">{[report.contact, report.product_name].filter(Boolean).join(" · ") || "Relatório da call"}</p>
          <h2 className="mt-1 font-heading text-2xl font-extrabold leading-tight text-foreground" data-testid="call-report-headline">{report.headline}</h2>
          <p className="mt-3 text-sm leading-6 text-foreground">{report.verdict}</p>
        </div>
        <div className={panel}>
          <div className="flex items-end gap-2"><span className="font-heading text-5xl font-extrabold leading-none text-foreground" data-testid="call-report-score">{fmt(report.overall_score)}</span><span className="pb-1 text-sm text-muted-foreground">/10</span></div>
          <div className="mt-4 space-y-2">
            {report.pillars.map((p) => (
              <div key={p.key} className="grid grid-cols-[6.5rem_minmax(0,1fr)_2.5rem] items-center gap-2 text-sm">
                <span className="truncate">{p.name}</span>
                <span className="h-2.5 overflow-hidden rounded-full bg-border"><span className={`block h-full rounded-full ${barColor(p.score)}`} style={{ width: `${p.score * 10}%` }} /></span>
                <b className="text-right">{fmt(p.score)}</b>
              </div>
            ))}
          </div>
          <p className="mt-4 border-t border-border pt-3 text-sm"><span className={`mr-2 rounded-full px-2 py-0.5 text-xs font-bold ${riskStyle[report.close_risk]}`}>Risco {report.close_risk}</span>{report.close_risk_reason}</p>
        </div>
      </div>

      <div className="flex gap-2 overflow-x-auto pb-1" role="tablist" data-testid="call-report-tabs">
        {TABS.map((t) => <button key={t.id} type="button" role="tab" aria-selected={tab === t.id} onClick={() => setTab(t.id)} className={`h-11 flex-none rounded-full border px-4 text-sm font-semibold ${tab === t.id ? "border-[#071525] bg-[#071525] text-white dark:border-[#24c6e8] dark:bg-[#24c6e8] dark:text-[#071525]" : "border-border bg-card"}`} data-testid={`call-report-tab-${t.id}`}>{t.label}</button>)}
      </div>

      {tab === "resumo" && (
        <div className="grid gap-4 md:grid-cols-2">
          <div className={panel}><h3 className="font-bold">O que o cliente quer</h3><p className="mt-2 text-sm leading-6">{report.client_wants || "Não ficou claro na call."}</p></div>
          <div className={panel}><h3 className="font-bold">O que trava</h3><p className="mt-2 text-sm leading-6">{report.blockers || "Nenhuma trava clara."}</p></div>
          <div className={panel}><h3 className="font-bold">Interesse: {report.interest_level}</h3><p className="mt-2 text-sm leading-6">{report.interest_reason}</p></div>
          <div className={panel}>
            <h3 className="font-bold">Tempo de fala</h3>
            {report.seller_talk_share === null ? <p className="mt-2 text-sm text-muted-foreground">Não deu pra separar os falantes nesta transcrição.</p> : <>
              <div className="mt-3 flex h-3 overflow-hidden rounded-full"><span className="bg-[#24c6e8]" style={{ width: `${report.seller_talk_share}%` }} /><span className="flex-1 bg-emerald-500" /></div>
              <p className="mt-2 text-sm text-muted-foreground">{report.seller_name || "Vendedor"} {report.seller_talk_share}% · cliente {100 - report.seller_talk_share}%</p>
            </>}
          </div>
          <div className={panel}><h3 className="font-bold">Pontos fortes</h3><ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm leading-6">{report.strengths.length ? report.strengths.map((s, i) => <li key={i}>{s.text}<Chip time={s.time} quote={s.quote} /></li>) : <li>Nenhum ponto forte claro.</li>}</ul></div>
          <div className={panel}><h3 className="font-bold">Pontos cegos</h3><ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm leading-6">{report.blind_spots.length ? report.blind_spots.map((b, i) => <li key={i}>{b}</li>) : <li>Nenhum ponto cego evidente.</li>}</ul></div>
        </div>
      )}

      {tab === "rubrica" && (
        <div className="grid gap-4 lg:grid-cols-3">
          {report.pillars.map((p) => (
            <div key={p.key} className={panel}>
              <div className="flex items-end justify-between gap-2"><div><p className="text-xs text-muted-foreground">Pilar {p.key}</p><h3 className="font-heading text-xl font-extrabold">{p.name}</h3></div><span className={`font-heading text-4xl font-extrabold ${scoreColor(p.score)}`}>{fmt(p.score)}</span></div>
              {p.criteria.map((c) => (
                <div key={c.name} className="mt-3 border-t border-border pt-3">
                  <div className="flex justify-between gap-3 text-sm"><span>{c.name}</span><b className={scoreColor(c.score)}>{c.score ?? "–"}</b></div>
                  <p className="mt-1 text-sm text-muted-foreground">{c.evidence}</p>
                </div>
              ))}
            </div>
          ))}
          <p className="text-xs text-muted-foreground lg:col-span-3">A nota do pilar é a média dos critérios, e a geral é a média dos pilares. As contas são feitas pelo Clarity, não pela IA.</p>
        </div>
      )}

      {tab === "objecoes" && (
        <div className="space-y-4">
          {report.objections.length ? report.objections.map((o, i) => (
            <div key={i} className={panel}>
              <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="font-bold">{o.objection}<Chip time={o.time} quote={o.quote} /></h3><span className={`rounded-full px-2 py-0.5 text-xs font-bold ${handlingStyle[o.handling]}`}>{handlingLabel[o.handling]}</span></div>
              {o.quote && <p className="mt-2 border-l-2 border-[#24c6e8] pl-3 text-sm">"{o.quote}"</p>}
              <div className="mt-3 grid gap-3 text-sm leading-6 md:grid-cols-2"><p><b>O que o vendedor fez:</b> {o.how_handled}</p><p><b>O que funcionaria melhor:</b> {o.better}</p></div>
            </div>
          )) : <p className="text-sm text-muted-foreground">Nenhuma objeção apareceu nesta call.</p>}
        </div>
      )}

      {tab === "melhorias" && (
        <div className="space-y-4">
          {report.improvements.length ? report.improvements.map((m, i) => (
            <div key={i} className={panel}>
              <h3 className="font-bold">{m.title}<Chip time={m.time} quote={m.quote} /></h3>
              <p className="mt-2 text-sm leading-6">{m.what_happened}</p>
              {m.say_instead && <p className="mt-3 border-l-2 border-[#24c6e8] pl-3 text-sm"><b>Diga assim:</b> {m.say_instead}</p>}
            </div>
          )) : <p className="text-sm text-muted-foreground">Nada importante a melhorar nesta call.</p>}
        </div>
      )}

      {tab === "proximo" && (
        <div className="grid gap-4 md:grid-cols-2">
          <div className={panel}>
            <h3 className="font-bold">Follow-up pronto para o WhatsApp</h3>
            <p className="mt-3 whitespace-pre-wrap rounded-xl bg-tint p-4 text-sm leading-6">{report.follow_up_message || "Sem mensagem sugerida."}</p>
            {report.follow_up_message && <button type="button" onClick={() => void copyText(report.follow_up_message)} className="mt-3 flex items-center gap-1.5 text-sm font-bold text-brand" data-testid="call-report-copy-followup"><Copy size={14} /> Copiar mensagem</button>}
          </div>
          <div className={panel}>
            <h3 className="font-bold">Nota para o CRM</h3>
            <dl className="mt-3 space-y-2 text-sm leading-6">{crmText.map(([label, value]) => <div key={label} className="grid gap-1 sm:grid-cols-[9rem_minmax(0,1fr)]"><dt className="text-xs font-bold text-muted-foreground">{label}</dt><dd>{value || "–"}</dd></div>)}</dl>
            <button type="button" onClick={() => void copyText(crmText.map(([l, v]) => `${l}: ${v}`).join("\n"), "Nota copiada")} className="mt-3 flex items-center gap-1.5 text-sm font-bold text-brand" data-testid="call-report-copy-crm"><Copy size={14} /> Copiar nota</button>
          </div>
          {report.manager_note && <div className={`${panel} md:col-span-2`}><h3 className="font-bold">Para o gestor</h3><p className="mt-2 text-sm leading-6">{report.manager_note}</p></div>}
        </div>
      )}

      {tab === "transcricao" && (
        <div className={panel}>
          <p className="mb-3 text-xs text-muted-foreground">A transcrição fica só nesta tela e não é salva. Toque num horário nas outras abas para vir até o trecho.</p>
          <div className="space-y-1">
            {turns.map((turn, i) => (
              <div key={i} id={`turn-${i}`} className={`grid grid-cols-[3.5rem_minmax(0,1fr)] gap-2 rounded-lg px-2 py-2 text-sm leading-6 sm:grid-cols-[3.5rem_7rem_minmax(0,1fr)] ${i === highlight ? "bg-[#24c6e8]/20" : ""}`}>
                <span className="text-xs text-muted-foreground">{turn.time}</span>
                <span className={`font-semibold ${turn.speaker && report.seller_name && turn.speaker.toLowerCase().startsWith(report.seller_name.toLowerCase()) ? "text-brand" : "text-emerald-700 dark:text-emerald-400"}`}>{turn.speaker}</span>
                <span className="col-span-2 sm:col-span-1">{turn.text}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function SetupEditor({ setup, onSaved }: { setup: CallSetup; onSaved: () => void }) {
  const queryClient = useQueryClient();
  const [rubric, setRubric] = useState<Rubric>(() => structuredClone(setup.rubric));
  const [products, setProducts] = useState<Product[]>(() => structuredClone(setup.products));

  const save = useMutation({
    mutationFn: () => apiPut<CallSetup>("/call-report/setup", { rubric, products }),
    onSuccess: (saved) => { queryClient.setQueryData(["call-setup"], saved); toast.success("Rubrica e produtos salvos"); onSaved(); },
    onError: (error) => toast.error(apiErrorMessage(error, "Não consegui salvar. Confira se todo pilar e critério tem nome.")),
  });

  const setPillar = (index: number, patch: Partial<RubricPillar>) => setRubric((r) => ({ ...r, pillars: r.pillars.map((p, i) => (i === index ? { ...p, ...patch } : p)) }));
  const setCriterion = (pi: number, ci: number, patch: Partial<RubricCriterion>) => setPillar(pi, { criteria: rubric.pillars[pi].criteria.map((c, i) => (i === ci ? { ...c, ...patch } : c)) });
  const setProduct = (index: number, patch: Partial<Product>) => setProducts((list) => list.map((p, i) => (i === index ? { ...p, ...patch } : p)));
  const productFields: [keyof Product, string][] = [["price", "Preço e condições"], ["audience", "Para quem é"], ["promise", "Promessa"], ["guarantee", "Garantia"], ["proof", "Provas e casos reais"], ["common_objections", "Objeções comuns"]];

  return (
    <div className="space-y-8">
      <section className={panel} data-testid="rubric-editor">
        <h2 className="font-heading text-xl font-extrabold">Rubrica</h2>
        {setup.is_default_rubric && <p className="mt-2 rounded-xl bg-tint p-3 text-sm text-brand">Esta é a rubrica DEF proposta pelo Clarity. Ajuste os pilares e critérios e salve para usar a sua.</p>}
        <label className="mt-4 block text-xs font-bold text-muted-foreground">Nome da rubrica<input value={rubric.name} onChange={(e) => setRubric({ ...rubric, name: e.target.value })} maxLength={60} className={field} data-testid="rubric-name" /></label>
        <div className="mt-5 grid gap-4 lg:grid-cols-3">
          {rubric.pillars.map((pillar, pi) => (
            <div key={pi} className="rounded-xl border border-border p-4">
              <div className="grid grid-cols-[4rem_minmax(0,1fr)_auto] items-end gap-2">
                <label className="text-xs font-bold text-muted-foreground">Letra<input value={pillar.key} onChange={(e) => setPillar(pi, { key: e.target.value.toUpperCase() })} maxLength={3} className={field} /></label>
                <label className="text-xs font-bold text-muted-foreground">Pilar<input value={pillar.name} onChange={(e) => setPillar(pi, { name: e.target.value })} maxLength={60} className={field} /></label>
                {rubric.pillars.length > 1 && <button type="button" aria-label="Remover pilar" onClick={() => setRubric({ ...rubric, pillars: rubric.pillars.filter((_, i) => i !== pi) })} className="mb-1 rounded-lg p-2 text-muted-foreground hover:text-red-600"><Trash2 size={16} /></button>}
              </div>
              {pillar.criteria.map((criterion, ci) => (
                <div key={ci} className="mt-3 border-t border-border pt-3">
                  <div className="flex items-center gap-2"><input value={criterion.name} onChange={(e) => setCriterion(pi, ci, { name: e.target.value })} maxLength={120} placeholder="Critério" className={`${field} mt-0`} />{pillar.criteria.length > 1 && <button type="button" aria-label="Remover critério" onClick={() => setPillar(pi, { criteria: pillar.criteria.filter((_, i) => i !== ci) })} className="rounded-lg p-2 text-muted-foreground hover:text-red-600"><Trash2 size={15} /></button>}</div>
                  <textarea value={criterion.description} onChange={(e) => setCriterion(pi, ci, { description: e.target.value })} maxLength={400} rows={2} placeholder="O que conta como bem feito" className={area} />
                </div>
              ))}
              {pillar.criteria.length < 6 && <button type="button" onClick={() => setPillar(pi, { criteria: [...pillar.criteria, { name: "", description: "" }] })} className="mt-3 flex items-center gap-1 text-sm font-semibold text-brand"><Plus size={14} /> Critério</button>}
            </div>
          ))}
        </div>
        {rubric.pillars.length < 5 && <button type="button" onClick={() => setRubric({ ...rubric, pillars: [...rubric.pillars, { key: "", name: "", criteria: [{ name: "", description: "" }] }] })} className="mt-4 flex items-center gap-1 text-sm font-semibold text-brand"><Plus size={14} /> Pilar</button>}
      </section>

      <section className={panel} data-testid="products-editor">
        <h2 className="font-heading text-xl font-extrabold">Produtos</h2>
        <p className="mt-1 text-sm text-muted-foreground">O Clarity usa estes dados para julgar se o vendedor apresentou o produto certo, para a pessoa certa, com a prova certa.</p>
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          {products.map((product, index) => (
            <div key={product.id} className="rounded-xl border border-border p-4">
              <div className="flex items-end gap-2"><label className="flex-1 text-xs font-bold text-muted-foreground">Nome<input value={product.name} onChange={(e) => setProduct(index, { name: e.target.value })} maxLength={120} className={field} /></label><button type="button" aria-label="Remover produto" onClick={() => setProducts(products.filter((_, i) => i !== index))} className="mb-1 rounded-lg p-2 text-muted-foreground hover:text-red-600"><Trash2 size={16} /></button></div>
              {productFields.map(([key, label]) => <label key={key} className="mt-3 block text-xs font-bold text-muted-foreground">{label}<textarea value={product[key]} onChange={(e) => setProduct(index, { [key]: e.target.value } as Partial<Product>)} rows={2} maxLength={key === "common_objections" ? 800 : 600} className={area} /></label>)}
            </div>
          ))}
        </div>
        {products.length < 10 && <button type="button" onClick={() => setProducts([...products, { id: crypto.randomUUID(), name: "", price: "", audience: "", promise: "", guarantee: "", proof: "", common_objections: "" }])} className="mt-4 flex items-center gap-1 text-sm font-semibold text-brand" data-testid="add-product"><Plus size={14} /> Produto</button>}
      </section>

      <Button type="button" onClick={() => save.mutate()} disabled={save.isPending} className="w-full gap-2 bg-primary py-5 hover:bg-primary/90 sm:w-auto sm:px-8" data-testid="save-setup">{save.isPending ? <><LoaderCircle size={16} className="animate-spin" /> Salvando...</> : "Salvar rubrica e produtos"}</Button>
    </div>
  );
}
