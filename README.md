# Clarity — copiloto comercial

O vendedor cola uma conversa de WhatsApp (texto e/ou print) e recebe:

- **Diagnóstico** — o que está acontecendo na conversa;
- **Ponto cego** — o que ele não está vendo;
- **Próxima ação** — o que fazer agora (com mensagens sugeridas).

Telas visíveis no MVP: **Login/Cadastro**, **Análise de WhatsApp**, **Minhas análises** (histórico)
e **Configurações**. Para o administrador existe também o **Painel admin** (`/admin`).

> As telas de KPIs, registro de vendas, agenda e análise de ligação estão **escondidas** da interface,
> mas o código continua no projeto (backend e frontend). Para reativar, mude
> `SHOW_EXTRA_FEATURES` para `true` em `frontend/src/pages/Clarity.tsx`.

## Tecnologias

| Parte | Tecnologia |
|---|---|
| Frontend | React 19 + Vite + TypeScript + Tailwind (`frontend/`) |
| Backend | FastAPI (Python) (`backend/`) |
| Banco de dados | MongoDB (ex.: MongoDB Atlas, plano gratuito) |
| IA | [Groq](https://console.groq.com) — modelo configurável em `GROQ_MODEL` (padrão `qwen/qwen3.8-27b`) |
| Hospedagem | Vercel (frontend e API no mesmo domínio, configurado em `vercel.json`) |

## Estrutura

```
Clarity/
├── vercel.json            # deploy: /api/* → backend, resto → frontend
├── .env.example           # lista de variáveis de ambiente (valores falsos)
├── backend/
│   ├── server.py          # app FastAPI (a Vercel detecta este arquivo)
│   ├── requirements.txt   # dependências de produção
│   ├── requirements-dev.txt # + ferramentas de teste
│   ├── lib/               # banco, autenticação, config, limites de uso
│   ├── routers/           # rotas /api/...
│   ├── models/            # modelos Pydantic
│   └── tests/             # testes (pytest) contra um backend rodando
└── frontend/
    └── src/
        ├── pages/Login.tsx
        └── pages/Clarity.tsx  # app principal
```

## Variáveis de ambiente

Todas estão explicadas em [`.env.example`](.env.example). As obrigatórias são:

| Variável | Para quê |
|---|---|
| `MONGO_URL` | Conexão com o MongoDB |
| `GROQ_API_KEY` | Análise com IA |
| `PILOT_INVITE_CODE` | Código exigido no cadastro |

Recomendadas: `DB_NAME` (padrão `clarity`), `CORS_ORIGINS` e `ADMIN_EMAIL` (quem acessa o painel `/admin`).

**Nunca** escreva chaves, senhas ou códigos de convite no código. Se faltar alguma variável,
o backend continua de pé, escreve no log o que falta e responde com erro claro (503).
Para conferir depois do deploy, abra `https://SEU-PROJETO.vercel.app/api/health`:
ele lista **os nomes** das variáveis que faltam (nunca os valores).

## Painel do administrador (`/admin`)

- **Quem é admin:** quem entra com um e-mail listado em `ADMIN_EMAIL` (variável de ambiente, nunca no
  código). O usuário tem o campo `role` (`user` ou `admin`), mas o acesso é sempre conferido contra a
  variável: tirar o e-mail dela remove o acesso na hora.
- **Proteção no backend:** todas as rotas `/api/admin/*` respondem 401 sem login e 403 para usuário comum.
  Esconder o link no frontend é só aparência.
- **O que o painel mostra por usuário:** análises por dia/semana, funções mais usadas, horários de uso,
  último acesso, erros da IA (por categoria), uso da contingência e avaliações 👍/👎 com comentários.
- **Privacidade:** o painel nunca mostra conversa, print, contato ou ponto cego. Diagnóstico e próxima
  ação só aparecem se o próprio usuário ligar, em Configurações, a opção *"Permitir que o administrador
  veja minhas análises para melhorar o app"* (desligada por padrão).
- **"Foi útil? 👍/👎":** salva apenas a nota, o tipo de análise e um comentário opcional.
- ⚠️ O app não confirma e-mails: crie a sua conta de admin **antes** de distribuir o código de convite.

## Rodar no seu computador

Pré-requisitos: Python 3.11+, Node 20+ e um MongoDB (local ou Atlas).

```bash
# 1) Backend
cd backend
cp ../.env.example .env        # depois edite .env com seus valores reais
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn server:app --reload --port 8001

# 2) Frontend (em outro terminal)
cd frontend
npm install
npm run dev                    # abre em http://localhost:3000 (o /api vai para :8001)
```

## Testes

Os testes do backend chamam um backend **rodando** (padrão `http://localhost:8001`) com banco de
dados. Use o mesmo `PILOT_INVITE_CODE` do backend:

```bash
cd backend
PILOT_INVITE_CODE=seu-codigo pytest
```

Para os testes do painel admin, o backend precisa rodar com `ADMIN_EMAIL` e o pytest precisa de
`ADMIN_EMAIL` e `TEST_ADMIN_PASSWORD` (senha da conta admin no banco de teste); sem elas, são pulados.

Sem `PILOT_INVITE_CODE`, os testes que precisam de cadastro são pulados. Sem `GROQ_API_KEY`
no backend, os testes de análise "real" falham, porque a resposta vem da contingência sem IA.

Build do frontend: `cd frontend && npm run build`.

## Deploy na Vercel

1. Importe o repositório na Vercel (Root Directory: a raiz do repositório).
2. Cadastre as variáveis de ambiente (veja `.env.example`).
3. Faça o deploy. O `vercel.json` já manda `/api/*` para o FastAPI e o resto para o Vite.
