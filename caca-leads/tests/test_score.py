from datetime import date
from pathlib import Path

import yaml

import score
from analise_site import AnaliseSite, classificar, classificar_url

CFG = yaml.safe_load((Path(__file__).resolve().parent.parent / "config.yaml").read_text(encoding="utf-8"))
ANO = date.today().year


def test_sem_site():
    pts, motivo = score.calcular(AnaliseSite(), 4.8, 230, "clínica odontológica", CFG)
    assert pts == 40 + 30 + 20 - 0 and pts <= 100
    assert motivo == "sem site | 4,8 com 230 avaliações | ticket alto"


def test_limite_100():
    # 40 + 30 + 20 = 90 é o máximo possível hoje; garante o teto mesmo com bônus alto
    cfg = dict(CFG, ticket_alto={"advocacia": 50})
    pts, _ = score.calcular(AnaliseSite(), 5.0, 500, "advocacia", cfg)
    assert pts == 100


def test_instagram():
    a = classificar("https://www.instagram.com/barbearia_x/", CFG)
    assert a.tem_site and not a.site_de_verdade
    pts, motivo = score.calcular(a, 4.3, 45, "barbearia", CFG)
    assert pts == 40 + 10 + 10
    assert motivo == "só Instagram | 4,3 com 45 avaliações"


def test_site_ruim():
    a = AnaliseSite(tem_site=True, site_de_verdade=True, status=200, https=False,
                    mobile=False, ano_copyright=ANO - 6, tempo_s=4.25)
    pts, motivo = score.calcular(a, 4.6, 85, "pet shop", CFG)
    assert pts == 30 + 15 + 10  # 10+8+6+6 = 30 (teto)
    assert motivo == f"sem HTTPS, sem mobile, © {ANO - 6}, lento 4,2s | 4,6 com 85 avaliações"


def test_site_quebrado_vale_30():
    a = AnaliseSite(tem_site=True, site_de_verdade=True, erro="timeout")
    pts, motivo = score.calcular(a, None, None, "restaurante", CFG)
    assert pts == 30
    assert motivo == "site fora do ar (timeout) | sem avaliações"
    a404 = AnaliseSite(tem_site=True, site_de_verdade=True, status=404)
    assert score.calcular(a404, None, None, "restaurante", CFG)[1].startswith("site fora do ar (erro 404)")


def test_site_bom():
    a = AnaliseSite(tem_site=True, site_de_verdade=True, status=200, https=True,
                    mobile=True, ano_copyright=ANO, tempo_s=0.8, pagespeed=85)
    pts, motivo = score.calcular(a, 3.9, 5, "oficina mecânica", CFG)
    assert pts == 0 + 3 + 0 + 15
    assert motivo == "site ok | 3,9 com 5 avaliações | ticket alto"


def test_pagespeed_baixo():
    a = AnaliseSite(tem_site=True, site_de_verdade=True, status=200, https=True,
                    mobile=True, pagespeed=32)
    assert score.calcular(a, None, None, "barbearia", CFG) == (6, "PageSpeed 32 | sem avaliações")


def test_milhar_br_e_ticket_sem_acento():
    pts, motivo = score.calcular(AnaliseSite(), 4.5, 1234, "Clinica Odontologica", CFG)
    assert "4,5 com 1.234 avaliações" in motivo and "ticket alto" in motivo


def test_dominios_sem_site_de_verdade():
    lista = CFG["sem_site_de_verdade"]
    assert classificar_url("https://linktr.ee/x", lista) == "só Linktree"
    assert classificar_url("https://api.whatsapp.com/send?phone=55", lista) == "só WhatsApp"
    assert classificar_url("https://loja.wixsite.com/site", lista) != ""
    assert classificar_url("https://minhaloja.webnode.page", lista) != ""
    assert classificar_url("https://pedido.anota.ai/loja", lista) != ""
    assert classificar_url("https://www.clinicasorriso.com.br", lista) == ""
    assert classificar_url("https://notinstagram.com", lista) == ""
