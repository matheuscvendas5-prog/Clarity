# CLARITY — especificação viva

## O que faz
CLARITY é um copiloto comercial que transforma conversas em diagnóstico, ponto cego e próxima ação. O fluxo central é conversa → clareza → próxima ação → follow-up; não é um CRM.

## Foco do produto (Fase 1)
Telas visíveis: Login/Cadastro, WhatsApp (tela inicial), Áudio do WhatsApp, Ligação, Revisar antes de enviar, Reativar lead, Minhas análises, Configurações, `/privacidade` (pública) e `/admin` (só admin).

Escondidas da interface (código mantido no frontend e rotas mantidas no backend): visão geral com KPIs, registro rápido de vendas, agenda/próximas ações e relatório da semana. Reativar: `SHOW_EXTRA_FEATURES = true` em `frontend/src/pages/Clarity.tsx`. Com o flag desligado, o frontend não chama `/api/dashboard` nem `/api/tasks`; o botão "Salvar como próxima ação" vira "Copiar próxima ação".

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

## Fase 1

### Funções de análise
Todas contam uma entrada em `ai_usage` (`analysis_type`: `whatsapp`, `call`, `review`, `reactivate`, `audio`), caem numa contingência local explicitamente marcada se a IA falhar (não salva no histórico) e aceitam o 👍/👎.
- `POST /api/analysis/review` (`lead_message`, `draft_reply`) → `verdict`, `risks`, `missing`, `improved_message`, `recommendation`. Histórico: diagnóstico = `verdict`, ponto de atenção = primeiro item de `missing`, próxima ação = `recommendation`.
- `POST /api/analysis/reactivate` (`conversation_text`, `contact`) → `diagnosis`, exatamente 3 `options` (`tone`, `message`) com tons diferentes, `next_action`. Frases de cobrança genérica ("conseguiu ver a proposta", "alguma novidade", "só passando para", "fico no aguardo") são proibidas no prompt e conferidas no código; se aparecerem, a resposta vira contingência.
- `POST /api/analysis/audio` (`audio`, `contact`) → `summary`, `interest_level`, `interest_reason`, `next_action`. Transcreve com `whisper-large-v3-turbo` na Groq; a transcrição não é salva nem devolvida.
- Áudio aceito (também na ligação): mp3, wav, m4a/mp4, ogg/opus, validado por assinatura; quando o celular não informa o tipo, vale a extensão. `.opus` é enviado à Groq como `.ogg`.
- Limite padrão de 4 MB para áudio e imagem (`MAX_AUDIO_UPLOAD_BYTES`, `MAX_IMAGE_UPLOAD_BYTES`), porque a Vercel recusa corpos acima de ~4,5 MB.
- Nunca são salvos: áudio, print, transcrição, conversa, mensagens do lead/rascunho, versão melhorada, opções de follow-up e mensagens sugeridas. `analyses.blind_spot` pode ser vazio (reativação e áudio).

### Login e senha
- Cadastro exige `accepted_privacy: true` (grava `privacy_accepted_at`); a tela tem "Confirmar senha", olho de mostrar/ocultar e checkbox da política. E-mail normalizado (minúsculas, sem espaços) no modelo, antes da validação.
- `users.must_change_password`: enquanto verdadeiro, `get_current_user` responde 403 em todas as rotas de dados; só `/auth/me`, `/auth/session`, `/auth/logout` e `/auth/change-password` funcionam (`get_session_user`). O frontend mostra a tela "Crie sua nova senha".
- `POST /api/auth/change-password`: com senha temporária pede só `new_password`; fora disso exige `current_password`. A nova senha deve ser diferente da atual; todas as sessões são encerradas e uma nova é criada.
- `POST /api/admin/users/{id}/temp-password` (só admin): senha aleatória de 10 caracteres sem letras parecidas, salva só com bcrypt, encerra as sessões do usuário, marca `must_change_password` e devolve o valor uma única vez (`Cache-Control: no-store`).
- Reset de emergência: `ADMIN_RESET_PASSWORD` (8+ caracteres) troca a senha do primeiro e-mail de `ADMIN_EMAIL`, encerra as sessões e marca `must_change_password`. Roda na inicialização e antes de cada login, mas só uma vez por valor: `auth_migrations` guarda `admin_reset_password` com o hash bcrypt do valor aplicado. O log diz apenas "senha do admin redefinida".
- `GET /api/config` (público): `support_whatsapp_url` montado de `SUPPORT_WHATSAPP` (só dígitos). Usado em "Esqueci minha senha" e no pedido de exclusão em `/privacidade`.
- `GET /api/health`: inclui `database` (`ok`/`erro`, ping com limite de 5 s); `status` é `ok`, `missing_config` ou `database_error`.

### Experiência
- PWA: `manifest.webmanifest` (ícones 192/512 e maskable), `sw.js` registrado só em produção. O service worker não guarda respostas da API; ele mostra `offline.html` quando a navegação falha e recebe o Share Target.
- Share Target (Android/Chrome com o app instalado): o `POST /share-target` é interceptado pelo service worker, que guarda texto/arquivo no cache `clarity-share-v1` do aparelho e abre `/`. `lib/share.ts` lê uma vez e apaga (validade de 10 minutos). Áudio abre "Áudio do WhatsApp"; imagem e texto (inclusive conversa exportada `.txt`, últimos 20.000 caracteres) abrem "WhatsApp". Nada é enviado ao servidor até o usuário tocar em analisar.
- Primeira experiência: sem análises no histórico, aparecem "Ver exemplo" (conversa fictícia fixa no frontend, sem IA, sem salvar, sem 👍/👎) e "Analisar minha primeira conversa".
- `/privacidade`: página pública em linguagem simples. Deve ser atualizada sempre que mudar o que é salvo.

### Admin
- `overview` e `users/{id}` trazem `functions` (por função: usos, contingências, 👍, 👎, `approval_rate` em % ou nulo sem notas) e `weekly` (8 semanas, segunda a domingo, fuso `APP_TZ`).
- Pendência conhecida: não existe botão para excluir conta; o pedido chega pelo WhatsApp do suporte e a exclusão é feita direto no banco.

## Registro rápido e Importar da Breeze
- A tela "Clareza" (view `home`) voltou ao menu com os KPIs do dia (conversas, vendas, conversão e valor vendido) e o Registro rápido. O bloco "Próximas ações" continua escondido junto com a agenda (`SHOW_EXTRA_FEATURES`).
- Registro rápido: um documento em `sales_logs` por evento (`kind` `call` = Conversa ou `sale` = Venda, `contact`, `amount`, `notes`, `date` do servidor), via `POST /api/logs`. Não existe "relatório diário" com totais: os KPIs são somas desses eventos (`routers/dashboard.py`).
- `POST /api/logs/breeze-extract` (`report_text` e/ou `image`): uma chamada à Groq que devolve `BreezeExtraction` = `conversations`, `sales`, `revenue` (null quando ausente, nunca estimado), `report_date` (AAAA-MM-DD ou null) e `other_metrics` (até 12 rótulos + valores de métricas sem campo no Clarity, sem nomes de clientes). Não grava nada além do registro de uso (`ai_usage`, tipo `breeze`). Falha da IA → 502 com "Preencha os números manualmente".
- Os números da IA passam por conversão segura no backend: contagens inteiras não negativas (até 10.000), valores em reais em formato BR ou US, qualquer outra coisa vira null.
- O frontend (`components/BreezeImport.tsx`) mostra os números para conferência, avisa se o relatório é de outro dia ou se já há registros hoje, e salva pelo mesmo `POST /api/logs`: N conversas + M vendas (máximo 500 de cada por importação), valor total na primeira venda, `notes` = "Importado da Breeze". O texto e o print do relatório não são guardados nem na tela depois da extração.
- Admin: a função aparece como "Importar da Breeze" no uso por função (sem 👍/👎).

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
