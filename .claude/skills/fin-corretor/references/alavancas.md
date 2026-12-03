# Alavancas de correção da Cami

Definições, sinais e exemplos reais da Base Atividades. Use para decidir a alavanca e para escrever a correção sugerida.

## Conteúdo

**O que é:** a informação que a Cami usou (artigo da Central ou snippet do Fin) não existe, está errada, desatualizada ou tem versões duplicadas conflitantes.

**Sinais:**
- caminho de menu ou nome de botão que não existe mais;
- regra ou valor diferente do produto atual;
- dois artigos/snippets com o mesmo assunto e textos diferentes;
- pergunta legítima sem nenhum conteúdo na Central.

**Não é Conteúdo quando:** o artigo certo existe, está certo e a Cami não usou ou interpretou mal (→ Guidance), ou usou o artigo de outro público (→ Audiência).

**Correção sugerida:** ID e título; trecho atual → texto novo; ou tema e pontos de um artigo novo; ou quais snippets unificar.

**Exemplos:**
- *Caminho que não existe mais (215476784512845)*: a Cami mandou um caminho antigo de importação do plano de categorias. Correção: ajustar o artigo 115008297307 e reescrever o snippet 4803073. Só Conteúdo.
- *Integração Stone (215476727284340)*: a Cami mandou "Habilitar integração" numa conta sem integração, inclusive dentro do procedimento "Status da Integração Bancária". O passo usou conteúdo errado; o procedimento estava certo. Correção real: ajustar 2 artigos com o mesmo texto e revisar snippets. **Só Conteúdo** — classificar como Procedimento foi erro da versão anterior.

## Audiência

**O que é:** o conteúdo está certo, mas para outro público. A Cami entregou ao cliente uma regra que não vale para ele.

**Sinais:** parceiro (Conta Azul Mais / Plano Exclusivo) recebendo regra do Conta Azul Pro; cliente de um plano recebendo regra de outro.

**Correção sugerida:** ID do conteúdo e qual público deve ou não deve recebê-lo; se faltar conteúdo para o público certo, some Conteúdo.

**Artigo × snippet no WhatsApp:** todo artigo tem uma versão em snippet, com o mesmo título, habilitada para os canais do WhatsApp. Por isso artigo sem audiência de WhatsApp é o esperado, não erro. Antes de propor "levar o artigo X ao WhatsApp", procure um snippet com o mesmo título do artigo (`search_articles`/fontes do `fontes.py`/snapshot/Operator):
- se existir: não proponha levar o artigo ao WhatsApp; confira só se o snippet tem as audiências certas e o mesmo texto do artigo;
- se não existir: proponha levar o artigo ao WhatsApp (ou criar o snippet), como antes.

**Exemplo:**
- *Pró rata (215476699895607)*: a Cami respondeu a uma parceira com as regras de cancelamento do Pro ("assinar 3 licenças e cancelar 2"). Os artigos do Pro chegam a parceiros. Alavancas: Audiência + Conteúdo (exceção de parceiro) + Guidance.

## Guidance

**O que é:** comportamento da Cami que vale para qualquer assunto. O conteúdo estava disponível; o problema foi como ela usou.

**Sinais:**
- respondeu termo ambíguo sem perguntar o que o cliente quer;
- ignorou dado que o cliente já deu (ID, print, dúvida dita antes);
- deu resposta que contradiz a anterior sem dizer o que mudou;
- prometeu prazo, valor ou condição que não controla;
- repetiu a mesma orientação depois de o cliente mostrar que não funciona;
- perguntou "Como posso te ajudar?" quando o cliente já tinha dito.

**Correção sugerida:** texto pronto para colar, no imperativo, com gatilho e comportamento. Ex.: "Quando o cliente usar 'conciliação das notas', pergunte se ele quer importar as notas ou conferir diferenças antes de responder."

**Exemplos:**
- *NFS-e Padrão Nacional (215476706620302)*: o artigo já existia. Correções: Guidance para desambiguar "conciliação das notas"; Guidance para confirmar número de 8 dígitos em vez de ignorar; não contradizer resposta anterior.
- *Conta Azul Mais teste (215476724599068)*: a Cami confundiu convite de teste com contrato recorrente. Correções: artigo novo (Conteúdo) + Guidance para perguntar se o parceiro quer que o cliente teste ou quer pagar por ele + não prometer "30 dias". A versão anterior marcou só Conteúdo e perdeu a Guidance.

## Procedimento

**O que é:** o erro foi causado por algo do procedimento: o gatilho, a instrução de um passo, uma condição ou o tratamento do retorno de uma ação.

**Sinais:**
- procedimento acionado para assunto que não é dele, ou não acionado quando deveria;
- o texto errado está escrito na instrução do passo;
- ação voltou vazia/erro e o passo não trata esse caso;
- o procedimento encerra antes de confirmar se resolveu;
- falta uma pergunta de triagem num passo.

**Não é Procedimento quando:** a resposta errada saiu dentro do procedimento, mas veio de conteúdo consultado (→ Conteúdo/Audiência/Guidance).

**Correção sugerida:** nome do procedimento, passo, instrução ou condição nova.

**Exemplos:**
- *NF - Erros V3 (215476701388873)*: a ação "NF - Busca erro NF V3" voltou vazia e, no passo continuar_anlise.4.1.1, a Cami disse "não encontrei nota com erro", ignorando o print. Correção: no passo, se a ação voltar vazia e o cliente mandou print ou texto do erro, usar o erro informado.
- *Bater saldo (215476867530589)*: no procedimento "Bater Saldo por arquivos", perguntar se o cliente encontrou a diferença antes de encerrar; antes do link, perguntar se há conciliações pendentes e o tipo de integração. Também houve Conteúdo (artigo 44330665248909) e Guidance (entender antes de responder).

## Fluxo

**O que é:** regras e workflows fora do Fin que controlam o caminho da conversa.

**Sinais:**
- transbordo imediato por regra (ex.: "Temas críticos") antes de a Cami tentar ajudar;
- transbordo para o time errado;
- cliente preso em botões reenviados;
- validação que não aceita o dado em texto livre;
- mensagem fora do horário errada;
- `operator_workflow_event` / Custom Bot envolvido.

**Correção sugerida:** regra/workflow afetado e o comportamento esperado.

**Exemplos:**
- *MFA (215476802180515)*: "troquei de celular e não gero o código" caiu na regra "Temas críticos" e transbordou na hora; o cliente ficou 31 min nos botões Sim/Não sei porque digitou o ID em texto livre. Sem ajuste de conteúdo (artigos de 2FA atualizados). Alavanca: Fluxo.
- *Pró rata*: a Cami encaminhou cancelamento de parceiro para Renovações, mas desde 09/10 é dos Gerentes de Parceria. Fluxo (destino do transbordo).

## Não acionável

**O que é:** a Cami não tinha como acertar com a configuração atual.

- **Limitação do produto:** ex.: cliente explicou o caso em áudio e a Cami não processa áudio.
- **Decisão de negócio pendente:** a regra ainda não foi definida (ex.: "se o lote pode ficar abaixo de 3 está em aberto, aguardando o Leonardo").

**Correção sugerida:** a limitação ou a decisão, quem precisa decidir (se o card disser) e o que pode ser feito enquanto isso (ex.: Guidance para pedir que o cliente escreva em texto).
