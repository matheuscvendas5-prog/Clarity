import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { AlertTriangle, FileText, Image as ImageIcon, LoaderCircle, Plus, Sparkles, X } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { apiErrorMessage } from "@/components/analysis-ui";
import { ApiError, apiPost, apiPostFormData } from "@/lib/api";

// Mirrors backend/models/sales.py → BreezeExtraction. null = "not in the report" (never guessed).
interface BreezeExtraction {
  conversations: number | null;
  sales: number | null;
  revenue: number | null;
  report_date: string | null;
  other_metrics: { label: string; value: string }[];
}

interface Props {
  todayIso?: string;
  todayCalls: number;
  todaySales: number;
  onSaved: () => void;
}

const MAX_IMAGE_BYTES = 4 * 1024 * 1024;
const MAX_PER_KIND = 500; // one import never creates more than this many entries of a kind
const IMPORT_NOTE = "Importado da Breeze";
const fieldClass = "mt-1 block h-10 w-full rounded-lg border border-border bg-card px-3 text-sm font-normal text-foreground outline-none focus:border-[#24c6e8] focus:ring-2 focus:ring-border";

const asField = (value: number | null) => (value === null ? "" : String(value));
const brDate = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;

function parseCount(value: string): number | null {
  if (!value.trim()) return 0;
  const number = Number(value);
  return Number.isInteger(number) && number >= 0 && number <= MAX_PER_KIND ? number : null;
}

function parseMoney(value: string): number | null {
  if (!value.trim()) return 0;
  const number = Number(value.replace(",", "."));
  return Number.isFinite(number) && number >= 0 ? number : null;
}

// "Importar da Breeze": reads the numbers of the HubSpot Breeze daily report, fills them in for
// review and saves them with the SAME quick-log endpoint (POST /logs) — one entry per conversation
// and per sale, the total value on the first sale. The report itself is never saved.
export default function BreezeImport({ todayIso, todayCalls, todaySales, onSaved }: Props) {
  const [open, setOpen] = useState(false);
  const [reportText, setReportText] = useState("");
  const [image, setImage] = useState<File | null>(null);
  const [extraction, setExtraction] = useState<BreezeExtraction | null>(null);
  const [aiFailed, setAiFailed] = useState<string | null>(null);
  const [conversations, setConversations] = useState("");
  const [sales, setSales] = useState("");
  const [revenue, setRevenue] = useState("");
  const imageTooBig = image !== null && image.size > MAX_IMAGE_BYTES;

  const reset = () => {
    setReportText(""); setImage(null); setExtraction(null); setAiFailed(null);
    setConversations(""); setSales(""); setRevenue("");
  };

  const extractMutation = useMutation({
    mutationFn: () => {
      const data = new FormData();
      data.append("report_text", reportText);
      if (image) data.append("image", image);
      return apiPostFormData<BreezeExtraction>("/logs/breeze-extract", data);
    },
    onSuccess: (result) => {
      setAiFailed(null);
      setExtraction(result);
      setConversations(asField(result.conversations));
      setSales(asField(result.sales));
      setRevenue(asField(result.revenue));
      setReportText(""); setImage(null); // the report is not kept, not even on screen
      const found = [result.conversations, result.sales, result.revenue].filter((value) => value !== null).length;
      if (found) toast.success("Números extraídos. Confira antes de registrar.");
    },
    onError: (error) => {
      setExtraction(null);
      const aiDown = error instanceof ApiError && error.status === 502;
      setAiFailed(aiDown ? "A IA não conseguiu ler o relatório agora." : apiErrorMessage(error, "Não foi possível ler o relatório."));
    },
  });

  const conversationsCount = parseCount(conversations);
  const salesCount = parseCount(sales);
  const revenueValue = parseMoney(revenue);
  const invalid = conversationsCount === null || salesCount === null || revenueValue === null;
  const revenueWithoutSales = !invalid && revenueValue > 0 && salesCount === 0;
  const nothingToSave = !invalid && conversationsCount === 0 && salesCount === 0;
  const otherDay = extraction?.report_date && todayIso && extraction.report_date !== todayIso ? extraction.report_date : null;

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (invalid) throw new Error("invalid");
      const entries = [
        ...Array.from({ length: conversationsCount }, () => ({ kind: "call", contact: "", amount: 0, notes: IMPORT_NOTE })),
        ...Array.from({ length: salesCount }, (_, index) => ({ kind: "sale", contact: "", amount: index === 0 ? revenueValue : 0, notes: IMPORT_NOTE })),
      ];
      let saved = 0;
      try {
        for (let start = 0; start < entries.length; start += 10) {
          await Promise.all(entries.slice(start, start + 10).map((entry) => apiPost("/logs", entry)));
          saved = Math.min(start + 10, entries.length);
        }
      } catch (error) {
        throw Object.assign(new Error("partial"), { saved, total: entries.length, cause: error });
      }
      return entries.length;
    },
    onSuccess: () => {
      toast.success(`Registrado: ${conversationsCount} ${conversationsCount === 1 ? "conversa" : "conversas"} e ${salesCount} ${salesCount === 1 ? "venda" : "vendas"}.`);
      reset();
      setOpen(false);
      onSaved();
    },
    onError: (error) => {
      const partial = error as Error & { saved?: number; total?: number };
      toast.error(partial.total ? `Só ${partial.saved} de ${partial.total} registros foram salvos. Confira os números do dia antes de tentar de novo.` : "Não foi possível registrar.");
      onSaved();
    },
  });

  if (!open) {
    return <Button type="button" variant="outline" onClick={() => setOpen(true)} className="h-10 gap-2 self-start" data-testid="breeze-open-button"><Sparkles size={15} /> Importar da Breeze</Button>;
  }

  return (
    <section className="w-full rounded-2xl border border-border bg-card p-4 sm:p-5" data-testid="breeze-panel">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-heading text-base font-extrabold text-foreground">Importar da Breeze</p>
          <p className="mt-1 text-xs leading-5 text-muted-foreground">Cole o relatório diário da Breeze IA (HubSpot) ou envie um print. O Clarity lê só os números e você confere antes de registrar.</p>
        </div>
        <button type="button" onClick={() => { reset(); setOpen(false); }} className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground" aria-label="Fechar importação" data-testid="breeze-close-button"><X size={17} /></button>
      </div>

      {!extraction && (
        <div className="mt-4" data-testid="breeze-input">
          <label className="block text-xs font-bold text-muted-foreground"><span className="flex items-center gap-1.5"><FileText size={13} /> Texto do relatório</span>
            <textarea value={reportText} onChange={(event) => setReportText(event.target.value)} maxLength={20000} placeholder="Cole aqui o relatório diário gerado pela Breeze." className="mt-1 min-h-32 w-full resize-y rounded-lg border border-border p-3 text-sm font-normal leading-6 outline-none focus:border-[#24c6e8] focus:ring-2 focus:ring-border" data-testid="breeze-textarea" />
          </label>
          <label className="mt-3 flex cursor-pointer items-center gap-3 rounded-lg border border-dashed border-border bg-tint px-3 py-3 text-sm hover:border-[#24c6e8]" data-testid="breeze-image-dropzone">
            <ImageIcon size={18} className="shrink-0 text-brand" />
            <span className="min-w-0 flex-1"><span className="block truncate font-bold text-brand">{image ? image.name : "Ou envie um print do relatório"}</span><span className="block text-xs text-muted-foreground">PNG, JPG ou WEBP · até 4 MB</span></span>
            <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(event) => setImage(event.target.files?.[0] ?? null)} className="sr-only" data-testid="breeze-image-input" />
          </label>
          {imageTooBig && <p className="mt-2 text-xs font-semibold text-red-600 dark:text-red-400" role="alert">Este print tem mais de 4 MB. Envie uma imagem menor.</p>}
          {aiFailed && (
            <div className="mt-3 flex gap-2 rounded-lg border border-amber-300 dark:border-amber-400/40 bg-amber-50 dark:bg-amber-400/10 p-3 text-sm leading-5 text-amber-900 dark:text-amber-200" role="alert" data-testid="breeze-ai-failed">
              <AlertTriangle size={16} className="mt-0.5 shrink-0" />
              <span><strong>{aiFailed}</strong> Preencha os números no Registro rápido acima, que continua funcionando normalmente.</span>
            </div>
          )}
          <Button type="button" onClick={() => extractMutation.mutate()} disabled={extractMutation.isPending || imageTooBig || (!reportText.trim() && !image)} className="mt-4 w-full gap-2 bg-primary sm:w-auto" data-testid="breeze-extract-button">{extractMutation.isPending ? <><LoaderCircle size={15} className="animate-spin" /> Lendo o relatório...</> : "Extrair"}</Button>
          <p className="mt-2 text-[11px] leading-4 text-muted-foreground">O texto e o print do relatório não são salvos. Só os números que você confirmar.</p>
        </div>
      )}

      {extraction && (
        <div className="mt-4" data-testid="breeze-review">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-brand">Confira os números</p>
          {[extraction.conversations, extraction.sales, extraction.revenue].every((value) => value === null) && (
            <p className="mt-2 rounded-lg border border-amber-300 dark:border-amber-400/40 bg-amber-50 dark:bg-amber-400/10 p-3 text-sm text-amber-900 dark:text-amber-200" role="alert" data-testid="breeze-nothing-found">Não encontrei conversas, vendas nem valor de vendas neste relatório. Preencha à mão, se quiser.</p>
          )}
          <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-3">
            <label className="text-xs font-bold text-muted-foreground">Conversas<input type="number" inputMode="numeric" min="0" max={MAX_PER_KIND} step="1" value={conversations} onChange={(event) => setConversations(event.target.value)} placeholder="Não estava no relatório" className={fieldClass} data-testid="breeze-conversations-input" /></label>
            <label className="text-xs font-bold text-muted-foreground">Vendas<input type="number" inputMode="numeric" min="0" max={MAX_PER_KIND} step="1" value={sales} onChange={(event) => setSales(event.target.value)} placeholder="Não estava no relatório" className={fieldClass} data-testid="breeze-sales-input" /></label>
            <label className="text-xs font-bold text-muted-foreground">Valor total das vendas (R$)<input type="number" inputMode="decimal" min="0" step="0.01" value={revenue} onChange={(event) => setRevenue(event.target.value)} placeholder="Não estava no relatório" className={fieldClass} data-testid="breeze-revenue-input" /></label>
          </div>
          <p className="mt-2 text-[11px] leading-4 text-muted-foreground">Campo vazio = não estava no relatório (conta como zero ao registrar). O valor total vai na primeira venda.</p>

          {otherDay && <p className="mt-3 rounded-lg border border-amber-300 dark:border-amber-400/40 bg-amber-50 dark:bg-amber-400/10 p-3 text-sm text-amber-900 dark:text-amber-200" role="alert" data-testid="breeze-other-day">Este relatório parece ser de <strong>{brDate(otherDay)}</strong>. O Clarity registra tudo com a data de <strong>hoje</strong>.</p>}
          {(todayCalls > 0 || todaySales > 0) && <p className="mt-3 rounded-lg border border-border bg-muted p-3 text-sm text-muted-foreground" data-testid="breeze-today-warning">Hoje já tem {todayCalls} {todayCalls === 1 ? "conversa" : "conversas"} e {todaySales} {todaySales === 1 ? "venda" : "vendas"} registradas. Importar <strong>soma</strong> a esses números.</p>}
          {invalid && <p className="mt-3 text-sm font-semibold text-red-600 dark:text-red-400" role="alert" data-testid="breeze-invalid">Use números inteiros de 0 a {MAX_PER_KIND} para conversas e vendas, e um valor positivo em reais.</p>}
          {revenueWithoutSales && <p className="mt-3 text-sm font-semibold text-red-600 dark:text-red-400" role="alert" data-testid="breeze-revenue-without-sales">Há valor de vendas, mas nenhuma venda. Informe quantas vendas foram.</p>}

          {extraction.other_metrics.length > 0 && (
            <div className="mt-4 rounded-lg border border-border p-3" data-testid="breeze-other-metrics">
              <p className="text-xs font-bold text-muted-foreground">Também estava no relatório</p>
              <p className="mt-0.5 text-[11px] leading-4 text-muted-foreground">O Clarity ainda não tem campo para estes números. Eles não são salvos.</p>
              <ul className="mt-2 grid gap-1 text-sm text-muted-foreground sm:grid-cols-2">{extraction.other_metrics.map((metric, index) => <li key={`${metric.label}-${index}`} className="flex justify-between gap-3"><span>{metric.label}</span><span className="font-bold text-foreground">{metric.value}</span></li>)}</ul>
            </div>
          )}

          <div className="mt-4 flex flex-col gap-2 sm:flex-row">
            <Button type="button" onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending || invalid || revenueWithoutSales || nothingToSave} className="h-10 gap-2 bg-primary" data-testid="breeze-save-button">{saveMutation.isPending ? <LoaderCircle className="animate-spin" size={15} /> : <Plus size={15} />} {invalid ? "Registrar" : `Registrar ${conversationsCount} ${conversationsCount === 1 ? "conversa" : "conversas"} e ${salesCount} ${salesCount === 1 ? "venda" : "vendas"}`}</Button>
            <Button type="button" variant="outline" onClick={reset} disabled={saveMutation.isPending} className="h-10" data-testid="breeze-restart-button">Importar outro relatório</Button>
          </div>
        </div>
      )}
    </section>
  );
}
