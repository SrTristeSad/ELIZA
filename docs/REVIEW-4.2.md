# Revisão técnica 4.2.0 — 06/12/2026

Escopo: motor principal, isolamento dos experimentos, interface e verificações automatizadas. Não é auditoria exaustiva de todos os módulos.

## Evidência dos treinamentos

| Versão | Run | Parâmetros | NLL híbrida de teste | Decisão |
|---|---:|---:|---:|---|
| 1 | 47603897654 | 989745 | 5,3915 | Não usar: 43,5% tokens desconhecidos |
| 2 | 47604181751 | 493568 | 4,0466 | Não usar: frases incoerentes |
| 3 | 47604305904 | 591872 | 4,0280 | Pesquisa apenas |

V1 usa outro conjunto e tokenização; sua NLL não é diretamente comparável. V2 e V3 usam o mesmo conjunto, 336 exemplos derivados/autoriais, 269/34/33, com zero tokens desconhecidos. A diferença de NLL com prompts trocados foi 0,00315 na V2 e 0,01937 na V3. O ganho é pequeno, sem avaliação humana independente. Exemplo real V3: "Qual gênero literessantes?" para "O dia começou meio devagar.". Nenhuma versão está apta a substituir o chat.

## Alterações
- Retirado o modo experimental de respostas do chat e a cadeia de adaptações condicionais/contextuais. Classificação neural de intenção e emoção preservadas.
- Carregamento sob demanda dos geradores legados apenas em /api/language; erro do modelo opcional não impede o servidor de iniciar.
- Removida retomada automática de qualquer mensagem curta desconhecida; mantidas continuações explícitas e termos do assunto.
- Sincronização final do texto e metadados do histórico.
- Ferramentas de desenvolvimento recolhidas, controle de envio evita colisão com memória/laboratório.
- Workflow de treinamento manual; CI separado com Node Linux/Windows e navegador real.
- README principal reduzido, histórico preservado. Nenhuma migração de dados.

## Limitações
O chat ainda usa seleção/composição, não geração livre aprovada. Os geradores legados são mantidos por compatibilidade de ferramentas, isolados. A CI cobre regressões, não mede qualidade semântica universal. Sem mudanças em licença, infraestrutura remota ou conteúdo pessoal. Verifique a execução da CI antes de considerar esta versão validada.
