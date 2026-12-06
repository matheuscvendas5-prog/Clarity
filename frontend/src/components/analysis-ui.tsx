/* oxlint-disable react/only-export-components -- small shared pieces + helpers for the analysis screens */
import { Copy } from "lucide-react";
import { toast } from "sonner";

import { ApiError } from "@/lib/api";

export const inputClass = "mt-2 w-full rounded-xl border border-border px-3 text-sm font-normal outline-none focus:border-[#24c6e8] focus:ring-2 focus:ring-border";

export function apiErrorMessage(error: unknown, fallback: string) {
  if (error instanceof ApiError && error.body && typeof error.body === "object" && "detail" in error.body) {
    const detail = (error.body as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
  }
  return fallback;
}

export async function copyText(text: string, done = "Mensagem copiada") {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const helper = document.createElement("textarea");
    helper.value = text;
    helper.setAttribute("readonly", "true");
    helper.style.position = "fixed";
    helper.style.opacity = "0";
    document.body.appendChild(helper);
    helper.select();
    document.execCommand("copy");
    helper.remove();
  }
  toast.success(done);
}

// On a phone the result sits below the form: bring it into view when the analysis arrives.
export function showResult(testId: string) {
  window.setTimeout(() => document.querySelector(`[data-testid="${testId}"]`)?.scrollIntoView({ behavior: "smooth", block: "start" }), 80);
}

export function Heading({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return <div className="mb-8 max-w-3xl" data-testid="page-heading"><p className="text-xs font-bold uppercase tracking-[0.2em] text-brand" data-testid="page-eyebrow">{eyebrow}</p><h1 className="mt-2 font-heading text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl" data-testid="page-title">{title}</h1><p className="mt-3 text-sm leading-6 text-muted-foreground sm:text-base" data-testid="page-description">{description}</p></div>;
}

export function SourceTag({ fallback, model }: { fallback: boolean; model: string }) {
  return <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-bold ${fallback ? "border-amber-300 dark:border-amber-400/40 bg-amber-50 dark:bg-amber-400/10 text-amber-800 dark:text-amber-200" : "border-border bg-tint text-brand"}`} data-testid="analysis-source-badge"><span className={`h-1.5 w-1.5 rounded-full ${fallback ? "bg-amber-50 dark:bg-amber-400/100" : "bg-cyan-500"}`} />{fallback ? "Contingência — sem IA" : model}</span>;
}

export function FallbackWarning() {
  return <div className="mb-5 rounded-xl border border-amber-300 dark:border-amber-400/40 bg-amber-50 dark:bg-amber-400/10 p-4 text-sm leading-6 text-amber-900 dark:text-amber-200" data-testid="fallback-warning"><strong>Esta não é uma análise de IA.</strong> O modelo ficou indisponível e mostramos apenas uma orientação geral. Ela não foi salva no histórico.</div>;
}

export function ResultHeader({ eyebrow, title, fallback, model }: { eyebrow: string; title: string; fallback: boolean; model: string }) {
  return <><div className="mb-6 flex flex-wrap items-center justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">{eyebrow}</p><h2 className="mt-1 font-heading text-2xl font-extrabold text-foreground">{title}</h2></div><SourceTag fallback={fallback} model={model} /></div>{fallback && <FallbackWarning />}</>;
}

export function Block({ label, children, accent = false }: { label: string; children: React.ReactNode; accent?: boolean }) {
  return <section className={`border-t py-5 first:border-t-0 first:pt-0 ${accent ? "border-border" : "border-border"}`}><p className={`mb-2 text-[11px] font-bold uppercase tracking-[0.18em] ${accent ? "text-brand" : "text-muted-foreground"}`}>{label}</p>{children}</section>;
}

export function Empty({ icon: Icon, title, description }: { icon: React.ComponentType<{ size?: number }>; title: string; description: string }) {
  return <div className="flex min-h-80 flex-col items-center justify-center border-y border-dashed border-border px-6 text-center" data-testid="analysis-empty-state"><span className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-tint text-brand"><Icon size={25} /></span><p className="font-heading text-lg font-bold text-foreground">{title}</p><p className="mt-2 max-w-sm text-sm leading-6 text-muted-foreground">{description}</p></div>;
}

export function TextList({ items, empty }: { items: string[]; empty: string }) {
  if (!items.length) return <p className="text-sm text-muted-foreground">{empty}</p>;
  return <ul className="list-disc space-y-1.5 pl-5 text-sm leading-6 text-muted-foreground">{items.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}</ul>;
}

export function NextAction({ text, testId }: { text: string; testId: string }) {
  return <div className="rounded-2xl bg-[#071525] p-5 text-white"><p className="text-base font-bold leading-7" data-testid={testId}>{text}</p><button type="button" onClick={() => void copyText(text, "Próxima ação copiada")} className="mt-4 inline-flex h-9 items-center gap-2 rounded-lg border border-white/20 bg-white/5 px-3 text-sm font-semibold text-white hover:bg-white/10" data-testid={`${testId}-copy`}><Copy size={15} /> Copiar próxima ação</button></div>;
}

export function CopyableMessage({ label, text, testId }: { label?: string; text: string; testId: string }) {
  return <div className="rounded-xl border border-border bg-card p-4" data-testid={testId}>{label && <p className="mb-2 inline-flex rounded-full bg-tint px-2.5 py-0.5 text-[11px] font-bold text-brand">{label}</p>}<p className="whitespace-pre-wrap text-sm leading-6 text-foreground">{text}</p><button type="button" onClick={() => void copyText(text)} className="mt-3 flex items-center gap-1.5 text-xs font-bold text-brand" data-testid={`${testId}-copy`}><Copy size={13} /> Copiar mensagem</button></div>;
}

export function PrivacyNote({ text }: { text: string }) {
  return <p className="mt-3 text-[11px] leading-4 text-muted-foreground" data-testid="privacy-note">{text}</p>;
}
