# ELIZA Studio 0.1.0 — experimental

Ferramenta independente do chat para preparar corpus e treinar modelos experimentais.

```
ELIZA-Studio/
  datasets/     # Base autoral congelada e dados locais
  checkpoints/  # Arquivo opcional de checkpoints
  exports/      # Arquivo opcional de pacotes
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

Abra esta pasta (ELIZA-Studio) e execute: `python -m studio.pipeline --help` ou `python -m studio.train --help`. O chat não importa o Studio. A preparação usa somente a biblioteca padrão do Python; treinamento opcional requer NumPy e PyTorch. A inferência experimental não está aprovada para o chat.

A base de demonstração própria não depende dos arquivos do Chatbot. `INICIAR.bat` abre a ajuda da CLI (não é interface gráfica). Python 3.10+ é necessário; Node.js é opcional se você copiar datasets/seed.json diretamente para a etapa clean.
