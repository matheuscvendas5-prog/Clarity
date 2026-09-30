import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { LockKeyhole, Mail, Sparkles, UserRound } from "lucide-react";
import { toast } from "sonner";
import { useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { apiPost } from "@/lib/api";
import type { AuthResponse } from "@/lib/auth";
import { beginSession } from "@/lib/session";

type AuthMode = "login" | "signup";

export default function Login() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<AuthMode>("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [inviteCode, setInviteCode] = useState("");

  const authMutation = useMutation({
    mutationFn: () => apiPost<AuthResponse>(
      mode === "login" ? "/auth/login" : "/auth/signup",
      mode === "login" ? { email, password } : { name, email, password, invite_code: inviteCode },
    ),
    onSuccess: () => {
      beginSession();
      navigate("/", { replace: true });
    },
    onError: (error) => {
      const message = error instanceof Error && error.message.includes("403")
        ? "Código de convite inválido."
        : error instanceof Error && error.message.includes("409")
        ? "Este e-mail já está cadastrado. Entre na sua conta."
        : mode === "login" ? "E-mail ou senha inválidos." : "Não foi possível criar sua conta agora.";
      toast.error(message);
    },
  });

  const isSignup = mode === "signup";
  return (
    <main className="flex min-h-screen items-center justify-center bg-[#f8fafc] px-5 py-10" data-testid="auth-page">
      <section className="w-full max-w-md rounded-3xl border border-slate-200 bg-white p-7 shadow-[0_18px_55px_rgba(10,58,64,0.10)] sm:p-9" data-testid="auth-card">
        <div className="mb-8 flex items-center gap-3" data-testid="auth-brand">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#24c6e8] text-[#071525]"><Sparkles size={21} /></div>
          <div><p className="font-heading text-xl font-extrabold tracking-[0.12em] text-[#071525]" data-testid="auth-brand-name">CLARITY</p><p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#176b86]" data-testid="auth-brand-subtitle">Seu copiloto comercial</p></div>
        </div>
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#0f6976]" data-testid="auth-eyebrow">Piloto privado</p>
        <h1 className="mt-2 font-heading text-3xl font-extrabold tracking-tight text-[#0f292f]" data-testid="auth-heading">{isSignup ? "Crie seu acesso" : "Entre no seu painel"}</h1>
        <p className="mt-2 text-sm leading-6 text-slate-500" data-testid="auth-description">{isSignup ? "Seus registros ficam isolados e visíveis somente para você." : "Acompanhe suas conversas e próximos passos com segurança."}</p>
        <form className="mt-7 space-y-4" onSubmit={(event) => { event.preventDefault(); authMutation.mutate(); }} data-testid="auth-form">
          {isSignup && <label className="block text-xs font-semibold text-slate-600" data-testid="auth-name-label">Nome<input value={name} onChange={(event) => setName(event.target.value)} autoComplete="name" placeholder="Seu nome" className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal text-slate-700 outline-none focus:border-[#70b8be] focus:bg-white focus:ring-2 focus:ring-[#d8f0f1]" data-testid="auth-name-input" /></label>}
          <label className="block text-xs font-semibold text-slate-600" data-testid="auth-email-label"><span className="flex items-center gap-1.5"><Mail size={13} /> E-mail</span><input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" placeholder="voce@empresa.com" className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal text-slate-700 outline-none focus:border-[#70b8be] focus:bg-white focus:ring-2 focus:ring-[#d8f0f1]" data-testid="auth-email-input" /></label>
          <label className="block text-xs font-semibold text-slate-600" data-testid="auth-password-label"><span className="flex items-center gap-1.5"><LockKeyhole size={13} /> Senha</span><input required minLength={8} type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={isSignup ? "new-password" : "current-password"} placeholder="Mínimo de 8 caracteres" className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal text-slate-700 outline-none focus:border-[#70b8be] focus:bg-white focus:ring-2 focus:ring-[#d8f0f1]" data-testid="auth-password-input" /></label>
          {isSignup && <label className="block text-xs font-semibold text-slate-600" data-testid="auth-invite-label">Código de convite<input required value={inviteCode} onChange={(event) => setInviteCode(event.target.value)} autoComplete="off" placeholder="Código do piloto" className="mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal tracking-wide text-slate-700 outline-none focus:border-[#4bbbd3] focus:bg-white focus:ring-2 focus:ring-[#dff7fb]" data-testid="auth-invite-input" /></label>}
          <Button type="submit" disabled={authMutation.isPending} className="w-full gap-2 bg-[#071525] py-5 hover:bg-[#102d48]" data-testid="auth-submit-button">{authMutation.isPending ? (isSignup ? "Criando acesso..." : "Entrando...") : isSignup ? <><UserRound size={16} /> Criar conta</> : <><LockKeyhole size={16} /> Entrar</>}</Button>
        </form>
        <button type="button" onClick={() => setMode(isSignup ? "login" : "signup")} className="mt-6 w-full text-center text-sm font-semibold text-[#0f6976] transition-colors hover:text-[#0a3a40]" data-testid="auth-mode-toggle">{isSignup ? "Já tenho uma conta" : "Criar primeiro acesso"}</button>
      </section>
    </main>
  );
}