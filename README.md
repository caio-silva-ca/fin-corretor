# Fin Corretor (Claude Code)

## Instalação
1. Abra a pasta no VS Code com a extensão do Claude Code.
2. `cp .env.example .env` e preencha `INTERCOM_TOKEN` (token de um app privado do Intercom com leitura e escrita de conversas).
3. No Claude Code, rode `/mcp` e autentique **notion** e **intercom** (OAuth).
4. Teste: `python3 .claude/skills/fin-corretor/scripts/intercom_sim.py check <ID de uma conversa de teste aberta>`.

- Abra uma conversa de teste com o Fin (ex.: Messenger com um usuário de teste) e copie o ID.
- `/fin-analisar <link do card> <ID da conversa de teste>`
- Implemente a correção sugerida em `logs/<card>/02-correcao.md`.
- Abra outra conversa de teste e rode `/fin-revalidar <link do card> <novo ID>`.

## Dashboard
Publicação no Apps Script: ver `docs/apps-script.md`.
Abra `logs/dashboard.html` no navegador. Ele é regenerado a cada etapa; para gerar manualmente: `python3 .claude/skills/fin-corretor/scripts/gerar_dashboard.py`.

## Estrutura
- `.claude/skills/fin-corretor/` — instruções, referências (alavancas, roteiro, modelos de log) e scripts.
- `logs/<data>_<card>_<conversa>/` — `00-analise`, `01-simulacao-antes`, `02-correcao`, `03-simulacao-depois` e `raw/`.
- `cache/` — snapshot diário de guidances e procedimentos (economiza créditos do Operator).
- `.claude/settings.json` — bloqueia ferramentas de escrita no Notion e `apply_proposals` no Intercom.
