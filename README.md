# ELIZA Local 4.2.0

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

## Estrutura

| Área | Arquivos |
|---|---|
| Chat | server.js, engine.js, index.html |
| Compreensão | matcher.js, neural.js, emotion.js, understanding.js, social-checkin.js |
| Respostas e memória | composer.js, grammar.js, conversation.js, long-memory.js, learning.js, corpus.js |
| Personagens | characters.js, character-style.js, character-appearance.js |
| Ferramentas de desenvolvimento | dataset.html, corpus-review.html, corpus-cli.js, translate_corpus.py |
| Pesquisa de geração | hybrid/, language.js, neural-language.js, conditional-language.js, contextual.js |
| Testes | test/, scripts/browser-smoke.cjs, .github/workflows/quality.yml |

## Qualidade e pesquisa

O [workflow de qualidade](https://github.com/SrTristeSad/ELIZA/actions/workflows/quality.yml) executa os testes reais do Node.js em Linux e Windows, testes de navegador Chromium e testes Python. O laboratório fica recolhido em Ferramentas de desenvolvimento; seus modelos são carregados sob demanda e nunca substituem respostas do chat. O formato de armazenamento anterior foi preservado.

O [ELIZA Studio](hybrid/README.md) treina GRU e Markov em CPU no GitHub Actions, exporta pesos, avalia e salva checkpoints. Nenhum dos três modelos experimentais produziu qualidade suficiente para ativação automática. Treinamento manual em [Actions](https://github.com/SrTristeSad/ELIZA/actions/workflows/train-hybrid.yml). Veja [revisão técnica](docs/REVIEW-4.2.md) e [histórico anterior](docs/HISTORY-4.1.2.md).

## Limites conhecidos

A conversação aberta continua limitada. Não há busca online nem LLM externo; perguntas fora do repertório podem receber uma resposta alternativa. A revisão não constitui certificação de segurança nem substitui testes no computador do usuário. Não foram removidos dados, personagens, backups ou modelos do histórico Git.
