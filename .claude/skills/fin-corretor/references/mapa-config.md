# Mapear guidances e procedimentos que podem estar impactando

O Operator do Intercom (MCP `send_operator_message` + `get_operator_response`) lê guidance, procedimentos, workflows, audiências e data connectors. **Cada mensagem consome créditos do Operator**, por isso:

1. **Snapshot do dia (1 vez por dia):** procure `cache/config-fin-<AAAA-MM-DD>.md`. Se não existir, envie ao Operator, num chat novo:

   > Read-only request, do not propose or change anything. List every LIVE Fin guidance and every LIVE procedure in this workspace. For each guidance: id, title, category, full text, audience. For each procedure: id, name, trigger/when to use, audience, channels, steps summary, data connectors used. Output as plain markdown.

   Aguarde (turnos levam 1 a 3 min; não consulte em sequência sem fazer outra coisa no meio). Salve a resposta completa no arquivo do cache.

2. **Por card:** cruze o assunto da conversa com o snapshot e selecione os itens relevantes:
   - procedimento acionado na conversa (pelos eventos `ai_agent_workflow_started`);
   - procedimentos cujo gatilho cobre a pergunta do cliente (mesmo que não tenham sido acionados);
   - guidances transversais que tocam o comportamento observado (desambiguar, uso de contexto/print, transbordo, tom, promessas);
   - guidances do mesmo tema.
   Para cada item, diga **por que** pode estar impactando (ajuda, atrapalha, conflita, falta).

3. **Dúvida específica** que o snapshot não resolve (ex.: "por que o procedimento X não acionou nessa conversa?"): uma pergunta pontual ao Operator, também somente leitura, citando o ID da conversa.

Regras:
- Se o Operator devolver `proposals`, **não aplique**. Registre que existem e siga.
- Se o Operator retornar `approval_required` ou `usage_limit`, pare e avise o usuário.
- Se o Operator não estiver disponível, registre "mapa de config indisponível" e faça a análise com o que a conversa mostra (procedimento acionado, fontes).
