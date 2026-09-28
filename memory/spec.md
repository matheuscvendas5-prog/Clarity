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
Sem autenticação no MVP. A análise usa o modelo Gemini 3.1 Pro Preview via `EMERGENT_LLM_KEY`; se o provedor estiver indisponível, a API retorna uma orientação local segura para manter o fluxo utilizável.