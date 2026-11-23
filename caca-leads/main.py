#!/usr/bin/env python3
"""caca-leads: acha comércios locais com potencial para comprar site e gera
uma planilha ranqueada por "lead quente".

Exemplos:
    python main.py                          # busca + análise + planilha
    python main.py --dry-run                # só mostra quantas requisições faria
    python main.py --nichos "barbearia,pet shop"
    python main.py --csv entrada.csv        # sem API: importa de um CSV
    python main.py --pagespeed              # + nota mobile do PageSpeed
    python main.py --so-reprocessar         # refaz análise/score com o cache
"""
from __future__ import annotations

import argparse
import os
import sys
import unicodedata
from datetime import date
from pathlib import Path

import yaml
from dotenv import load_dotenv

import analise_site
import busca
import planilha
import score

PASTA = Path(__file__).resolve().parent
PASTA_CACHE = PASTA / "cache"


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return " ".join(t.lower().split())


def argumentos(argv):
    ap = argparse.ArgumentParser(prog="caca-leads", description=__doc__.split("\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="\n".join(__doc__.split("\n")[3:]))
    ap.add_argument("--dry-run", action="store_true",
                    help="não chama nada: mostra quantas requisições faria")
    ap.add_argument("--nichos", help='só estes nichos, separados por vírgula (ex.: "barbearia,pet shop")')
    ap.add_argument("--csv", metavar="ARQUIVO", help="importa leads de um CSV em vez da API")
    ap.add_argument("--pagespeed", action="store_true", help="inclui a nota mobile do PageSpeed")
    ap.add_argument("--so-reprocessar", action="store_true",
                    help="refaz análise e score usando só o cache (não chama a API)")
    ap.add_argument("--forcar-busca", action="store_true", help="ignora o cache e busca de novo")
    ap.add_argument("--saida", help="planilha de saída (padrão: a do config.yaml)")
    ap.add_argument("--config", default=str(PASTA / "config.yaml"))
    args = ap.parse_args(argv)
    if args.csv and args.so_reprocessar:
        ap.error("use --csv OU --so-reprocessar, não os dois")
    return args


def escolher_nichos(cfg: dict, filtro: str | None) -> list[str]:
    todos = list(cfg.get("nichos") or [])
    if not filtro:
        return todos
    pedidos = [p.strip() for p in filtro.split(",") if p.strip()]
    mapa = {_norm(n): n for n in todos}
    desconhecidos = [p for p in pedidos if _norm(p) not in mapa]
    if desconhecidos:
        sys.exit(f"Nicho não encontrado no config.yaml: {', '.join(desconhecidos)}\n"
                 f"Disponíveis: {', '.join(todos)}")
    return [mapa[_norm(p)] for p in pedidos]


# ---------------------------------------------------------------------------
# Fontes
# ---------------------------------------------------------------------------
def dry_run(args, cfg, nichos) -> int:
    if args.csv:
        leads = busca.ler_csv(Path(args.csv))
        print(f"[dry-run] {len(leads)} leads no CSV | 0 requisições à API do Google")
        return 0
    limite = cfg.get("max_requests_por_execucao", 40)
    total = 0
    print(f"[dry-run] {cfg['cidade']} | centro {cfg['centro']['lat']}, {cfg['centro']['lng']} "
          f"| raio {cfg['raio_km']} km")
    for nicho, qtd, data in busca.requisicoes_previstas(
            nichos, cfg, PASTA_CACHE, args.forcar_busca):
        if args.so_reprocessar:
            c = busca.ler_cache(PASTA_CACHE, nicho, cfg, qualquer_idade=True)
            print(f"  {nicho}: " + (f"usa cache de {c['data']:%d/%m}" if c else "sem cache, será pulado"))
            continue
        if data:
            print(f"  {nicho}: cache de {data:%d/%m} → 0 requisições")
        else:
            print(f"  {nicho}: até {qtd} requisições")
            total += qtd
    if args.so_reprocessar:
        total = 0
    print(f"Total: até {total} requisições (limite {limite}).")
    if total > limite:
        print(f"  ! Passa do limite: a execução vai parar em {limite}. "
              "Use --nichos para dividir em mais de um dia.")
    if total and not os.getenv("GOOGLE_PLACES_API_KEY"):
        print("  ! GOOGLE_PLACES_API_KEY não está no .env: a busca real vai falhar.")
    return 0


def leads_da_api(args, cfg, nichos) -> tuple[list[dict], busca.Contador]:
    contador = busca.Contador(cfg.get("max_requests_por_execucao", 40),
                              cfg.get("pausa_entre_chamadas_s", 1))
    chave = os.getenv("GOOGLE_PLACES_API_KEY", "").strip()
    leads: list[dict] = []
    parar = False
    for nicho in nichos:
        if parar:
            print(f"{nicho}: pulado")
            continue
        cache = busca.ler_cache(PASTA_CACHE, nicho, cfg,
                                qualquer_idade=args.so_reprocessar)
        if cache and (args.so_reprocessar or not args.forcar_busca):
            places, origem = cache["places"], f"cache de {cache['data']:%d/%m}"
        elif args.so_reprocessar:
            print(f"{nicho}: sem cache, pulado (rode sem --so-reprocessar para buscar)")
            continue
        else:
            if not chave:
                sys.exit("Falta a chave: coloque GOOGLE_PLACES_API_KEY no arquivo .env "
                         "(copie de .env.example), ou use --csv.")
            try:
                places, interrupcao = busca.buscar_api(nicho, cfg, chave, contador)
            except busca.LimiteAtingido as e:
                print(f"\n! {e}\n")
                break
            except busca.ErroAPI as e:
                print(f"\n! {nicho}: {e}\n")
                if e.fatal:
                    parar = True
                continue
            if interrupcao is None:
                busca.salvar_cache(PASTA_CACHE, nicho, cfg, places)
                origem = "API"
            else:
                origem = "API, parcial"
                print(f"\n! {interrupcao}\n")
                parar = True
        leads.extend(busca.place_para_lead(p, nicho) for p in places)
        print(f"{nicho}: {len(places)} encontrados ({origem}) | requisições usadas {contador}")
    return leads, contador


# ---------------------------------------------------------------------------
# Principal
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    args = argumentos(argv)
    load_dotenv(PASTA / ".env")
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    nichos = escolher_nichos(cfg, args.nichos)

    if args.dry_run:
        return dry_run(args, cfg, nichos)

    saida = Path(args.saida or cfg.get("saida", "leads.xlsx"))
    if not saida.is_absolute():
        saida = PASTA / saida
    try:
        planilha.verificar_gravavel(saida)
    except planilha.PlanilhaAberta:
        sys.exit(f"A planilha {saida.name} está aberta no Excel. Feche e rode de novo.")

    # 1) Fonte de dados
    contador = None
    if args.csv:
        leads = busca.ler_csv(Path(args.csv))
        if args.nichos:
            alvo = {_norm(n) for n in nichos}
            leads = [l for l in leads if _norm(l["nicho"]) in alvo]
        print(f"CSV: {len(leads)} leads lidos de {args.csv}")
    else:
        leads, contador = leads_da_api(args, cfg, nichos)

    leads, fora, dup = busca.filtrar_e_deduplicar(leads, cfg)
    extras = [f"{fora} fora do raio"] if fora else []
    extras += [f"{dup} duplicados"] if dup else []
    print(f"\n{len(leads)} comércios únicos" + (f" ({', '.join(extras)} descartados)" if extras else ""))
    if not leads:
        print("Nada para analisar.")
        return 1

    # 2) Análise dos sites
    lista_falsos = cfg.get("sem_site_de_verdade", [])
    reais = [l["site"] for l in leads if l["site"] and not analise_site.classificar_url(l["site"], lista_falsos)]
    if reais:
        print(f"Analisando {len(set(reais))} sites"
              f"{' + PageSpeed' if args.pagespeed else ''} "
              f"({cfg.get('analise_site', {}).get('workers', 8)} em paralelo)...")
    analises = analise_site.analisar_todos(reais, cfg, args.pagespeed,
                                           os.getenv("GOOGLE_PLACES_API_KEY", "").strip())

    # 3) Score
    ddd = str(cfg.get("ddd_padrao", "12"))
    linhas = []
    for l in leads:
        a = analises.get(l["site"]) or analise_site.classificar(l["site"], cfg)
        pts, motivo = score.calcular(a, l["nota"], l["avaliacoes"], l["nicho"], cfg)
        linhas.append({
            "score": pts, "motivo": motivo, "nome": l["nome"], "nicho": l["nicho"],
            "telefone": l["telefone"], "whatsapp": planilha.whatsapp(l["telefone"], ddd),
            "endereço": l["endereco"], "nota": l["nota"], "avaliações": l["avaliacoes"],
            "site": l["site"], "link maps": l["link_maps"], "status": "novo",
            "data": date.today(), "observações": "", "place_id": l["id"],
        })

    # 4) Planilha (merge + backup)
    existentes = planilha.ler_existentes(saida)
    final = planilha.mesclar(linhas, existentes)
    backup = planilha.fazer_backup(saida)

    def eh_sem_site(linha: dict) -> bool:
        s = linha.get("site") or ""
        return not s or bool(analise_site.classificar_url(s, lista_falsos))

    try:
        planilha.salvar(final, saida, eh_sem_site)
    except planilha.PlanilhaAberta:
        sys.exit(f"A planilha {saida.name} está aberta no Excel. Feche e rode de novo.")

    novos = sum(1 for l in linhas if l["place_id"] not in existentes)
    print(f"\nPlanilha salva: {saida.name} | {len(final)} leads ({novos} novos, "
          f"{len(final) - len(linhas)} antigos mantidos)")
    if backup:
        print(f"Backup da anterior: {backup.name}")
    if contador:
        print(f"Requisições à API do Google: {contador}")
    print("\nTop 5:")
    for l in final[:5]:
        print(f"  {l['score']:>3}  {l['nome']}  —  {l['motivo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
