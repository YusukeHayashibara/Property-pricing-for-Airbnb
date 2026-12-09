# ISP → SSP-SP

**Papel:** risco

> #decision (2026-09-07): a fonte de São Paulo é a **SSP-SP** (Secretaria da Segurança Pública do Estado de São
> Paulo). A nota mantém o nome "ISP" para não quebrar os links; o ISP-RJ não é mais usado.

## O que fornece

Contagem mensal de ocorrências por **Delegacia de Polícia (DP)** e tipo de crime (`NATUREZA2`), para 2024 e 2025
(12 arquivos mensais em `data/raw/ISP/`, consolidados em
`data/processed/ISP/dados_criminais_sao_paulo_2025.csv`; 94 DPs no município). EDA:
`notebooks/initialAnalysis/crime_analysis.ipynb`.

## Como usamos

- Correspondência revisada DP → distrito (`data/reference/dp_distrito_crosswalk.csv`; 22 das 94 linhas do rascunho
  corrigidas em 2026-11-03). 76 distritos têm DP própria; os 20 restantes herdam a **taxa** do distrito mais
  próximo.
- Crime por 100 mil moradores (população IBGE 2022): `crime_total_100k`, `crime_violento_100k`,
  `crime_patrimonial_100k`.
- Na escolha de distritos por Pareto (Yusuke): **crime violento** é um dos quatro objetivos.
- No score (Leonardo): risco = crime total por 100 mil, como penalidade (peso 0,25). **Não é variável do modelo
  de receita**: entra como decisão de negócio.

## Limitações conhecidas

- As áreas das DPs não coincidem com os distritos; a sede da DP é um substituto para a área atendida
  (tratamento A). Veja [[09 - Spatial Aggregation]].
- Subnotificação e atraso de registro são problemas conhecidos de estatísticas públicas de crime; vale a ressalva
  no relatório.
- A EDA espacial não encontrou associação entre crime e o prêmio de preço (Moran bivariado = 0,00), nem com a
  receita depois de controlar pelos POIs.

## Perguntas

- ~~Diferença de escopo (Rio × São Paulo)~~ #decision (2026-09-07): resolvida, a fonte é a SSP-SP.
  `ISP_RJ_BASE_URL` no `.env.example` está obsoleta.
- #open-question Cesta de crimes: **patrimônio × pessoa**? Medido (2026-11-03): total, patrimonial e uma cesta de
  exposição na rua dão o mesmo ranking (ρ ≥ 0,995); só crimes contra a **pessoa** mudam (ρ = 0,69). Padrões
  provisórios: total no score, violento no Pareto. Veja `docs/crime-sensitivity.md`.
- Janela de tempo: medida como irrelevante (2024, 2025, média 2024–25, cada semestre: ρ ≥ 0,99). Proposta: ano
  de 2025.
- #open-question Denominador: por 100 mil moradores × por km². Os distritos centrais têm poucos moradores e muita
  população flutuante, o que infla os dois. A exposição real não é medida.

## Links

- Método e sensibilidade: `../docs/crime-crosswalk-review.md` e `../docs/crime-sensitivity.md`
- População: IBGE Censo 2022, `data/external/populacao_distrito_2022.csv`
- [[05 - Methodology]]
