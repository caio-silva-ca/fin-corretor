---
name: fin-corretor
description: Analisa cards de correção do bot Fin (Cami) indicados pelo usuário no Claude Code, reproduz a conversa vinculada numa conversa de teste aberta via API do Intercom, registra se o problema continua e propõe a correção (guidance, procedimento/skill ou ajuste em item existente) em arquivos de log. Depois que o usuário implementa, roda a segunda simulação para confirmar. Use SEMPRE que o usuário passar um link de card do Notion para analisar, pedir "simula esse card", "roda a primeira simulação", "corrigi o card X", "roda a revalidação", "o erro foi resolvido?", ou usar /fin-analisar e /fin-revalidar.
---

# Fin Corretor

Fluxo por card, sempre registrado em `logs/`:

| Etapa | Arquivo | Gatilho |
|---|---|---|
| 1. Análise | `00-analise.md` | usuário passa o link do card + conversa de teste |
| 2. Simulação antes | `01-simulacao-antes.md` | logo após a análise |
| 3. Proposta de correção | `02-correcao.md` | logo após a simulação antes |
| 4. Simulação depois | `03-simulacao-depois.md` | usuário avisa que corrigiu + nova conversa de teste |

## Regras que nunca mudam

- **Só leitura no Notion e no Intercom**, exceto a nota de card resolvido (etapa 4, passo 4). Não muda nenhuma propriedade, não aplica proposal do Operator, não edita artigo. A saída é arquivo em `logs/`, o dashboard publicado e, só quando o caso for resolvido, essa nota no card.
- **Cards:** só os links que o usuário passar no Claude Code. Nunca busca nem filtra cards por conta própria.
- **Sem dado pessoal nos logs.** O dashboard é publicado para a empresa inteira. Nunca grave nome, e-mail, telefone, CPF/CNPJ, ID de empresa, ID de nota ou print do cliente. Use "cliente"; no roteiro, nomes fictícios. Trechos de mensagens do cliente só se não tiverem dado pessoal (troque por [removido] se tiverem).
- **Conversa de teste é do usuário.** Cada simulação exige uma conversa aberta, com o Fin ativo, criada pelo usuário. Se ele pedir uma simulação sem enviar o ID, **cobre o ID e pare**. Nunca reuse a conversa da simulação anterior nem a conversa original do cliente.
- **Nunca invente** ID, URL, nome de guidance ou procedimento. Se não achou, escreva "não encontrado".
- Horários em Brasília (UTC−3).
- Critérios de sucesso vêm do card. Se o card não diz o que é o comportamento certo, **pergunte antes** de escrever os critérios.

## Pasta do card

`logs/<AAAA-MM-DD>_<slug-do-titulo>_<id-conversa-original>/` com `raw/` para JSON bruto.
Se a pasta do card já existir, reutilize (nunca sobrescreva `01-simulacao-antes.md`; um novo "antes" vira `01b-...`).

## Etapa 1 — Análise (`00-analise.md`)

1. `notion-fetch` do card: título, erro descrito, o que humanos já fizeram, ID(s) da conversa (título, corpo ou links `app.intercom.com/.../conversation/<ID>`).
2. Conversa original no Intercom: `fetch` (`conversation_<ID>`); se houver `ai_agent_event`, `get_conversation`, salve em `raw/original.json` e rode `python3 .claude/skills/fin-corretor/scripts/fontes.py raw/original.json`.
   - `ai_agent_workflow_started/finished` dão o nome real do procedimento. Ignore o atributo `procedimento_acionado`.
   - `operator_workflow_event` e `custom_action_*` fora de procedimento são evidência de Fluxo, não de procedimento.
3. Identifique o erro e a causa com a cascata de alavancas de `references/alavancas.md` (Conteúdo, Audiência, Guidance, Procedimento, Fluxo, Não acionável). Verifique os artigos citados (`search_articles` / `get_article`) antes de concluir Conteúdo.
4. **Mapeie guidances e procedimentos que podem estar impactando** — ver `references/mapa-config.md`. Use o snapshot do dia em `cache/` se existir; senão, peça ao Operator (somente leitura) e salve o snapshot.
5. Escreva o **roteiro da simulação** como uma Simulação de Eval — ver `references/roteiro-simulacao.md`: primeira mensagem, instruções de acompanhamento (o que o cliente sabe, o que conta se perguntarem, como fala) e os dados que o usuário de teste não tem e precisam ser contados na mensagem.
6. Escreva os **critérios de verificação** (o que significa "o problema continua"), a partir do card.

Use o modelo de `references/modelos-log.md`.

## Etapa 2 — Simulação antes (`01-simulacao-antes.md`)

1. `python3 .claude/skills/fin-corretor/scripts/intercom_sim.py check <conv_teste>`. Se não estiver `open`, ou se já houver humano atribuído, pare e peça outra conversa.
2. Você interpreta o cliente simulado seguindo **só** o roteiro de `00-analise.md`. Para cada turno:
   `python3 .claude/skills/fin-corretor/scripts/intercom_sim.py send <conv_teste> "<mensagem>"`
   - Leia `partes_novas` e decida a próxima fala pelas instruções de acompanhamento, sem ajudar o Fin além do que o cliente real faria.
   - `parada = timeout_sem_resposta`: rode `wait` uma vez; se continuar sem resposta, registre e encerre.
   - `parada = transbordo`: registre e encerre.
3. Encerre quando: o Fin tiver respondido **6 vezes**, resolver, transbordar, ou o cliente simulado não tiver mais o que dizer.
4. `dump` para `raw/simulacao-antes.json` e rode `fontes.py` nele para ver as fontes usadas.
5. Registre: transcrição, procedimentos/fontes usados, **Problema continua? Sim / Não / Inconclusivo** com evidência (trecho e horário), e **Outros problemas encontrados** (mesmos sinais de erro da análise: contradição, loop, ignorar dado dado pelo cliente, promessa de prazo, conteúdo errado, transbordo indevido).
   - Inconclusivo quando a simulação não chegou ao ponto do erro (ex.: o Fin seguiu outro caminho por causa do usuário de teste). Explique o porquê e o que mudar no roteiro.

## Etapa 3 — Proposta de correção (`02-correcao.md`)

Com a análise e a simulação antes. Para cada alavanca, uma ação concreta:
- **Guidance nova:** texto pronto para colar, no imperativo, com gatilho ("Quando o cliente...") e comportamento esperado. Diga se conflita com alguma guidance existente do mapa.
- **Ajuste em guidance existente:** nome/ID, trecho atual → texto novo.
- **Procedimento/skill novo:** nome, gatilho (quando deve e quando não deve acionar), passos, condições, ações/data connectors necessários, quando transbordar.
- **Ajuste em procedimento existente:** nome/ID, passo, instrução ou condição atual → nova.
- **Conteúdo / Audiência / Fluxo / Não acionável:** como em `references/alavancas.md`.
- **Critérios de aceite** para a simulação depois (vêm dos critérios da etapa 1, atualizados).
- **Riscos:** o que a correção pode quebrar em outros assuntos (olhe o mapa de config).

Ao final, diga no chat: "Quando implementar, me avise com o card e uma nova conversa de teste aberta."

## Etapa 4 — Simulação depois (`03-simulacao-depois.md`)

Só quando o usuário avisar que implementou **e** enviar uma nova conversa de teste aberta (sem o ID, cobre e pare).
1. Leia `00-analise.md` e `02-correcao.md` da pasta do card. Pergunte o que de fato foi implementado se diferir da proposta, e registre.
2. Rode a simulação com **o mesmo roteiro** da etapa 2 (mesma primeira mensagem e mesmas instruções). Mude o roteiro só se o usuário pedir; nesse caso registre a mudança.
3. Registre no mesmo formato da etapa 2, mais a comparação **antes × depois** por critério de aceite e o veredito: **Resolvido / Parcial / Não resolvido / Inconclusivo**, além de regressões ou problemas novos.
4. **Card resolvido → atualize o card no Notion.** Quando o veredito for **Resolvido** (inclusive quando o usuário decidir considerar como resolvido), acrescente ao **fim do corpo do card** (`notion-update-page`, inserindo conteúdo; nada de apagar ou reescrever o que existe, nem mexer em propriedades) uma única linha neste formato:
   `🤖 <mention-date start="AAAA-MM-DD"/> <mention-user url="user://<id do usuário>"/> → Resolvido. Solução: <o que foi feito, em uma frase>.`
   - O emoji 🤖 é obrigatório. A data é a de hoje (menção de data) e o usuário é quem pediu a revalidação (menção de pessoa; descubra o ID com `notion-get-self`/`notion-get-users`, nunca invente).
   - Texto sempre curto e objetivo, uma frase: diga só o que resolveu (ex.: "Adicionado novo cenário ao procedimento para desambiguar problemas de MFA."). Sem histórico, sem lista de tudo que foi proposto, sem dado pessoal.
   - Só para **Resolvido**. Parcial, Não resolvido e Inconclusivo não escrevem no card. Não duplique: se o card já tiver uma nota 🤖 igual, não escreva de novo. Mostre ao usuário o texto escrito no relatório do chat.

## Dashboard

Depois de gravar qualquer arquivo de log (etapas 1 a 4), rode:
`python3 .claude/skills/fin-corretor/scripts/gerar_dashboard.py`
Ele regenera `logs/dashboard.html` com todas as conversas: página inicial com a situação de cada etapa e uma página por conversa (`#c-<id>`) com análise (sem a Localização do erro), simulação antes, correção sugerida e simulação depois. Para o veredito aparecer, mantenha exatamente as linhas `Problema continua: Sim|Não|Inconclusivo` (01) e `Veredito: Resolvido|Parcial|Não resolvido|Inconclusivo` (03); simulação não executada leva `STATUS: NÃO EXECUTADA`. No 03, uma linha `STATUS: <texto>` (sem veredito) mostra esse texto como status do Depois (ex.: `STATUS: skill em teste`, a pedido do usuário).

**Erro que não ocorre na simulação antes:** quando o 01 der `Problema continua: Não`, grave logo depois da etapa 3 um `03-simulacao-depois.md` com `STATUS: Corrigido anteriormente` e uma linha explicando (conversa de teste do antes e por que o erro já não acontece). O dashboard mostra esse status em verde no Depois. Se o usuário depois implementar as correções de reforço e pedir `/fin-revalidar`, a simulação depois substitui esse arquivo.

## Publicação no Apps Script

Ao final de cada `/fin-analisar` ou `/fin-revalidar` que gravou algum log, gere o dashboard e publique com a skill `skills-ca:publicar-interno`:
- slug fixo `fin-corretor`, título "Correções do Fin";
- primeira vez: `publish logs/dashboard.html fin-corretor "Correções do Fin"` (confirme com o usuário antes);
- demais vezes: `publish --update logs/dashboard.html fin-corretor "Correções do Fin"`.
Siga todas as regras daquela skill (doctor, política de conteúdo, gates de PII e segredo). Exceção: a escrita no Notion está bloqueada neste projeto (`.claude/settings.json`), então a sincronização da lista do publicar-interno no Notion não roda aqui; avise o usuário na primeira publicação e quando o título mudar. Se um gate de dado pessoal disparar, **não use a flag de liberação**: corrija o log que tem o dado e gere de novo. Com vários cards no mesmo comando, publique uma vez só, no fim (cada publicação gasta uma versão do Apps Script). Não publique se nenhum log foi gravado.

## Relatório no chat

Curto: card, alavancas, veredito da simulação e o link `logs/dashboard.html#c-<id>`. Com muitos cards, processe um por vez e diga quantos faltam (cada conversa ocupa muito contexto).
