"""Checagem das variáveis de ambiente.

Nunca derruba o servidor: só escreve no log o que está faltando, com uma dica de onde configurar.
Os valores nunca são impressos — só os nomes.
"""

import logging
import os

logger = logging.getLogger("clarity.config")

# nome -> para que serve (aparece no log quando faltar)
REQUIRED_VARS: dict[str, str] = {
    "MONGO_URL": "conexão com o MongoDB (login, histórico)",
    "GROQ_API_KEY": "análise de conversas com IA (sem ela, só a orientação de contingência)",
    "PILOT_INVITE_CODE": "código de convite exigido no cadastro (sem ele, ninguém consegue se cadastrar)",
}

DEFAULT_GROQ_MODEL = "qwen/qwen3.8-27b"


def groq_model() -> str:
    """Groq model used for analyses (env GROQ_MODEL, with a default)."""
    return os.environ.get("GROQ_MODEL", "").strip() or DEFAULT_GROQ_MODEL


def admin_emails() -> set[str]:
    """E-mails with admin access, from ADMIN_EMAIL (comma-separated). Never hardcoded."""
    raw = os.environ.get("ADMIN_EMAIL", "")
    return {item.strip().lower() for item in raw.split(",") if item.strip()}


def role_for_email(email: str) -> str:
    return "admin" if email.strip().lower() in admin_emails() else "user"


def support_whatsapp_url() -> str | None:
    """wa.me link built from SUPPORT_WHATSAPP (digits only, with country code). None when not set."""
    digits = "".join(ch for ch in os.environ.get("SUPPORT_WHATSAPP", "") if ch.isdigit())
    return f"https://wa.me/{digits}" if len(digits) >= 8 else None


HINT = "Configure em Vercel → Project → Settings → Environment Variables (ou no arquivo backend/.env em local). Veja .env.example."


def missing_vars() -> list[str]:
    return [name for name in REQUIRED_VARS if not os.environ.get(name, "").strip()]


def log_config_status() -> None:
    missing = missing_vars()
    for name in missing:
        logger.error("Variável %s não configurada — necessária para %s. %s", name, REQUIRED_VARS[name], HINT)
    if not os.environ.get("DB_NAME", "").strip():
        logger.warning("Variável DB_NAME não configurada — usando o nome padrão 'clarity'.")
    if not admin_emails():
        logger.warning("Variável ADMIN_EMAIL não configurada — ninguém terá acesso ao painel /admin.")
    if not missing:
        logger.info("Configuração OK: todas as variáveis obrigatórias estão definidas.")
