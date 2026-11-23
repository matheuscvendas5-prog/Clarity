# caca-leads

Caça comércios locais (Zona Sul de São José dos Campos/SP) com potencial para comprar site.

Busca comércios perto de você no Google Maps, analisa o site de cada um e gera
`leads.xlsx` ranqueado por "lead quente" (0 a 100).

## Instalação (uma vez)

```bash
cd caca-leads
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # e cole sua chave no .env
```

### Chave do Google

1. Em <https://console.cloud.google.com>, crie um projeto e ative o faturamento.
2. Em **APIs e serviços → Biblioteca**, ative **Places API (New)**. Se for usar `--pagespeed`, ative também **PageSpeed Insights API**.
3. Em **Credenciais → Criar credenciais → Chave de API**, copie a chave e cole no `.env`.
4. (Recomendado) Restrinja a chave a essas duas APIs.

## Uso

```bash
python main.py                      # busca todos os nichos do config.yaml
python main.py --pagespeed          # + nota mobile do PageSpeed (mais lento)
python main.py --nichos Barbearia "Pet shop"
python main.py --sem-analise        # não visita os sites (mais rápido)
python main.py --raio 2              # muda o raio só nesta execução
```

Para mudar nichos, centro, raio e limites, edite o `config.yaml`.

## Estrutura

| Arquivo | O que faz |
|---|---|
| `main.py` | Linha de comando: junta as etapas e imprime o resumo |
| `busca.py` | Google Places (Text Search), paginação, raio, duplicados e limite de requisições |
| `analise_site.py` | Visita o site: status, HTTPS, viewport mobile, copyright, tempo e PageSpeed |
| `score.py` | Score de 0 a 100 e o texto do "motivo" |
| `planilha.py` | Lê, mescla e grava o `leads.xlsx` |
| `config.yaml` | Nichos, centro, raio, limites e domínios que não contam como site |

## Como o score é calculado

| Critério | Pontos |
|---|---|
| Sem site, ou só Instagram/Facebook/Linktree/WhatsApp/iFood/subdomínio grátis | +40 |
| Site ruim: quebrado (+30) **ou** sem HTTPS (+10), sem viewport mobile (+10), copyright de 4+ anos atrás (+8), lento > 3 s (+5), PageSpeed < 50 (+7) | até +30 |
| Negócio ativo: nota (4,5+ = 15, 4,0+ = 10, 3,5+ = 5) + avaliações (200+ = 15, 100+ = 12, 50+ = 9, 20+ = 6, 5+ = 3) | até +30 |
| Nicho de ticket alto (definido por nicho no `config.yaml`) | +0 a +20 |

A coluna **motivo** resume o porquê, por exemplo: `sem site | 4,8 com 230 avaliações | ticket alto`.

## A planilha

- As linhas vêm ordenadas por score e a cor da célula indica o quanto o lead está quente.
- A coluna **status** tem lista suspensa: novo, abordado, respondeu, reunião, fechou, perdido.
- **Rodar de novo é seguro.** O script atualiza nota, avaliações, site e score, mas
  mantém **status**, **observações** e **data** de quem já estava na planilha.
  Leads que não aparecerem na nova busca continuam na planilha.
- Feche a planilha no Excel antes de rodar, senão o arquivo não pode ser salvo.
- A coluna oculta `place_id` identifica cada lead. Não apague essa coluna.
- O link de **WhatsApp** só é gerado para celular (número com 9 dígitos). Telefone fixo fica sem link.

## Custos e limites

- Cada página da busca traz até 20 resultados. Com 7 nichos × 3 páginas são cerca de 21 chamadas por execução.
- Os campos pedidos (telefone, site, nota) entram na faixa "Enterprise" da Places API.
  Confira o preço e a cota grátis mensal em <https://developers.google.com/maps/billing-and-pricing/pricing>.
- O `limites.max_requisicoes` do `config.yaml` é uma trava de segurança por execução.

## Testes

```bash
python -m pytest -q tests
```

Os testes rodam offline, com a API e os sites simulados.
