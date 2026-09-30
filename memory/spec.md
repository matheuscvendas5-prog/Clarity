# CLARITY — especificação viva

## O que faz
CLARITY é um copiloto comercial que transforma conversas em diagnóstico, ponto cego e próxima ação. O fluxo central é conversa → clareza → próxima ação → follow-up; não é um CRM.

## Dados
- `sales_logs`: ligação ou venda, contato, valor, observações, data do servidor.
- `tasks`: título, contato, data, horário, prioridade, observações e concluída.
- `analyses`: salva somente tipo, contato opcional, diagnóstico, ponto cego, próxima ação e data. Nunca salva áudio, print, transcrição, conversa original ou mensagens sugeridas.
- `ai_usage`: metadados técnicos sem conteúdo da conversa para contar uma chamada por análise, observar sucesso/fallback, duração e limitar abuso.

## Fluxos principais
1. Visão geral mostra KPIs do dia, meta, próximas tarefas e relatório de sete dias.
2. Registro rápido salva ligação ou venda e atualiza os KPIs.
3. Análise de ligação aceita áudio e/ou transcrição e retorna diagnóstico, interesse, necessidades, objeções, perguntas ausentes, forças, pontos cegos, risco, próxima ação e fala sugerida.
4. Follow-up aceita print e/ou texto de WhatsApp e retorna diagnóstico, interesse, trava, ponto cego, próxima ação e mensagens contextualizadas.
5. Agenda cria tarefas com lembrete visual e permite concluir com um clique.
6. Minhas análises permite voltar ao essencial de cada conversa sem reter o conteúdo sensível enviado.

## Auth e integrações
Cadastro exige código de convite do piloto, e-mail e senha. A senha é armazenada somente com hash bcrypt; a sessão é um token opaco armazenado somente em cookie httpOnly por 7 dias, com hash do token na coleção `sessions`. O cookie é Secure no host público HTTPS e não-secure somente em localhost. Todas as rotas de dados exigem sessão e filtram por `user_id`.

A análise usa uma única chamada ao Gemini 3.1 Pro Preview via `EMERGENT_LLM_KEY`. Há timeout de 75 segundos, limite de 20 análises por usuário/hora, imagem de até 5 MB e áudio de até 20 MB com validação de MIME e assinatura. Se o provedor falhar, a API retorna uma orientação local explicitamente marcada como contingência sem IA e não a salva no histórico.

## Estado do piloto
Antes da publicação, todas as contas `@example.com` e seus registros de teste vinculados foram inventariados e removidos. Não havia usuários de domínio real no banco. A rotina idempotente de migração permanece disponível para proteger e atribuir qualquer documento legado sem `user_id`, mas o banco do piloto inicia sem contas, sessões, logs, tarefas ou análises de teste.