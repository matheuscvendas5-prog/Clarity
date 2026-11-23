"""leads.xlsx: leitura, merge, backup e gravação (abas Leads e Resumo)."""
from __future__ import annotations

import re
import shutil
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

STATUS = ["novo", "abordado", "respondeu", "reunião", "fechou", "perdido"]
COLUNAS = ["score", "motivo", "nome", "nicho", "telefone", "whatsapp", "endereço", "nota",
           "avaliações", "site", "link maps", "status", "data", "observações", "place_id"]
PRESERVADAS = ("status", "observações", "data")  # nunca sobrescritas no merge
LARGURAS = {"score": 7, "motivo": 50, "nome": 32, "nicho": 20, "telefone": 16,
            "whatsapp": 28, "endereço": 45, "nota": 6, "avaliações": 11, "site": 32,
            "link maps": 15, "status": 12, "data": 11, "observações": 40, "place_id": 30}

CABECALHO = Font(bold=True, color="FFFFFF")
FUNDO_CAB = PatternFill("solid", fgColor="1F2937")
LINK = Font(color="0563C1", underline="single")


class PlanilhaAberta(Exception):
    pass


# ---------------------------------------------------------------------------
# Telefone / WhatsApp
# ---------------------------------------------------------------------------
def normalizar_telefone(telefone: str | None, ddd_padrao: str = "12") -> str:
    """Retorna 55+DDD+número ("5512991296716") ou "" se não der para entender."""
    d = re.sub(r"\D", "", telefone or "")
    if not d:
        return ""
    if d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    d = d.lstrip("0")
    if len(d) in (8, 9):
        d = ddd_padrao + d
    return "55" + d if len(d) in (10, 11) else ""


def whatsapp(telefone: str | None, ddd_padrao: str = "12") -> str:
    """Link wa.me para celular (9 dígitos começando com 9), "fixo" para fixo."""
    n = normalizar_telefone(telefone, ddd_padrao)
    if not n:
        return ""
    numero = n[4:]  # tira 55 + DDD
    if len(numero) == 9 and numero.startswith("9"):
        return f"https://wa.me/{n}"
    return "fixo"


# ---------------------------------------------------------------------------
# Leitura / merge
# ---------------------------------------------------------------------------
def verificar_gravavel(caminho: Path) -> None:
    """Falha cedo se o Excel estiver com a planilha aberta."""
    if (caminho.parent / f"~${caminho.name}").exists():
        raise PlanilhaAberta(caminho)
    if caminho.exists():
        try:
            with open(caminho, "r+b"):
                pass
        except PermissionError:
            raise PlanilhaAberta(caminho)


def ler_existentes(caminho: Path) -> dict[str, dict]:
    """place_id -> linha da planilha anterior."""
    if not caminho.exists():
        return {}
    wb = load_workbook(caminho)
    ws = wb["Leads"] if "Leads" in wb.sheetnames else wb.active
    cab = [c.value for c in ws[1]]
    if "place_id" not in cab:
        return {}
    linhas = {}
    for row in ws.iter_rows(min_row=2):
        d = {}
        for nome, cel in zip(cab, row):
            # links com texto amigável ("abrir no Maps"): recupera a URL
            d[nome] = cel.hyperlink.target if cel.hyperlink and cel.hyperlink.target else cel.value
        if isinstance(d.get("data"), datetime):
            d["data"] = d["data"].date()
        if d.get("place_id"):
            linhas[str(d["place_id"])] = d
    return linhas


def mesclar(novos: list[dict], existentes: dict[str, dict]) -> list[dict]:
    """Atualiza dados/score, preserva status/observações/data e mantém
    os leads antigos que não vieram nesta execução."""
    final = {}
    for lead in novos:
        antigo = existentes.get(lead["place_id"])
        if antigo:
            for c in PRESERVADAS:
                if antigo.get(c) not in (None, ""):
                    lead[c] = antigo[c]
        final[lead["place_id"]] = lead
    for pid, antigo in existentes.items():
        final.setdefault(pid, {c: antigo.get(c) for c in COLUNAS})
    return sorted(final.values(), key=lambda l: (-(l.get("score") or 0), str(l.get("nome") or "")))


def fazer_backup(caminho: Path) -> Path | None:
    if not caminho.exists():
        return None
    destino = caminho.with_name(f"{caminho.stem}_backup_{datetime.now():%Y%m%d_%H%M}{caminho.suffix}")
    shutil.copy2(caminho, destino)
    return destino


# ---------------------------------------------------------------------------
# Gravação
# ---------------------------------------------------------------------------
def _cabecalho(ws, colunas: list[str]) -> None:
    ws.append(colunas)
    for cel in ws[ws.max_row]:
        cel.font, cel.fill = CABECALHO, FUNDO_CAB
        cel.alignment = Alignment(vertical="center")


def _aba_leads(wb: Workbook, leads: list[dict]) -> None:
    ws = wb.active
    ws.title = "Leads"
    _cabecalho(ws, COLUNAS)
    for lead in leads:
        ws.append([lead.get(c) for c in COLUNAS])

    idx = {c: i + 1 for i, c in enumerate(COLUNAS)}
    letra = {c: ws.cell(1, i).column_letter for c, i in idx.items()}
    for c, w in LARGURAS.items():
        ws.column_dimensions[letra[c]].width = w

    n = ws.max_row
    for r in range(2, n + 1):
        for c, texto in (("site", None), ("whatsapp", None), ("link maps", "abrir no Maps")):
            cel = ws.cell(r, idx[c])
            if cel.value and str(cel.value).startswith("http"):
                cel.hyperlink = str(cel.value)
                if texto:
                    cel.value = texto
                cel.font = LINK
        ws.cell(r, idx["data"]).number_format = "DD/MM/YYYY"
        ws.cell(r, idx["nota"]).number_format = "0.0"
        ws.cell(r, idx["motivo"]).alignment = Alignment(wrap_text=False)

    dv = DataValidation(type="list", formula1='"' + ",".join(STATUS) + '"', allow_blank=True,
                        showErrorMessage=True, errorTitle="Status inválido",
                        error="Escolha um status da lista.")
    dv.add(f"{letra['status']}2:{letra['status']}{n + 1000}")
    ws.add_data_validation(dv)

    ws.conditional_formatting.add(
        f"{letra['score']}2:{letra['score']}{max(n, 2)}",
        ColorScaleRule(start_type="num", start_value=0, start_color="F8696B",
                       mid_type="num", mid_value=50, mid_color="FFEB84",
                       end_type="num", end_value=100, end_color="63BE7B"))

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.column_dimensions[letra["place_id"]].hidden = True


def _aba_resumo(wb: Workbook, leads: list[dict], eh_sem_site) -> None:
    ws = wb.create_sheet("Resumo")
    negrito = Font(bold=True)
    ws.append(["Resumo gerado em", datetime.now().strftime("%d/%m/%Y %H:%M")])
    ws.append(["Total de leads", len(leads)])
    ws.append(["Sem site (ou só rede social)", sum(1 for l in leads if eh_sem_site(l))])
    for r in range(1, 4):
        ws.cell(r, 1).font = negrito
    ws.append([])

    _cabecalho(ws, ["Nicho", "Leads", "Sem site"])
    por_nicho = Counter(l.get("nicho") or "?" for l in leads)
    sem_por_nicho = Counter(l.get("nicho") or "?" for l in leads if eh_sem_site(l))
    for nicho, qtd in por_nicho.most_common():
        ws.append([nicho, qtd, sem_por_nicho.get(nicho, 0)])
    ws.append([])

    _cabecalho(ws, ["Top 10", "Score", "Nicho", "Motivo", "WhatsApp"])
    for l in leads[:10]:
        ws.append([l.get("nome"), l.get("score"), l.get("nicho"), l.get("motivo"), l.get("whatsapp")])
        cel = ws.cell(ws.max_row, 5)
        if cel.value and str(cel.value).startswith("http"):
            cel.hyperlink, cel.font = str(cel.value), LINK

    for col, w in zip("ABCDE", (34, 10, 20, 55, 28)):
        ws.column_dimensions[col].width = w


def salvar(leads: list[dict], caminho: Path, eh_sem_site) -> None:
    wb = Workbook()
    _aba_leads(wb, leads)
    _aba_resumo(wb, leads, eh_sem_site)
    try:
        wb.save(caminho)
    except PermissionError:
        raise PlanilhaAberta(caminho)
