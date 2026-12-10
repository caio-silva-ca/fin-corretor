# Fin Corretor (Claude Code)

## Instalação
1. Abra a pasta no VS Code com a extensão do Claude Code.
2. `cp .env.example .env` e preencha: `INTERCOM_TOKEN` (app privado do Intercom com leitura e escrita de conversas e contatos), as credenciais da Conversations API do Zendesk (`SUNCO_*`), `TEST_USER_EXTERNAL_ID` e `EMAIL_SUPORTE_TESTE`.
3. No Claude Code, rode `/mcp` e autentique **notion** e **intercom** (OAuth).
4. Confira as duas configurações de produção abaixo.
5. Teste: `python3 .claude/skills/fin-corretor/scripts/sunco_sim.py abrir "Oi, preciso da 2ª via do boleto"` e depois `python3 .claude/skills/fin-corretor/scripts/sunco_sim.py encerrar`.

## Configurações de produção (uma vez)
- **Gatilho no Zendesk, no topo da lista.** Condições: Ticket é Criado; Tags contém `qa_fin`. Ações: Atribuído = você (ou um agente de QA); Sessão de mensagens = Encerrar sessão; Status = Resolvido; Adicionar tags `qa_fin_isolado`. Ele tira da fila os tickets do transbordo de teste.
- **Audiência de teste no Fin** com a marca `Conta Azul (Fin default)`, que é a marca que as conversas abertas pela API recebem.

## Uso
- `/fin-analisar <link do card>`: análise, simulação antes, correção sugerida e dashboard. A conversa de teste é aberta pelo agente.
- Implemente a correção sugerida em `logs/<card>/02-correcao.md`.
- `/fin-revalidar <link do card>`: simulação depois e veredito.

## Como a simulação funciona
`sunco_sim.py` abre uma conversa nova a cada simulação (recria o usuário `qa-fin-simulacao` na Sunshine), passa o controle ao Fin, cumpre o preâmbulo de identificação da conta de teste e envia a primeira mensagem do roteiro. No fim, `encerrar` pede um atendente (e, se o Fin oferecer "Seguir para a fila" ou "Abrir chamado", escolhe sempre "Seguir para a fila"): é uma escalação comum, que o Fin não cobra, e o gatilho do Zendesk isola o ticket. Se o estado no Fin não for `Escalated`, o script avisa que a conversa pode ser cobrada.

Limitações conhecidas: as conversas entram com canal `api:conversations` e marca `Conta Azul (Fin default)`, não com a marca do widget; a conta de teste não tem telefone (a tag `autenticacao_falha_telefone_vazio` aparece).

## Dashboard
Publicação no Apps Script: ver `docs/apps-script.md`.
Abra `logs/dashboard.html` no navegador. Ele é regenerado a cada etapa; para gerar manualmente: `python3 .claude/skills/fin-corretor/scripts/gerar_dashboard.py`.

## Estrutura
- `.claude/skills/fin-corretor/` — instruções, referências (alavancas, roteiro, modelos de log) e scripts (`sunco_sim.py` simula; `intercom_sim.py` faz `dump` e `transcript`).
- `logs/<data>_<card>_<conversa>/` — `00-analise`, `01-simulacao-antes`, `02-correcao`, `03-simulacao-depois` e `raw/`.
- `cache/` — snapshot diário de guidances e procedimentos e o estado da simulação atual (`simulacao-atual.json`).
- `.claude/settings.json` — bloqueia ferramentas de escrita no Notion e `apply_proposals` no Intercom.
