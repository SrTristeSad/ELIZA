# Organização 4.2.1

Refatoração de caminhos, sem alterar a arquitetura de conversação ou pesos treinados. A última versão anterior validada é 5c7e408fa1f762fe5475e48bd87ceb50b9dc62b1 (CI 47604629362, quatro jobs aprovados).

- Código estável em src/; interface em web/; dados de referência em resources/.
- Código experimental isolado em research/ e comandos de desenvolvimento em tools/.
- Dados privados continuam na raiz data/ e são ignorados pelo Git, exceto a documentação da pasta.
- src/paths.js é a referência para diretórios persistentes e recursos, independente do diretório de execução.
- Testes do servidor e navegador copiam explicitamente o runtime para uma pasta temporária, sem acessar dados privados do usuário.
- Scripts de treinamento escrevem nos mesmos modelos de referência após --write; caminhos CLI atualizados.
- Nenhum treinamento disparado pela reorganização. A CI verifica funcionamento, caminhos e navegador.

O histórico 4.1.2 documenta comandos antigos e deve ser lido como registro histórico, não instrução atual. As rotas HTTP e o formato de dados foram preservados.
