# ITBI → IPTU-SP

**Papel:** custo

> #decision (2026-09-07): a fonte de custo em São Paulo é o **IPTU-SP** (cadastro do IPTU municipal,
> `data/raw/IPTU-SP/`, ≈ 3,8 milhões de linhas), não as transações do ITBI. A nota mantém o nome "ITBI" para não
> quebrar os links. O Data.Rio e o ITBI do Rio não são mais usados. EDA:
> `notebooks/initialAnalysis/iptu_analysis.ipynb`.

## O que fornece

O cadastro inteiro de imóveis da cidade, com valor venal (fiscal) do terreno e da construção, área, tipo e
finalidade. Não traz transações, anúncios de venda nem atributos como quartos ou estado de conservação.

## Como usamos

- Junção: `numero_contribuinte`[:6] (setor fiscal + quadra) → polígono `quadra_fiscal` do GeoSampa → distrito,
  cobrindo 99,94% das linhas sem geocodificação (as rotas por `cep` e por `bairro` foram descartadas). Veja
  [[09 - Spatial Aggregation]].
- Sinal de custo: **venal/m²** do distrito, filtrado para finalidade residencial, como mediana e, nos 20 distritos
  bimodais, também pelos dois **picos** (modo baixo e alto). #decision (2026-11-19): os picos são usados só no custo
  (`modelagem/yusuke/notebooks/dataset_crime_iptu_receita.ipynb`).
- Na escolha de onde investir (Yusuke): venal/m² mediano do distrito (`escolha_bairros`) e por célula de 400 m
  (`microrregioes_centro`) como objetivo a minimizar no Pareto. Até 2026-12-09 o simulador também convertia o
  venal/m² em custo em reais com um fator do [[FipeZAP]]; esse passo foi retirado.
- No score do Leonardo: retorno = log(receita esperada) − log(IPTU/m²), em escala relativa, sem o FipeZAP.

## Limitações conhecidas

- **Valores fiscais, não de mercado.** Por isso o custo é usado só em escala relativa (comparar distritos e
  células), nunca como preço de compra em reais.
- Descreve o estoque de imóveis, não o que está à venda. Serve para um custo por m² por distrito, não para o preço
  de um imóvel específico.

## Perguntas

- ~~Diferença de escopo (Rio × São Paulo)~~ #decision (2026-09-07): resolvida, a fonte é o IPTU-SP.
  `DATA_RIO_BASE_URL` no `.env.example` está obsoleta.
- ~~Granularidade da junção~~ resolvida pela rota SQL → quadra fiscal (2026-09-07).
- ~~Base de deflação (IPTU 2025 × Airbnb 2026-06)~~ #decision (2026-11-30 e 2026-12-09): nenhuma deflação; o
  FipeZAP não é usado, porque um fator único não muda o ranking.

## Links

- [[FipeZAP]]: avaliado para dar o nível de mercado, não usado
- Dados: `data/raw/IPTU-SP/iptu_2025.zip` (cópia limpa em `data/processed/`)
- Distribuição por distrito: `notebooks/initialAnalysis/distribuicao_valor_m2_distrito.ipynb`
- [[05 - Methodology]]
