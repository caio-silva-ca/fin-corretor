# Modelos dos arquivos de log

## 00-analise.md
```
# <título do card>
Card: <url do card>
Conversa original: <ID> · <data/hora BRT>
Analisado em: <DD/MM/AAAA HH:MM>

## Erro
<o que deu errado, em 1–3 frases>
Localização: <horário BRT, o que o cliente pediu, o que o Fin respondeu, de onde veio (procedimento X passo Y / conteúdo / guidance / workflow)>
Outros sinais na conversa: <lista curta ou "nenhum">

## Causa e alavancas
Alavancas: <lista na ordem Conteúdo, Audiência, Guidance, Procedimento, Fluxo, Não acionável>
Confiança: <Alta|Média|Baixa> — <por quê>
Fontes usadas pelo Fin: <tipo · ID · título> | não identificado

## Guidances e procedimentos que podem estar impactando
| Tipo | ID · nome | Por que impacta | Efeito (ajuda/atrapalha/conflita/falta) |
|---|---|---|---|
Snapshot usado: cache/config-fin-<data>.md

## Roteiro da simulação
Primeira mensagem: "<texto>"
Instruções de acompanhamento: <texto>
Dados injetados: <lista>
Anexos: <lista ou "nenhum">
Ponto de verificação: <qual resposta do Fin decide>

## Critérios de verificação
- [ ] <comportamento certo esperado, vindo do card>
- [ ] <o que NÃO pode acontecer>
Origem dos critérios: <card | confirmado pelo usuário em DD/MM>
```

## 01-simulacao-antes.md e 03-simulacao-depois.md
```
# Simulação <antes|depois> — <título do card>
Conversa de teste: <conversa_intercom> (aberta pelo agente via Sunshine) · <DD/MM/AAAA HH:MM>
Preâmbulo de identificação: automático (<N> passos)
Roteiro: igual ao de 00-analise.md | alterado: <o quê e por quê>
<só no depois> Correção implementada: <o que o usuário disse que implementou>

## Transcrição
[HH:MM:SS] CLIENTE: ...
[HH:MM:SS] FIN (<procedimento, se houver>): ...
Encerramento: <6 respostas | resolvido | transbordo do Fin | timeout | cliente sem mais o que dizer> · depois: transbordo de teste (estado no Fin: <estado_fin>)
Improvisos do cliente simulado: <lista ou "nenhum">

## Procedimentos e fontes usados
<procedimentos acionados; fontes do fontes.py>

## Resultado
Problema continua: <Sim | Não | Inconclusivo>
Evidência: <trecho curto e horário>
| Critério | Resultado | Evidência |
|---|---|---|

## Outros problemas encontrados
- <problema · horário · alavanca provável> | nenhum

<só no depois>
## Antes × depois
| Critério | Antes | Depois |
|---|---|---|
Veredito: <Resolvido | Parcial | Não resolvido | Inconclusivo>
Regressões: <lista ou "nenhuma">
```

## 02-correcao.md
```
# Proposta de correção — <título do card>
Gerado em: <DD/MM/AAAA HH:MM> · Base: 00-analise.md + 01-simulacao-antes.md

## Correções
### [<Alavanca>] <criar | ajustar> <guidance | procedimento | skill | artigo | ...>
Onde: <ID · nome, ou "novo">
Atual: <trecho atual, se for ajuste>
Proposto:
<texto pronto para colar / passos do procedimento>
Por quê: <ligação com a causa>

## Critérios de aceite para a simulação depois
- [ ] ...

## Riscos e itens que podem ser afetados
- <guidance/procedimento do mapa> — <efeito possível>
```
