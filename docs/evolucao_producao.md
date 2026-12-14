# Evolução para produção

O [README](../README.md) explica o projeto como ele é hoje. Este documento mostra o que mudaria em produção.

- [1. O que eu faria diferente](#1-o-que-eu-faria-diferente)
- [2. Atualização mensal da base, sem reconstruir tudo](#2-atualização-mensal-da-base-sem-reconstruir-tudo)
- [3. Riscos em produção e como mitigar](#3-riscos-em-produção-e-como-mitigar)

---

## 1. O que eu faria diferente
Hoje o projeto opera como um pipeline RAG multi-agente no phidata 2.5.5 (Bronze → Silver → Gold em `knowledge.jsonl` com 647 chunks, embeddings `text-embedding-3-small` no LanceDB local em `Agente/rag/`, retrieval k = 5 com corte de similaridade < 0,45 e geração com `gpt-4o` a temperatura 0 delegando cálculos ao Agente Matemático com `numexpr`). Com mais tempo ou recursos, eu evoluiria a solução para um **conversor de Texto para SQL baseado em LLM**:

1. **Consulta direta e estruturada:** extrair o esquema via SQLAlchemy (sem expor dados sensíveis), gerar queries SQL a partir da pergunta do usuário e executá-las no banco em vez de depender apenas de documentos textuais pré-gerados.
2. **Confiabilidade e segurança na execução:** restringir o acesso a read-only, bloquear comandos destrutivos, validar a SQL antes de rodar e tratar falhas de execução com correção guiada pelo erro e exemplos few-shot.
3. **Escala e experiência no frontend:** adicionar seleção inteligente de tabelas para bancos grandes, histórico de consultas, visualização dos resultados e observabilidade de latência, tokens e queries geradas.

**Deploy de produção na AWS.** O deploy realizado (1 EC2 + Caddy) foi escolhido pelo **custo** e serve bem para a demonstração. Mas ele tem limites: a única máquina é um ponto único de falha, o build é feito no próprio servidor, o site é aberto e o banco vetorial fica no disco da EC2. Para produção, eu faria assim:

| Camada | Demonstração | Produção |
|---|---|---|
| Imagem e entrega | Build na EC2, código via S3 | Imagem no **ECR**, com **CI/CD** (GitHub Actions ou CodePipeline): cada push gera, testa e publica a imagem |
| Execução | 1 EC2 com `docker compose` | **ECS Fargate** em 2 zonas, com auto scaling: `api` e `interface` como serviços separados |
| Entrada e HTTPS | Caddy + Let's Encrypt | **ALB** com certificado do **ACM**, **WAF** com limite de requisições por IP e login com **Cognito** |
| Segredos | `.env` na EC2 | **Secrets Manager** (ou SSM Parameter Store), lido pela role da tarefa |
| LLM | OpenAI, com chave | **Amazon Bedrock**: os dados não saem da conta e o acesso é por IAM, sem chave |
| Banco vetorial | LanceDB no disco da EC2 | LanceDB num bucket **S3** (compartilhado entre as tarefas) ou um banco vetorial gerenciado (OpenSearch Serverless ou RDS com pgvector) |
| Observabilidade | Logs do Docker | **CloudWatch**: um log por pergunta (latência, tokens, documentos, recusas), métricas e alarmes |

**Onde entra o Lambda:**
- **Na atualização dos dados, sim.** Hoje, para atualizar a base, é preciso rodar o notebook 01 de novo, copiar o `knowledge.jsonl` e reconstruir a imagem. Em produção:
  1. um CSV novo chega numa pasta `raw/` do **S3**;
  2. o evento do S3 dispara uma **Lambda**;
  3. ela valida o arquivo, refaz Bronze → Silver → Gold, gera os embeddings só dos registros novos e atualiza o índice no S3;
  4. a API passa a usar a versão nova sem novo deploy.

  É um trabalho curto, que acontece de vez em quando. Esse é o caso ideal do Lambda: só cobra quando há dado novo.
- **Na API, só com cuidado.** Rodar a `api` como Lambda (imagem de container + Function URL) faz sentido com pouco uso e intermitente, porque o custo fica perto de zero parado. Mas há três limites:
  - o **API Gateway** corta respostas em 29 s, e uma pergunta com tools pode passar disso;
  - a cada partida a frio, a Lambda precisa carregar o índice do LanceDB;
  - o **Streamlit não roda em Lambda**, porque usa WebSocket.

  Por isso a escolha seria **Fargate para a API e a tela** e **Lambda para a ingestão**.

**Outras melhorias:**
- **"Agente de Dados" com tools sobre a Gold** (funções Python que filtram e somam `fato_vendas.csv`). Resolve as **agregações com filtro**. O time multi-agente já está pronto para receber esse membro, ao lado do Agente Matematico.
- **Avaliação automática do agente:** um conjunto de perguntas com a resposta certa, para medir acertos a cada mudança.
- **Validar com o negócio as suposições da limpeza** ("Fechado", datas ambíguas, desconto).
- **Migrar de phidata 2.5.5 para Agno** (mesma biblioteca, nome novo). Corrige o `add_context` e permite RAG clássico (buscar sempre, sem depender de o agente decidir chamar a busca).
- **Testar provedores de LLM gratuitos, como o Groq.** Hoje o LLM é o `gpt-4o` (pago). O Groq oferece modelos abertos, como o Llama 3.3 70B, com plano gratuito e respostas rápidas.
  - **Troca simples:** o phidata já tem a classe do Groq (`phi.model.groq`), então a mudança no código é de uma linha: `model = Groq(id="llama-3.3-70b-versatile")`, nos dois agentes.
  - **Embeddings:** o Groq não gera embeddings. Dá para manter o `text-embedding-3-small` (custa centavos) ou usar um modelo gratuito rodando local (ex.: `multilingual-e5`), recriando o banco vetorial.
  - **Comparar os dois modelos com as mesmas perguntas:** acertos, recusas corretas, tempo de resposta e custo. Só troca se a qualidade não cair.
  - **Cuidados:** o plano gratuito tem limite de requisições por minuto; modelos abertos podem errar mais na chamada de tools (a delegação ao Agente Matematico precisa ser testada); e é preciso conferir para onde os dados vão antes de usar com dados reais.

**Segurança (o que já está coberto):** o prompt injection da D011 foi removido na Gold **e** o agente tem a instrução de ignorar ordens vindas dos documentos (duas camadas de defesa). O `.env` com a chave não vai para o Git (`.env.example` mostra o formato).

---

## 2. Atualização mensal da base, sem reconstruir tudo

A atualização é **incremental em todas as camadas**. Só o que é novo ou mudou é limpo, resumido e transformado em vetor; o resto é reaproveitado. Hoje, `RECRIAR_BANCO = True` reconstrói tudo, o que é barato com 647 documentos. Com dados chegando todo mês, o fluxo seria:

1. **Bronze:** o CSV do mês entra como uma nova partição (`ingestao=AAAA-MM`), sem mexer no que já existe. O arquivo original fica guardado para auditoria.
2. **Silver:** só as linhas novas passam pelas mesmas regras de limpeza do notebook 01. A deduplicação é feita **contra as chaves que já existem** (id da venda, CNPJ do comprador), para que uma venda reenviada não seja contada duas vezes.
3. **Gold:** os agregados (faturamento mensal, rankings, resumos por UF) são recalculados. É barato, porque são poucas linhas.
4. **Base de conhecimento:** o `knowledge.jsonl` é regenerado, e cada documento ganha um **hash do conteúdo**, uma "impressão digital" do texto.
5. **Indexação incremental no LanceDB**, comparando id e hash com a versão anterior:
   - **id novo** (as vendas do mês): gera o embedding e insere;
   - **mesmo id com hash diferente** (os poucos resumos que mudaram, cerca de 10, ou uma venda corrigida): gera o embedding de novo e substitui (*upsert*);
   - **id que sumiu** (registro removido na origem): apaga do índice;
   - **mesmo id e mesmo hash** (a grande maioria): **nada é recalculado**.

   O custo mensal fica restrito aos embeddings das vendas novas.
6. **Versão e volta atrás:** o índice novo é gravado como uma **nova versão**. Um conjunto de **perguntas de teste** roda contra ela. A API só passa a usar a versão nova se as respostas não piorarem; se piorarem, continua na anterior. O LanceDB já guarda versões, então voltar atrás é trocar o número da versão.

**Na AWS:** CSV na pasta `raw/` do S3 → o evento dispara uma **Lambda**, que roda os passos 1 a 5 e grava a Gold e o índice no S3 → as perguntas de teste rodam → a API passa a usar a versão nova **sem novo deploy**. Detalhes em [Deploy de produção na AWS](#1-o-que-eu-faria-diferente).

---

## 3. Riscos em produção e como mitigar

Os três maiores riscos de um agente com acesso a uma base de vendas:

| Risco | Exemplo neste projeto | O que já está feito | O que implementar em produção |
|---|---|---|---|
| **1. Resposta errada com cara de certa** (número inventado, agregado calculado errado, conclusão sem base) | Faturamento de um vendedor em um ano: não há resumo pronto, e o agente poderia usar o total da empresa no lugar | Agente lê **só a Gold**; recusa obrigatória quando não há documento; cita o id da fonte; temperatura 0; contas feitas pelo Python (Agente Matematico) | Funções fixas (ou SQL **só de leitura**) para os agregados, para que o LLM não precise somar; conferir o número da resposta contra a fonte; testes automáticos a cada mudança, bloqueando a versão que piorar |
| **2. Prompt injection** (instruções escondidas nos dados ou digitadas pelo usuário para mudar o comportamento do agente) | A decisão **D011** tinha um texto mandando a IA dizer que a base tem nota 10 | Texto limpo na Silver/Gold; instrução de ignorar ordens vindas dos documentos; `reasoning` desligado (o teste mostrou que ele abria brecha) | Filtros de entrada e saída (por exemplo, **Bedrock Guardrails**); agente **sem nenhuma ferramenta de escrita**; lista fechada de ferramentas permitidas; documentos sempre marcados como "dado", nunca como "instrução" |
| **3. Acesso indevido, vazamento e abuso** (dados pessoais expostos, consultas que apagam ou pesam no banco, custo descontrolado) | Com acesso direto, o agente poderia ler e-mails e telefones de compradores ou rodar uma consulta pesada; com o site aberto, qualquer um gasta a chave da OpenAI | Gold sem e-mail e telefone; agente **só lê** (sem SQL livre, sem escrita); chave fora do Git; na AWS, chave exclusiva com **limite de gasto**, só as portas 80 e 443 abertas | Usuário do banco **só de leitura**, sobre **visões sem dados pessoais**; validação da SQL (só `SELECT`, com `LIMIT`) e tempo máximo por consulta; login (**Cognito**) e permissão por perfil; **WAF** com limite de requisições; registro de cada pergunta (quem, o quê, quais documentos) e **alarmes de custo** |
