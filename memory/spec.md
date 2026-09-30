# VendasFlow AI — especificação viva

## O que faz
Painel profissional em português para vendedor registrar ligações e vendas, acompanhar conversão e metas, organizar tarefas de follow-up e analisar transcrições/áudios de ligações e textos/imagens de WhatsApp com IA.

## Dados
- `sales_logs`: ligação ou venda, contato, valor, observações, data do servidor.
- `tasks`: título, contato, data, horário, prioridade, observações e concluída.
- Análises de ligação e WhatsApp são respostas sob demanda; não exigem login no MVP.

## Fluxos principais
1. Visão geral mostra KPIs do dia, meta, próximas tarefas e relatório de sete dias.
2. Registro rápido salva ligação ou venda e atualiza os KPIs.
3. Análise de ligação aceita áudio e/ou transcrição e retorna pontos ausentes, objeções, interesse e próximo passo.
4. Follow-up aceita print e/ou texto de WhatsApp e retorna três mensagens sugeridas e tática.
5. Agenda cria tarefas com lembrete visual e permite concluir com um clique.

## Auth e integrações
Cadastro e login usam e-mail + senha. A senha é armazenada somente com hash bcrypt; a sessão é um token opaco armazenado somente em cookie httpOnly por 7 dias, com hash do token na coleção `sessions`. Todas as rotas de dados exigem sessão e filtram por `user_id`.

A análise usa o modelo Gemini 3.1 Pro Preview via `EMERGENT_LLM_KEY`; se o provedor estiver indisponível, a API retorna uma orientação local segura para manter o fluxo utilizável. As respostas de análise carregam o `user_id` autenticado para futuras persistências.

## Migração de dados legados
No primeiro cadastro, o usuário mais antigo recebe todos os documentos de `sales_logs` e `tasks` que não possuíam `user_id`. Antes da alteração, cada documento legado é copiado para `auth_migration_backups`. A migração é idempotente, não remove documentos, registra o estado em `auth_migrations` e só altera documentos órfãos. Usuários posteriores não recebem os dados legados. Se a primeira execução for interrompida, o login do primeiro usuário retoma a migração.

Em 30/09/2026, a migração inicial foi submetida a rollback controlado e reaplicada porque a primeira execução ocorreu antes da rotina de backup estar disponível. Foram reconstruídos e gravados 26 snapshots pré-vínculo (18 `sales_logs` e 8 `tasks`), os documentos foram temporariamente desvinculados e então associados novamente ao primeiro usuário. O marcador guarda `original_completed_at`, `replayed_at` e o novo `completed_at`; ao final havia zero documentos órfãos.