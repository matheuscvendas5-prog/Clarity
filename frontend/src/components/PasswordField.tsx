import { useState } from "react";
import { Eye, EyeOff, LockKeyhole } from "lucide-react";

interface Props {
  label: string;
  value: string;
  onChange: (value: string) => void;
  autoComplete: "current-password" | "new-password";
  placeholder?: string;
  testId: string;
  error?: string;
}

// Password input with a show/hide eye. Phone keyboards must not capitalize or "correct" a password.
export default function PasswordField({ label, value, onChange, autoComplete, placeholder, testId, error }: Props) {
  const [visible, setVisible] = useState(false);
  return (
    <label className="block text-xs font-semibold text-muted-foreground" data-testid={`${testId}-label`}>
      <span className="flex items-center gap-1.5"><LockKeyhole size={13} /> {label}</span>
      <span className="relative mt-1.5 block">
        <input
          required
          minLength={8}
          maxLength={128}
          type={visible ? "text" : "password"}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          autoComplete={autoComplete}
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          placeholder={placeholder}
          aria-invalid={error ? true : undefined}
          className={`h-11 w-full rounded-xl border bg-muted/50 pl-3 pr-11 text-sm font-normal text-foreground outline-none focus:bg-card focus:ring-2 ${error ? "border-red-300 focus:border-red-400 focus:ring-red-100" : "border-border focus:border-border focus:ring-ring"}`}
          data-testid={`${testId}-input`}
        />
        <button type="button" onClick={() => setVisible((current) => !current)} className="absolute inset-y-0 right-0 flex w-11 items-center justify-center rounded-r-xl text-muted-foreground hover:text-foreground" aria-label={visible ? "Ocultar senha" : "Mostrar senha"} aria-pressed={visible} data-testid={`${testId}-toggle`}>
          {visible ? <EyeOff size={17} /> : <Eye size={17} />}
        </button>
      </span>
      {error && <span className="mt-1.5 block text-xs font-semibold text-red-600 dark:text-red-400" role="alert" data-testid={`${testId}-error`}>{error}</span>}
    </label>
  );
}
