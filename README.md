# ELIZA 2.0

Protótipo de uma IA conversacional local em português brasileiro, sem histórias obrigatórias e sem API externa. A primeira implementação web é independente do motor ELIZA 1.0, que permanece no arquivo original e poderá ser integrado posteriormente.

## Executar

Requer Node.js 18 ou superior. Não há dependências externas.

```sh
node server.js
```

Abra http://127.0.0.1:3000. Para executar os testes: `node --test`.

O modo normal é o padrão. O modo romântico oferece afeto e flerte leve; o modo flerte exige confirmação de maioridade na interface. Não há geração de linguagem por LLM: respostas são selecionadas de um repertório local, com correspondência textual e memória simples. A memória é gravada localmente em `data/local.json`; não é criptografada. O servidor é apenas para uso local, não para publicação na internet. O histórico pode ser apagado na interface.

## Motor conversacional 2.1

- 36 intenções com repertório inicial editável em `dialogues.json`.
- Normalização de abreviações, acentos e negações; correspondência por padrões, não compreensão semântica geral.
- Preferências explícitas: `gosto de jazz`, `não gosto de jazz`, `do que eu gosto?`, `esqueça jazz`. A remoção retira a preferência estruturada, não as mensagens históricas; para eliminar ambas, use Apagar memória.
- Continuidade temática curta e estado emocional simulado de resposta, sem atribuir sentimentos reais à IA.
- Três estilos disponíveis na interface: equilibrada, direta e brincalhona; altere respostas e tópicos em `personality.json` e `dialogues.json`.
- A confirmação de maioridade é autodeclarada e não constitui verificação de idade. O flerte é leve e não explícito. O modo escolhido é manual; a frase de limite interrompe a resposta de flerte naquele turno.
- O motor continua baseado em regras e não aprende automaticamente novos diálogos.

Execute `node --test` para testar o motor. O servidor permanece restrito ao computador local.

## Motor 2.2 — associação lexical e conhecimento

- 59 intenções, 346 padrões conversacionais e 147 respostas-base, além de variantes de estilo.
- `matcher.js` indexa padrões e compara grupos de palavras relevantes, com limiar de similaridade e margem entre candidatos. A associação aproximada é limitada a tópicos neutros; não é aplicada a flerte, romance ou frases negadas. Não é um modelo neural nem uma análise semântica geral. O valor de confiança é uma pontuação heurística, não uma probabilidade calibrada.
- `lexicon.json` contém grupos de sinônimos e formas relacionadas, palavras comuns e as intenções habilitadas para associação. Acrescente vocabulário ali sem alterar o motor.
- `knowledge.json` contém 24 perguntas factuais com respostas estáveis, selecionadas por correspondência exata de padrões normalizados. Para perguntas desconhecidas, a ELIZA não inventa fatos.
- As respostas continuam sendo compostas de regras, frases e fatos locais. A escolha de nome em saudações e a continuidade de tópicos são exemplos de composição contextual simples.
- Os modos existentes e o armazenamento local foram mantidos. O reconhecimento de um pedido para parar o flerte tem prioridade sobre um pedido de cantada na mesma mensagem, mas ainda não altera permanentemente o seletor de modo.

Exemplo: `Gostaria de dialogar sobre canções brasileiras` pode ser associado ao tópico música; `Qual é a capital do Brasil?` retorna a informação da base local.
