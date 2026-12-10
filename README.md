# Fin Corretor

Agente do Claude Code que corrige o **Fin** (a Cami) a partir de **cards de correção** do Notion. Para cada card, ele analisa o erro, reproduz a conversa numa **conversa de teste** que ele mesmo abre pelo canal real (Zendesk Messaging / Sunshine), propõe a correção e, depois que você implementa, roda a simulação de novo para dizer se o erro foi resolvido. É usado pela equipe de autoatendimento da Conta Azul.

> **Status:** pronto para uso. A simulação pelo canal real (Sunshine) já está no `main`. Para começar, veja [Como começar](#como-começar).

## Em resumo

Tudo acontece numa conversa com o Claude Code, sem tela nova e sem programação:

1. **Analisar.** Você passa o link do card. O Claude lê o card e a conversa original no Intercom, descobre o que o Fin respondeu de errado e escolhe a **alavanca** da correção: Conteúdo, Audiência, Guidance, Procedimento, Fluxo ou Não acionável. Também mapeia as guidances e os procedimentos que podem estar influenciando a resposta.
2. **Simular antes.** O Claude abre uma conversa de teste, faz o papel do cliente seguindo um roteiro escrito a partir do card e registra se o problema continua.
3. **Propor a correção.** Sai um texto pronto para colar (guidance, ajuste de procedimento, artigo ou snippet), com critérios de aceite e riscos.
4. **Revalidar.** Depois que você implementa, o Claude roda o mesmo roteiro e dá o veredito: Resolvido, Parcial, Não resolvido ou Inconclusivo.
5. **Acompanhar no dashboard.** A cada etapa, o `logs/dashboard.html` é regenerado e publicado para a empresa inteira.

## Como funciona

Não há aplicação nem servidor. Tudo roda como uma skill do Claude Code, na sessão de quem dispara. A lógica completa está em [.claude/skills/fin-corretor/SKILL.md](.claude/skills/fin-corretor/SKILL.md).

Cada card passa por quatro etapas, sempre registradas em `logs/<data>_<card>_<conversa>/`:

| Etapa | Arquivo | Quando roda |
|---|---|---|
| 1. Análise | `00-analise.md` | você passa o link do card |
| 2. Simulação antes | `01-simulacao-antes.md` | logo após a análise |
| 3. Proposta de correção | `02-correcao.md` | logo após a simulação antes |
| 4. Simulação depois | `03-simulacao-depois.md` | você avisa que implementou |

### A simulação

O `sunco_sim.py` abre uma conversa nova a cada simulação (recria o usuário `qa-fin-simulacao` na Sunshine), passa o controle ao Fin, cumpre o preâmbulo de identificação da conta de teste e envia a primeira mensagem do roteiro. O Claude conduz o cliente com `send` até o Fin responder 6 vezes, resolver, transbordar ou o cliente não ter mais o que dizer.

No fim, o `encerrar` pede um atendente. Se o Fin oferecer "Seguir para a fila" ou "Abrir chamado", escolhe sempre "Seguir para a fila". É uma escalação comum, que o Fin não cobra, e o gatilho do Zendesk isola o ticket. Se o estado no Fin não for `Escalated`, o script avisa que a conversa pode ser cobrada.

Limitações conhecidas: as conversas entram com canal `api:conversations` e marca `Conta Azul (Fin default)`, não com a marca do widget; a conta de teste não tem telefone (a tag `autenticacao_falha_telefone_vazio` aparece).

### Regras que não mudam

- **Cards:** só os links que você passar. O agente nunca busca cards por conta própria.
- **Sem escrita nos sistemas de origem:** nada é aplicado no Intercom. No Notion, a única escrita permitida é a nota curta de "Resolvido" na revalidação (ver a skill).
- **Sem dado pessoal nos logs.** O dashboard é publicado para a empresa inteira: nada de nome, e-mail, telefone, CPF/CNPJ, ID de empresa ou print de cliente. O preâmbulo de identificação do teste também não vai para o log.
- **Uma simulação por vez, sempre encerrada**, mesmo quando der erro no meio.
- **Créditos do Operator:** o agente usa o snapshot diário em `cache/` e só pergunta ao Operator o que o snapshot não responde.

## Comandos

| Comando | O que faz | Exemplo |
|---|---|---|
| `/fin-analisar <link do card>` | Etapas 1 a 3: análise, simulação antes e proposta de correção, com o dashboard publicado. Aceita vários cards no mesmo comando. | `/fin-analisar https://www.notion.so/...` |
| `/fin-revalidar <link do card>` | Etapa 4: simulação depois, veredito antes × depois e dashboard republicado. | `/fin-revalidar https://www.notion.so/...` |
| `/fin-ajuda` | Mostra os comandos e confere o que falta no ambiente. | `/fin-ajuda` |

Pedidos em texto livre equivalentes ("analisa esse card", "corrigi o card X") seguem o mesmo fluxo.

## Como começar

1. Clone o repositório e abra a pasta no VS Code com a extensão do Claude Code:

   ```
   git clone https://github.com/caio-silva-ca/fin-corretor.git
   ```

2. Prepare o computador e a conta, como em [Pré-requisitos](#pré-requisitos).
3. Teste a simulação (o `encerrar` fecha a conversa de teste):

   ```
   python3 .claude/skills/fin-corretor/scripts/sunco_sim.py abrir "Oi, preciso da 2ª via do boleto"
   python3 .claude/skills/fin-corretor/scripts/sunco_sim.py encerrar
   ```

4. Rode `/fin-analisar` com o link de um card.
5. Implemente a correção sugerida em `logs/<card>/02-correcao.md` e rode `/fin-revalidar` com o mesmo link.

Para receber as atualizações da skill, rode `git pull` na pasta.

**Os logs ficam só no seu computador.** `logs/` e `cache/` estão no `.gitignore`. O que compartilha o resultado com a equipe é o dashboard publicado ([docs/apps-script.md](docs/apps-script.md)).

## Estrutura

```
CLAUDE.md                          regras do projeto e como o usuário aciona o agente
docs/apps-script.md                publicação do dashboard no Apps Script
.claude/skills/fin-corretor/       SKILL.md, referências e scripts
  references/alavancas.md          as alavancas e exemplos reais
  references/mapa-config.md        como mapear guidances e procedimentos
  references/roteiro-simulacao.md  como escrever o roteiro da simulação
  references/modelos-log.md        modelos dos arquivos de log
  scripts/sunco_sim.py             abre, conduz e encerra a simulação (Sunshine)
  scripts/intercom_sim.py          lê conversas do Intercom (dump e transcript)
  scripts/fontes.py                lista as fontes que o Fin usou numa conversa
  scripts/gerar_dashboard.py       gera o logs/dashboard.html
.claude/commands/                  /fin-analisar, /fin-revalidar e /fin-ajuda
.claude/hooks/                     dica de início e conferência do .env
.claude/settings.json              permissões e bloqueio de escrita no Notion e no Intercom
logs/                              uma pasta por card, com 00 a 03 e raw/ (fora do git)
cache/                             snapshot diário de guidances e procedimentos e o estado da simulação atual (fora do git)
```

## Pré-requisitos

- Claude Code aberto na pasta do repositório.
- **Python 3.** Os scripts usam só a biblioteca padrão, sem dependências para instalar.
- **Conectores `notion` e `intercom`** autenticados. No Claude Code, rode `/mcp` e autentique os dois (OAuth).
- **Um arquivo `.env`** na raiz (já ignorado pelo git) com:

  ```
  INTERCOM_TOKEN=...          # app privado do Intercom, com leitura e escrita de conversas e contatos
  SUNCO_APP_ID=...            # credenciais da Conversations API do Zendesk
  SUNCO_KEY_ID=...
  SUNCO_SECRET=...
  TEST_USER_EXTERNAL_ID=...   # usuário de teste
  EMAIL_SUPORTE_TESTE=...     # e-mail da conta de teste
  ```

  O hook de início avisa quais variáveis estão faltando.
- **Duas configurações de produção, feitas uma vez:**
  - **Gatilho no Zendesk, no topo da lista.** Condições: Ticket é Criado; Tags contém `qa_fin`. Ações: Atribuído = você (ou um agente de QA); Sessão de mensagens = Encerrar sessão; Status = Resolvido; Adicionar tag `qa_fin_isolado`. Ele tira da fila os tickets do transbordo de teste.
  - **Audiência de teste no Fin** com a marca `Conta Azul (Fin default)`, que é a marca que as conversas abertas pela API recebem.
- **Para publicar o dashboard:** o plugin `skills-ca` (skill `publicar-interno`) com o `clasp` logado na conta @contaazul.com. O passo a passo está em [docs/apps-script.md](docs/apps-script.md).
