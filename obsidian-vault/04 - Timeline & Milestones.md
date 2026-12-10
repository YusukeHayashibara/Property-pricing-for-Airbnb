# Cronograma e marcos

Plano de 4 meses, espelhado em `../docs/TIMELINE.md`. Atualize os dois quando as datas mudarem. Esta nota é para
a discussão do grupo; o `docs/TIMELINE.md` é a versão para citar no relatório, com o detalhe de cada fase.

Última atualização: 2026-12-09.

## Visão geral

As datas das apresentações vêm da disciplina; a da Apresentação 3 é a data prevista atualmente. As barras
concluídas usam as datas reais dos commits.

```mermaid
gantt
    title Precificação de imóveis para Airbnb - SSC0957
    dateFormat YYYY-MM-DD
    axisFormat %d/%m
    tickInterval 1month

    section Fase 1 - Agregação
    Fontes e análises iniciais             :done, p1a, 2026-08-13, 2026-09-07
    Estudo de agregação espacial           :done, p1b, 2026-09-07, 2026-09-08
    Tabela agregada por distrito           :done, p1c, 2026-09-08, 2026-11-03
    Apresentação 1                         :milestone, m1, 2026-09-17, 0d
    Revisão do crime e população           :done, p1d, 2026-10-28, 2026-11-03

    section Fase 2 - Interpretação visual
    Fotos e avaliações (CLIP)              :done, p2a, 2026-11-02, 2026-11-11
    EDA espacial (PySAL)                   :done, p2b, 2026-09-17, 2026-11-03
    Street View                            :done, p2c, 2026-11-03, 2026-11-11
    Apresentação 2                         :milestone, m2, 2026-11-12, 0d

    section Fase 3 - Modelagem
    IPTU por distrito e picos              :done, p3a, 2026-11-12, 2026-11-19
    Simulador e Pareto (Yusuke)            :done, p3b, 2026-11-19, 2026-11-26
    Hedônico e score (Leonardo)            :done, p3c, 2026-11-19, 2026-11-30
    Rodada nos dados reais                 :done, p3d, 2026-12-08, 1d
    Modelos rodando                        :milestone, m3, 2026-12-08, 0d

    section Fase 4 - Validação e relatório
    Sensibilidade e robustez               :done, p4a, 2026-11-30, 2026-12-08
    Relatório final e slides               :crit, active, p4b, 2026-12-08, 2026-12-10
    Apresentação 3 e relatório final       :milestone, m4, 2026-12-10, 0d
```

## Pontos de decisão

As datas marcadas com #decision são os pontos de tomada de decisão que entram na timeline da apresentação final.

| Data | O que aconteceu |
|---|---|
| 2026-08-13 | Reunião de início; criação deste vault |
| 2026-08-14 | #decision **Mudança de escopo:** Rio de Janeiro → São Paulo, acompanhando os dados do Inside Airbnb |
| 2026-08-20 | Primeira análise exploratória dos dados do Airbnb |
| 2026-08-27 | Análise exploratória do IPTU |
| 2026-09-07 | #decision **Fontes e unidade espacial:** custo pelo IPTU-SP, risco pela SSP-SP, tudo no **distrito** (96). Estudo de viabilidade da agregação ([[09 - Spatial Aggregation]]) |
| 2026-09-08 | #decision Primeira tabela agregada: uma linha por anúncio, versão larga com todas as colunas possíveis |
| 2026-09-17 | **Apresentação 1** |
| 2026-10-28 | Padronização dos nomes de bairro; lista de pendências da agregação |
| 2026-11-02 | Fotos de capa × avaliações com embeddings CLIP |
| 2026-11-03 | #decision Correspondência delegacia → distrito revisada (22 das 94 linhas corrigidas), população (IBGE 2022), crime por 100 mil moradores, sensibilidade do crime e EDA espacial com PySAL |
| 2026-11-11 | Imagens do Google Street View e análise do entorno dos anúncios |
| 2026-11-12 | **Apresentação 2** |
| 2026-11-19 | IPTU por distrito, com os dois picos do venal/m² nos distritos bimodais |
| 2026-11-26 | #decision **Produto definido:** dos atributos da casa (e, na proposta inicial, da foto), quanto ela renderia no Airbnb. Simulador A–E. Escolha de distritos e microrregiões por Pareto |
| 2026-11-30 | Modelo hedônico em dois estágios e score composto, testados em dados sintéticos |
| 2026-12-08 | #decision Dados regenerados; as duas modelagens rodadas nos dados reais; a foto sai do simulador; código separado por autor em `modelagem/` |
| 2026-12-09 | #decision Passo [E] (custo em reais e yield) retirado do simulador: o fator venal → mercado do FipeZAP era único e aproximado. Custo e crime ficam só no Pareto |
| 2026-12-10 | **Apresentação 3 e entrega do relatório final** (data prevista) |

## Situação por fase

### Fase 1 — Agregação: concluída, com decisões em aberto

- **Marco:** base única e georreferenciada no distrito (Apresentação 1, 2026-09-17).
- `notebooks/aggregation.ipynb` gera `listings_aggregated.csv` (42.354 × 192) e `distrito_features.csv`
  (96 × 113), regenerados em 2026-12-08. Detalhe em [[09 - Spatial Aggregation]].
- Em aberto: cesta de crimes e denominador, Google Places no lugar do OSM e regra de imputação dos
  20 distritos sem delegacia. As modelagens usam padrões provisórios e mostram as outras opções como cenários.

### Fase 2 — Interpretação visual: concluída

- **Marco:** relatório exploratório / Apresentação 2 (2026-11-12).
- EDA espacial (`notebooks/eda_espacial.ipynb`, `docs/eda-espacial.md`), EDA geral
  (`notebooks/eda_agregado.ipynb`) e fotos, Street View e avaliações (`notebooks/imageAnalysis/`).
- Conclusão que guiou a modelagem: o distrito explica só ≈ 4% da variância da receita dos anúncios, e o resíduo
  de preço ainda tem autocorrelação espacial (Moran ≈ 0,31). Vale modelar no anúncio e na vizinhança.

### Fase 3 — Modelagem: concluída e rodada nos dados reais

- **Marco:** modelos rodando nos dados reais (2026-12-08; a meta original era 2026-11-29).
- Yusuke: simulador A–D (diária com R² ≈ 0,53 no log e erro mediano ≈ 18%), Pareto de distritos (30 na frente 1)
  e de microrregiões do centro (16 na frente 1; a melhor é a C037, na República).
- Leonardo: hedônico em dois estágios (AUC ≈ 0,79 para ficar ativo, R² ≈ 0,25 no log da receita dos ativos) e
  score por distrito × perfil (133 das 280 células com amostra suficiente).
- Resumo das decisões em [[05 - Methodology]].

### Fase 4 — Validação e relatório: em andamento

- Sensibilidade e robustez: bootstrap, sorteio de pesos e cenários do score (`modelagem/leonardo/score.py`);
  validação agrupada e calibração do intervalo no simulador.
- Relatório final e slides da Apresentação 3 em produção.
- **Marco:** relatório final entregue e Apresentação 3 (2026-12-10).

## Acompanhamento

- As tags #decision e #open-question espalhadas pelo vault marcam o que afeta o cronograma; procure por elas
  antes de cada reunião.
- Andamento reunião a reunião: `06 - Meetings/`.
