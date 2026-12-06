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
