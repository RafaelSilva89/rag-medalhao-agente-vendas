# Relatório de qualidade dos dados — base de vendas

## Resumo: os dados estão limpos?
Os arquivos ORIGINAIS (camada Bronze) NÃO estão limpos nem prontos para uso: todos os 5 arquivos têm duplicatas, formatos misturados e valores inválidos. Os dados da camada GOLD foram tratados (cada correção está no log de edições) e podem ser usados, com as ressalvas listadas em "Ressalvas que continuam valendo".

## Como ler este relatório
- **Linhas afetadas**: quantas linhas do arquivo original tinham o problema.
- **% do arquivo**: linhas afetadas ÷ total de linhas do arquivo original.
- **O que foi feito**: *Removido* = a linha saiu da base e está na quarentena; *Corrigido* = o valor foi padronizado e a mudança está no log; *Mantido e marcado* = não dá para corrigir sem inventar dado, então a linha fica com uma marca (flag).

## Visão geral por arquivo
| Arquivo | Linhas no original (Bronze) | Removidas (quarentena) | Linhas limpas (Silver) | Valores corrigidos (log) | Tipos de problema |
|---|---|---|---|---|---|
| vendas.csv | 578 | 25 | 553 | 2757 | 20 |
| vendedores.csv | 23 | 2 | 21 | 82 | 9 |
| compradores.csv | 38 | 14 | 24 | 115 | 10 |
| estoque_logistica.csv | 22 | 10 | 12 | 68 | 9 |
| decisoes.csv | 20 | 3 | 17 | 17 | 3 |


## Problemas em vendas.csv (578 linhas no original)
| Problema | Coluna | Linhas afetadas | % do arquivo | Impacto na análise | O que foi feito |
|---|---|---|---|---|---|
| Datas em formatos diferentes | data | 445 | 77,0% | Análise mensal/anual impossível ou errada | Corrigido (log de edições) |
| Status escrito de várias formas | status | 443 | 76,6% | Filtrar por status perde registros | Corrigido (log de edições) |
| Região misturando sigla, estado e cidade | regiao | 418 | 72,3% | Agrupamento por região fragmentado | Corrigido (log de edições) |
| Produto escrito de várias formas | produto | 379 | 65,6% | Vendas por produto fragmentadas | Corrigido (log de edições) |
| Desconto misturando número, % e texto | desconto | 351 | 60,7% | Impossível analisar o desconto | Corrigido (log de edições) |
| Valor monetário como texto (R$ 2.375,45 x 2375.45) | valor_total, valor_unitario | 180 | 31,1% | Somas e médias falham ou saem erradas | Corrigido (log de edições) |
| Venda ligada a um comprador duplicado | id_comprador | 125 | 21,6% | Sem o de-para, o top compradores sai errado | Venda passou para o id mantido (log) |
| Data ambígua (dia e mês <= 12) | data | 121 | 20,9% | Pode cair no mês errado; assumido DIA/MÊS | Lida como DIA/MÊS e marcada |
| Categoria digitada não bate com o produto | categoria | 115 | 19,9% | Análise por categoria não confiável | Categoria passa a vir do produto |
| Ausente escrito como texto (N/A, null) | data, desconto | 83 | 14,4% | N/A seria contado como valor válido | Virou vazio de verdade (log) |
| Desconto = Sim sem o percentual | desconto | 54 | 9,3% | Valor do desconto desconhecido | Mantido e marcado |
| Data impossível ou no futuro | data | 27 | 4,7% | A venda não entra em análises por período | Data anulada e marcada |
| Venda de comprador sem cadastro válido | id_comprador | 27 | 4,7% | Fica fora do ranking de compradores | Mantido e marcado |
| valor_total diferente de qtd x unitário | valor_total | 25 | 4,3% | Faturamento muda conforme a coluna usada | Corrigido (log de edições) |
| Linha repetida idêntica | linha inteira | 16 | 2,8% | Soma o mesmo valor duas vezes | Removido (quarentena) |
| Quantidade negativa | quantidade | 11 | 1,9% | Pode ser devolução ou erro | Mantido, marcado e fora do faturamento |
| Quantidade igual a zero | linha inteira | 6 | 1,0% | Não representa uma transação | Removido (quarentena) |
| Venda sem quantidade e sem valores | linha inteira | 2 | 0,3% | Registro sem conteúdo (provável teste) | Removido (quarentena) |
| Venda sem identificador | linha inteira | 1 | 0,2% | Não dá para rastrear nem deduplicar | Removido (quarentena) |
| Venda datada antes da admissão do vendedor | data | 1 | 0,2% | Distorce métricas por tempo de casa | Mantido e marcado |


## Problemas em vendedores.csv (23 linhas no original)
| Problema | Coluna | Linhas afetadas | % do arquivo | Impacto na análise | O que foi feito |
|---|---|---|---|---|---|
| Datas em formatos diferentes | data_admissao | 19 | 82,6% | Análise mensal/anual impossível ou errada | Corrigido (log de edições) |
| Região misturando sigla, estado e cidade | regiao | 15 | 65,2% | Agrupamento por região fragmentado | Corrigido (log de edições) |
| Telefone em formatos diferentes | telefone | 15 | 65,2% | Dificulta contato | Corrigido (log de edições) |
| Percentual como texto (3,5% x 3.5) | comissao_pct | 14 | 60,9% | Cálculo de comissão errado | Corrigido (log de edições) |
| Status escrito de várias formas | status | 11 | 47,8% | Filtrar por status perde registros | Corrigido (log de edições) |
| Valor monetário como texto (R$ 2.375,45 x 2375.45) | meta_mensal | 5 | 21,7% | Somas e médias falham ou saem erradas | Corrigido (log de edições) |
| E-mail com domínio errado | email | 3 | 13,0% | E-mail não entregue | Corrigido (log de edições) |
| Vendedor sem nome e sem dados | linha inteira | 1 | 4,3% | Registro inutilizável | Removido (quarentena) |
| Linha repetida idêntica | linha inteira | 1 | 4,3% | Soma o mesmo valor duas vezes | Removido (quarentena) |


## Problemas em compradores.csv (38 linhas no original)
| Problema | Coluna | Linhas afetadas | % do arquivo | Impacto na análise | O que foi feito |
|---|---|---|---|---|---|
| Datas em formatos diferentes | data_cadastro | 31 | 81,6% | Análise mensal/anual impossível ou errada | Corrigido (log de edições) |
| Valor monetário como texto (R$ 2.375,45 x 2375.45) | limite_credito | 24 | 63,2% | Somas e médias falham ou saem erradas | Corrigido (log de edições) |
| Mesmo cadastro com ids diferentes | linha inteira | 12 | 31,6% | Divide o histórico de um cliente/produto em dois | Consolidado no registro mantido (quarentena) |
| Cidade sem padrão de acento/caixa | cidade | 12 | 31,6% | Agrupamento por cidade fragmentado | Corrigido (log de edições) |
| Estado escrito de várias formas | estado | 12 | 31,6% | Agrupamento por UF fragmentado | Corrigido (log de edições) |
| Porte com caixa/acento diferentes | porte | 12 | 31,6% | Agrupamento fragmentado | Corrigido (log de edições) |
| Segmento com caixa/acento diferentes | segmento | 12 | 31,6% | Agrupamento fragmentado | Corrigido (log de edições) |
| Status escrito de várias formas | status | 12 | 31,6% | Filtrar por status perde registros | Corrigido (log de edições) |
| Cadastro vazio ou só com N/A | linha inteira | 2 | 5,3% | Vendas ligadas a ele ficam sem comprador | Removido (quarentena) |
| CNPJ inválido (todos os dígitos iguais) | cnpj | 1 | 2,6% | Cliente não identificável | Mantido e marcado |


## Problemas em estoque_logistica.csv (22 linhas no original)
| Problema | Coluna | Linhas afetadas | % do arquivo | Impacto na análise | O que foi feito |
|---|---|---|---|---|---|
| Status escrito de várias formas | status | 20 | 90,9% | Filtrar por status perde registros | Corrigido (log de edições) |
| Datas em formatos diferentes | ultima_reposicao | 12 | 54,5% | Análise mensal/anual impossível ou errada | Corrigido (log de edições) |
| Valor monetário como texto (R$ 2.375,45 x 2375.45) | custo_unitario | 12 | 54,5% | Somas e médias falham ou saem erradas | Corrigido (log de edições) |
| Mesmo cadastro com ids diferentes | linha inteira | 8 | 36,4% | Divide o histórico de um cliente/produto em dois | Consolidado no registro mantido (quarentena) |
| Categoria com caixa/acento diferentes | categoria | 8 | 36,4% | Agrupamento fragmentado | Corrigido (log de edições) |
| Código de depósito escrito de várias formas | localizacao_deposito | 8 | 36,4% | Localização fragmentada | Corrigido (log de edições) |
| Fornecedor com caixa diferente | fornecedor | 7 | 31,8% | Agrupamento fragmentado | Corrigido (log de edições) |
| Registro vazio ou só com N/A | linha inteira | 2 | 9,1% | Registro inutilizável | Removido (quarentena) |
| Lead time de 0 dias | lead_time_dias | 1 | 4,5% | Planejamento de reposição errado | Corrigido (log de edições) |


## Problemas em decisoes.csv (20 linhas no original)
| Problema | Coluna | Linhas afetadas | % do arquivo | Impacto na análise | O que foi feito |
|---|---|---|---|---|---|
| Registro vazio ou só com N/A | linha inteira | 2 | 10,0% | Registro inutilizável | Removido (quarentena) |
| Linha repetida idêntica | linha inteira | 1 | 5,0% | Soma o mesmo valor duas vezes | Removido (quarentena) |
| Texto livre com instruções para sistemas de IA | observacoes | 1 | 5,0% | Pode manipular o LLM (prompt injection) | Marcado e removido da base do RAG |


## Ressalvas que continuam valendo
- 121 vendas tinham data ambígua; foi assumido DIA/MÊS. Em 8 pares de cadastros duplicados que permitiam conferir, a leitura bateu em 8.
- 1 vendas estão datadas antes da admissão do vendedor; foram mantidas e marcadas.
- 61 vendas ficaram sem data válida e não entram em análises por período.
- 54 vendas têm desconto = 'Sim' sem o percentual.
- A categoria digitada divergia do produto em 115 vendas; a categoria da Gold vem do produto.
- Só 331 das 553 vendas da Silver entram no faturamento.
- O dígito verificador do CNPJ não foi validado (base fictícia).
- 1 registro de decisão tinha, no texto livre, instruções para sistemas de IA; esse texto foi removido da base de conhecimento.
