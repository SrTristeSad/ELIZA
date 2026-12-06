# ELIZA Studio — preparação leve do corpus

A preparação de dados funciona separadamente do chat, sem PyTorch, NumPy, GPU, VPS ou dependências externas. Requer Python 3.10+; Node.js é opcional para copiar a base de demonstração incluída em datasets/seed.json. Você também pode passar esse arquivo diretamente à etapa clean. Nenhuma leitura automática de data/local.json. Nenhum dado local é enviado ao GitHub.

## Etapas independentes

Use o terminal dentro de ELIZA-Studio. Os comandos abaixo usam apenas exemplos autorais incluídos no projeto.

```bash
node studio/importacao/prepare.js hybrid-output/seed.json
python -m studio.pipeline clean hybrid-output/seed.json hybrid-output/clean
python -m studio.pipeline split hybrid-output/clean/cleaned.json hybrid-output/split.json
python -m studio.pipeline tokenize hybrid-output/split.json hybrid-output/prepared.json --vocab 512
```

- **Limpeza:** normalização Unicode NFC, espaços, validação dos campos, deduplicação, preservação de acentos, gírias, pontuação e maiúsculas. Links, marcação HTML, caracteres de controle invisíveis e possíveis dados pessoais são rejeitados, não reparados silenciosamente. Não é um filtro exaustivo de privacidade nem detector de idioma, licença ou qualidade semântica.
- **Revisão:** cleaned.json contém apenas pares explicitamente marcados reviewed:true; pending.json contém pares que precisam de revisão humana. clean-report.json informa motivos e posições dos rejeitados, sem repetir seus textos. A marcação reviewed:true só deve ser feita após conferir relevância, autorização/licença e privacidade. O formato atual aceita somente modo normal em português; não é um corpus geral de livros ou prosa solta.
- **Divisão:** aproximadamente 80/10/10, agrupando origem de conversas, prompts e respostas normalizados iguais para reduzir vazamento. Proporções podem variar por tamanho dos grupos. Não detecta paráfrases.
- **Tokenização:** BPE de bytes aprendido somente no treino (261–1024 tokens totais, padrão 512); exporta vocabulário, merges, IDs de tokens dos três conjuntos e estatísticas. Não remove palavras desconhecidas. Rejeita campos com mais de 160 tokens, em vez de truncar silenciosamente. O modelo usa a normalização em minúsculas do tokenizador; a limpeza preserva o texto original normalizado.

Arquivos existentes não são sobrescritos. Escolha um novo diretório/arquivo para repetir o processo. Limite de 16 MiB de entrada e 20.000 pares; o BPE em Python é adequado para corpora pequenos, não para bilhões de tokens.

## Importar dados próprios

JSON (lista de objetos) ou JSONL (um objeto por linha):

```json
{"id":"meu-001","source":"meu-corpus-autoral","group":"conversa-001","mode":"normal","category":"social","language":"pt-BR","prompt":"Tudo bem?","reply":"Tudo certo! E você?","reviewed":false}
```

Também aceita TXT/TSV com pergunta e resposta separadas por TAB, uma por linha. Texto sem pares é recusado. Informe a origem e use arquivos UTF-8:

```bash
python -m studio.pipeline clean meus-pares.tsv hybrid-output/importacao --source meu-corpus-autoral
```

Revise pending.json em editor, retire registros inadequados e marque os aprovados como reviewed:true. Para incorporar os aprovados da primeira rodada, reúna-os com os registros revisados em uma nova lista JSON e execute clean novamente, em outro diretório. Não envie corpus privado, dados pessoais ou arquivos sem direitos de uso para repositórios públicos.

## Treinar posteriormente

A preparação não inicia o treinamento. Quando aprovar a base, instale as dependências de pesquisa em ambiente virtual:

```bash
python -m pip install numpy==2.2.6
python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
python -m studio.train train hybrid-output/split.json hybrid-output/model --prepared hybrid-output/prepared.json --epochs 20 --hidden 256
```

O treinamento utiliza vocabulário e IDs pré-calculados, verifica o hash da divisão e a decodificação dos tokens; não reaprende o BPE. O parâmetro --prepared é opcional para compatibilidade com os experimentos anteriores. A inferência continua separada e o modelo não é ativado automaticamente no chat.

No GitHub Actions, use **Studio 01 - Preparar dados** para gerar o artifact `eliza-studio-prepared`. A preparação também roda automaticamente quando o código ou corpus autoral do Studio muda na main; não instala PyTorch. Confira o resumo e os arquivos. Quando quiser treinar, abra **Studio 02 - Treinar modelo**, informe o ID numérico da execução aprovada do Studio 01, épocas e dimensões ocultas. O treinamento verifica a origem, o manifesto SHA-256 e os tokens antes de instalar PyTorch. Não recalcula o vocabulário. Ambos os artifacts expiram em 30 dias. Somente a base autoral versionada é processada na nuvem; dados privados permanecem locais.

## Interface visual local (Windows)

Execute INICIAR.bat e abra http://127.0.0.1:7860 se o navegador não abrir. Alternativa: python -m studio.visual.server. Se a porta estiver ocupada, use INICIAR.bat --port 7861. A janela permanece aberta enquanto o servidor funciona; erros são exibidos. Importe texto livre como resposta a uma pergunta informada, diálogos em linhas Usuário:/ELIZA: (linhas em branco separam conversas independentes), TSV, JSON e JSONL. Importações precisam de revisão. O rascunho não é criptografado. A preparação cria um ZIP e mostra o comando de treino separado; não inicia treinamento automaticamente. Os workflows continuam usando a base autoral versionada, não o rascunho local.

## Biblioteca de textos naturais (0.3.0)

O painel abre na biblioteca. Cole ou importe TXT/MD UTF-8, informe título, categoria e origem da obra, salve e revise cada documento. Até 1 MiB por documento, 8 MiB de texto no total; a biblioteca fica em workspace/texts.json, ignorada pelo Git, sem criptografia. A limpeza mantém parágrafos e pontuação, detecta duplicatas normalizadas e sinaliza possíveis dados pessoais (não é detector completo). São necessárias três obras independentes revisadas para divisão por origem e parágrafos repetidos; não há garantia contra paráfrases. BPE usa apenas treino e normaliza para minúsculas e espaços; janelas de 128 transições, preservando a ordem dentro de cada parágrafo. Não é necessário criar pares artificiais. A preparação exporta text-prepared.json. Com NumPy/PyTorch CPU instalados, o botão Pré-treinar localmente aprende o próximo token em GRU causal e gera pretrained.json, weights.npz, checkpoint.pt e report.json em hybrid-output/text-*/pretrained/. Fechar o servidor termina o processo. Os pesos são experimentais, não são um chatbot e não são enviados à nuvem. Para ajuste conversacional, use python -m studio.train train CAMINHO/split.json SAIDA --pretrained CAMINHO/pretrained --hidden 128 (mesma dimensão do pré-treino; omita --prepared para reutilizar seu vocabulário). Não misture conjuntos de avaliação entre pré-treino e ajuste; a separação entre corpora distintos é responsabilidade do operador. As receitas, livros e contos precisam ser autorais, licenciados ou autorizados. Não foram adicionados textos de terceiros.

### Diagnóstico de inicialização (0.3.1)

Execute DIAGNOSTICO.bat para verificar Python, arquivos, área de trabalho e servidor em porta livre sem abrir navegador. INICIAR.bat mantém a janela aberta após o encerramento ou erro. Consulte studio-startup.log na pasta do Studio. A porta padrão é 7860; se ocupada, tenta até 7870 e informa a URL efetiva. A opção --port fixa uma porta. O log pode conter caminhos locais; revise antes de compartilhar. Preserve workspace/ e hybrid-output/ ao atualizar.

## Limpeza e importação de WhatsApp (0.4.0)

O botão Revisar automaticamente apresenta o texto limpo e contagens antes de salvar. A limpeza também ocorre ao salvar. Não altera o original até salvar a revisão; documentos já existentes não são alterados em lote. O método é heurístico, não revisão semântica. Em Diálogos, selecione WhatsApp e importe TXT UTF-8 exportado sem mídia; escolha o nome exato do participante que fornecerá respostas e use um código anônimo (chat-001). Reutilize o código para a mesma conversa; cada conversa fica no mesmo grupo para evitar vazamento. O parser exige dois participantes, datas dia/mês/ano, e junta mensagens consecutivas do mesmo remetente. Pares são formados de turnos adjacentes dentro de 30 minutos, sem atravessar mensagens descartadas ou intervalos longos. Nenhum arquivo original é gravado. As mensagens limpas continuam locais, sem criptografia. Nomes conhecidos são mascarados e mensagens com links, possíveis telefones/CPFs/e-mails e mídia são descartadas. Outros dados pessoais podem permanecer; obtenha autorização dos participantes e revise tudo antes de aprovar. Para preparar diálogos são necessários pelo menos três grupos independentes. Não envie conversas particulares para o GitHub.

## Modo automático (0.5.0)

O botão Preparar e treinar automaticamente faz a limpeza, prepara os dados e inicia o treinamento local. Confirme o direito de uso. Não precisa aprovar cada item. Para diálogos, importe antes na aba Diálogos e abra Preparar. Para textos, o botão também salva o conteúdo que estiver no editor. Se existirem menos de três grupos independentes, todos os dados úteis vão para treino, sem validação nem teste: as métricas são null, o relatório marca train-only, e o último checkpoint é salvo. O modo estrito da CLI permanece disponível; para diálogo sem teste use --allow-train-only. E-mails, links, CPFs, telefones e alguns identificadores detectados são substituídos por marcadores; nomes não reconhecidos, endereços, segredos e outros dados podem permanecer. Não é anonimização completa. Não envie dados privados à nuvem. Pares longos são ignorados automaticamente na preparação e permanecem na biblioteca. Treinar requer PyTorch e NumPy instalados. O Chatbot não recebe pesos automaticamente.

## Preparação neural (0.6.0)

Rede MLP 384→24→3, 9.315 parâmetros, palavras e bigramas com hashing estável, indicadores estruturais, tanh e softmax. Classes: útil, ruído, privado. Treino offline sobre 130 exemplos sintéticos; conjunto separado de 26 exemplos sintéticos: 25/26 classificados corretamente pelo argmax (não mede eficácia do filtro final nem generalização real). O filtro automático descarta linhas curtas com score ≥0,90 e confirmação lexical; filtros determinísticos continuam ativos. A rede não reescreve a história. Valores pessoais detectados e marcadores antigos são removidos, inclusive no próximo preparo automático de documentos existentes. O arquivo de dados e os pesos estão em studio/limpeza/; recrie com python -m studio.limpeza.train_preparation. Não há dependência adicional nem envio à nuvem. Revisão é opcional; consentimento de uso permanece obrigatório. Não é anonimização completa e há risco de falsos positivos/negativos. Pacotes e checkpoints antigos não são reescritos: se contiverem informação privada, exclua-os localmente antes de treinar novamente. O chatbot não foi alterado.

## Cabeçalhos WhatsApp (0.6.1)

A biblioteca remove automaticamente cabeçalhos reconhecidos `[5/31/26, 3:46:23 PM] Pessoa: mensagem` e `31/05/2026 15:46 - Pessoa: mensagem`. O conteúdo após o primeiro delimitador é preservado, inclusive dois-pontos internos e mensagens de várias linhas. Datas com AM/PM usam mês/dia quando ambíguas; datas inequívocas orientam a ordem no importador de diálogos. Para texto livre, não é necessário escolher participante. Mensagens do sistema e mídias reconhecidas são ignoradas. A limpeza é reaplicada no preparo automático, mas cabeçalhos previamente danificados não podem ser recuperados com garantia. Reimporte o TXT original. Pacotes e pesos antigos não são modificados.

## Exportações compactadas (0.6.2)

A preparação detecta cabeçalhos completos entre colchetes em qualquer posição do texto, antes da limpeza neural, inclusive quando as quebras de linha foram substituídas por espaços. O parser recupera os limites das mensagens e elimina cabeçalhos, avisos iniciais e tags de mídia conhecidas (incluindo áudio, mensagem de voz e imagem ocultada). A inferência de datas e a formação de pares continuam locais. Para bases antigas, reimporte a exportação original e gere outro pacote. Os pacotes já tokenizados e checkpoints não são alterados automaticamente. Os testes de regressão usam exclusivamente mensagens sintéticas.

## Auditoria 0.7.0

Seleção explícita CPU, XPU e DirectML por índice; lotes 1–32, teste de forward/backward/otimizador antes de treinar em GPU; GRU decomposta para DirectML mantendo pesos compatíveis. O backend pode ter operações não suportadas; avisos Python de fallback para CPU são promovidos a erro, mas não há garantia de detectar todo fallback interno. Exportação e checkpoints em CPU. `python -m studio.train hardware` enumera adaptadores, `python -m studio.train hardware --device directml:0` testa o selecionado. `--device xpu:0` usa backend Intel instalado; `--batch 4` ajusta memória; `--resume` retoma `last.pt` do mesmo corpus, dimensão, lote e vocabulário; `--epochs` é o total alvo. Não carregue checkpoints de origem não confiável. RNG de GPU não restaurado; retomada não bit a bit. A barra de hardware é compartilhada entre abas. Cancelar mantém a última época concluída. Cache BPE limitado a 8192 chunks por instância. Auditoria de janelas e cabeçalhos WhatsApp antes de treinar texto. Não garante anonimização; dados e pesos antigos não são alterados.
