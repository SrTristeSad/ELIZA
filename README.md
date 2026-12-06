# ELIZA

Dois produtos independentes no mesmo repositório.

| Produto | Função | Versão |
|---|---|---|
| [ELIZA Chatbot](ELIZA-Chatbot/) | Conversas, personagens, memória e inteligência local | 4.2.1 |
| [ELIZA Studio](ELIZA-Studio/) | Limpeza, tokenização, preparação e treinamento experimental | 0.3.0 |

## ELIZA Chatbot

Abra a pasta [ELIZA-Chatbot](ELIZA-Chatbot/), instale Node.js 22 ou superior e execute `INICIAR.bat`. Acesse http://127.0.0.1:3000. Não precisa instalar o Studio, Python ou PyTorch para conversar.

## ELIZA Studio

Abra a pasta [ELIZA-Studio](ELIZA-Studio/) e execute `INICIAR.bat` para abrir o painel local. O preparador usa Python 3.10+ e a base de exemplo própria; o treinamento requer dependências opcionais. Veja o [guia completo](ELIZA-Studio/STUDIO.md). Não precisa executar ou instalar o Chatbot. Os pesos GRU + Markov são experimentais e ainda não estão integrados ao chat.

## Atualizar instalações antigas

Faça backup da antiga pasta `data/`. Em uma extração nova, copie seu conteúdo para `ELIZA-Chatbot/data/` antes de iniciar. Se estiver atualizando via Git e os dados antigos permanecerem na raiz deste repositório, o Chatbot detecta essa pasta quando a nova está vazia. Caso ambas contenham dados, ele interrompe a inicialização para evitar escolher silenciosamente um histórico. Não apague a pasta antiga antes de conferir o backup e a memória.

## GitHub Actions

[Studio 01 — Preparar dados](https://github.com/SrTristeSad/ELIZA/actions/workflows/prepare-studio.yml) · [Studio 02 — Treinar modelo](https://github.com/SrTristeSad/ELIZA/actions/workflows/train-hybrid.yml) · [Verificação dos produtos](https://github.com/SrTristeSad/ELIZA/actions/workflows/quality.yml)

A preparação não inicia treinamento de produção. O Studio 02 é manual e usa o ID da execução aprovada do Studio 01. Nenhum dado privado é enviado automaticamente.

```
ELIZA/
├── ELIZA-Chatbot/
├── ELIZA-Studio/
├── .github/
├── .gitignore
└── README.md
```
