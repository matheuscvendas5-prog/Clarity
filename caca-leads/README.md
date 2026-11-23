# caca-leads

Acha comércios da Zona Sul de São José dos Campos sem site (ou com site ruim)
e gera `leads.xlsx` ranqueado por **lead quente** (score de 0 a 100).

## Instalar

```bash
cd caca-leads
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Configurar

1. Copie `.env.example` para `.env` e cole sua chave: `GOOGLE_PLACES_API_KEY=...`
   - No [Google Cloud Console](https://console.cloud.google.com): crie um projeto, ative o
     faturamento, ative a **Places API (New)** e crie uma chave em *Credenciais*.
2. Ajuste o `config.yaml`: centro (lat/lng), raio, nichos, pesos de ticket alto e a
   lista de domínios que não contam como site.

Sem chave? Use o modo CSV (`--csv`), veja abaixo.

## Rodar

```bash
python main.py
```

Busca na API, analisa os sites e grava `leads.xlsx`. Pode rodar de novo quando quiser:
o **status**, as **observações** e a **data** que você preencheu nunca são apagados, e
antes de salvar é feito um backup `leads_backup_AAAAMMDD_HHMM.xlsx`.

## Exemplos

```bash
python main.py --dry-run                     # mostra quantas requisições faria (não gasta nada)
python main.py --nichos "barbearia,pet shop" # só alguns nichos
python main.py --csv entrada_modelo.csv      # sem API: importa de um CSV
python main.py --pagespeed                   # + nota mobile do Google PageSpeed (mais lento)
python main.py --so-reprocessar              # refaz análise e score com o cache, sem API
python main.py --forcar-busca                # ignora o cache de 7 dias
```

## Custo

- Cada nicho usa até 3 requisições (20 resultados cada). Com 7 nichos, são até 21 por execução.
- Há uma trava de **40 requisições por execução** (`max_requests_por_execucao`).
- O resultado de cada nicho fica em `cache/` por 7 dias, e rodar de novo nesse período não gasta nada.
- Rode `--dry-run` antes, se estiver em dúvida.

## CSV manual

Colunas: `nome, nicho, telefone, site, endereco, nota, avaliacoes, link_maps`. Só `nome` e
`nicho` são obrigatórios. Aceita `,` ou `;` como separador. Veja `entrada_modelo.csv`.

## Score

| Critério | Pontos |
|---|---|
| Sem site, ou só Instagram/Linktree/WhatsApp/subdomínio grátis | +40 |
| Site fora do ar (erro, timeout, status ≥ 400) | +30 |
| Senão: sem HTTPS +10, sem mobile +8, © de 4+ anos +6, resposta > 3 s +6, PageSpeed < 50 +6 | máx. +30 |
| Nota: ≥ 4,5 +15, ≥ 4,0 +10, menor +3 | máx. +30 |
| Avaliações: ≥ 100 +15, 30 a 99 +10, 10 a 29 +5 | (junto com a nota) |
| Ticket alto (odonto/advocacia +20, estética/oficina +15) | +0 a +20 |

## Testes

```bash
python -m pytest -q tests
```
