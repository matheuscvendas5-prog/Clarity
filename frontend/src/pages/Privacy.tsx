import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { Link } from "react-router-dom";

import { apiGet } from "@/lib/api";
import { ThemeToggle } from "@/lib/theme";
import type { PublicConfig } from "@/lib/auth";

const DELETE_MESSAGE = "Olá! Quero pedir a exclusão da minha conta do Clarity. Meu e-mail de cadastro é: ";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="mt-9"><h2 className="font-heading text-xl font-extrabold text-foreground">{title}</h2><div className="mt-3 space-y-3 text-[15px] leading-7 text-muted-foreground">{children}</div></section>;
}

function Bullets({ items }: { items: React.ReactNode[] }) {
  return <ul className="list-disc space-y-1.5 pl-5">{items.map((item, index) => <li key={index}>{item}</li>)}</ul>;
}

// Public page (no login). Keep it true to what the backend really does — see memory/spec.md.
export default function Privacy() {
  const configQuery = useQuery({ queryKey: ["public-config"], queryFn: () => apiGet<PublicConfig>("/config"), retry: false, staleTime: Infinity });
  const supportUrl = configQuery.data?.support_whatsapp_url ?? null;

  return (
    <main className="min-h-screen bg-background px-5 py-10" data-testid="privacy-page">
      <article className="mx-auto max-w-2xl rounded-3xl border border-border bg-card p-7 sm:p-10">
        <div className="flex items-center justify-between"><Link to="/" className="inline-flex items-center gap-1.5 text-sm font-bold text-brand" data-testid="privacy-back-link"><ArrowLeft size={15} /> Voltar</Link><ThemeToggle /></div>
        <p className="mt-6 text-xs font-bold uppercase tracking-[0.2em] text-brand">Clarity</p>
        <h1 className="mt-2 font-heading text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl">Política de Privacidade</h1>
        <p className="mt-3 text-sm text-muted-foreground">Em linguagem simples. Última atualização: dezembro de 2026.</p>

        <Section title="Resumo em três frases">
          <p>O Clarity lê a conversa que você envia, devolve uma análise e <strong>não guarda a conversa</strong>. Guardamos só o resultado essencial, para você rever depois. Não vendemos seus dados e não usamos anúncios.</p>
        </Section>

        <Section title="O que salvamos">
          <Bullets items={[
            <><strong>Sua conta:</strong> nome, e-mail e senha. A senha é guardada embaralhada (bcrypt): nem nós conseguimos lê-la.</>,
            <><strong>O essencial de cada análise:</strong> o tipo (WhatsApp, áudio, ligação, revisão ou reativação), um diagnóstico curto, o ponto de atenção, a próxima ação, as mensagens sugeridas, a data e o nome do contato, se você preencher esse campo. As mensagens ficam guardadas para você copiar depois, mesmo dias depois da análise.</>,
            <><strong>Registro de uso:</strong> que função foi usada, quando, o tamanho do envio e se a IA respondeu ou falhou. Esse registro não tem conteúdo e é apagado sozinho depois de 90 dias.</>,
            <><strong>Suas avaliações:</strong> o 👍 ou 👎, o tipo de análise e o comentário, se você escrever um.</>,
            <><strong>Acesso:</strong> a data do seu último acesso e a data em que você aceitou esta política.</>,
          ]} />
        </Section>

        <Section title="O que NÃO salvamos">
          <Bullets items={[
            "O texto da conversa que você cola.",
            "Prints e imagens.",
            "Áudios e a transcrição dos áudios.",
          ]} />
          <p>O texto da conversa, os prints e os áudios são usados só no momento da análise e descartados em seguida. As mensagens sugeridas são a exceção: elas ficam guardadas no histórico, para você copiar quando for enviar.</p>
        </Section>

        <Section title="Como a inteligência artificial é usada">
          <p>Para gerar a análise, enviamos o conteúdo (texto, print ou áudio) para a <strong>Groq</strong>, a empresa que opera os modelos de IA que usamos. Os servidores dela ficam fora do Brasil, e ela tem a própria política de privacidade.</p>
          <p>Por isso, <strong>evite enviar dados sensíveis de outras pessoas</strong>, como CPF, número de cartão, senhas ou informações de saúde. Se a conversa tiver esses dados, apague ou cubra antes de enviar.</p>
          <p>A análise é uma sugestão. A IA pode errar: a decisão sobre o que dizer ao seu cliente é sempre sua.</p>
        </Section>

        <Section title="O que o administrador do Clarity vê">
          <Bullets items={[
            "Números de uso: quantas análises você fez, em que horários, quais funções usa e seu último acesso.",
            "Suas avaliações (👍/👎) e os comentários que você escrever nelas.",
            <>O diagnóstico e a próxima ação das suas análises, <strong>somente se você ligar</strong> essa permissão em Configurações. Ela vem desligada, e você pode desligar de novo quando quiser.</>,
          ]} />
          <p>O administrador nunca vê a conversa, o print, o áudio, as mensagens sugeridas nem o nome do contato. Ele também não vê sua senha: se você esquecer, ele só consegue gerar uma senha temporária, que você troca no primeiro acesso.</p>
        </Section>

        <Section title="Onde os dados ficam">
          <p>O aplicativo é hospedado na Vercel e o banco de dados fica no MongoDB Atlas. Usamos um único cookie, necessário para manter você logado. Não usamos cookies de anúncio nem de rastreamento.</p>
          <p>Se você instalar o Clarity no celular e compartilhar algo do WhatsApp para ele, o conteúdo fica guardado só no seu aparelho até a tela de análise abrir, e é apagado em seguida.</p>
        </Section>

        <Section title="Como pedir a exclusão da sua conta">
          <p>Você pode pedir a exclusão da conta e de tudo que está ligado a ela (análises salvas, avaliações e registros de uso) a qualquer momento. Também pode pedir uma cópia dos seus dados ou a correção do seu nome e e-mail.</p>
          {supportUrl
            ? <p><a href={`${supportUrl}?text=${encodeURIComponent(DELETE_MESSAGE)}`} target="_blank" rel="noreferrer" className="font-bold text-brand underline" data-testid="privacy-delete-link">Pedir exclusão pelo WhatsApp do suporte</a></p>
            : <p data-testid="privacy-delete-fallback">Fale com a pessoa que te enviou o convite do Clarity e peça a exclusão.</p>}
        </Section>

        <Section title="Mudanças nesta política">
          <p>Se algo importante mudar no que salvamos ou em como usamos a IA, esta página será atualizada e a data no topo muda.</p>
        </Section>
      </article>
    </main>
  );
}
