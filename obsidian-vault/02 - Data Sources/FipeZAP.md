# FipeZAP

**Papel:** nível de preço de mercado — **avaliado, não usado**

## O que fornece

Índice histórico de preço de imóveis residenciais e sua tendência, publicado pela FIPE com o ZAP.

## Situação

O IPTU-SP dá valores fiscais, não preços de mercado ([[ITBI]]). Como o FipeZAP de São Paulo é só da cidade
inteira, ele só poderia entrar como **um fator único**, que muda o nível em reais mas não muda nenhum ranking.
Por isso ele não é usado em nenhuma das modelagens:

- **Score (Leonardo):** #decision (2026-11-30): não entra. Um fator único multiplica todos os custos igualmente.
- **Simulador (Yusuke):** #decision (2026-12-09): o passo [E] Investimento usava um fator venal → mercado ≈ 4,63
  (R$ 11.500/m² do FipeZAP SP ÷ mediana do venal/m² de R$ 2.486) para dar custo e yield em reais. Foi retirado:
  - o valor de R$ 11.500/m² estava marcado no notebook como aproximado e não tinha fonte no repositório;
  - o fator parecia alto, porque compara a média de anúncios de venda (mais apartamentos, mais regiões caras) com a
    mediana do cadastro residencial inteiro.

O custo continua no projeto pelo venal/m² em escala relativa, na escolha de onde investir (Pareto).

## Perguntas

- ~~O FipeZAP tem granularidade de bairro em SP ou só da cidade?~~ #decision (2026-09-07): tratar como índice da
  cidade / só tendência. Veja [[09 - Spatial Aggregation]].
- ~~Confirmar o valor de R$/m² do FipeZAP SP usado no fator.~~ Não é mais necessário (2026-12-09).
- Se o grupo quiser custo em reais no futuro: comparar o FipeZAP com o venal/m² de apartamentos dos mesmos
  distritos, ou usar o FipeZAP por bairro, se houver acesso.

## Links

- [[ITBI]]
- [[05 - Methodology]]
