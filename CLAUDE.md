# Projeto: Fin Corretor

Agente que analisa cards de correção do bot Fin (Cami), reproduz a conversa numa conversa de teste via API do Intercom e registra tudo em `logs/`. A lógica completa está na skill `.claude/skills/fin-corretor/SKILL.md`; leia antes de qualquer análise.

## Como o usuário aciona
- `/fin-analisar <card> <conversa de teste>` → análise, 1ª simulação, proposta de correção, dashboard publicado.
- `/fin-revalidar <card> <nova conversa de teste>` → 2ª simulação, veredito, dashboard publicado.
- Pedidos em texto livre equivalentes ("analisa esse card", "corrigi o card X") seguem o mesmo fluxo.

## Regras do projeto
- Saída só em `logs/`. Depois de cada etapa, regenere `logs/dashboard.html` com o script `gerar_dashboard.py`. Nada é escrito no Notion nem aplicado no Intercom.
- Cards vêm só dos links que o usuário passa; não busque cards por outro critério.
- Nada é alterado no Notion.
- Logs não têm dado pessoal de cliente: o dashboard é publicado para a empresa inteira.
- Toda simulação precisa de uma conversa de teste aberta enviada pelo usuário. Sem ela, cobre e pare.
- Mensagens ao Operator gastam créditos: use o snapshot diário em `cache/` e só pergunte ao Operator o que o snapshot não responde.
- Scripts rodam a partir da raiz do projeto (leem o `.env` daqui).
- Responda em português, direto ao ponto.
