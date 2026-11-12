# CLARITY — especificação viva

## O que faz
CLARITY é um copiloto comercial que transforma conversas em diagnóstico, ponto cego e próxima ação. O fluxo central é conversa → clareza → próxima ação → follow-up; não é um CRM.

## Foco do MVP
O vendedor cola uma conversa de WhatsApp (texto e/ou print) e recebe diagnóstico, ponto cego e próxima ação.
Telas visíveis: **Login/Cadastro**, **Análise de WhatsApp** (tela inicial) e **Minhas análises**.

Escondidas da interface (código mantido no frontend e rotas mantidas no backend): visão geral com KPIs, registro rápido de vendas, análise de ligação, agenda/próximas ações e relatório da semana. Reativar: `SHOW_EXTRA_FEATURES = true` em `frontend/src/pages/Clarity.tsx`. Com o flag desligado, o frontend não chama `/api/dashboard` nem `/api/tasks`; o botão "Salvar como próxima ação" vira "Copiar próxima ação".

## Dados
- `sales_logs`: ligação ou venda, contato, valor, observações, data do servidor.
- `tasks`: título, contato, data, horário, prioridade, observações e concluída.
- `analyses`: salva somente tipo, contato opcional, diagnóstico, ponto cego, próxima ação e data. Nunca salva áudio, print, transcrição, conversa original ou mensagens sugeridas.
- `ai_usage`: metadados técnicos sem conteúdo da conversa para contar uma chamada por análise, observar sucesso/fallback, duração e limitar abuso.

## Fluxos principais
Visíveis no MVP: 4 (follow-up de WhatsApp) e 6 (Minhas análises). Os demais estão escondidos.

1. Visão geral mostra KPIs do dia, meta, próximas tarefas e relatório de sete dias.
2. Registro rápido salva ligação ou venda e atualiza os KPIs.
3. Análise de ligação aceita áudio e/ou transcrição e retorna diagnóstico, interesse, necessidades, objeções, perguntas ausentes, forças, pontos cegos, risco, próxima ação e fala sugerida.
4. Follow-up aceita print e/ou texto de WhatsApp e retorna diagnóstico, interesse, trava, ponto cego, próxima ação e mensagens contextualizadas.
5. Agenda cria tarefas com lembrete visual e permite concluir com um clique.
6. Minhas análises permite voltar ao essencial de cada conversa sem reter o conteúdo sensível enviado.

## Painel admin, feedback e privacidade
- `users` ganhou `role` (`user`/`admin`), `last_seen_at` (gravado no máximo a cada 5 min) e `share_analyses_with_admin` (padrão `false`).
- Admin = e-mail listado em `ADMIN_EMAIL` (lista separada por vírgula). O papel devolvido pela API é sempre calculado a partir da variável; o campo gravado é só espelho. `require_admin` (lib/auth.py) protege todo `/api/admin/*`: 401 sem sessão, 403 para usuário comum.
- `GET /api/admin/overview`: totais e uma linha por usuário (análises hoje/7 dias/90 dias, contingências, 👍/👎, último acesso, se compartilha). `GET /api/admin/users/{id}`: série de 14 dias, funções mais usadas, histograma de 24 horas (fuso `APP_TZ`), sucesso × contingência, erros por categoria, avaliações e, somente se o usuário compartilha, `diagnosis` + `next_action` das análises (nunca contato, ponto cego ou conversa).
- Os números vêm de `ai_usage` (expira em 90 dias). Em falha da IA, `ai_usage.error_kind` guarda só a categoria: `sem_chave`, `timeout`, `limite_groq`, `erro_groq`, `conexao`, `resposta_invalida`, `outro`.
- `feedback`: uma avaliação por usuário e análise (`POST /api/feedback`, votar de novo atualiza) com `analysis_type`, `rating` (`up`/`down`), `comment` opcional (até 500 caracteres), `used_fallback` e datas. Comentários ficam sempre visíveis ao admin; a interface avisa para não colar a conversa.
- `GET/PATCH /api/auth/settings` controla `share_analyses_with_admin`; a tela Configurações tem o interruptor. Desligar remove o conteúdo do painel imediatamente.
- Frontend: página `/admin` (`pages/Admin.tsx`), link "Painel admin" só para admin, `components/FeedbackPrompt.tsx` e `components/SettingsView.tsx`.
- Risco conhecido: não há verificação de e-mail, então a conta do `ADMIN_EMAIL` deve ser criada antes de distribuir convites.

## Auth e integrações
Cadastro exige código de convite do piloto, e-mail e senha. A senha é armazenada somente com hash bcrypt; a sessão é um token opaco armazenado somente em cookie httpOnly por 7 dias, com hash do token na coleção `sessions`. O cookie é Secure no host público HTTPS e não-secure somente em localhost. Todas as rotas de dados exigem sessão e filtram por `user_id`.

A análise usa uma única chamada à API da Groq (`GROQ_API_KEY`), com o modelo definido em `GROQ_MODEL` (padrão `qwen/qwen3.8-27b`); a transcrição de áudio da análise de ligação usa `whisper-large-v3-turbo` na Groq. Há timeout de 75 segundos, limite de 20 análises por usuário/hora, imagem de até 5 MB e áudio de até 20 MB com validação de MIME e assinatura. Se o provedor falhar, a API retorna uma orientação local explicitamente marcada como contingência sem IA e não a salva no histórico.

## Estado do piloto
Antes da publicação, todas as contas `@example.com` e seus registros de teste vinculados foram inventariados e removidos. Não havia usuários de domínio real no banco. A rotina idempotente de migração permanece disponível para proteger e atribuir qualquer documento legado sem `user_id`, mas o banco do piloto inicia sem contas, sessões, logs, tarefas ou análises de teste.

## Configuração e deploy
- Hospedagem na Vercel: `vercel.json` usa `services` (backend FastAPI em `backend/`, frontend Vite em `frontend/`); `/api/*` vai para o backend com o caminho inteiro, o resto vai para o frontend com fallback de SPA para `index.html`.
- Frontend instalado com Yarn (`frontend/yarn.lock`); o `npm install` atual falha com um bug interno do npm nesse conjunto de dependências.
- Todas as variáveis estão documentadas em `.env.example`. Obrigatórias: `MONGO_URL`, `GROQ_API_KEY`, `PILOT_INVITE_CODE`. Nenhum segredo fica no código, nem nos testes.
- Se faltar variável, o backend não cai: `lib/config.py` registra no log o que falta, rotas que usam o banco respondem 503 com mensagem clara e `GET /api/health` lista os nomes das variáveis ausentes.
