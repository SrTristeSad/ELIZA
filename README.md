# ELIZA 2.0

Protótipo de uma IA conversacional local em português brasileiro, sem histórias obrigatórias e sem API externa. A primeira implementação web é independente do motor ELIZA 1.0, que permanece no arquivo original e poderá ser integrado posteriormente.

## Executar

Requer Node.js 18 ou superior. Não há dependências externas.

```sh
node server.js
```

Abra http://127.0.0.1:3000. Para executar os testes: `node --test`.

O modo normal é o padrão. O modo romântico oferece afeto e flerte leve; o modo flerte exige confirmação de maioridade na interface. Não há geração de linguagem por LLM: respostas são selecionadas de um repertório local, com correspondência textual e memória simples. A memória é gravada localmente em `data/local.json`; não é criptografada. O servidor é apenas para uso local, não para publicação na internet. O histórico pode ser apagado na interface.
