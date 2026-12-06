# Auditoria ELIZA Studio — 0.7.0

Escopo: código do Studio, pipeline, servidor local, treinamento, exportação e testes. Chatbot preservado.

| Prioridade | Achado | Alteração / situação |
|---|---|---|
| Alta | CPU fixa e GRU sem teste de hardware | Seleção explícita CPU/XPU/DirectML, teste de treino, GRU decomposta DirectML; GPU física pendente. |
| Alta | Sem retomada | last.pt atômico por época, metadados de compatibilidade e pesos portáveis. |
| Alta | Corpus antigo pode conter cabeçalhos | Validação de janelas e bloqueio de cabeçalhos/mídia conhecidos antes do pré-treino. |
| Alta | Privacidade limitada | Filtros atuais mantidos. Auditoria não garante anonimização; descarte corpus/checkpoints contaminados localmente. |
| Média | BPE recodifica chunks | Cache LRU limitado, sem alterar tokenização. |
| Média | Lote fixo | 1–32, logs de throughput, cancelamento. |
| Média | Dependências GPU podem conflitar | Ambiente .venv-dml separado e instalador Windows. |
| Alta | Treino incremental entre novos corpora | Pendente: congelamento do vocabulário, replay e avaliação independente; retomar não equivale a aprender novos dados. |
| Média | Processos independentes podem disputar workspace | Pendente: lock interprocesso; use uma instância por pasta. |
| Média | Interface síncrona durante tokenização | Pendente: fila de preparação e progresso granular. |
| Média | MLP de limpeza pequena e sintética | Pendente: corpus anotado representativo, métricas de falsos positivos/negativos. |
| Média | Modelo não ativado no Chatbot | Pendente: validação de respostas e integração controlada. |

GPU integrada: selecione o adaptador pelo nome; nenhum modelo de placa foi informado. Uso de GPU estrito na seleção do dispositivo, não garantia de que todas as operações internas do backend sejam executadas exclusivamente na GPU. Preparação, I/O, avaliação NumPy e exportação usam CPU. CPU pode superar iGPU em lotes pequenos. Testes CI usam CPU e paridade da GRU decomposta; não comprovam desempenho ou compatibilidade de drivers reais.

Fontes de compatibilidade: https://learn.microsoft.com/en-us/windows/ai/directml/pytorch-windows ; https://docs.pytorch.org/docs/stable/notes/get_start_xpu.html .
