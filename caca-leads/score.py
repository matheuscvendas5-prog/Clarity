"""Score de "lead quente" (0 a 100) e coluna "motivo"."""
from __future__ import annotations

import unicodedata
from datetime import date

from analise_site import AnaliseSite


def num_br(x: float, casas: int = 1) -> str:
    """4.8 -> "4,8"; 1234 -> "1.234"."""
    if casas == 0:
        return f"{int(x):,}".replace(",", ".")
    return f"{x:.{casas}f}".replace(".", ",")


def _chave(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(t.lower().split())


def bonus_ticket(nicho: str, cfg: dict) -> int:
    tabela = {_chave(k): int(v) for k, v in (cfg.get("ticket_alto") or {}).items()}
    return tabela.get(_chave(nicho or ""), 0)


def pontos_site_ruim(a: AnaliseSite, cfg: dict) -> tuple[int, str]:
    """Máx. 30. Retorna (pontos, texto dos problemas)."""
    if a.quebrado:
        motivo = a.erro or f"erro {a.status}"
        return 30, f"site fora do ar ({motivo})"
    opc = cfg.get("analise_site", {})
    pts, probs = 0, []
    if a.https is False:
        pts += 10; probs.append("sem HTTPS")
    if a.mobile is False:
        pts += 8; probs.append("sem mobile")
    if a.ano_copyright and a.ano_copyright <= date.today().year - opc.get("anos_copyright_velho", 4):
        pts += 6; probs.append(f"© {a.ano_copyright}")
    if a.tempo_s is not None and a.tempo_s > opc.get("lento_acima_de_s", 3):
        pts += 6; probs.append(f"lento {num_br(a.tempo_s)}s")
    if a.pagespeed is not None and a.pagespeed < 50:
        pts += 6; probs.append(f"PageSpeed {a.pagespeed}")
    return min(pts, 30), (", ".join(probs) if probs else "site ok")


def pontos_atividade(nota: float | None, avaliacoes: int | None) -> int:
    """Máx. 30."""
    pts = 0
    if nota is not None:
        pts += 15 if nota >= 4.5 else 10 if nota >= 4.0 else 3
    n = avaliacoes or 0
    pts += 15 if n >= 100 else 10 if n >= 30 else 5 if n >= 10 else 0
    return min(pts, 30)


def calcular(a: AnaliseSite, nota: float | None, avaliacoes: int | None,
             nicho: str, cfg: dict) -> tuple[int, str]:
    score, motivos = 0, []

    if not a.tem_site:
        score += 40; motivos.append("sem site")
    elif not a.site_de_verdade:
        score += 40; motivos.append(a.tipo_falso)
    else:
        pts, texto = pontos_site_ruim(a, cfg)
        score += pts; motivos.append(texto)

    score += pontos_atividade(nota, avaliacoes)
    if nota is not None:
        motivos.append(f"{num_br(nota)} com {num_br(avaliacoes or 0, 0)} avaliações")
    else:
        motivos.append("sem avaliações")

    bonus = bonus_ticket(nicho, cfg)
    if bonus:
        score += bonus; motivos.append("ticket alto")

    return min(score, 100), " | ".join(motivos)
