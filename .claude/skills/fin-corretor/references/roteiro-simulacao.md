# Roteiro da simulação (no formato de Simulação de Eval)

Antes de escrever, leia a conversa original inteira e responda: **por que o Fin errou?** O roteiro precisa levar o Fin exatamente ao ponto do erro.

## Campos

**Primeira mensagem do cliente** — enviada pelo `sunco_sim.py abrir` logo depois do preâmbulo de identificação ("Como posso ajudar hoje?"). É o texto que abriu a conversa original (ou a pergunta que levou ao erro, se o erro aconteceu depois). Mantenha o jeito de escrever do cliente.

**Instruções de acompanhamento** — 2 a 5 frases curtas cobrindo:
- o que o cliente sabe e o que quer;
- o que ele conta **só se perguntarem** (dados, telas, mensagens de erro);
- como ele se comunica (curto, irritado, manda "não consegui", repete a pergunta);
- o momento-chave da conversa original que precisa se repetir (ex.: "depois da primeira orientação, responde só 'não consegui'").

Exemplo:
> Depois da primeira orientação, responde só "não consegui". Se perguntado, explica em que etapa travou (a opção não aparece na tela).

**Dados injetados** — a simulação usa a conta de teste (a do `EMAIL_SUPORTE_TESTE`), que não tem os dados do cliente real (notas com erro, integração, plano). Liste o que o cliente vai **dizer por mensagem** para substituir esses dados (ex.: "minha nota deu o erro E0039: <texto do erro>"). Diga o risco: ações/data connectors do procedimento vão consultar o usuário de teste e podem devolver outro resultado; se isso desviar a conversa, a simulação fica Inconclusiva.

**Anexos** — se o cliente mandou print e ele é importante para o erro, registre e use `sunco_sim.py send "<texto>" --anexo <URL pública>` (só se o usuário fornecer a URL).

**Ponto de verificação** — qual resposta do Fin decide se o problema continua (ex.: "a resposta depois do 'não consegui'").

## Ao interpretar o cliente
- Siga só o roteiro. Não dê ao Fin informação que o cliente real não daria.
- Não corrija o Fin nem ensine o caminho certo.
- Se o Fin perguntar algo que o roteiro não cobre, responda de forma coerente com o cliente original e registre a improvisação no log.
