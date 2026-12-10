# Projeto: Fin Corretor

Agente que analisa cards de correção do bot Fin (Cami), reproduz a conversa numa conversa de teste que o próprio agente abre pelo canal real (Zendesk Messaging / Sunshine) e registra tudo em `logs/`. A lógica completa está na skill `.claude/skills/fin-corretor/SKILL.md`; leia antes de qualquer análise.

## Como o usuário aciona
- `/fin-analisar <card>` → análise, 1ª simulação, proposta de correção, dashboard publicado.
- `/fin-revalidar <card>` → 2ª simulação, veredito, dashboard publicado.
- Pedidos em texto livre equivalentes ("analisa esse card", "corrigi o card X") seguem o mesmo fluxo.

## Regras do projeto
- Saída só em `logs/`. Depois de cada etapa, regenere `logs/dashboard.html` com o script `gerar_dashboard.py`. Nada é aplicado no Intercom; no Notion só a nota de card resolvido (ver abaixo).
- Cards vêm só dos links que o usuário passa; não busque cards por outro critério.
- Nada é alterado no Notion, com uma única exceção: quando o veredito da revalidação for **Resolvido**, acrescente ao fim do card uma nota curta no formato `🤖 @hoje @<usuário> → Resolvido. Solução: <1 frase>.` (detalhes na etapa 4 da skill). Não altere propriedades nem outro conteúdo do card.
- Logs não têm dado pessoal de cliente: o dashboard é publicado para a empresa inteira.
- A conversa de teste é aberta pelo agente com `sunco_sim.py abrir`; nunca peça ID de conversa ao usuário. Toda simulação termina com `sunco_sim.py encerrar` (transbordo de teste, não cobrado).
- Mensagens ao Operator gastam créditos: use o snapshot diário em `cache/` e só pergunte ao Operator o que o snapshot não responde.
- Scripts rodam a partir da raiz do projeto (leem o `.env` daqui).
- Responda em português, direto ao ponto.
