# ELIZA Studio — motor híbrido experimental

O objetivo é produzir os pesos fora do PC do usuário. O experimento utiliza somente os pares autorais normais, revisados e não factuais do corpus 4.0. Não usa histórico de usuários, textos privados, fontes externas ou conteúdo explícito. O corpus ainda é pequeno demais para treinamento de um chatbot natural.

## GitHub Actions

Abra [Actions](https://github.com/SrTristeSad/ELIZA/actions/workflows/train-hybrid.yml), selecione **Run workflow**, informe as épocas (1 a 60; padrão 20) e execute na branch main. O workflow atual é manual; escolha stage=prepare ou stage=train. Nenhuma execução recorrente. Limite de 20 minutos por job. O treinamento usa CPU; não requer segredos ou permissões de escrita.

O preparador Node valida o corpus, filtra o modo normal e separa conversas e prompts equivalentes entre treino, validação e teste, usando o método existente. O vocabulário (máximo 1024 tokens) e o Markov são aprendidos apenas no treino. Uma GRU com embedding 128 e estado oculto 448 é treinada com PyTorch: prevê tokens da resposta condicionada à mensagem, ignorando a perda dos tokens do prompt. O número real de parâmetros depende do vocabulário; não é fixo. Salva o melhor checkpoint segundo NLL de validação. O pacote exportado contém pesos float32 comprimidos em NPZ (não INT8), vocabulário, probabilidades Markov de ordem variável 0–3 e relatório. Checkpoint separado contém também o otimizador; retomada automática não implementada.

A avaliação compara perda logarítmica por token em teste com Markov 0%, 35% e 100%, incluindo o número de tokens fora do vocabulário. A inferência NumPy verifica paridade numérica com PyTorch. NLL não é uma medida de qualidade conversacional; o relatório inclui exemplos para inspeção humana. A aprovação e publicação de uma release estável são manuais. Artifacts expiram em 30 dias.

## Executar o pacote pronto (sem treinamento)

Baixe o artifact **eliza-hybrid-runtime** e extraia numa pasta, por exemplo `hybrid-output/model`. Instale Python 3.12 e NumPy: `python -m pip install numpy==2.2.6`.

```bash
python research/hybrid/hybrid.py generate hybrid-output/model "Como foi seu dia?" --alpha 0.35
```

Alpha 0 usa a GRU, 1 usa Markov, 0.35 combina as probabilidades (35% Markov). A execução não usa PyTorch nem Internet. Limita o prompt a 80 tokens e a resposta a 40; o vocabulário é de palavras, não subpalavras. Use somente pacotes produzidos pelo projeto. O hash detecta inconsistência entre pesos e manifesto, não autentica o autor. O modelo pode repetir, misturar frases ou produzir texto incoerente. O experimento não está ligado ao chat web e não modifica memória, dados nem modos existentes.

## Desenvolvedor: treinamento local opcional

```bash
python -m pip install numpy==2.2.6
python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
node research/hybrid/prepare.js hybrid-output/split.json
python research/hybrid/hybrid.py train hybrid-output/split.json hybrid-output/model --epochs 20
```

Use caminhos novos para não sobrescrever arquivos anteriores. O pacote deve passar por avaliação qualitativa e expansão de corpus antes de integrar automaticamente ao chat.

## Experimento 2 — vocabulário byte BPE e regularização

O primeiro treinamento (run 47603897654) produziu 989.745 parâmetros, mas a melhor época foi 1/20; 40 de 92 tokens de teste eram desconhecidos e as amostras eram incoerentes. O formato 2 utiliza BPE de bytes com 256 bytes de base, até 512 tokens totais e merges aprendidos apenas no conjunto de treino. Não há token desconhecido na codificação de texto UTF-8 normalizado. O runtime ainda aceita o formato 1. O tokenizador é carregado de model.json; pesos continuam float32 NPZ. O gerador pode produzir texto incoerente ou bytes inválidos; neste último caso devolve texto vazio.

A preparação inclui exemplos autorais normais do corpus anterior, pares derivados dos padrões existentes (uma resposta por padrão, não produto cartesiano) e 36 novos exemplos cotidianos/social check-in. Não são conversas humanas coletadas. A divisão agrupa prompts, respostas exatas normalizadas e grupos de origem; a proporção aproxima 80/10/10. O novo conjunto de teste é de desenvolvimento e não é diretamente comparável ao anterior. O workflow treina uma GRU de 256 dimensões ocultas, com dropout de 15%, máximo de 30 épocas por padrão e parada antecipada após 4 épocas sem melhora. Escolhe alpha de Markov pela validação; reporta teste separado e diagnóstico de prompts trocados. Bits por byte inclui EOS e não mede coerência. Nenhum modelo é automaticamente aprovado para uso no chat.

A execução deve permanecer experimental. Dados externos continuam pendentes. Os testes de BPE rodam antes do treinamento. A partir do formato 2, o script aceita até 160 subpalavras por mensagem e gera até 120; a preparação falha em diálogos longos em vez de truncar os dados de avaliação. O comando generate aceita --alpha com o valor escolhido no report.json; o padrão continua 0.35 para comparabilidade manual.

## Experimento 3 — condicionamento persistente pela pergunta

Resultado v2 (run 47604181751): 493.568 parâmetros, 0 tokens desconhecidos, melhor época 4, NLL de teste 4,1809 (GRU), 4,0466 (mistura 35% Markov), 4,5447 (Markov). Ao trocar os prompts, NLL híbrida foi 4,0498, diferença de apenas 0,00315: pouca evidência de que a rede usa o prompt. Exemplos gerados permanecem incoerentes.

O formato 3 concatena a média dos embeddings da mensagem aos embeddings de cada token, incluindo os passos de geração. A GRU recebe 256 dimensões de entrada e 256 ocultas no workflow. A perda de treino combina NLL e termo contrastivo (peso 0,35, margem 0,20 nats/token), comparando a mesma resposta com outra pergunta de categoria diferente no lote; pares incompatíveis são aproximações e não garantem julgamento semântico. Validação continua por NLL; não usa os negativos no teste. O diagnóstico de prompts trocados permanece e o relatório inclui a diferença de NLL e o hash da divisão anterior. Mantemos os mesmos 336 pares e o mesmo preparador para comparação controlada. A inferência NumPy preserva suporte aos formatos 1 e 2. O teste de paridade agora inclui até oito tokens após a pergunta, verificando que o contexto persiste. O modelo ainda é candidato experimental, sem ativação automática no chat.

## Revisão 4.2.0 — pesquisa isolada

O terceiro treinamento (run 47604305904) concluiu com 591.872 parâmetros e NLL híbrida 4,0280 contra 4,0466 da v2 no mesmo conjunto. A diferença de NLL com prompts trocados aumentou de 0,00315 para 0,01937, ainda pequena. As frases continuam incoerentes; nenhuma das três versões foi aprovada para chat. Mantemos o formato 3 e a compatibilidade com formatos anteriores como pesquisa, sem baixar ou carregar pesos no servidor de produção. Não há mais treinamento por push: use Run workflow manualmente. Os antigos artefatos de Actions são temporários. O pipeline de qualidade do aplicativo é independente.

## Pipeline independente de preparação

A partir da revisão do Studio, a limpeza, revisão, divisão e tokenização são comandos separados sem dependências externas. Veja [STUDIO.md](STUDIO.md) para os comandos atuais. O workflow prepara a base antes de instalar as dependências de treinamento e aceita execução somente de preparação. As instruções anteriores são históricas.

### GitHub Actions — organização atual

[Studio 01 - Preparar dados](https://github.com/SrTristeSad/ELIZA/actions/workflows/prepare-studio.yml) prepara e publica o corpus autoral. [Studio 02 - Treinar modelo](https://github.com/SrTristeSad/ELIZA/actions/workflows/train-hybrid.yml) exige o ID de uma execução bem-sucedida da etapa 01 na main, verifica manifesto e tokens e só então instala as dependências. Treinamento somente manual. Veja [STUDIO.md](STUDIO.md) para as instruções atuais.
