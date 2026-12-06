# ELIZA Studio

Ferramenta independente do chat para preparar corpus e treinar modelos experimentais.

```
studio/
  importacao/    # Leitura de arquivos e corpus de exemplo
  limpeza/       # Normalização, deduplicação, revisão
  divisao/       # Treino, validação e teste sem vazamento exato
  tokenizacao/   # BPE, vocabulário e dados tokenizados
  treinamento/  # GRU, Markov, avaliação
  exportacao/    # Pesos e pacotes de dados/manifestos
  runtime/       # Inferência NumPy
  shared/        # I/O e limites
  tests/         # Testes automatizados
  pipeline.py    # CLI leve
  train.py       # CLI neural
```

[Guia de uso atual](STUDIO.md) · [Histórico dos experimentos](HISTORY.md)

Execute da raiz do repositório: `python -m studio.pipeline --help` ou `python -m studio.train --help`. O chat não importa o Studio. A preparação usa somente a biblioteca padrão do Python; treinamento opcional requer NumPy e PyTorch. A inferência experimental não está aprovada para o chat.
