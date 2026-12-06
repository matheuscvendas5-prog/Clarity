import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { KeyRound } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/lib/theme";
import PasswordField from "@/components/PasswordField";
import { ApiError, apiPost } from "@/lib/api";
import type { AuthResponse, AuthUser } from "@/lib/auth";
import { endSession } from "@/lib/session";

// Shown instead of the app while the account holds a temporary password. The backend also
// blocks every data route until this is done, so skipping this screen gets nowhere.
export default function ChangePassword({ user }: { user: AuthUser }) {
  const queryClient = useQueryClient();
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const mismatch = confirmPassword.length > 0 && confirmPassword !== password;

  const mutation = useMutation({
    mutationFn: () => apiPost<AuthResponse>("/auth/change-password", { new_password: password }),
    onSuccess: (result) => {
      // Update the session in place (the screen watching it re-renders into the app), then drop
      // whatever failed to load while the temporary password was blocking the data routes.
      queryClient.setQueryData(["auth", "session"], { authenticated: true, user: result.user });
      void queryClient.invalidateQueries({ predicate: (query) => query.queryKey[0] !== "auth" });
      toast.success("Senha nova criada");
    },
    onError: (error) => {
      const detail = error instanceof ApiError && error.body && typeof error.body === "object" && "detail" in error.body ? (error.body as { detail?: unknown }).detail : null;
      toast.error(typeof detail === "string" ? detail : "Não foi possível salvar a senha. Use pelo menos 8 caracteres.");
    },
  });

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-5 py-10" data-testid="change-password-page">
      <section className="w-full max-w-md rounded-3xl border border-border bg-card p-7 shadow-[0_18px_55px_rgba(10,58,64,0.10)] sm:p-9">
        <div className="flex items-start justify-between"><div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#24c6e8] text-[#071525]"><KeyRound size={21} /></div><ThemeToggle /></div>
        <h1 className="mt-5 font-heading text-3xl font-extrabold tracking-tight text-foreground">Crie sua nova senha</h1>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">Você entrou com uma senha temporária. Para continuar, escolha uma senha que só você conheça.</p>
        <p className="mt-1 text-xs text-muted-foreground">{user.email}</p>
        <form className="mt-7 space-y-4" onSubmit={(event) => { event.preventDefault(); if (password === confirmPassword) mutation.mutate(); }} data-testid="change-password-form">
          <PasswordField label="Nova senha" value={password} onChange={setPassword} autoComplete="new-password" placeholder="Mínimo de 8 caracteres" testId="new-password" />
          <PasswordField label="Confirmar nova senha" value={confirmPassword} onChange={setConfirmPassword} autoComplete="new-password" placeholder="Digite a senha de novo" testId="confirm-new-password" error={mismatch ? "As senhas não são iguais." : undefined} />
          <Button type="submit" disabled={mutation.isPending || password.length < 8 || password !== confirmPassword} className="w-full bg-primary py-5 hover:bg-primary/90" data-testid="change-password-submit">{mutation.isPending ? "Salvando..." : "Salvar nova senha"}</Button>
        </form>
        <button type="button" onClick={() => void endSession()} className="mt-5 w-full text-center text-sm font-semibold text-muted-foreground hover:text-foreground" data-testid="change-password-logout">Sair</button>
      </section>
    </main>
  );
}
