#!/usr/bin/env python3
"""caca-leads: encontra comércios locais com potencial para comprar site e
gera uma planilha ranqueada por "lead quente".

    python main.py                       # tudo, com os padrões do config.yaml
    python main.py --pagespeed           # + nota mobile do PageSpeed
    python main.py --nichos Barbearia "Pet shop"
    python main.py --sem-analise         # não visita os sites (mais rápido)
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

import yaml
from dotenv import load_dotenv

import planilha
from analise_site import AnaliseSite, analisar_site, so_classificar
from busca import (Limitador, LimiteAtingido, buscar_nicho, filtrar_e_deduplicar,
                   resolver_centro)
from score import calcular_score

PASTA = Path(__file__).resolve().parent


def montar_lead(item: dict, analise: AnaliseSite, cfg: dict) -> dict:
    lugar, nicho = item["lugar"], item["nicho"]
    nota, avaliacoes = lugar.get("rating"), lugar.get("userRatingCount")
    score, motivo = calcular_score(analise, nota, avaliacoes, int(nicho.get("bonus", 0)), cfg)
    telefone = lugar.get("nationalPhoneNumber") or ""
    return {
        "score": score,
        "motivo": motivo,
        "nome": (lugar.get("displayName") or {}).get("text", ""),
        "nicho": nicho["nome"],
        "telefone": telefone,
        "whatsapp": planilha.link_whatsapp(telefone),
        "endereço": lugar.get("formattedAddress", ""),
        "nota": nota,
        "avaliações": avaliacoes,
        "site": lugar.get("websiteUri") or "",
        "maps": lugar.get("googleMapsUri") or "",
        "status": "novo",
        "data": date.today(),
        "observações": "",
        "place_id": lugar["id"],
    }


def argumentos(argv):
    ap = argparse.ArgumentParser(prog="caca-leads",
                                 description="Caça comércios locais sem site (ou com site ruim).")
    ap.add_argument("--config", default=str(PASTA / "config.yaml"), help="arquivo de configuração")
    ap.add_argument("--saida", help="planilha .xlsx (padrão: a do config.yaml)")
    ap.add_argument("--pagespeed", action="store_true",
                    help="inclui a nota mobile do Google PageSpeed (mais lento)")
    ap.add_argument("--sem-analise", action="store_true",
                    help="não acessa os sites (só detecta Instagram, Linktree etc.)")
    ap.add_argument("--nichos", nargs="+", metavar="NICHO", help="rodar só estes nichos")
    ap.add_argument("--raio", type=float, help="raio em km (sobrepõe o config.yaml)")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = argumentos(argv)

    load_dotenv(PASTA / ".env")
    chave = os.getenv("GOOGLE_PLACES_API_KEY", "").strip()
    if not chave:
        sys.exit("Defina GOOGLE_PLACES_API_KEY no arquivo .env (copie de .env.example).")

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    nichos = cfg["nichos"]
    if args.nichos:
        pedidos = {n.lower() for n in args.nichos}
        nichos = [n for n in nichos if n["nome"].lower() in pedidos]
        if not nichos:
            nomes = ", ".join(n["nome"] for n in cfg["nichos"])
            sys.exit(f"Nenhum nicho encontrado. Disponíveis: {nomes}")

    lim = cfg.get("limites", {})
    limitador = Limitador(lim.get("requisicoes_por_segundo", 2), lim.get("max_requisicoes", 100))
    raio = float(args.raio or cfg.get("raio_km", 5))
    saida = Path(args.saida or cfg.get("saida", "leads.xlsx"))
    if not saida.is_absolute():
        saida = PASTA / saida

    # 1) Busca
    achados: list[tuple[dict, dict]] = []
    centro = None
    try:
        centro = resolver_centro(cfg, chave, limitador)
        print(f"Centro {centro[0]:.5f}, {centro[1]:.5f} | raio {raio:g} km")
        for nicho in nichos:
            res = buscar_nicho(nicho, centro, raio, lim.get("paginas_por_nicho", 3),
                               chave, limitador)
            print(f"  {nicho['nome']}: {len(res)} resultados")
            achados.extend((nicho, l) for l in res)
    except LimiteAtingido as e:
        print(f"  ! {e}; seguindo com o que foi encontrado", file=sys.stderr)
    if not achados:
        print("Nenhum comércio encontrado.", file=sys.stderr)
        return 1

    unicos = filtrar_e_deduplicar(achados, centro, raio)
    print(f"{len(unicos)} comércios únicos dentro do raio.")

    # 2) Análise dos sites + 3) score
    leads, pagespeed = [], args.pagespeed
    for i, item in enumerate(unicos.values(), 1):
        url = item["lugar"].get("websiteUri")
        if args.sem_analise:
            a = so_classificar(url, cfg)
        else:
            try:
                a = analisar_site(url, cfg, limitador, chave, pagespeed)
            except LimiteAtingido as e:
                print(f"  ! {e}; PageSpeed desligado para o restante", file=sys.stderr)
                pagespeed = False
                a = analisar_site(url, cfg)
        lead = montar_lead(item, a, cfg)
        leads.append(lead)
        if a.site_de_verdade and not args.sem_analise:
            print(f"  [{i}/{len(unicos)}] {lead['nome']}: {lead['motivo']}")

    # 4) Planilha
    existentes = planilha.ler_existentes(saida)
    final = planilha.mesclar(leads, existentes)
    try:
        planilha.salvar(final, saida)
    except PermissionError:
        sys.exit(f"Não consegui salvar {saida}. A planilha está aberta no Excel? Feche e rode de novo.")

    novos = sum(1 for l in leads if l["place_id"] not in existentes)
    print(f"\nPlanilha salva: {saida}")
    print(f"{len(final)} leads ({novos} novos) | {limitador.feitas} requisições à API do Google")
    print("\nTop 5:")
    for l in final[:5]:
        print(f"  {l['score']:>3}  {l['nome']}  —  {l['motivo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
