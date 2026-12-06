# Teste local no Windows (4.1.2)

Instale Node.js 22 ou superior (https://nodejs.org/). Baixe e extraia o ZIP da branch main. O chat não depende de npm install, Python, GPU, Docker ou VPS. Clique em **VERIFICAR.bat** para executar a suíte Node, incluindo um servidor HTTP real em pasta temporária, estatísticas do corpus e testes opcionais Python, se disponível. Os testes HTTP não usam nem apagam os dados reais do usuário. Depois clique em **INICIAR.bat** e, quando aparecer a mensagem ELIZA, abra http://127.0.0.1:3000 no navegador. Se a porta estiver ocupada, feche a outra instância ou execute `set PORT=3001` e `node server.js` no CMD; use a nova porta. Para parar, Ctrl+C.

Alternativa no terminal: `npm test`, `npm run smoke`, `npm start`. Não é necessário instalar pacotes npm. A tradução neural é opcional e exige Python, instalação das dependências e download/conversão do modelo em etapa separada (ver 4.1 abaixo). O teste Python utiliza um tradutor simulado, não os pesos. Não exponha o servidor local à Internet. Faça backup de data/local.json se atualizar uma instalação existente.

---

# ELIZA 2.0

Protótipo de uma IA conversacional local em português brasileiro, sem histórias obrigatórias e sem API externa. A primeira implementação web é independente do motor ELIZA 1.0, que permanece no arquivo original e poderá ser integrado posteriormente.

## Executar

Requer Node.js 18 ou superior. Não há dependências externas.

```sh
node server.js
```

Abra http://127.0.0.1:3000. Para executar os testes: `node --test`.

O modo normal é o padrão. O modo romântico oferece afeto e flerte leve; o modo flerte exige confirmação de maioridade na interface. Não há geração de linguagem por LLM: respostas são selecionadas de um repertório local, com correspondência textual e memória simples. A memória é gravada localmente em `data/local.json`; não é criptografada. O servidor é apenas para uso local, não para publicação na internet. O histórico pode ser apagado na interface.

## Motor conversacional 2.1

- 36 intenções com repertório inicial editável em `dialogues.json`.
- Normalização de abreviações, acentos e negações; correspondência por padrões, não compreensão semântica geral.
- Preferências explícitas: `gosto de jazz`, `não gosto de jazz`, `do que eu gosto?`, `esqueça jazz`. A remoção retira a preferência estruturada, não as mensagens históricas; para eliminar ambas, use Apagar memória.
- Continuidade temática curta e estado emocional simulado de resposta, sem atribuir sentimentos reais à IA.
- Três estilos disponíveis na interface: equilibrada, direta e brincalhona; altere respostas e tópicos em `personality.json` e `dialogues.json`.
- A confirmação de maioridade é autodeclarada e não constitui verificação de idade. O flerte é leve e não explícito. O modo escolhido é manual; a frase de limite interrompe a resposta de flerte naquele turno.
- O motor continua baseado em regras e não aprende automaticamente novos diálogos.

Execute `node --test` para testar o motor. O servidor permanece restrito ao computador local.

## Motor 2.2 — associação lexical e conhecimento

- 59 intenções, 346 padrões conversacionais e 147 respostas-base, além de variantes de estilo.
- `matcher.js` indexa padrões e compara grupos de palavras relevantes, com limiar de similaridade e margem entre candidatos. A associação aproximada é limitada a tópicos neutros; não é aplicada a flerte, romance ou frases negadas. Não é um modelo neural nem uma análise semântica geral. O valor de confiança é uma pontuação heurística, não uma probabilidade calibrada.
- `lexicon.json` contém grupos de sinônimos e formas relacionadas, palavras comuns e as intenções habilitadas para associação. Acrescente vocabulário ali sem alterar o motor.
- `knowledge.json` contém 24 perguntas factuais com respostas estáveis, selecionadas por correspondência exata de padrões normalizados. Para perguntas desconhecidas, a ELIZA não inventa fatos.
- As respostas continuam sendo compostas de regras, frases e fatos locais. A escolha de nome em saudações e a continuidade de tópicos são exemplos de composição contextual simples.
- Os modos existentes e o armazenamento local foram mantidos. O reconhecimento de um pedido para parar o flerte tem prioridade sobre um pedido de cantada na mesma mensagem, mas ainda não altera permanentemente o seletor de modo.

Exemplo: `Gostaria de dialogar sobre canções brasileiras` pode ser associado ao tópico música; `Qual é a capital do Brasil?` retorna a informação da base local.

## Motor 2.3 — aprendizado supervisionado

Na interface, clique em **Aprendizado** para ensinar uma associação frase → resposta, ou em **Corrigir resposta** abaixo de uma mensagem da ELIZA. É possível listar, editar (salvando a mesma frase) e excluir associações no modo selecionado. Alterar a frase cria uma nova associação; exclua a antiga se não quiser mantê-la.

As associações são armazenadas em `data/local.json`, com limite de 500 registros. A comparação é exata após normalização de acentos, pontuação e abreviações. Cada modo tem seu próprio repertório aprendido. O flerte exige confirmação autodeclarada de maioridade; os textos personalizados são fornecidos pelo usuário e não passam por verificação factual. Não há aprendizado automático nem treinamento neural. Regras de memória estruturada e pedidos de interrupção do flerte têm prioridade; respostas aprendidas substituem respostas comuns e fatos da base padrão para a frase correspondente. A interface retorna ao modo normal quando reconhece um pedido para interromper o flerte.

**Apagar memória** também apaga as respostas ensinadas. O servidor permanece local. Os arquivos de conhecimento e vocabulário padrão continuam editáveis manualmente; não há editor separado para sinônimos nesta versão.

API local: `POST /api/learn`, `POST /api/learn/list`, `POST /api/learn/remove`. Todas exigem a mesma origem do servidor e JSON; parâmetros `message`, `reply` (para salvar), `mode`, `adult` (para flerte).

## Motor 2.4 — composição modular e memória temática

O módulo `composer.js` usa estruturas editáveis em `composition.json` para combinar saudações, nome informado, estilo de fala, perguntas temáticas e preferências explicitamente registradas. Há 14 tópicos configurados; preferências são associadas por vocabulário exato normalizado e apenas quando positivas e pertinentes. A seleção evita repetir respostas recentes. Fatos, respostas ensinadas e flerte continuam intactos; o compositor não gera texto livre nem realiza inferência semântica. As respostas compostas são identificadas na interface.

Pergunte `Sobre o que já conversamos?` para consultar os tópicos registrados neste modo. O resumo usa uma contagem de ocorrências de intenções temáticas reconhecidas e a última ocorrência, não o conteúdo bruto das mensagens. Os dados são separados por modo e persistem no mesmo arquivo `data/local.json`; registros anteriores não são reconstruídos. Apagar memória remove tudo, incluindo o índice temático. Não há inferência de interesse a partir da frequência nem retomada automática de assunto antigo. Exemplo: após `gosto de jazz`, diga `vamos falar de música` para obter uma pergunta relacionada à preferência informada.

A composição é baseada em combinações finitas de frases, não em um LLM. A normalização também foi corrigida para não consultar propriedades herdadas do objeto de abreviações.

## Motor 2.5 — classificador neural experimental

Rede densa com entrada binária de palavras normalizadas, 250 entradas, 24 unidades ocultas tanh e 15 saídas softmax, implementada em JavaScript puro com retropropagação. Treinamento determinístico com 196 exemplos únicos por 120 épocas. O modelo pré-treinado fica em `neural-model.json`; não precisa treinar ao iniciar o servidor. Execute `node train-neural.js` para avaliar, ou `node train-neural.js --write` para substituir o modelo após editar `neural-data.json` ou os diálogos.

A rede só atua quando o casamento de padrões e a associação lexical falham. Apenas tópicos neutros da lista permitida são elegíveis; há rejeição por vocabulário insuficiente, negação, interrogação, baixa pontuação ou pouca separação entre classes. Regras de memória, respostas ensinadas e conhecimento factual mantêm prioridade. As pontuações softmax não são probabilidades calibradas. O conjunto de avaliação manual tem 20 frases e o modelo obtém 16/20 acertos (rejeição contada como classe desconhecida). É uma avaliação pequena de desenvolvimento, não uma estimativa confiável de generalização; exemplos foram escritos junto ao corpus e podem compartilhar palavras e estruturas. Não há treinamento automático com conversas pessoais, geração livre de texto ou classificador neural de sentimentos nesta versão. O estado emocional anterior continua baseado em regras.

## Motor 2.6 — classificação emocional experimental e continuidade

Uma segunda rede neural independente, com 131 entradas, 16 unidades ocultas e 6 saídas, foi treinada em 75 exemplos por 150 épocas. Reconhece indícios textuais de alegria, tristeza, ansiedade, raiva e cansaço, com classe desconhecida. A classificação exige descrição explícita em primeira pessoa, palavra emocional inicial, concordância entre vocabulário e rede, e rejeita perguntas, negação, sinais mistos e baixa confiança. Não é diagnóstico, não infere o estado mental real nem atribui sentimentos à IA. Respostas emocionais só entram quando as regras, conhecimento e aprendizado não resolvem a mensagem. A etiqueta emocional inferida não é salva como fato pessoal; mensagens, respostas e método continuam no histórico local. O tom da ELIZA permanece uma simulação. Execute `node train-emotion.js` para avaliar ou `node train-emotion.js --write` para gerar novos pesos. Avaliação manual: 18/18, pequena e criada junto do corpus, sem validade clínica.

A rede de intenções recebeu 16 exemplos adicionais direcionados às quatro categorias com rejeições na avaliação anterior. Resultado na avaliação antiga: 20/20; avaliação adicional: 8/8. O conjunto antigo orientou a expansão, portanto não é independente; o adicional é pequeno e também escrito durante o desenvolvimento. Não há treinamento automático. A continuidade agora reconhece pedidos explícitos de prosseguimento, inclusive com interrogação, e encerra o tópico quando a resposta cai no fallback. A interface identifica respostas por classificação neural e classificação emocional experimental.

## Motor 2.7 — memória episódica explícita e referências

- `Lembre que terminei meu projeto` guarda o texto fornecido pelo usuário, sem verificar sua veracidade. `O que pedi para lembrar?` consulta os cinco registros mais recentes do modo atual. `Esqueça o acontecimento terminei meu projeto` remove a associação exata normalizada. Há até 100 registros no total, separados por modo; duplicatas são atualizadas. A data gravada indica o registro, não quando o evento ocorreu. Não há extração automática de acontecimentos nem inferência de datas.
- `O que eu disse antes?` e `Qual foi sua última resposta?` citam somente o turno imediatamente anterior, se estiver no mesmo modo. Não há busca semântica em todo o histórico.
- O módulo `conversation.js` e o vocabulário `conversation.json` fornecem perguntas encadeadas para oito tópicos. Fragmentos exatos reconhecidos, como `Minecraft` após `vamos falar de jogos`, recebem uma pergunta específica sem virar preferência permanente. Regras, conhecimento e respostas aprendidas mantêm prioridade sobre o encadeamento. Os comandos explícitos de memória episódica têm prioridade sobre o repertório aprendido.
- O painel **Como lembrar** explica os comandos. A exclusão individual de um acontecimento não apaga a mensagem original no histórico; **Apagar memória** remove o estado todo. Dados locais não são criptografados.
- O servidor rejeita mensagens sem caracteres normalizáveis com HTTP 400 e restaura o estado em memória se a gravação de uma conversa ou reset falhar.

A memória é compatível com arquivos locais anteriores: os registros são criados sob demanda. Não há geração gramatical livre, nem ampliação de dados neurais nesta versão.

## Motor 2.8 — gramática controlada e repertório ampliado

O módulo `grammar.js` com dados em `grammar.json` reconhece um subconjunto explícito de declarações em primeira pessoa sobre aprender, criar, conhecer, ler, praticar e tocar. Gera uma reflexão em segunda pessoa de tratamento (você, verbo na terceira pessoa), com concordância de artigo, substantivo e adjetivo a partir de formas cadastradas. Exemplos: `quero criar duas personagens novas`, `estou aprendendo Python` e `quero conhecer um país diferente`. O motor gera perguntas de continuidade e registra o tópico reconhecido. São 570 formas nominais distintas, não frases livres; negações, perguntas, formas incompatíveis e estruturas fora do vocabulário são rejeitadas pelo módulo. As respostas ensinadas, memória e conhecimento preservam sua prioridade. A gramática não é um analisador geral da língua nem um corretor ortográfico.

O repertório agora contém 75 intenções, 426 padrões e 195 respostas-base (sem contar variantes). Foram acrescentados assuntos cotidianos, criatividade, brincadeiras, romance e flerte leve, com as restrições existentes. A ampliação não alterou os pesos neurais; novas intenções entram por regras. Execute `node --test` para verificar as regressões.

## Motor 2.9 — laboratório de linguagem probabilística

O módulo `language.js` aprende frequências de transições de trigramas a partir de 66 frases originais em `language-corpus.json`, distribuídas em cinco temas. Tokeniza palavras, acentos e pontuação, estima a distribuição condicional do próximo token, amostra com temperatura de 0,5 a 1,5 e encerra em marcador de fim. Modelos são separados por tema; romance e flerte leve respeitam os modos existentes, com confirmação autodeclarada de maioridade para flerte. Não utiliza mensagens pessoais, memória ou aprendizado do usuário no treino.

Abra **Laboratório** na interface para gerar uma frase experimental. A opção de novidade rejeita frases idênticas às do corpus e informa se não houver resultado dentro de 40 tentativas limitadas a 40 tokens. Isso não garante correção gramatical, novidade fora do corpus, relevância ou coerência. O laboratório é independente do motor principal e não modifica o histórico. A API local `POST /api/language` recebe `topic`, `mode`, `adult`, `temperature` e `novel`. Para experimentar via terminal em temas normais, execute `node generate-language.js criatividade`.

É um modelo estatístico de sequências, não uma terceira rede neural, Transformer ou LLM. Aumentar o corpus melhora cobertura, mas não garante qualidade. A versão mantém as duas redes neurais e as regras conversacionais anteriores intactas. A interface agora identifica a versão 2.9.

O filtro estrutural do corpus inicial aceita somente sequências de 6 a 20 palavras e uma ocorrência de `pode` ou `podem`. Esse filtro reduz fragmentos e repetições, mas não valida gramática geral; ao editar o corpus com outras estruturas, adapte também o filtro em `language.js`.

## Motor 3.0 — modelo neural de linguagem experimental

O laboratório passa a oferecer um preditor autoregressivo neural de próxima palavra, implementado do zero em JavaScript. São cinco modelos independentes por tema, com janela de três tokens, embeddings de oito dimensões, camada densa tanh de 24 unidades e saída softmax sobre o vocabulário do tema. Os embeddings e pesos são aprendidos por retropropagação e descida de gradiente. Os cinco modelos somam 8907 parâmetros e 721 posições de previsão no corpus de 66 frases, incluindo marcadores de fim. Treinamento determinístico por 90 épocas; pesos incluídos em `neural-language-models.json`. Execute `node train-language-neural.js` para treinar e medir a perda no corpus ou adicione `--write` para salvar os pesos. As métricas são medidas no próprio treino, não em teste independente.

No **Laboratório**, selecione Rede neural ou Trigramas. O endpoint `POST /api/language` aceita o novo campo `model` (`neural` ou `trigram`, padrão de API: trigram). O gerador usa os cinco tokens de maior pontuação, temperatura e filtro estrutural de 6 a 20 palavras, uma ocorrência de pode/podem e pontuação final. A opção de novidade compara somente com o corpus do tema. A rede não usa o índice de trigramas para gerar. Cada tema tem seu próprio vocabulário e pesos; mantêm-se as restrições de romance e flerte leve. Nenhuma conversa pessoal é utilizada no treinamento.

A geração permanece no laboratório: não substitui o motor de chat, não recebe mensagens livres como prompt e não é um Transformer nem um LLM de uso geral. O corpus é muito pequeno e repetitivo; redução da perda demonstra aprendizado do treino, não capacidade de conversação. Saídas podem ser incoerentes ou não atender ao filtro. O modelo não faz afirmações factuais verificadas.

## Motor 3.1 — geração neural condicionada à mensagem

Três modelos separados por modo recebem a média dos embeddings das palavras da mensagem e embeddings dos dois últimos tokens de saída. A rede usa 20 unidades ocultas tanh e softmax, com treinamento de todos os pesos por retropropagação. O corpus editável `conditional-data.json` possui 10 grupos de intenções, 60 mensagens de treino e 20 respostas revisadas (120 pares por combinação dentro do grupo); são 990 posições de previsão, 4624 parâmetros e 45 épocas. Dez mensagens adicionais foram escritas para verificar reconhecimento experimental; não constituem avaliação independente. A perda é medida no treino. Refaça o treinamento com `node train-conditional.js --write`.

No laboratório, selecione **Rede neural condicionada à mensagem** e digite uma mensagem. A associação lexical limita a geração às mensagens próximas do repertório, e a rede recebe as palavras da mensagem a cada passo; a geração livre pode ser incoerente. O tema é identificado automaticamente. O endpoint `/api/language` aceita `model: conditional` e `prompt`. Os outros modelos permanecem disponíveis.

No chat, a opção **Respostas neurais experimentais** habilita o ranking neural de respostas revisadas somente quando a intenção reconhecida pelo motor principal coincide com o grupo experimental. Não envia geração livre ao chat. Memória, fatos, respostas ensinadas, gramática e comandos mantêm precedência. O ranking evita respostas recentes quando possível e o histórico registra a resposta efetivamente apresentada. Os modos são separados; o modo flerte continua condicionado à confirmação autodeclarada. Não há aprendizado automático das conversas nem dependência externa. O modelo é pequeno, sem atenção ou contexto de múltiplos turnos. Não é um LLM geral.

A revisão do condicionamento remove palavras funcionais muito comuns da representação da mensagem e acrescenta paráfrases ao treino. A avaliação de desenvolvimento orientou essa revisão; não é independente. A geração livre pode misturar temas e não recebe aprovação automática. O ranking no chat seleciona apenas respostas cadastradas do grupo reconhecido.

O reconhecimento também normaliza algumas variantes de pedidos de carinho. A geração experimental não exige novidade, e as amostras de avaliação podem reproduzir respostas de treino. A opção no chat continua desativada por padrão.

## Motor 3.2 — continuidade contextual experimental

Quando a opção **Respostas neurais experimentais** estiver ativa, pedidos explícitos de continuidade (`me conta mais`, `continua`) ou de sugestões (`o que você sugere?`) usam até três turnos consecutivos do mesmo modo e tópico, o tópico ativo, a personalidade e uma preferência positiva já informada que corresponda ao vocabulário temático. Referências a termos são limitadas a mensagens exatas do vocabulário. O contexto precisa estar ativo antes do turno; não se faz busca semântica geral no histórico. O módulo não aprende com dados pessoais. As respostas preservam regras de memória, conhecimento, aprendizado e gramática e apenas substituem continuidade ou fallback nesses pedidos explícitos. O ranking anterior também preserva respostas compostas personalizadas e estilos não equilibrados.

O módulo `context-network.js` é uma rede densa 7→10→4 (124 parâmetros) que escolhe uma estratégia: pergunta, sugestão, referência a termo ou referência a preferência. Foi treinada em 144 combinações sintéticas de características, rotuladas por regras de design, por 100 épocas. A acurácia no treino é 100.0%; não demonstra generalização nem compreensão. O arquivo `context-data.json` contém 90 frases e estruturas revisadas distribuídas em 14 temas. O modelo não gera texto livre: seleciona uma estratégia e uma resposta revisada, com interpolação de termos explicitamente conhecidos. A interface identifica essa resposta como continuidade neural experimental. Execute `node train-context.js --write` para regenerar os pesos. Os três modelos condicionados anteriores e o laboratório permanecem disponíveis. O histórico passa a gravar o tópico por turno, sem migração retroativa; o contexto antigo é compatível quando a intenção indica o tópico.

## Motor 3.3 — dataset, editor e treinamento supervisionado

A base condicionada expandida contém 20 grupos, 110 mensagens únicas por grupo, 50 respostas por grupo e 270 combinações de treino (2520 posições de previsão). Inclui dez novos grupos de conversação; os pesos expandidos são usados por padrão no laboratório e no ranking opcional. Os arquivos e pesos 3.1 permanecem como base original. A seleção neural só atua quando a intenção principal coincide. Não é uma coleção de milhares de diálogos reais.

Abra **Dataset** no site para importar, editar, validar e exportar arquivos JSON no formato de grupos `[{intent,mode,prompts,answers}]`. O editor não grava nem treina automaticamente. Use `node dataset-cli.js check arquivo.json` para validar junto da base; `node dataset-cli.js train arquivo.json` para treinar (35 épocas) e gravar o pacote local em `data/conditional-local.json`; reinicie o servidor. Sem arquivo, o treino usa a base expandida. Para restaurar os pesos distribuídos, mova o arquivo local para outra pasta com o servidor desligado e reinicie. O arquivo local é ignorado pelo Git. O limite é de 3.000 combinações e 45.000 posições, com limites adicionais de tamanho e vocabulário; modelos grandes podem consumir bastante CPU. O formato de grupos combina cada mensagem com cada resposta; não representa pares individuais arbitrários. Use apenas conteúdo autorizado e revisado. A validação estrutural não verifica adequação factual, direitos autorais ou conteúdo.

`node dataset-cli.js evaluate` mede reconhecimento lexical no conjunto separado `dataset-evaluation.json`: 20/28 acertos nesta execução, com 0 mensagens idênticas normalizadas excluídas. As frases foram escritas durante o desenvolvimento, podem compartilhar termos com o treino e não constituem avaliação independente da qualidade da geração neural. O arquivo de avaliação não é usado no treinamento. O treino usa apenas dados fornecidos explicitamente, nunca o histórico. A expansão é experimental e preserva as regras e modos existentes.

## Motor 3.4 — personagens locais

No chat, abra **Personagens** para criar ou editar até 20 personagens (incluindo ELIZA). Nome, descrição de apresentação, saudação inicial e perfil são editáveis; a ELIZA original mantém seu nome e não pode ser excluída. Cada personagem tem seu próprio histórico, fatos, preferências, memória temática e episódica, contexto e respostas ensinadas (inclusive separação por modo). Use Aprendizado para configurar repertório específico. A descrição é exibida na apresentação, não interpretada como prompt de personalidade. Os modelos neurais e o repertório geral são compartilhados: não há pesos ou treinamento neural individuais. A interface volta à ELIZA ao recarregar; o histórico de cada personagem permanece salvo.

A memória antiga `data/local.json` é migrada em memória para a estrutura versão 2, preservando todos os campos na personagem ELIZA; a primeira gravação bem-sucedida persiste a migração. Faça backup do arquivo com o servidor desligado antes de atualizar: versões anteriores não leem a nova estrutura. As operações gravam por arquivo temporário e renomeação, só então trocam o estado ativo. Apagar memória e Excluir personagem afetam apenas o selecionado. O arquivo continua local e sem criptografia. A API legada sem characterId usa ELIZA; as rotas de gerenciamento exigem identificação para editar ou excluir. O modo de flerte mantém confirmação autodeclarada. Não há múltiplos usuários nem sincronização em nuvem.

## Motor 3.5 — estilo individual dos personagens

Em **Personagens → Estilo avançado**, configure expressão característica (até 60 caracteres), até oito interesses temáticos, humor, carinho e flerte em três níveis, e até 20 respostas personalizadas por modo e intenção. O repertório avançado usa JSON com objetos `{mode,intent,reply}`, aceitando as intenções listadas no editor. Exemplo: `[{"mode":"normal","intent":"tecnologia","reply":"Vamos testar essa ideia."}]`. As respostas são texto local informado pelo usuário, não fatos verificados nem treinamento de pesos. O estilo funciona como uma camada determinística de seleção e prefixos sobre intenções conversacionais permitidas. Interesses orientam a escolha de assunto; não são memórias do usuário. Humor e expressão atuam em saudações e brincadeiras; carinho e flerte atuam somente nas intenções do respectivo modo, com flerte condicionado à confirmação autodeclarada. O nível padrão não acrescenta prefixos; não desativa o repertório original do modo. Não altera emoções delicadas, comandos de limite, memória, fatos, respostas ensinadas ou gramática. Referências compostas a preferências pessoais são preservadas. O estilo é salvo na ficha do personagem, inclusive após apagar memória, e personagens antigos recebem configuração padrão sem migração destrutiva. A descrição continua sendo apresentação, não prompt livre. Todos compartilham pesos neurais; não há treinamento individual. O editor de repertório é textual (JSON), não uma tabela visual.

## Próxima etapa reservada — ELIZA 3.6

Status: retomada e implementada na versão 3.6. A pesquisa de geração local de imagens permanece separada.

Escopo retomado:
- Avatares personalizados.
- Galeria de personagens.
- Interface de conversação mais moderna.
- Temas e cores individuais.
- Editor visual de repertório, sem edição manual de JSON.
- Importação e exportação de fichas de personagens.

A investigação de geração de imagens é separada e não altera automaticamente o escopo da versão 3.6.

## Motor 3.6 — galeria, aparência e fichas portáteis

Abra **Galeria** para alternar entre personagens, criar novos e exportar/importar fichas JSON. O editor **Personagens** permite tema escuro/claro, cinco cores, símbolos e avatar importado de PNG, JPEG ou WebP. O navegador recorta e reduz a imagem a 96 × 96 pixels PNG antes de enviar. O servidor restringe o formato, tamanho e dimensões declaradas do PNG; não aceita SVG, links remotos nem outros tipos de imagem. A imagem é armazenada localmente na ficha. A interface usa cores e temas por personagem e um layout responsivo; o repertório avançado agora possui linhas editáveis de modo, intenção e resposta, sem JSON manual.

O formato de intercâmbio é `{format:"eliza-character",version:1,character:{name,description,greeting,profile,style,appearance}}`. Exporta somente os campos da ficha; não exporta identificador, histórico, fatos, preferências nem respostas ensinadas. Importa como novo personagem com novo identificador e memória vazia, sujeito ao limite de 20 personagens e às validações existentes. A aparência é preservada ao apagar memória. As fichas antigas recebem valores padrão e não exigem conversão manual. Não há geração neural de imagens nesta versão, nem sincronização externa. O avatar é um arquivo fornecido pelo usuário, não uma imagem produzida por IA. Faça backup de `data/local.json` antes de atualizar.

## Motor 3.7 — ritmo de conversa e sugestões de sessão

A opção **Ritmo natural** (ativa por padrão) apresenta algumas respostas casuais longas em até duas bolhas, separadas apenas por uma fronteira de frase. A resposta original permanece integral no histórico e no botão Corrigir resposta. A apresentação usa pausas de 100 a 550 ms por bolha, sem espera quando desativada ou quando o navegador solicita redução de movimento. Não simula execução de um modelo mais potente: as pausas são apenas visuais. O texto digitado durante a espera é preservado. Respostas factuais, ensinadas, de limite, emocionais delicadas e outros tipos protegidos não são fragmentados. O tom simulado é mostrado na interface e gravado nos novos turnos; não representa emoções reais nem diagnóstico do usuário. A reprodução de histórico não tem pausas.

A opção **Sugestão espontânea nesta sessão** é desativada por padrão. Após um turno casual elegível no modo normal, pode mostrar uma única sugestão de assunto na página, depois de 90 segundos, desde que a aba continue visível, focada, sem rascunho, modal ou outra operação em curso. A sugestão não é mensagem de chat, não altera memória, não chama API, não envia notificações, não aparece após despedidas ou limites, e pode ser dispensada. Troca de personagem, mudança de modo, perda de foco, digitação e desativação cancelam a sugestão; habilitar exige um novo turno para agendar. A opção não é persistida. Foram adicionadas seis respostas de fallback, 14 perguntas gerais de continuidade e 8 perguntas de continuidade específica; não houve novo treinamento neural.

## Motor 3.8 — arquivo de lembranças e recuperação explícita

O painel **Memória** reúne os acontecimentos já registrados e conversas arquivadas do personagem e modo selecionados. Permite busca por termos normalizados, filtro de tipo, ordem cronológica, marcação prioritária, paginação, correção e exclusão individual. A busca compara palavras inteiras do texto do usuário e rótulos temáticos, com cobertura mínima de 60%; prioridade e data desempatarão correspondências. Não é busca semântica neural. A opção **Arquivar assuntos no modo normal** fica desligada por padrão, não persiste entre personagens e arquiva novos turnos temáticos elegíveis. O botão **Guardar lembrança** guarda individualmente turnos novos que tenham identificador (histórico anterior à 3.8 não recebe identificadores retroativos). Limite de 500 conversas arquivadas por personagem, em todos os modos, sem descarte automático quando cheio. O histórico normal mantém até 200 turnos; o arquivo é separado. Não há treinamento com os registros.

Comandos: `busque na memória aventura` pesquisa até três lembranças guardadas; `retome o assunto jogos` reabre um tema já registrado naquele modo e cita, quando disponível, o trecho arquivado mais recente. Não há injeção automática de lembranças em outras respostas. As correções alteram apenas o arquivo ou acontecimento e marcam a data da edição; o histórico original e os contadores temáticos não são alterados. Excluir uma lembrança não apaga sua origem no histórico, e o usuário pode guardá-la novamente manualmente enquanto ela existir. Apagar memória elimina todo o estado da personagem. Nome e preferências estruturadas anteriores permanecem compartilhados entre modos dentro do mesmo personagem, e não são administrados pelo novo painel; as conversas guardadas e acontecimentos são isolados por modo. Dados permanecem no disco local sem criptografia. Não são incluídos na exportação de fichas. Faça backup de data/local.json antes de atualizar.

## Motor 3.9 — análise linguística conservadora

O módulo `understanding.js` usa um dicionário explícito de abreviações, gírias e erros frequentes, apenas para reconhecer intenções sociais e temáticas normais quando a frase corrigida coincide integralmente com um padrão conhecido. Não modifica a mensagem original, o texto registrado, nomes, comandos de memória, perguntas ou negações. Reconhece pedidos explícitos com dois ou três temas coordenados (ex.: "bora falar de muscia e jogos") e pergunta qual assunto iniciar, sem assumir preferências. Referências como "e sobre isso?" usam somente um tópico ativo no mesmo modo. A busca do arquivo agora considera equivalências temáticas configuradas (ex.: jogos, games, videogames), com peso menor que coincidências lexicais. Não é um embedding neural ou uma correção ortográfica geral. Os modos romântico e flerte não são ativados pela correção. A interface identifica o método novo. Os dados de treinamento existentes permanecem inalterados.

## Roadmap 4.0 — dados conversacionais

Prioridade solicitada pelo criador: pesquisar datasets de diálogos em português e, quando útil, em outros idiomas, com conversação cotidiana, humor, amizade, romance e flerte entre adultos. Priorizar conversas naturais e variadas, não apenas frases combinatórias. Antes de incorporar dados, conferir licença, origem, autorização e privacidade, separar categorias/modos, deduplicar e remover dados pessoais, preparar conjuntos separados de treino, validação e teste, e medir qualidade e desempenho em hardware modesto. Começar por fontes abertas e autorizadas, conteúdo não explícito e exemplos autorais revisados. Não importar chats privados, nem conteúdo de origem duvidosa. A busca e a importação de datasets externos ainda não foram feitas nesta versão.

## Motor 4.0 — corpus de diálogos e importação revisada

A ELIZA 4.0 inclui 100 pares autorais sintéticos de mensagens e respostas: 60 normais, 20 românticos, 20 de flerte leve. Não são conversas reais nem dados baixados. O banco separado `corpus-original.json` mantém pares individuais (sem produto cartesiano). O índice local utiliza correspondência exata e, apenas no modo normal não factual, associação lexical conservadora; o motor consulta o banco quando regras, memória, conhecimento, aprendizado, gramática, emoções e continuidades específicas não responderem. O banco não treina pesos neurais. O modo flerte exige confirmação e correspondência exata. Perguntas factuais do banco só são recuperadas por correspondência exata. O texto dos dados externos precisa de revisão humana.

### Fontes pesquisadas

- OpenAssistant OASST1 — Apache-2.0, https://huggingface.co/datasets/OpenAssistant/oasst1 — 2.969 mensagens pt-BR no corpus completo, não necessariamente na exportação ready. Candidato a importação; manter avisos de licença e atribuição.
- Blended Skill Talk — CC BY 4.0, https://github.com/facebookresearch/ParlAI/blob/main/parlai/tasks/blended_skill_talk/README.md — aproximadamente 7 mil diálogos em inglês; tradução e revisão pendentes, atribuir autores e indicar alterações.
- DailyDialog — CC BY-NC-SA 4.0, https://huggingface.co/datasets/314lg/dailydialog — excluído do fluxo comercial.
- C-ORAL-BRASIL — https://www.c-oral-brasil.org/ — acesso público, permissões de reutilização ainda a confirmar.

### Importação local

`node corpus-cli.js sources` lista fontes. Para obter candidatos OASST1, baixe manualmente o arquivo `2023-04-12_oasst_ready.messages.jsonl.gz` da fonte oficial e execute `node corpus-cli.js import-oasst caminho/do/arquivo.gz`. O importador usa JSONL (gzip opcional), filtra pt, pares pai prompter → assistant e rank 0 quando informado; salva em `data/corpus-candidates-oasst1.json`. Não baixa, traduz ou ativa dados automaticamente. Revise cada par, direitos, privacidade, qualidade e conteúdo; descarte os inadequados, marque `reviewed:true` nos aprovados e salve outro arquivo. `node corpus-cli.js activate arquivo-revisado.json` valida e instala um corpus complementar (reinicie o servidor). `node corpus-cli.js stats` mostra os totais. `node corpus-cli.js split arquivo-revisado.json` cria os conjuntos train/validation/test agrupando conversas e mensagens normalizadas iguais; isso não realiza treinamento. Os arquivos locais são ignorados pelo Git. Limite de 10.000 pares incluindo a base original. A detecção de possíveis dados pessoais é parcial, não garante anonimização ou adequação. Nenhum histórico pessoal entra no corpus. Não usar conteúdo sexual explícito ou dados privados. A importação externa real e a medição em hardware real continuam pendentes.

## Motor 4.1 — tradução neural de datasets e revisão visual

A tradução é uma ferramenta Python opcional, separada do servidor Node. Usa OPUS-MT (Helsinki-NLP/opus-mt-tc-big-en-pt, revisão 9f2863d), MarianMT, marcador >>pob<< para português brasileiro e CTranslate2 INT8 em CPU. O modelo é CC BY 4.0: https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-pt. A preparação baixa os pesos do Hugging Face; a tradução posterior usa os arquivos locais. O chat não carrega o tradutor. Não há API externa de tradução.

### Instalação (Python 3.10–3.12 recomendado)
```bash
python -m venv .venv-translation
```
No Windows, execute `.venv-translation\Scripts\python.exe -m pip install -r requirements-translation.txt` e depois `.venv-translation\Scripts\python.exe translate_corpus.py prepare`. No Linux/macOS, use `.venv-translation/bin/python` no lugar do executável Windows. Ative o ambiente ou use o caminho completo nos comandos abaixo.

```bash
node corpus-cli.js import-oasst arquivo.jsonl.gz en
python translate_corpus.py translate data/corpus-candidates-oasst1-en.json data/corpus-traduzido.json --batch 8 --threads 2
```

O tradutor aceita listas de pares em inglês, de fontes autorizadas oasst1, bst ou local-authorized, no formato do corpus. Traduz mensagens e respostas separadamente em lotes, preserva a origem, grupo, ID, inglês original e metadados do modelo, sinaliza textos inalterados ou acima do limite e marca todos como não revisados. Não sobrescreve arquivos existentes. Não há tradução automática do histórico privado. A opção `--batch 4 --threads 1` reduz o paralelismo para hardware limitado. O download, conversão e a inferência real ainda precisam ser verificados; não há benchmark de memória ou qualidade.

Abra **Revisar diálogos** no chat (ou /corpus-review) para comparar inglês e português, corrigir os campos, aprovar/rejeitar e exportar somente os aprovados. O editor roda no navegador, não envia dados ao servidor e não guarda rascunhos ao fechar a página. Em seguida, execute `node corpus-cli.js activate corpus-revisado.json` e reinicie o servidor. O corpus ativo mantém atribuição e metadados de tradução; o arquivo de revisão preserva originais. A licença da tradução não substitui a licença da fonte; mantenha os avisos e atribuições exigidos. Use apenas conteúdo autorizado, não explícito, e revise naturalidade e privacidade antes de aprovar. O importador de Blended Skill Talk ainda requer conversão de seu formato para pares. Não foram incorporados novos diálogos externos nesta versão.

Testes do pipeline sem pesos: `python -m unittest -v test_translate_corpus`. O teste utiliza backend simulado; não mede qualidade de tradução.

## 4.1.2 — correção do primeiro teste e interface de chat

A tela principal passou a ter uma barra lateral recolhível com personagens, memória, aprendizado, configurações e ferramentas, um cabeçalho compacto e uma área de conversa sem moldura. As ações de corrigir e guardar resposta estão no menu de três pontos de cada mensagem; copiar fica disponível junto ao menu. O campo de mensagem cresce com o texto, Enter envia e Shift+Enter insere nova linha. O tema individual permanece disponível. Em telas estreitas a barra lateral abre sob demanda. Não foram removidas funções ou migrados dados.

O módulo social-checkin distingue perguntas diretas à assistente, incluindo "tudo bem?", "esta bem?" e abreviações, de afirmações como "estou bem". Respostas recíprocas exigem contexto social recente do mesmo modo; o aprendizado explícito e comandos protegidos mantêm prioridade. A melhoria é baseada em padrões explícitos, não em um novo modelo de linguagem. Não amplia o repertório de conteúdo sexual explícito. A compreensão geral continua limitada. Testes unitários em test/social-checkin.test.js.

## ELIZA Studio — experimento GRU + Markov

O treinamento separado da aplicação está em [hybrid/README.md](hybrid/README.md). O workflow do GitHub Actions prepara dados, treina em CPU, valida e exporta pesos prontos para inferência. Ainda não está integrado ao chat e não é uma atualização do modelo conversacional de produção.

### Experimento híbrido 2

O treinamento seguinte usa vocabulário byte BPE, mais pares cotidianos autorais/derivados, regularização e parada antecipada. Veja [hybrid/README.md](hybrid/README.md). Não altera o chat de produção.

### Experimento híbrido 3

Condicionamento persistente pela mensagem e perda contrastiva para investigar se a GRU usa o contexto do usuário. Mesmos dados do experimento 2; avaliação e detalhes em [hybrid/README.md](hybrid/README.md).
