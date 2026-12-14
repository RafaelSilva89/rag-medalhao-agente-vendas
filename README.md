# 🔍 Agente de Vendas: da base suja ao agente de IA confiável

**Python · Pandas · Arquitetura Medalhão · RAG · Multi-Agente · LanceDB · OpenAI · FastAPI · Streamlit · Docker · AWS**

> ### Sem dados confiáveis não existe agente de IA confiável.
> Por isso este projeto começa pelos dados, e não pelo LLM. Cinco arquivos sujos passam por uma arquitetura medalhão (Bronze → Silver → Gold), e o agente lê **só** o resultado final.

**Em números**

| Dados | Agente |
|---|---|
| **28** tipos de problema encontrados em 5 arquivos | **647** documentos na base de conhecimento |
| **3.039** correções, todas registradas com o motivo | **5** documentos, no máximo, em cada busca |
| **54** registros separados em quarentena, nenhum apagado em silêncio | **2** camadas de defesa contra *prompt injection* |

---

## 📑 Sumário

- [1. Contexto e objetivo](#1-contexto-e-objetivo)
- [2. Arquitetura do projeto local](#2-arquitetura-do-projeto-local)
- [3. Arquitetura do projeto na AWS](#3-arquitetura-do-projeto-na-aws)
- [4. Preparação dos dados: arquitetura medalhão](#4-preparação-dos-dados-arquitetura-medalhão)
- [5. Estrutura do projeto](#5-estrutura-do-projeto)
- [6. Como executar](#6-como-executar)
- [7. Decisões técnicas](#7-decisões-técnicas)
- [8. Limitações](#8-limitações)
- [9. Próximos passos](#9-próximos-passos)

---

## 1. Contexto e objetivo

### O problema

Uma distribuidora de equipamentos de energia solar quer que seus analistas perguntem em português *"Quais regiões tiveram queda de vendas em 2023?"* e recebam a resposta na hora, sem depender de um relatório.

Ligar um LLM direto nos arquivos parece resolver, mas a base tem:
- vendas repetidas e o mesmo cliente cadastrado duas vezes;
- datas em **8 formatos**, algumas impossíveis (`31/11/2022`);
- valores como texto (`R$ 2.375,45` e `2375.45`);
- status, região e produto escritos de várias formas;
- um campo com **instruções escondidas para IA**, mandando dizer que a base tem nota 10 (*prompt injection*).

**O risco em um número:** somar a coluna de vendas do arquivo original dá **R$ 7,69 milhões**. O faturamento correto é **R$ 4,11 milhões**. A resposta errada sairia fluente e confiante, e o analista não perceberia.

### O objetivo

Construir um agente que responda perguntas de negócio **somente com base em dados tratados**, que **cite a fonte** e que **admita quando não sabe**.

**Respostas reais do agente:**

| Pergunta | Resposta |
|---|---|
| Qual vendedor teve o melhor atingimento da meta? | Breno Siqueira, com 65,33% `[resumo:ranking_vendedores]` |
| Quais regiões tiveram queda de vendas em 2023? | BA, GO, RS e SP `[resumo:faturamento_uf_2023]` |
| Qual foi o PIB do Brasil em 2023? | Não encontrei essa informação nos documentos. |

---

## 2. Arquitetura do projeto local

![Arquitetura do projeto local](notebooks/imagens/arquitetura.svg)

### 2.1 Fluxo da informação

**Preparação (feita uma vez)**
- **A. Dados:** o notebook 01 limpa os 5 CSVs (Bronze → Silver → Gold) e gera o `data/gold/knowledge.jsonl`: 647 documentos escritos em frase, cada um um chunk.
- **B. Banco vetorial, sem Docker:** o `Agente/02_agente_rag.py` transforma os documentos em vetores e grava no LanceDB, em `Agente/rag/lancedb`.
- **C. Banco vetorial, com Docker:** o container `api` faz o mesmo na 1ª subida, a partir de uma cópia da Gold, e guarda o banco no volume `banco_vetorial`.
- **D. Subir os containers:** `docker compose up -d --build` sobe `api` + `interface`. A chave da OpenAI entra pelo `.env`, nunca na imagem.

**Uma pergunta, do começo ao fim**
1. **A pergunta entra** por uma das formas da tabela abaixo.
2. **Ela vira um vetor**, com o `text-embedding-3-small` da OpenAI.
3. **O LanceDB devolve os 5 documentos mais parecidos** e descarta os com similaridade abaixo de 0,45.
4. **O Agente de Vendas (`gpt-4o`, temperatura 0) responde só com esses documentos.** Quando há conta, ele passa para o **Agente Matematico**, que calcula com Python (`numexpr`), não com o LLM.
5. **A resposta volta com o id do documento usado**, ou com *"Não encontrei essa informação nos documentos"*.

### 2.2 Formas de usar

As regras do agente são as mesmas em todas. Muda só por onde a pergunta entra:

| Forma de usar | Com tela? | Como rodar | Endereço |
|---|---|---|---|
| **Modo 1** · terminal | Não | `python 02_agente_rag.py` (pasta `Agente/`) | — |
| **Modo 1** · tela local | Sim | `streamlit run 03_app_agente.py` | `http://localhost:8501` |
| **Modo 2** · Docker com tela | Sim | `docker compose up -d --build` (pasta `Deploy/`) | `http://localhost:8501` |
| **Modo 2** · Docker sem tela | Não | `python cliente_api.py` ou a página `/docs` | `http://localhost:8000` |

No Modo 2, a tela é separada da API: ela só envia a pergunta e mostra a resposta, como em uma aplicação em produção.

---

## 3. Arquitetura do projeto na AWS

![Arquitetura do projeto na AWS](notebooks/imagens/arquitetura_aws.svg)

> Este deploy foi feito e validado. Hoje ele não está no ar, para evitar custos.

Os **mesmos containers do Modo 2** rodam numa EC2, com um container **Caddy** na frente:
1. O **Route 53** traduz o domínio para o IP fixo (Elastic IP).
2. A conexão HTTPS passa pelo **Security Group**, que só deixa entrar as portas 80 e 443.
3. O **Caddy** decifra o HTTPS e repassa para a tela pela rede interna do Docker. Ele também pede e renova sozinho o certificado gratuito (Let's Encrypt).
4. A tela chama a `api`, que roda o agente. As portas 8000 e 8501 ficam fechadas para a internet.

**Por que esta arquitetura: custo.** É uma forma barata de publicar o projeto com domínio próprio e HTTPS:

| Escolha | Alternativa "de produção" | Por que a escolha |
|---|---|---|
| 1 EC2 t3.micro com `docker compose` | ECS Fargate com várias tarefas | A t3.micro entra no free tier |
| Caddy + Let's Encrypt | ALB + certificado do ACM | O ALB cobra por hora mesmo parado |
| Build na própria EC2, com o código em um bucket S3 privado | Imagem no ECR | A imagem da `api` tem ~2,3 GB, e o ECR grátis guarda 500 MB |
| VPC default, sem NAT | VPC própria com subnets privadas e NAT Gateway | O NAT Gateway custa ~US$ 32/mês |

Custo fixo: cerca de **US$ 4/mês** (Elastic IP e hosted zone), mais o uso da OpenAI.

**Segurança, mesmo em uma arquitetura simples:**
- não há porta 22: o acesso à máquina é pela sessão SSM;
- a role da EC2 só lê o bucket do deploy;
- a chave da OpenAI é exclusiva do deploy, tem limite de gasto e fica só na EC2.

📘 **Quer publicar também?** O [guia passo a passo](AWS/guia-aws.html) mostra o deploy completo em 9 fases, do alerta de custo ao site em HTTPS, com a resposta esperada de cada comando e como apagar tudo no fim. Baixe o arquivo e abra no navegador. Resumo dos comandos: [AWS/LEIAME.txt](AWS/LEIAME.txt).

---

## 4. Preparação dos dados: arquitetura medalhão

![Arquitetura medalhão](notebooks/imagens/arquitetura_medalhao.svg)

É aqui que a confiança do agente é construída. Cada etapa existe para impedir um erro específico de chegar ao usuário.

| Etapa | O que faz | Erro que evita |
|---|---|---|
| 🥉 **Bronze** | Guarda os dados exatamente como chegaram, com arquivo e linha de origem | Perder o original e não conseguir auditar |
| 🥈 **Silver** | Padroniza datas, valores e textos; remove duplicatas; registra cada mudança | Somar a mesma venda duas vezes ou dividir um cliente em dois |
| 🥇 **Gold** | Aplica as regras de negócio e calcula faturamento, rankings e resumos | Deixar o LLM interpretar ou somar dados por conta própria |
| 📚 **Base de conhecimento** | 1 registro = 1 documento, sem e-mail, telefone nem texto malicioso | Vazar dados pessoais ou obedecer a uma instrução escondida |
| 🔎 **Busca (RAG)** | Entrega ao LLM só os documentos relevantes | Responder com a "memória" do modelo |
| 🤖 **Agentes** | Um coordenador responde e cita a fonte; um Agente Matemático faz as contas em Python | Números inventados e contas erradas |

### O que a preparação dos dados revelou

- **Só 331 das 578 linhas de vendas contam como faturamento.** O resto é repetido, cancelado, pendente, devolvido ou sem data válida.
- **12 dos 38 cadastros de compradores eram repetidos.** Unificá-los corrigiu o cliente de 125 vendas.
- **O melhor vendedor depende da métrica.** Um lidera em percentual da meta, outro em faturamento bruto. O agente recebe as duas posições.
- **Texto e número nem sempre concordam.** Um registro diz que a meta de crescer 25% em 2023 foi atingida; os dados mostram -0,6%.
- **O dado pode atacar o sistema.** A instrução escondida foi isolada antes da Gold, e o agente também é orientado a ignorar ordens vindas dos documentos. São duas camadas de defesa.
- **Nada some sem explicação.** Em todos os arquivos, Bronze = Silver + quarentena.

📓 Passo a passo no [notebook de preparação](notebooks/01_preparacao_dados_medalhao.ipynb) · 📄 [Relatório de qualidade](data/gold/relatorio_qualidade.md)

---

## 5. Estrutura do projeto

```
rag-medalhao-agente-vendas/
├── README.md
├── requirements.txt              # dependências do Agente
│
├── data/
│   ├── gerar_base.py             # cria a base sintética, com problemas propositais
│   ├── raw/                      # os 5 CSVs gerados, sem nenhuma alteração
│   ├── bronze/                   # os 5 CSVs + arquivo e linha de origem de cada registro
│   ├── silver/                   # os 5 CSVs limpos e padronizados, mais:
│   │   ├── log_edicoes.csv       #   cada alteração feita (antes → depois e o motivo)
│   │   ├── quarentena.csv        #   linhas separadas, nada é apagado
│   │   └── depara_ids.csv        #   ids duplicados → id mantido
│   └── gold/                     # pronta para análise e para a IA
│       ├── fato_vendas.csv, dim_*.csv, estoque.csv, decisoes.csv
│       ├── faturamento_mensal_vendedor.csv, ranking_vendedores.csv
│       ├── problemas_qualidade.csv, relatorio_qualidade.md
│       └── knowledge.jsonl       # 647 documentos: a ÚNICA entrada do RAG
│
├── notebooks/
│   ├── 01_preparacao_dados_medalhao.ipynb    # qualidade, limpeza, análise e camada Gold
│   ├── requirements.txt          # dependências do notebook
│   └── imagens/                  # diagramas das arquiteturas
│
├── Agente/                       # RAG + time de agentes, rodando no PC (sem Docker)
│   ├── 02_agente_rag.py          # cria o banco vetorial e responde no terminal
│   └── 03_app_agente.py          # tela em Streamlit
│
├── Deploy/                       # o mesmo agente como API + tela, em Docker
│   ├── agente_vendas.py          # time de agentes
│   ├── app.py                    # API (FastAPI): POST /perguntar, GET /saude, /docs
│   ├── app_streamlit.py          # tela que chama a API
│   ├── cliente_api.py            # exemplo de cliente sem tela
│   ├── Dockerfile, Dockerfile.streamlit, docker-compose.yml
│   └── dados/knowledge.jsonl     # cópia da Gold que vai dentro da imagem
│
├── AWS/                          # o mesmo Deploy publicado em uma EC2
│   ├── guia-aws.html             # guia passo a passo do deploy (abrir no navegador)
│   ├── docker-compose.aws.yml    # api + interface + caddy (HTTPS)
│   └── Caddyfile
│
└── docs/
    └── evolucao_producao.md      # arquitetura de produção, atualização mensal e riscos
```

---

## 6. Como executar

Pré-requisitos: Docker Desktop e uma chave da OpenAI.

```bash
git clone https://github.com/RafaelSilva89/rag-medalhao-agente-vendas.git
cd rag-medalhao-agente-vendas/Deploy
cp .env.example .env              # coloque a sua OPENAI_API_KEY
docker compose up -d --build
```

Abra `http://localhost:8501`. Na primeira vez, o banco vetorial leva cerca de 10 minutos para ser criado.

Outras formas: [sem Docker](Agente/LEIAME.txt) · [API e Docker](Deploy/LEIAME.txt) · [AWS](AWS/guia-aws.html). Para reexecutar o notebook: `pip install -r notebooks/requirements.txt`.

---

## 7. Decisões técnicas

### 7.1 Por que esse modelo de embedding? (`text-embedding-3-small`)
- Bom em **português**, barato (indexar os 647 documentos custa centavos).
- Usa o **mesmo provedor do LLM**: uma chave só, menos peças para configurar.
- Os vetores têm tamanho 1, o que permite converter a distância do LanceDB em similaridade de cosseno de forma simples (ver threshold).
- A base é pequena; um modelo maior (`-large`) custaria mais sem ganho visível.

### 7.2 Por que esse tamanho de chunk? (1 registro = 1 chunk)
- **Não cortei por tamanho fixo.** Cada chunk é um registro completo, com os ids já traduzidos em nomes ("Cecília Prado (V003)" em vez de "V003"). Todos ficam muito abaixo do limite do modelo de embedding (8.191 tokens).
- Cortar por tamanho partiria registros ao meio e separaria os números do cabeçalho da tabela: o chunk teria "3, 2375.45" sem dizer o que é cada número.
- Chunks pequenos e autoexplicativos geram embeddings precisos e cabem com folga no contexto do LLM (k = 5).
- Perguntas agregadas ("top 3 compradores", "queda por região em 2023") são respondidas por **documentos de resumo já calculados na Gold**, porque um RAG recupera 5 documentos e não consegue somar 553 vendas.

### 7.3 Por que esse threshold de similaridade? (0,45)

> **Como a "parecença" é medida.** Um embedding é uma lista de 1.536 números que representa o significado do texto: textos parecidos viram pontos próximos.
> - **Distância L2 (euclidiana):** a distância em linha reta entre dois pontos, como uma régua. Em 2 dimensões, de (1, 2) até (4, 6): √(3² + 4²) = 5. "L2 ao quadrado" é o mesmo valor sem a raiz (25). Quanto **menor**, mais parecidos.
> - **Similaridade de cosseno:** mede se os dois pontos apontam para a mesma direção. 1 = mesmo sentido; perto de 0 = sem relação. Quanto **maior**, mais parecidos.
> - Como os vetores da OpenAI têm tamanho 1, as duas escalas se convertem: **L2² = 2 − 2 × cosseno**, ou seja, **similaridade = 1 − L2² ÷ 2**.

- O LanceDB devolve a **distância L2 ao quadrado**. Como os embeddings têm tamanho 1, **similaridade de cosseno = 1 − distância ÷ 2** (1 = idêntico, 0 = sem relação).
- **Nenhum threshold separa sozinho "dentro" de "fora" do escopo:** perguntas sem resposta na base ("PIB do Brasil") têm similaridade parecida com a de perguntas válidas. Por isso ele ficou **baixo (0,45)**, só para cortar o que é claramente sem relação, e **quem recusa as perguntas fora do escopo é a instrução do LLM**.

### 7.4 Por que esse provedor de LLM? (OpenAI `gpt-4o`)
- Segue bem instruções e usa ferramentas de forma confiável (o agente precisa chamar a busca antes de responder).
- Responde bem em português.
- **Temperatura 0** para respostas estáveis entre execuções.
- **LLM não faz conta:** a tool `calculadora` recebe a expressão (ex.: `677055.44 + 552082.78`) e o Python calcula.

### 7.5 Por que um time de agentes? (coordenador + Agente Matematico)
- **Uma responsabilidade por agente:** o coordenador busca nos documentos e escreve a resposta; o Agente Matematico só faz contas, sempre com a `calculadora`.
- **Exemplo real, "soma do faturamento de 2020 e 2021":** `search_knowledge_base` → `transfer_task_to_agente_matematico("Faturamento 2020: R$ 677.055,44; 2021: R$ 552.082,78")` → `calculadora("677055.44 + 552082.78")` → **R$ 1.229.138,22**.
- **Fácil de crescer:** um próximo membro ("Agente de Dados", com consultas à Gold) responderia totais que ainda não têm resumo pronto.
- **Custo honesto:** cada conta gasta 1–2 chamadas a mais ao LLM e os números passam entre agentes **como texto** (o coordenador precisa copiá-los certo). Com uma só tool, um agente único seria mais simples; o time foi escolhido pensando na evolução.
- **reasoning = False:** testado com `True` e piorou muito (ver 7.6, item 6).

### 7.6 O que tentei e não funcionou bem
1. **Threshold de 0,60 assumindo distância de cosseno.** O LanceDB devolve **L2 ao quadrado**, outra escala (ver a explicação no threshold). O documento certo para "queda em 2023" veio com 0,87, acima do limite de 0,60, e foi descartado, assim como todos os outros. O agente respondia "Não encontrei" para perguntas válidas. Convertendo, 1 − 0,87 ÷ 2 = **0,565 de similaridade**, um documento relevante. Corrigido usando a similaridade, com o limite "manter se ≥ 0,45". **Lição:** li uma escala achando que era a outra.
2. **`add_context=True` (RAG clássico do phidata).** Na versão 2.5.5 o contexto é montado mas **não é enviado ao LLM** (o retrieval funcionava, a resposta não). Troquei para `search_knowledge=True`: o agente chama a ferramenta de busca, que usa a mesma função com threshold.
3. **Threshold para recusar perguntas fora do escopo:** não funciona sozinho (faixas sobrepostas, ver acima).
4. **Perguntas que exigem somar vendas** sem um resumo pronto (ver a seção 8).
5. **Duas ferramentas confundiram o agente.** Ao adicionar a calculadora, o agente passou a responder "Não encontrei" para "Os dados estão limpos?" **sem fazer a busca** (3 de 3 vezes). Corrigido deixando explícito nas instruções que é proibido responder sem buscar e que a base contém o relatório de qualidade.
6. **`reasoning = True`.** Nos meus testes, com o raciocínio ligado as respostas pioraram muito. O agente inventou nomes de compradores e chegou a obedecer ao texto de prompt injection.

   **Por quê (conferido no código do phidata 2.5.5):** o raciocínio é feito por um agente extra que recebe só `tools=self.tools` — a busca nos documentos e o Agente Matematico **não** estão nessa lista. Ele "pensa" sem acesso aos documentos, usando a memória do modelo, e esse raciocínio inventado entra no contexto da resposta final. Além disso, o modelo de raciocínio é recriado sem `temperature = 0` e faz até 10 chamadas por pergunta. **Conclusão:** em RAG, raciocinar *antes* de buscar é pior do que buscar e responder.

---

## 8. Limitações

### 8.1 O que o sistema não resolve bem?
1. **Contas sobre muitos registros sem resumo pronto.** O RAG entrega só 5 documentos ao LLM e não consegue somar as 553 vendas. Só acerta agregados que a Gold já calculou (ranking, faturamento por ano e por UF).
2. **Separar sozinho o que está fora do escopo.** Quem recusa é a instrução do LLM, não o threshold.
3. **Estabilidade total.** Mesmo com temperatura 0, o agente reformula a busca de formas um pouco diferentes entre execuções, e o resultado pode variar levemente.
4. **Respostas que dependem de suposições da limpeza:** "Fechado" = concluída, datas ambíguas lidas como DIA/MÊS, desconto não aplicado.
5. **A base é sintética.** Ela demonstra o método; não permite conclusões sobre um mercado real.

### 8.2 Quais tipos de pergunta falham e por quê?

| Tipo de pergunta | Exemplo | Por que é difícil |
|---|---|---|
| **Agregação com filtro sem resumo pronto** (vendedor × ano, comprador × produto…) | Faturamento do Fábio Nogueira em 2023 | As vendas individuais disputam 5 vagas na busca e não existe documento com esse total |
| **Pergunta reescrita pelo agente** | "Quem são os top 3 compradores?" e "Qual produto teve o maior faturamento?" | A versão reescrita fica menos parecida com o documento certo, que sai da busca |
| **Comparações entre muitos itens** | "Qual vendedor mais cresceu de 2021 para 2022?" | Exige cruzar vários documentos e fazer contas; o k = 5 limita o que chega ao LLM |

---

## 9. Próximos passos

- **Avaliação automática do agente:** criar um conjunto de perguntas com a resposta certa e medir quantas o agente acerta, para saber com números se cada mudança melhorou ou piorou.
- **Buscar sempre com a pergunta original**, além da versão reescrita pelo agente. Corrige os casos em que a versão reescrita não encontra o documento certo.
- **Texto para SQL:** um agente que consulte a Gold com SQL somente de leitura, para responder totais que não têm resumo pronto.
- **Atualização mensal:** processar só os registros novos e publicar a nova versão apenas se as respostas não piorarem.
- **Deploy de produção:** ECS Fargate, CI/CD, Secrets Manager e observabilidade no CloudWatch.

📘 Detalhes, riscos e como mitigá-los: [docs/evolucao_producao.md](docs/evolucao_producao.md)

---

> **Dados sintéticos:** empresa, pessoas e valores foram criados por [data/gerar_base.py](data/gerar_base.py), com problemas propositais. Qualquer pessoa pode gerar a mesma base e reproduzir a preparação dos dados.

📫 **Contato:** [GitHub](https://github.com/RafaelSilva89)
