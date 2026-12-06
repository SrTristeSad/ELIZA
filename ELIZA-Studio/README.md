# ELIZA Studio 0.7.0 — experimental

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

A base de demonstração própria não depende dos arquivos do Chatbot. `INICIAR.bat` inicia o servidor local e abre a interface visual em http://127.0.0.1:7860. Mantenha o terminal aberto. Python 3.10+ é necessário; Node.js é opcional se você copiar datasets/seed.json diretamente para a etapa clean.

## Painel visual

Cole textos, importe TXT/TSV/JSON/JSONL, revise e prepare o vocabulário BPE. O rascunho é salvo em workspace/draft.json (sem criptografia, ignorado pelo Git); os pacotes ficam em hybrid-output/. A biblioteca de textos livres aceita documentos naturais sem perguntas; os diálogos continuam em área separada. O painel mostra o comando de treinamento local; a execução neural permanece separada e requer as dependências opcionais.

## Se não iniciar

Extraia o ZIP por completo. Execute DIAGNOSTICO.bat. A janela mostra o erro e permanece aberta. O arquivo studio-startup.log guarda os detalhes da inicialização. O inicializador verifica Python 3.10+, tenta o ambiente .venv, py e python; o servidor tenta portas 7860–7870 quando necessário. Nenhum dado da biblioteca é apagado. Não envie o log sem revisar caminhos pessoais.

## Limpeza automática e WhatsApp

Use Revisar automaticamente para comparar original e prévia limpa antes de salvar. O filtro remove linhas exatas de publicidade/navegação, numeração explícita de páginas, separadores, tags HTML conhecidas, links isolados, caracteres invisíveis e parágrafos longos adjacentes idênticos. Não reescreve a história nem corrige gramática por IA. Importação do WhatsApp: exporte TXT sem mídia, abra Diálogos, escolha WhatsApp, informe o nome exato do participante que fornecerá respostas e um código anônimo da conversa. Somente conversas individuais e formatos Android/iOS reconhecidos. Não use mensagens sem autorização. O original não é armazenado; nomes, horários e mensagens com mídia, links ou possíveis dados pessoais são descartados/mascarados. Revisão obrigatória antes do treino. Use o mesmo código para novas exportações da mesma conversa. O filtro não garante anonimização completa.

Modo automático: cole conteúdo, salve ou clique Preparar e treinar automaticamente, confirme o direito de uso. Menos de três grupos permite treino sem avaliação independente. Possíveis identificadores são mascarados, não há garantia de anonimização. PyTorch/NumPy necessários para treinar.

Preparação neural: MLP local de 9.315 parâmetros com classes útil/ruído/privado, combinada com regras conservadoras. Dados pessoais detectados são removidos em vez de mascarados. A rede usa exemplos sintéticos e ainda não tem avaliação em corpus real; consulte STUDIO.md.

A limpeza reconhece cabeçalhos de exportação WhatsApp Android/iOS também na biblioteca de textos, retirando data, hora, AM/PM, nome e delimitador. Mantém apenas a mensagem e suas continuações. Na aba Diálogos, o parser usa datas e remetentes apenas para formar pares; não entram no corpus. Reimporte exportações originais se uma versão antiga tiver alterado os cabeçalhos.

A versão 0.7.0 reconhece também exportações com cabeçalhos entre colchetes compactados em uma única linha, inclusive após avisos iniciais. Remove as variantes de marcação de mídia, inclusive mensagem de voz omitida e figurinha omitida.

## GPU integrada e retomada (0.7.0)

No Windows com Python 3.12 x64 e driver DirectX 12, execute INSTALAR_GPU.bat e depois INICIAR_GPU.bat. Clique Detectar GPUs e selecione explicitamente a integrada pelo nome. DirectML é experimental; operações incompatíveis podem falhar. Não há troca automática de dispositivo. Para CPU use INICIAR.bat. Para Intel XPU compatível instale a distribuição PyTorch XPU em um ambiente separado conforme https://docs.pytorch.org/docs/stable/notes/get_start_xpu.html. CPU permanece necessária para I/O e preparação. Retomar usa o último checkpoint completo do mesmo pacote, dimensão e lote; informe um total maior de épocas. O treinamento não é contínuo entre corpora diferentes. Veja AUDITORIA.md.
