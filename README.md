# Clarity — copiloto comercial

O vendedor traz uma conversa comercial e recebe diagnóstico, ponto cego e próxima ação.

## Funções

| Função | O que o vendedor envia | O que recebe |
|---|---|---|
| **WhatsApp** | Texto e/ou print da conversa | Diagnóstico, interesse, trava, ponto cego, próxima ação, mensagens sugeridas |
| **Áudio do WhatsApp** | Áudio `.ogg`, `.opus`, `.mp3` ou `.m4a` (até 4 MB) | Resumo, interesse e próxima ação |
| **Ligação** | Áudio e/ou transcrição | Diagnóstico completo da ligação e fala sugerida |
| **Revisar antes de enviar** | Última mensagem do lead + a resposta que pretende mandar | Riscos, o que falta e uma versão melhorada |
| **Reativar lead** | A conversa com o lead que sumiu | 3 follow-ups em tons diferentes |

Também existem: a tela **Clareza** (KPIs do dia + **Registro rápido** de conversas e vendas, com
**Importar da Breeze**), **Minhas análises** (histórico), **Configurações**, a página pública
**`/privacidade`** e, para o administrador, o **Painel admin** (`/admin`). Toda análise tem o
botão **"Foi útil? 👍/👎"**.

**Privacidade:** áudio, print, transcrição e conversa **não são salvos**. O
histórico guarda só tipo, diagnóstico curto, ponto de atenção, próxima ação, as
mensagens sugeridas, data e o nome do contato (se preenchido).

## "Adicionar contexto" (carta na manga)

Depois de qualquer análise, o vendedor pode tocar em **Adicionar contexto** (recolhido por padrão)
e escrever um objetivo ou detalhe que a conversa não mostrava — por exemplo, "o objetivo é que ele
entre para a Nova Aliança". O Clarity gera uma **nova abordagem**, uma próxima ação e novas mensagens
sugeridas **sem refazer a análise**: usa só o que já está salvo no histórico (diagnóstico, ponto cego,
próxima ação e mensagens) mais o contexto novo. A conversa original, o print e o áudio continuam sem
ser salvos.

- Rota: `POST /api/analyses/{id}/refine` com `{"context": "..."}` (até 1.000 caracteres).
- Só funciona para análises do próprio usuário (de outra conta responde 404).
- **Limite de 3 refinamentos por análise** (resposta 429 com mensagem clara), para poupar a cota
  gratuita da Groq. Cada refinamento também conta no limite por hora de uso da IA.
- O contexto e o resultado ficam no histórico, em `refinements`, sem apagar a sugestão original.
- Se a IA falhar, a rota responde 502 e nada é gravado; tentativas que falharam não contam no limite.
- Funciona logo após a análise e ao abrir uma análise em **Minhas análises**.

**Limite de envio:** 4 MB por arquivo. A Vercel recusa envios acima de ~4,5 MB.

## Registro rápido e "Importar da Breeze"

Na tela **Clareza**, o bloco "Pulso comercial" mostra conversas, vendas, conversão e valor vendido
hoje, calculados a partir do **Registro rápido** (coleção `sales_logs`, um registro por conversa ou
venda, via `POST /api/logs`).

**Importar da Breeze:** cole o relatório diário da Breeze IA (HubSpot) ou envie um print e toque
em "Extrair". A IA (Groq) devolve só os números dos campos que o registro rápido já tem: conversas,
vendas e valor total das vendas, ou vazio quando o número não está no relatório (nunca inventa).
Você confere, corrige e toca em "Registrar": o app usa o mesmo `POST /api/logs`, criando um
registro por conversa e por venda; o valor total vai na primeira venda. Outros números do relatório
(e-mails, reuniões etc.) são só listados na tela e não são salvos. O texto e o print do relatório
**nunca são salvos**. Se a IA falhar, aparece um aviso e o registro manual continua normal.

> A agenda (próximas ações) e o relatório da semana estão **escondidos** da interface,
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

Recomendadas: `DB_NAME` (padrão `clarity`), `CORS_ORIGINS`, `ADMIN_EMAIL` (quem acessa o painel
`/admin`) e `SUPPORT_WHATSAPP` (número do suporte, só dígitos com DDI — usado em "Esqueci minha
senha" e no pedido de exclusão de conta).

Só em emergência: `ADMIN_RESET_PASSWORD` (veja "Senhas" abaixo).

**Nunca** escreva chaves, senhas ou códigos de convite no código. Se faltar alguma variável,
o backend continua de pé, escreve no log o que falta e responde com erro claro (503).
Para conferir depois do deploy, abra `https://SEU-PROJETO.vercel.app/api/health`:
ele lista **os nomes** das variáveis que faltam (nunca os valores) e testa o banco
(`"database": "ok"` ou `"erro"`).

## Senhas

- **Cadastro:** campo "Confirmar senha", ícone de olho e aceite obrigatório da Política de Privacidade.
  O e-mail é sempre salvo em minúsculas e sem espaços.
- **Esqueci minha senha:** o link na tela de login abre o WhatsApp do suporte (`SUPPORT_WHATSAPP`).
- **Senha temporária:** no `/admin`, o botão "Gerar senha temporária" cria uma senha de 10 caracteres,
  mostra uma única vez, desconecta o usuário e o obriga a criar uma senha nova no próximo login
  (o backend bloqueia as demais rotas até lá). Só o hash bcrypt é guardado.
- **Reset de emergência do admin:** crie `ADMIN_RESET_PASSWORD` na Vercel e faça Redeploy. A senha
  do primeiro e-mail de `ADMIN_EMAIL` vira esse valor e o login seguinte exige senha nova. Cada valor
  funciona uma vez só. **Apague a variável depois de entrar.**

## App no celular (PWA)

O Clarity pode ser instalado na tela inicial (Android: menu do Chrome → "Instalar app"; iPhone:
Compartilhar → "Adicionar à Tela de Início"). No **Android**, com o app instalado, ele aparece no
menu **Compartilhar** do WhatsApp: texto ou conversa exportada e prints abrem a análise de WhatsApp;
áudios abrem "Áudio do WhatsApp", já com o conteúdo preenchido. O iPhone não permite receber
compartilhamentos em apps instalados desse jeito.

Arquivos: `frontend/public/manifest.webmanifest`, `frontend/public/sw.js` (service worker: recebe o
compartilhamento e mostra uma página "sem conexão"; não guarda dados da API) e `frontend/src/lib/share.ts`.

## Painel do administrador (`/admin`)

- **Quem é admin:** quem entra com um e-mail listado em `ADMIN_EMAIL` (variável de ambiente, nunca no
  código). O usuário tem o campo `role` (`user` ou `admin`), mas o acesso é sempre conferido contra a
  variável: tirar o e-mail dela remove o acesso na hora.
- **Proteção no backend:** todas as rotas `/api/admin/*` respondem 401 sem login e 403 para usuário comum.
  Esconder o link no frontend é só aparência.
- **O que o painel mostra:** uso por função, por usuário e por semana; taxa de 👍/👎 por função;
  horários de uso; último acesso; erros da IA (por categoria), uso da contingência e comentários das
  avaliações. Também tem o botão "Gerar senha temporária".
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

`tests/test_fase1_admin_reset.py` roda sozinho, com um banco em memória (`mongomock-motor`), sem
backend nem MongoDB.

Sem `PILOT_INVITE_CODE`, os testes que precisam de cadastro são pulados. Sem `GROQ_API_KEY`
no backend, os testes de análise "real" falham, porque a resposta vem da contingência sem IA.

Build do frontend: `cd frontend && npm run build`.

## Deploy na Vercel

1. Importe o repositório na Vercel (Root Directory: a raiz do repositório).
2. Cadastre as variáveis de ambiente (veja `.env.example`).
3. Faça o deploy. O `vercel.json` já manda `/api/*` para o FastAPI e o resto para o Vite.
