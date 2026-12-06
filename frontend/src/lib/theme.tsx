import { Moon, Sun } from "lucide-react";
import { ThemeProvider as NextThemeProvider, useTheme as useNextTheme } from "next-themes";
import type { ReactNode } from "react";

// Theme lives in localStorage ("clarity-theme") and defaults to the system
// preference when the user never picked one. next-themes toggles the .dark
// class on <html>, which is what Tailwind's dark variant listens to
// (see index.css). An inline script in index.html applies the same choice
// before first paint, so the page never flashes the wrong theme.
export function ThemeProvider({ children }: { children: ReactNode }) {
  return (
    <NextThemeProvider attribute="class" defaultTheme="system" enableSystem storageKey="clarity-theme" disableTransitionOnChange>
      {children}
    </NextThemeProvider>
  );
}

// One discreet Sun/Moon button. It always flips between light and dark and
// saves that as the explicit choice (system is only the default).
export function ThemeToggle() {
  const { resolvedTheme, setTheme } = useNextTheme();
  const dark = resolvedTheme === "dark";
  return (
    <button
      type="button"
      onClick={() => setTheme(dark ? "light" : "dark")}
      className="rounded-lg p-2 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
      aria-label={dark ? "Mudar para o modo claro" : "Mudar para o modo escuro"}
      title={dark ? "Modo claro" : "Modo escuro"}
      data-testid="theme-toggle"
    >
      {dark ? <Sun size={17} /> : <Moon size={17} />}
    </button>
  );
}
