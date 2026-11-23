"""Leitura, mesclagem e gravação do leads.xlsx."""
from __future__ import annotations

import re
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

STATUS_OPCOES = ["novo", "abordado", "respondeu", "reunião", "fechou", "perdido"]

COLUNAS = [
    "score", "motivo", "nome", "nicho", "telefone", "whatsapp", "endereço",
    "nota", "avaliações", "site", "maps", "status", "data", "observações",
    "place_id",  # coluna oculta: identifica o lead entre execuções
]

# Colunas que o usuário edita e que nunca são sobrescritas.
PRESERVADAS = ("status", "observações", "data")

LARGURAS = {"score": 7, "motivo": 48, "nome": 34, "nicho": 18, "telefone": 16,
            "whatsapp": 28, "endereço": 48, "nota": 6, "avaliações": 11, "site": 34,
            "maps": 16, "status": 12, "data": 11, "observações": 40, "place_id": 30}


def link_whatsapp(telefone: str | None) -> str:
    """wa.me só para celular brasileiro (DDD + 9 + 8 dígitos)."""
    if not telefone:
        return ""
    d = re.sub(r"\D", "", telefone)
    if d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    d = d.lstrip("0")
    if len(d) == 11 and d[2] == "9":
        return f"https://wa.me/55{d}"
    return ""


def ler_existentes(caminho: Path) -> dict[str, dict]:
    """place_id -> linha da planilha anterior."""
    if not caminho.exists():
        return {}
    ws = load_workbook(caminho).active
    cab = [c.value for c in ws[1]]
    if "place_id" not in cab:
        return {}
    linhas = {}
    for row in ws.iter_rows(min_row=2):
        d = {}
        for nome, cel in zip(cab, row):
            # Links gravados com texto amigável ("abrir no Maps"): recupera a URL.
            d[nome] = cel.hyperlink.target if cel.hyperlink else cel.value
        if d.get("place_id"):
            linhas[d["place_id"]] = d
    return linhas


def mesclar(novos: list[dict], existentes: dict[str, dict]) -> list[dict]:
    """Dados novos atualizam os antigos, mas status/observações/data ficam.
    Leads que não vieram nesta busca continuam na planilha."""
    final = {}
    for lead in novos:
        antigo = existentes.get(lead["place_id"])
        if antigo:
            for c in PRESERVADAS:
                if antigo.get(c):
                    lead[c] = antigo[c]
        final[lead["place_id"]] = lead
    for pid, antigo in existentes.items():
        final.setdefault(pid, {c: antigo.get(c) for c in COLUNAS})
    return sorted(final.values(), key=lambda l: -(l.get("score") or 0))


def salvar(leads: list[dict], caminho: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Leads"
    ws.append(COLUNAS)
    for lead in leads:
        ws.append([lead.get(c) for c in COLUNAS])

    for cel in ws[1]:
        cel.font = Font(bold=True, color="FFFFFF")
        cel.fill = PatternFill("solid", fgColor="1F2937")
        cel.alignment = Alignment(vertical="center")

    idx = {c: i + 1 for i, c in enumerate(COLUNAS)}
    letra = {c: ws.cell(1, i).column_letter for c, i in idx.items()}
    for c, w in LARGURAS.items():
        ws.column_dimensions[letra[c]].width = w

    n = ws.max_row
    link = Font(color="0563C1", underline="single")
    for r in range(2, n + 1):
        for c, texto in (("whatsapp", None), ("site", None), ("maps", "abrir no Maps")):
            cel = ws.cell(r, idx[c])
            if cel.value and str(cel.value).startswith("http"):
                cel.hyperlink = str(cel.value)
                if texto:
                    cel.value = texto
                cel.font = link
        ws.cell(r, idx["data"]).number_format = "DD/MM/YYYY"
        ws.cell(r, idx["nota"]).number_format = "0.0"

    dv = DataValidation(type="list", formula1='"' + ",".join(STATUS_OPCOES) + '"',
                        allow_blank=True)
    dv.add(f"{letra['status']}2:{letra['status']}{max(n, 2) + 500}")
    ws.add_data_validation(dv)

    ws.conditional_formatting.add(
        f"{letra['score']}2:{letra['score']}{max(n, 2)}",
        ColorScaleRule(start_type="num", start_value=0, start_color="F3F4F6",
                       mid_type="num", mid_value=50, mid_color="FDE68A",
                       end_type="num", end_value=100, end_color="F87171"))

    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions
    ws.column_dimensions[letra["place_id"]].hidden = True
    wb.save(caminho)
