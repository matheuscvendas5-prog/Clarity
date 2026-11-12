import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { LockKeyhole, Mail, MessageCircle, Sparkles, UserRound } from "lucide-react";
import { toast } from "sonner";
import { Link, useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import PasswordField from "@/components/PasswordField";
import { ApiError, apiGet, apiPost } from "@/lib/api";
import type { AuthResponse, PublicConfig } from "@/lib/auth";
import { beginSession } from "@/lib/session";

type AuthMode = "login" | "signup";

const inputClass = "mt-1.5 h-11 w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3 text-sm font-normal text-slate-700 outline-none focus:border-[#70b8be] focus:bg-white focus:ring-2 focus:ring-[#d8f0f1]";
const FORGOT_MESSAGE = "Olá! Esqueci minha senha do Clarity. Meu e-mail de cadastro é: ";

function errorText(error: unknown, mode: AuthMode): string {
  if (error instanceof ApiError) {
    const detail = error.body && typeof error.body === "object" && "detail" in error.body ? (error.body as { detail?: unknown }).detail : null;
    if (typeof detail === "string") return detail;
    if (error.status === 409) return "Este e-mail já está cadastrado. Entre na sua conta.";
    if (error.status === 422) return "Confira os dados: e-mail válido e senha com pelo menos 8 caracteres.";
  }
  return mode === "login" ? "E-mail ou senha inválidos." : "Não foi possível criar sua conta agora.";
}

export default function Login() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<AuthMode>("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [acceptedPrivacy, setAcceptedPrivacy] = useState(false);
  const isSignup = mode === "signup";

  const configQuery = useQuery({ queryKey: ["public-config"], queryFn: () => apiGet<PublicConfig>("/config"), retry: false, staleTime: Infinity });
  const supportUrl = configQuery.data?.support_whatsapp_url ?? null;

  // The backend normalizes too; doing it here keeps what the user sees equal to what is saved.
  const cleanEmail = email.trim().toLowerCase();
  const passwordsMismatch = isSignup && confirmPassword.length > 0 && confirmPassword !== password;
  const signupBlocked = isSignup && (password !== confirmPassword || !acceptedPrivacy);

  const authMutation = useMutation({
    mutationFn: () => apiPost<AuthResponse>(
      isSignup ? "/auth/signup" : "/auth/login",
      isSignup
        ? { name, email: cleanEmail, password, invite_code: inviteCode.trim(), accepted_privacy: acceptedPrivacy }
        : { email: cleanEmail, password },
    ),
    onSuccess: () => {
      beginSession();
      navigate("/", { replace: true });
    },
    onError: (error) => toast.error(errorText(error, mode)),
  });

  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    if (signupBlocked) return;
    authMutation.mutate();
  };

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
        <form className="mt-7 space-y-4" onSubmit={submit} data-testid="auth-form">
          {isSignup && <label className="block text-xs font-semibold text-slate-600" data-testid="auth-name-label">Nome<input value={name} onChange={(event) => setName(event.target.value)} autoComplete="name" placeholder="Seu nome" className={inputClass} data-testid="auth-name-input" /></label>}
          <label className="block text-xs font-semibold text-slate-600" data-testid="auth-email-label"><span className="flex items-center gap-1.5"><Mail size={13} /> E-mail</span><input required type="email" inputMode="email" value={email} onChange={(event) => setEmail(event.target.value)} onBlur={() => setEmail(cleanEmail)} autoComplete="email" autoCapitalize="none" autoCorrect="off" spellCheck={false} placeholder="voce@empresa.com" className={inputClass} data-testid="auth-email-input" /></label>
          <PasswordField label="Senha" value={password} onChange={setPassword} autoComplete={isSignup ? "new-password" : "current-password"} placeholder="Mínimo de 8 caracteres" testId="auth-password" />
          {isSignup && <PasswordField label="Confirmar senha" value={confirmPassword} onChange={setConfirmPassword} autoComplete="new-password" placeholder="Digite a senha de novo" testId="auth-confirm-password" error={passwordsMismatch ? "As senhas não são iguais." : undefined} />}
          {isSignup && <label className="block text-xs font-semibold text-slate-600" data-testid="auth-invite-label">Código de convite<input required value={inviteCode} onChange={(event) => setInviteCode(event.target.value)} autoComplete="off" autoCapitalize="none" autoCorrect="off" spellCheck={false} placeholder="Código do piloto" className={`${inputClass} tracking-wide`} data-testid="auth-invite-input" /></label>}
          {isSignup && (
            <label className="flex items-start gap-3 text-sm leading-5 text-slate-600" data-testid="auth-privacy-label">
              <input type="checkbox" required checked={acceptedPrivacy} onChange={(event) => setAcceptedPrivacy(event.target.checked)} className="mt-0.5 h-4 w-4 shrink-0 rounded border-slate-300 accent-[#0f6976]" data-testid="auth-privacy-checkbox" />
              <span>Li e aceito a <Link to="/privacidade" target="_blank" rel="noreferrer" className="font-semibold text-[#0f6976] underline" data-testid="auth-privacy-link">Política de Privacidade</Link>.</span>
            </label>
          )}
          <Button type="submit" disabled={authMutation.isPending || signupBlocked} className="w-full gap-2 bg-[#071525] py-5 hover:bg-[#102d48]" data-testid="auth-submit-button">{authMutation.isPending ? (isSignup ? "Criando acesso..." : "Entrando...") : isSignup ? <><UserRound size={16} /> Criar conta</> : <><LockKeyhole size={16} /> Entrar</>}</Button>
        </form>
        {!isSignup && supportUrl && (
          <a href={`${supportUrl}?text=${encodeURIComponent(FORGOT_MESSAGE + cleanEmail)}`} target="_blank" rel="noreferrer" className="mt-5 flex items-center justify-center gap-1.5 text-sm font-semibold text-slate-500 transition-colors hover:text-[#0a3a40]" data-testid="auth-forgot-password-link"><MessageCircle size={14} /> Esqueci minha senha</a>
        )}
        <button type="button" onClick={() => setMode(isSignup ? "login" : "signup")} className="mt-5 w-full text-center text-sm font-semibold text-[#0f6976] transition-colors hover:text-[#0a3a40]" data-testid="auth-mode-toggle">{isSignup ? "Já tenho uma conta" : "Criar primeiro acesso"}</button>
        <p className="mt-6 text-center text-xs text-slate-400"><Link to="/privacidade" className="underline hover:text-slate-600" data-testid="auth-privacy-footer-link">Política de Privacidade</Link></p>
      </section>
    </main>
  );
}
