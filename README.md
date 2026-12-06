# ELIZA Local 4.2.1

Assistente conversacional local e editável em português brasileiro. A aplicação é um motor híbrido de regras, classificação neural pequena, memória e repertório de diálogos. Não é um LLM de conversação aberta. Os geradores GRU + Markov continuam em pesquisa, separados do chat.

## Começar

1. Instale Node.js 22 ou superior.
2. Baixe e extraia o projeto. Se estiver atualizando, faça uma cópia da pasta `data` antes de substituir arquivos.
3. No Windows, execute `VERIFICAR.bat` para testar e `INICIAR.bat` para iniciar.
4. Abra http://127.0.0.1:3000. Para parar use Ctrl+C na janela do servidor.

Alternativa: `npm run verify` e `npm start`. Nenhuma dependência npm é necessária para executar o chat. Python é opcional para tradução e pesquisa. Porta alternativa: configure a variável PORT. Não exponha diretamente à Internet: o servidor foi projetado para localhost e não possui autenticação.

## O que funciona no chat

- Personagens locais, estilos e fichas exportáveis sem memória.
- Respostas por regras, classificadores de intenção/emoção, gramática, correção informal e repertório.
- Memória de fatos, preferências, assuntos e acontecimentos; arquivo opcional de conversas, edição e exclusão.
- Aprendizado explícito de pares de diálogo, sem retreinamento silencioso do usuário.
- Modos normal, romântico e flerte leve com confirmação; tom simulado, não emoções reais.
- Interface responsiva com menu lateral, envio por Enter e Shift+Enter para nova linha.

Dados pessoais ficam em `data/local.json` sem criptografia; cada personagem tem seu próprio estado. Backup e exclusão são manuais. As preferências pessoais de um personagem são compartilhadas entre modos; o histórico recente também pode mostrar múltiplos modos. O arquivo de lembranças e o aprendizado explícito são filtrados por modo. Não copie a pasta data para um repositório público.

## Estrutura do repositório

```text
ELIZA/
├── src/                     # Código da aplicação
│   ├── server.js            # Servidor HTTP local
│   ├── paths.js             # Caminhos absolutos do projeto
│   ├── chat/                # Motor, gramática e repertório
│   ├── understanding/       # Intenção, emoção e linguagem
│   ├── memory/              # Memória e aprendizado explícito
│   ├── characters/          # Personagens, estilo e aparência
│   └── shared/              # Normalização de texto
├── web/                     # Páginas e recursos do navegador
├── resources/               # Dados e pesos distribuídos
│   ├── chat/
│   ├── understanding/
│   ├── corpus/
│   └── research/
├── data/                    # Dados locais privados (não versionados)
├── research/
│   ├── hybrid/              # Studio: GRU + Markov
│   └── legacy/              # Modelos anteriores e laboratório
├── tools/
│   ├── corpus/              # Importação e revisão de corpus
│   ├── training/            # Treinamento e avaliação de modelos
│   └── translation/         # Tradução opcional do corpus
├── test/                    # Testes automatizados Node.js
├── scripts/                 # Teste de navegador e suporte
├── docs/                    # Revisões e histórico
└── .github/workflows/       # CI e treinamento sob demanda
```

`server.js` na raiz é apenas um ponto de entrada compatível com versões anteriores. O runtime continua lendo e escrevendo a mesma pasta `data/`; nenhum arquivo de memória precisa ser migrado.

### Comandos de desenvolvimento

- `npm run verify`: testes e estatísticas.
- `npm run corpus -- sources`: origens do corpus.
- `npm run corpus -- activate arquivo.json`: ativar corpus revisado.
- `npm run dataset -- evaluate`: avaliar o modelo experimental.
- `python tools/translation/translate_corpus.py --help`: tradução opcional. Dependências: `python -m pip install -r tools/translation/requirements-translation.txt`.
- `python research/hybrid/hybrid.py --help`: Studio, com dependências descritas em [research/hybrid/README.md](research/hybrid/README.md).

Para atualizar uma instalação antiga, extraia o ZIP em uma pasta nova e copie somente a pasta `data/` antiga, após backup. Não misture os arquivos de código da raiz antiga com os novos. Comandos de desenvolvimento antigos que apontavam para scripts na raiz passaram a usar os caminhos acima; `node server.js`, `npm start`, INICIAR.bat e VERIFICAR.bat continuam disponíveis.

## Qualidade e pesquisa

O [workflow de qualidade](https://github.com/SrTristeSad/ELIZA/actions/workflows/quality.yml) executa os testes reais do Node.js em Linux e Windows, testes de navegador Chromium e testes Python. O laboratório fica recolhido em Ferramentas de desenvolvimento; seus modelos são carregados sob demanda e nunca substituem respostas do chat. O formato de armazenamento anterior foi preservado.

O [ELIZA Studio](research/hybrid/README.md) treina GRU e Markov em CPU no GitHub Actions, exporta pesos, avalia e salva checkpoints. Nenhum dos três modelos experimentais produziu qualidade suficiente para ativação automática. Treinamento manual em [Actions](https://github.com/SrTristeSad/ELIZA/actions/workflows/train-hybrid.yml). Veja [revisão técnica](docs/REVIEW-4.2.md) e [histórico anterior](docs/HISTORY-4.1.2.md).

## Limites conhecidos

A conversação aberta continua limitada. Não há busca online nem LLM externo; perguntas fora do repertório podem receber uma resposta alternativa. A revisão não constitui certificação de segurança nem substitui testes no computador do usuário. Não foram removidos dados, personagens, backups ou modelos do histórico Git.

## ELIZA Studio — preparação leve de dados

A preparação de corpus agora é independente do treinamento. Veja [guia do Studio](research/hybrid/STUDIO.md) para limpeza, revisão, divisão, tokenização BPE e treinamento opcional. A preparação roda apenas com a biblioteca padrão do Python, não altera o chat e não acessa o histórico pessoal.

### GitHub Actions do Studio

[01 — Preparar dados](https://github.com/SrTristeSad/ELIZA/actions/workflows/prepare-studio.yml) · [02 — Treinar modelo](https://github.com/SrTristeSad/ELIZA/actions/workflows/train-hybrid.yml) · [Verificações da aplicação](https://github.com/SrTristeSad/ELIZA/actions/workflows/quality.yml)

A etapa 02 usa o pacote de dados de uma execução bem-sucedida da etapa 01, indicada manualmente pelo ID. A preparação não inicia treinamento neural.
