import { useState } from "react";
import {
  ArrowRight,
  Check,
  ClipboardCopy,
  Eye,
  LockKeyhole,
  MessageCircle,
  Mic,
  Phone,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/lib/theme";

const SUGGESTED_MESSAGES = [
  "Oi, Ana! Como foi a conversa com seu sócio sobre a proposta? Se quiser, posso te ajudar a apresentar o valor para ele — me diz o que ficou em dúvida.",
  "Oi, Ana! Passando para acompanhar: que tal uma ligação rápida de 10 minutos para alinharmos os próximos passos da proposta?",
  "Apenas um acompanhamento rápido. Como foi a conversa com seu sócio?",
];

function SectionTitle({ eyebrow, title, description }: { eyebrow: string; title: string; description?: string }) {
  return (
    <div className="mx-auto max-w-2xl text-center">
      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand">{eyebrow}</p>
      <h2 className="mt-2 font-heading text-2xl font-extrabold tracking-tight text-foreground sm:text-3xl">{title}</h2>
      {description ? <p className="mt-3 text-sm leading-6 text-muted-foreground sm:text-base">{description}</p> : null}
    </div>
  );
}

export default function Landing() {
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);

  const copyMessage = async (message: string, index: number) => {
    try {
      await navigator.clipboard.writeText(message);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = message;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
    }
    setCopiedIndex(index);
    window.setTimeout(() => setCopiedIndex((current) => (current === index ? null : current)), 2000);
  };

  return (
    <main className="min-h-screen bg-background" data-testid="landing-page">
      <header className="sticky top-0 z-10 border-b border-border bg-background/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-5">
          <div className="flex items-center gap-3" data-testid="landing-brand">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#24c6e8] text-[#071525]">
              <Sparkles size={20} />
            </div>
            <div>
              <p className="font-heading text-lg font-extrabold tracking-[0.12em] text-foreground">CLARITY</p>
              <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand">Seu copiloto comercial</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Button variant="ghost" className="text-brand" render={<Link to="/login" data-testid="landing-header-login-link" />}>
              Entrar
            </Button>
            <Button className="bg-primary hover:bg-primary/90" render={<Link to="/login" data-testid="landing-header-cta-link" />}>
              Criar acesso
            </Button>
          </div>
        </div>
        {/* Linha de sinal: a marca do Clarity sob o cabeçalho, teal que some no escuro. */}
        <div aria-hidden="true" className="h-px bg-gradient-to-r from-[#24c6e8] via-[#24c6e8]/40 to-transparent" />
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-5xl px-5 pb-14 pt-14 sm:pt-20" data-testid="landing-hero">
        <div className="flex items-center gap-2.5">
          <span aria-hidden="true" className="flex items-end gap-[3px]">
            <span className="h-2 w-1 rounded-full bg-brand/50" />
            <span className="h-3 w-1 rounded-full bg-brand/75" />
            <span className="h-4 w-1 rounded-full bg-brand" />
          </span>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand">Piloto privado</p>
        </div>
        <h1 className="mt-3 max-w-2xl font-heading text-4xl font-extrabold tracking-tight text-foreground sm:text-5xl">
          Seu copiloto comercial
        </h1>
        <p className="mt-4 max-w-2xl text-base leading-7 text-muted-foreground sm:text-lg">
          Envie uma conversa de vendas e receba diagnóstico, ponto de atenção, próxima ação e mensagens prontas para
          copiar. Você decide o que dizer ao cliente — o Clarity só deixa claro o próximo passo.
        </p>
        <div className="mt-7 flex flex-col gap-3 sm:flex-row">
          <Button
            className="gap-2 bg-primary py-6 text-base hover:bg-primary/90 dark:shadow-[0_10px_36px_rgba(36,198,232,0.28)]"
            render={<Link to="/login" data-testid="landing-hero-cta-link" />}
          >
            Testar com minha conversa <ArrowRight size={18} />
          </Button>
          <Button variant="outline" className="py-6 text-base" render={<a href="#demonstracao" data-testid="landing-hero-demo-link" />}>
            Ver demonstração
          </Button>
        </div>
        <p className="mt-4 text-sm text-muted-foreground">Sem instalar nada. O acesso é feito com o Código do piloto.</p>
      </section>

      {/* How it works */}
      <section className="mx-auto max-w-5xl px-5 pb-14" data-testid="landing-how-it-works">
        <SectionTitle
          eyebrow="Como funciona"
          title="Da conversa ao próximo passo em 3 passos"
          description="Funciona com texto do WhatsApp, print, áudio ou ligação."
        />
        <div className="mt-8 grid gap-4 sm:grid-cols-3">
          <article className="rounded-3xl border border-border bg-card p-6">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-tint text-brand">
              <MessageCircle size={21} />
            </div>
            <p className="mt-4 text-xs font-semibold uppercase tracking-[0.18em] text-brand">Passo 1</p>
            <h3 className="mt-1 font-heading text-lg font-extrabold text-foreground">Envie a conversa</h3>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              Cole o texto do WhatsApp, envie um print, um áudio ou o resumo de uma ligação.
            </p>
          </article>
          <article className="rounded-3xl border border-border bg-card p-6">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-tint text-brand">
              <Eye size={21} />
            </div>
            <p className="mt-4 text-xs font-semibold uppercase tracking-[0.18em] text-brand">Passo 2</p>
            <h3 className="mt-1 font-heading text-lg font-extrabold text-foreground">Receba a análise</h3>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              Diagnóstico, ponto de atenção e próxima ação — sem enrolação, direto ao que fazer agora.
            </p>
          </article>
          <article className="rounded-3xl border border-border bg-card p-6">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-tint text-brand">
              <ClipboardCopy size={21} />
            </div>
            <p className="mt-4 text-xs font-semibold uppercase tracking-[0.18em] text-brand">Passo 3</p>
            <h3 className="mt-1 font-heading text-lg font-extrabold text-foreground">Copie e envie</h3>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              Mensagens sugeridas prontas para copiar e enviar ao cliente, no seu tom.
            </p>
          </article>
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card px-3 py-1.5 text-xs font-semibold text-muted-foreground">
            <MessageCircle size={13} /> Texto do WhatsApp
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card px-3 py-1.5 text-xs font-semibold text-muted-foreground">
            <Mic size={13} /> Áudio
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card px-3 py-1.5 text-xs font-semibold text-muted-foreground">
            <Phone size={13} /> Ligação
          </span>
        </div>
      </section>

      {/* Demo */}
      <section id="demonstracao" className="mx-auto max-w-5xl scroll-mt-20 px-5 pb-14" data-testid="landing-demo">
        <SectionTitle
          eyebrow="Demonstração"
          title="Veja o que o Clarity devolve"
          description="Exemplo fictício, sem login e sem enviar nada. É o mesmo formato de análise que aparece dentro do aplicativo."
        />
        <div className="mx-auto mt-8 max-w-3xl rounded-3xl border border-border bg-card p-6 shadow-[0_18px_55px_rgba(10,58,64,0.10)] sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand">Exemplo fictício</p>
            <span className="rounded-full bg-tint px-3 py-1 text-xs font-semibold text-brand">Revisão • WhatsApp</span>
          </div>
          <h3 className="mt-3 font-heading text-xl font-extrabold text-foreground">Cliente: Ana</h3>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            A cliente demonstrou interesse na proposta, mas resistiu ao preço e disse que precisa validar com o sócio
            antes de decidir. O vendedor encerrou a conversa sem combinar um retorno concreto.
          </p>

          <div className="mt-6 space-y-5">
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-brand">Diagnóstico</h4>
              <p className="mt-1.5 text-[15px] leading-7 text-muted-foreground">
                A cliente demonstrou interesse inicial ao receber a proposta, mas sinalizou resistência ao preço e
                necessidade de validação interna. O vendedor encerrou a interação sem estabelecer um compromisso
                concreto de retorno, deixando o ciclo de venda em aberto. A ausência de uma data ou horário definido
                para o follow-up aumenta o risco de perda do lead.
              </p>
            </div>
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-brand">Ponto de atenção</h4>
              <p className="mt-1.5 text-[15px] leading-7 text-muted-foreground">
                O vendedor não explorou o valor percebido da solução para justificar o investimento nem definiu um
                prazo específico para o retorno, aceitando passivamente a demora.
              </p>
            </div>
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-brand">Próxima ação</h4>
              <p className="mt-1.5 text-[15px] leading-7 text-muted-foreground">
                Enviar uma mensagem de follow-up em 3 dias úteis, oferecendo ajuda para a conversa com o sócio e
                propondo um horário específico para um breve alinhamento.
              </p>
            </div>
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-brand">Mensagens sugeridas</h4>
              <ul className="mt-3 space-y-3">
                {SUGGESTED_MESSAGES.map((message, index) => (
                  <li
                    key={index}
                    className="flex items-start justify-between gap-3 rounded-2xl border border-border bg-muted/50 p-4"
                  >
                    <p className="text-sm leading-6 text-muted-foreground">{message}</p>
                    <button
                      type="button"
                      onClick={() => void copyMessage(message, index)}
                      className="flex shrink-0 items-center gap-1.5 rounded-lg border border-border bg-card px-2.5 py-1.5 text-xs font-semibold text-brand transition-colors hover:text-foreground"
                      data-testid={`landing-demo-copy-${index}`}
                    >
                      {copiedIndex === index ? <Check size={13} /> : <ClipboardCopy size={13} />}
                      {copiedIndex === index ? "Copiado" : "Copiar"}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <Button
            className="mt-7 w-full gap-2 bg-primary py-6 hover:bg-primary/90"
            render={<Link to="/login" data-testid="landing-demo-cta-link" />}
          >
            Testar com minha conversa <ArrowRight size={18} />
          </Button>
        </div>
      </section>

      {/* Pilot + privacy */}
      <section className="mx-auto max-w-5xl px-5 pb-14" data-testid="landing-pilot">
        <div className="grid gap-4 sm:grid-cols-2">
          <article className="rounded-3xl border border-border bg-card p-6 sm:p-8">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-tint text-brand">
              <LockKeyhole size={21} />
            </div>
            <h3 className="mt-4 font-heading text-xl font-extrabold text-foreground">Piloto privado</h3>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              O Clarity está em piloto privado: para criar o acesso, você precisa de um Código do piloto, enviado por
              quem te convidou. Com o código em mãos, crie sua conta na tela de login.
            </p>
            <Button
              className="mt-5 bg-primary hover:bg-primary/90"
              render={<Link to="/login" data-testid="landing-pilot-cta-link" />}
            >
              Criar primeiro acesso
            </Button>
          </article>
          <article className="rounded-3xl border border-border bg-card p-6 sm:p-8">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-tint text-brand">
              <ShieldCheck size={21} />
            </div>
            <h3 className="mt-4 font-heading text-xl font-extrabold text-foreground">Sua conversa não fica guardada</h3>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              A análise não salva a conversa original, o print ou o áudio. No histórico ficam o diagnóstico, o
              ponto de atenção, a próxima ação e as mensagens sugeridas.
            </p>
            <Link
              to="/privacidade"
              className="mt-5 inline-block text-sm font-semibold text-brand underline"
              data-testid="landing-privacy-link"
            >
              Ler a Política de Privacidade
            </Link>
          </article>
        </div>
      </section>

      <footer className="border-t border-border bg-card">
        <div className="mx-auto flex max-w-5xl flex-col items-start justify-between gap-4 px-5 py-8 sm:flex-row sm:items-center">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#24c6e8] text-[#071525]">
              <Sparkles size={17} />
            </div>
            <p className="text-sm font-semibold text-muted-foreground">
              CLARITY — <span className="font-normal text-muted-foreground">Seu copiloto comercial</span>
            </p>
          </div>
          <div className="flex items-center gap-5 text-sm font-semibold text-brand">
            <Link to="/login" data-testid="landing-footer-login-link">Entrar</Link>
            <Link to="/privacidade" data-testid="landing-footer-privacy-link">Política de Privacidade</Link>
          </div>
        </div>
      </footer>
    </main>
  );
}
