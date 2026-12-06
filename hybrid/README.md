# ELIZA Studio — motor híbrido experimental

O objetivo é produzir os pesos fora do PC do usuário. O experimento utiliza somente os pares autorais normais, revisados e não factuais do corpus 4.0. Não usa histórico de usuários, textos privados, fontes externas ou conteúdo explícito. O corpus ainda é pequeno demais para treinamento de um chatbot natural.

## GitHub Actions

Abra [Actions](https://github.com/SrTristeSad/ELIZA/actions/workflows/train-hybrid.yml), selecione **Run workflow**, informe as épocas (1 a 60; padrão 20) e execute na branch main. A criação/alteração do próprio workflow em main também dispara um teste de treinamento. Nenhuma execução recorrente. Limite de 20 minutos por job. O treinamento usa CPU; não requer segredos ou permissões de escrita.

O preparador Node valida o corpus, filtra o modo normal e separa conversas e prompts equivalentes entre treino, validação e teste, usando o método existente. O vocabulário (máximo 1024 tokens) e o Markov são aprendidos apenas no treino. Uma GRU com embedding 128 e estado oculto 448 é treinada com PyTorch: prevê tokens da resposta condicionada à mensagem, ignorando a perda dos tokens do prompt. O número real de parâmetros depende do vocabulário; não é fixo. Salva o melhor checkpoint segundo NLL de validação. O pacote exportado contém pesos float32 comprimidos em NPZ (não INT8), vocabulário, probabilidades Markov de ordem variável 0–3 e relatório. Checkpoint separado contém também o otimizador; retomada automática não implementada.

A avaliação compara perda logarítmica por token em teste com Markov 0%, 35% e 100%, incluindo o número de tokens fora do vocabulário. A inferência NumPy verifica paridade numérica com PyTorch. NLL não é uma medida de qualidade conversacional; o relatório inclui exemplos para inspeção humana. A aprovação e publicação de uma release estável são manuais. Artifacts expiram em 30 dias.

## Executar o pacote pronto (sem treinamento)

Baixe o artifact **eliza-hybrid-runtime** e extraia numa pasta, por exemplo `hybrid-output/model`. Instale Python 3.12 e NumPy: `python -m pip install numpy==2.2.6`.

```bash
python hybrid/hybrid.py generate hybrid-output/model "Como foi seu dia?" --alpha 0.35
```

Alpha 0 usa a GRU, 1 usa Markov, 0.35 combina as probabilidades (35% Markov). A execução não usa PyTorch nem Internet. Limita o prompt a 80 tokens e a resposta a 40; o vocabulário é de palavras, não subpalavras. Use somente pacotes produzidos pelo projeto. O hash detecta inconsistência entre pesos e manifesto, não autentica o autor. O modelo pode repetir, misturar frases ou produzir texto incoerente. O experimento não está ligado ao chat web e não modifica memória, dados nem modos existentes.

## Desenvolvedor: treinamento local opcional

```bash
python -m pip install numpy==2.2.6
python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
node hybrid/prepare.js hybrid-output/split.json
python hybrid/hybrid.py train hybrid-output/split.json hybrid-output/model --epochs 20
```

Use caminhos novos para não sobrescrever arquivos anteriores. O pacote deve passar por avaliação qualitativa e expansão de corpus antes de integrar automaticamente ao chat.
