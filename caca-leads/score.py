"""Score de "lead quente" (0-100) e o texto do motivo."""
from __future__ import annotations

from datetime import date

from analise_site import AnaliseSite


def _num_br(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def pontos_atividade(nota: float | None, avaliacoes: int | None) -> int:
    """Até 30: nota (até 15) + volume de avaliações (até 15)."""
    pts = 0
    if nota is not None:
        pts += 15 if nota >= 4.5 else 10 if nota >= 4.0 else 5 if nota >= 3.5 else 0
    n = avaliacoes or 0
    pts += (15 if n >= 200 else 12 if n >= 100 else 9 if n >= 50
            else 6 if n >= 20 else 3 if n >= 5 else 0)
    return min(pts, 30)


def pontos_site_ruim(a: AnaliseSite, cfg: dict) -> tuple[int, list[str]]:
    """Até 30 pontos e a lista de problemas encontrados."""
    opc = cfg.get("analise_site", {})
    if a.quebrado:
        return 30, [f"site quebrado ({a.erro or a.status})"]
    pts, probs = 0, []
    if a.https is False:
        pts += 10; probs.append("sem HTTPS")
    if a.mobile is False:
        pts += 10; probs.append("não é mobile")
    if a.ano_copyright and a.ano_copyright <= date.today().year - opc.get("anos_copyright_velho", 4):
        pts += 8; probs.append(f"copyright {a.ano_copyright}")
    if a.tempo_s is not None and a.tempo_s > opc.get("lento_acima_de_s", 3.0):
        pts += 5; probs.append(f"lento ({_num_br(a.tempo_s)}s)")
    if a.pagespeed is not None and a.pagespeed < 50:
        pts += 7; probs.append(f"PageSpeed {a.pagespeed}")
    return min(pts, 30), probs


def calcular_score(a: AnaliseSite, nota: float | None, avaliacoes: int | None,
                   bonus_nicho: int, cfg: dict) -> tuple[int, str]:
    score, motivos = 0, []

    if not a.tem_site:
        score += 40
        motivos.append("sem site")
    elif not a.site_de_verdade:
        score += 40
        motivos.append(a.tipo_falso)
    else:
        pts, probs = pontos_site_ruim(a, cfg)
        score += pts
        motivos.append(" | ".join(probs) if probs else "tem site ok")

    score += pontos_atividade(nota, avaliacoes)
    motivos.append(f"{_num_br(nota)} com {avaliacoes or 0} avaliações" if nota is not None
                   else "sem avaliações")

    if bonus_nicho:
        score += bonus_nicho
        motivos.append("ticket alto")

    return max(0, min(score, 100)), " | ".join(motivos)
