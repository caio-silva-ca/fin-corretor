# Dashboard no Google Apps Script

## Fluxo
1. **Claude Code** — `/fin-analisar <link do card> <conversa de teste>`: análise, simulação antes, proposta de correção; gera `logs/dashboard.html` e publica.
2. **Dashboard (Apps Script)** — você lê o resultado e implementa a correção no Fin.
3. **Claude Code** — `/fin-revalidar <link do card> <nova conversa de teste>`: simulação depois e veredito; republica o dashboard.
4. **Dashboard** — veredito antes × depois.

Nada é escrito no Notion em nenhuma etapa.

## Onde cada coisa mora
| Peça | Onde | Quem mexe |
|---|---|---|
| Cards de correção | Base Atividades (Notion), só leitura | Você |
| Análises e simulações (fonte) | `logs/<card>/*.md` no seu computador | Claude Code |
| Dashboard | `logs/dashboard.html` (gerado) | Claude Code |
| Página publicada | Projeto Apps Script "Artefatos internos" da sua conta, slug `fin-corretor` | Skill `skills-ca:publicar-interno` |

Não existe código Apps Script próprio deste projeto: a publicação usa o web app que a skill `publicar-interno` já mantém (acesso restrito a @contaazul.com, CSP, scanners de segredo e dado pessoal, rodapé de autoria). A URL não muda entre publicações.

## Preparação (uma vez)
1. Ter o plugin `skills-ca` instalado no Claude Code (traz a skill `publicar-interno`).
2. Rodar o doctor da skill e resolver o que faltar: `clasp login` com o e-mail @contaazul.com e o toggle "Google Apps Script API" ligado em https://script.google.com/home/usersettings.
3. Aceitar a política de conteúdo na primeira publicação.
4. Primeira publicação: o agente pergunta antes de criar o slug `fin-corretor`. Depois, só `--update`.

## Limites
- **Só leitura:** a página publicada é estática (a CSP bloqueia `fetch` e formulário). Pedidos de análise são feitos no Claude Code.
- **Atualização sob demanda:** a página muda quando um comando grava log e publica. Leva 2–3 min para propagar.
- **Versões:** cada publicação gasta 1 das ~200 versões do projeto Apps Script. Com vários cards num comando, o agente publica uma vez só, no fim.
- **Empresa inteira:** qualquer pessoa @contaazul.com com o link abre, e não há registro de acesso. Por isso os logs não podem ter dado pessoal de cliente.
- **Navegação:** cada conversa abre dentro da própria página (`#c-<id>`); links externos (card do Notion) abrem em nova aba.
- **Lista no Notion da skill publicar-interno:** a escrita no Notion está bloqueada neste projeto; sincronize essa lista manualmente ou numa sessão fora deste projeto.
