---
description: Mostra os comandos do Fin Corretor
---
Mostre ao usuário, sem rodar nada, os comandos deste projeto:

- `/fin-analisar <link do card>`: análise, simulação antes, correção sugerida e dashboard publicado.
- `/fin-revalidar <link do card>`: simulação depois, veredito e dashboard publicado.
- Vários cards: passe todos no mesmo `/fin-analisar`.
- Dashboard local: `logs/dashboard.html`. Publicado: página `fin-corretor` da skill publicar-interno.

Depois, confira e avise só o que estiver faltando: `.env` com `INTERCOM_TOKEN`, `SUNCO_APP_ID`, `SUNCO_KEY_ID`, `SUNCO_SECRET`, `TEST_USER_EXTERNAL_ID` e `EMAIL_SUPORTE_TESTE`; conectores notion e intercom autenticados (`/mcp`).
