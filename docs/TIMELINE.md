# Cronograma e marcos

Plano de 4 meses da disciplina **SSC0957 — Prática em Ciência de Dados II**. Esta é a versão para citar no
relatório; `obsidian-vault/04 - Timeline & Milestones.md` espelha o plano para a discussão do grupo. Atualize os
dois quando as datas mudarem.
Última atualização: 2026-12-08.

## Visão geral

As datas das apresentações vêm da disciplina; a da Apresentação 3 é a data prevista atualmente. As barras
marcadas como concluídas usam as datas reais dos commits.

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
    IPTU por distrito e picos (Yusuke)     :done, p3a, 2026-11-12, 2026-11-19
    Simulador A-E e Pareto (Yusuke)        :done, p3b, 2026-11-19, 2026-11-26
    Hedônico e score (Leonardo)            :done, p3c, 2026-11-19, 2026-11-30
    Rodada nos dados reais                 :done, p3d, 2026-12-08, 1d
    Modelos rodando                        :milestone, m3, 2026-12-08, 0d

    section Fase 4 - Validação e relatório
    Sensibilidade e robustez               :done, p4a, 2026-11-30, 2026-12-08
    Relatório final e slides               :crit, active, p4b, 2026-12-08, 2026-12-10
    Apresentação 3 e relatório final       :milestone, m4, 2026-12-10, 0d
```

## Linha do tempo

| Data | O que aconteceu |
|---|---|
| 2026-08-13 | Reunião de início; criação da base de conhecimento (`obsidian-vault/`) |
| 2026-08-14 | **Mudança de escopo:** o projeto passa do Rio de Janeiro para São Paulo, acompanhando os dados do Inside Airbnb. O ITBI e o ISP-RJ, previstos para o Rio, precisam de equivalentes em São Paulo |
| 2026-08-20 | Primeira análise exploratória dos dados do Airbnb |
| 2026-08-27 | Análise exploratória do IPTU |
| 2026-09-07 | **Decisões de fontes e de unidade espacial:** custo pelo IPTU-SP, risco pela SSP-SP, tudo agregado no **distrito** (96). Estudo de viabilidade da agregação (`docs/specs/2026-09-07-spatial-aggregation.md`) |
| 2026-09-08 | Primeira tabela agregada: uma linha por anúncio, versão larga com todas as colunas possíveis |
| 2026-09-17 | **Apresentação 1** |
| 2026-10-28 | Padronização dos nomes de bairro; lista de pendências da agregação (`docs/notes/aggregation-open-items.md`) |
| 2026-11-02 | Fotos de capa × avaliações com embeddings CLIP (`notebooks/imageAnalysis/`) |
| 2026-11-03 | Revisão da correspondência delegacia → distrito (22 das 94 linhas corrigidas), população por distrito (IBGE 2022), crime por 100 mil moradores, sensibilidade do ranking de crime e EDA espacial com PySAL. Entram o CI e as regras de estilo |
| 2026-11-11 | Imagens do Google Street View e análise do entorno dos anúncios |
| 2026-11-12 | **Apresentação 2** |
| 2026-11-19 | Estimativa do IPTU por distrito, com os dois picos do venal/m² nos distritos com distribuição bimodal (`modelagem/yusuke/notebooks/dataset_crime_iptu_receita.ipynb`) |
| 2026-11-26 | **Produto definido:** a partir dos atributos da casa (e, na proposta inicial, da foto), estimar quanto ela renderia no Airbnb. Simulador com os passos A a E (diária, foto, ocupação, receita e investimento). Escolha de distritos e de microrregiões do centro por ordenação não dominada (Pareto) |
| 2026-11-30 | Modelo hedônico de receita em dois estágios e score composto de investimento, com bootstrap, sorteio de pesos e cenários, testados em dados sintéticos (`modelagem/leonardo/`) |
| 2026-12-08 | Dados regenerados com a correspondência revisada e a população. As duas modelagens rodadas nos dados reais. A foto sai do simulador. Código separado por autor em `modelagem/` e README em português com roteiro de leitura |
| 2026-12-10 | **Apresentação 3 e entrega do relatório final** (data prevista) |

## Fase 1 — Agregação (mês 1): concluída, com decisões em aberto

- Coletar, geocodificar e integrar as fontes: Inside Airbnb, IPTU-SP, SSP-SP, GeoSampa, IBGE e POIs.
- Limpar os dados e diagnosticar a qualidade.
- **Marco:** base única e georreferenciada no nível do distrito (Apresentação 1, 2026-09-17).
- **Situação:** `listings_aggregated.csv` (42.354 × 192) e `distrito_features.csv` (96 × 113) são gerados por
  `notebooks/aggregation.ipynb` e foram regenerados em 2026-12-08. A correspondência delegacia → distrito foi
  revisada (22 das 94 linhas corrigidas; distritos com DP própria passaram de 71 para 76). O crime é dado como taxa
  por 100 mil moradores, e a sensibilidade do ranking de crime às escolhas em aberto foi medida
  (`docs/crime-crosswalk-review.md`, `docs/crime-sensitivity.md`).
- **Ainda em aberto:**
  - cesta de crimes e denominador (decisão do grupo; as modelagens usam padrões provisórios e mostram as outras
    opções como cenários);
  - base de deflação do FipeZAP (proposta: não aplicar ao score, porque um fator único para a cidade não muda o
    ranking);
  - Google Places no lugar do OSM (sem chave; será declarado como limitação);
  - regra de imputação para os 20 distritos sem delegacia (hoje, o distrito mais próximo).

## Fase 2 — Interpretação visual (mês 2): concluída

- Mapas e gráficos (PySAL, seaborn) para mostrar a representatividade da base; análise espacial exploratória.
- **Marco:** relatório exploratório / apresentação de acompanhamento (Apresentação 2, 2026-11-12).
- **Situação:**
  - EDA espacial nos polígonos dos distritos (`notebooks/eda_espacial.ipynb`, `docs/eda-espacial.md`): Moran
    global, LISA com FDR, Getis-Ord G*, Moran bivariado, Moran no nível do anúncio e diagnósticos com `spreg`.
  - EDA geral em `notebooks/eda_agregado.ipynb`.
  - Fotos de capa, Street View e avaliações: `notebooks/imageAnalysis/` (CLIP, DINOv2, clusters, texto das
    avaliações).
- **Conclusões que alimentam a modelagem:** a localização carrega informação de preço além do tipo de imóvel
  (Moran do resíduo por perfil no nível do anúncio ≈ 0,31), e o distrito explica só ≈ 4% da variância da receita
  dos anúncios. Por isso vale modelar no nível do anúncio e da vizinhança, não só do distrito.
- O deck da Apresentação 2 não está no repositório; os roteiros estão nos documentos acima.

## Fase 3 — Modelagem (mês 3): concluída e rodada nos dados reais

Duas modelagens independentes, cada uma na pasta do autor (`modelagem/README.md`).

**Yusuke Hayashibara (`modelagem/yusuke/`): quanto uma casa renderia e onde investir**

- Simulador com os passos A a E (`modelo.py`, `notebooks/modelagem.ipynb`):
  - **[A] Diária:** gradient boosting quantílico com 63 variáveis que o dono sabe informar (imóvel, comodidades,
    localização e preço dos vizinhos de outros anfitriões). R² ≈ 0,53 no log do preço e erro mediano ≈ 18%, com
    validação agrupada por anfitrião e sem vazamento. Intervalo de 80% calibrado por regressão quantílica conformal.
  - **[B] Foto:** o ajuste pelo embedding CLIP da capa piorou o erro mediano (de 18,2% para 18,7%) e saiu do modelo
    em 2026-12-08.
  - **[C] Ocupação:** distribuição de anúncios parecidos no mesmo distrito, puxada para grupos maiores quando há
    poucos dados.
  - **[D] Receita:** Monte Carlo de diária × ocupação. Sem viés (50,8% abaixo da mediana prevista) e com cobertura
    de 85%, mas com faixa larga, porque a ocupação depende da operação do anfitrião.
  - **[E] Investimento:** custo pelo venal/m² do IPTU vezes um fator venal → mercado (≈ 4,63) e yield bruto.
- Onde investir:
  - `escolha_bairros.ipynb`: ordenação não dominada (Pareto) dos distritos por diária, ocupação, custo e crime,
    sem pesos. Com os dados regenerados, a frente 1 tem 30 distritos, entre eles Liberdade, Bela Vista, Sé e
    República.
  - `microrregioes_centro.ipynb`: grade de 400 m nesses 4 distritos, com diária prevista e chance de o anúncio
    engrenar (AUC ≈ 0,76). A frente 1 tem 14 células; a melhor é a C037, na República.
- Os picos do venal/m² (distritos com distribuição bimodal) são usados só no custo do IPTU; a receita do Airbnb
  usa a mediana.

**Leonardo Runho (`modelagem/leonardo/`): receita esperada e score por distrito**

- Modelo hedônico de receita em dois estágios, com variáveis ex-ante, defasagem espacial sem vazamento e
  validação agrupada (`hedonic.py`, `notebooks/modelagem_hedonica.ipynb`, `docs/modelagem-hedonica.md`). Nos
  dados reais: AUC ≈ 0,79 para prever se o anúncio fica ativo e R² ≈ 0,25 no log da receita dos ativos (o dobro do
  melhor modelo simples sem machine learning).
- Score composto por distrito × perfil: retorno (0,50), turismo (0,25) e risco (0,25) (`score.py`,
  `notebooks/score_investimento.ipynb`, `docs/score-investimento.md`). 133 das 280 células têm amostra suficiente
  para receber score.

- **Marco:** modelos rodando nos dados reais (2026-12-08). A meta original era 2026-11-29.
- **Em discussão no grupo:** qual modelagem é a linha principal do relatório e como as duas se combinam.

## Fase 4 — Validação e relatório (mês 4): validação feita; relatório pendente

- **Sensibilidade e robustez:**
  - Score: bootstrap, sorteio de pesos e cenários rodados nos dados reais. O ranking é sensível aos pesos:
    sorteando os pesos ao acaso, em média só metade a 60% do top 10 se mantém, e só 1 das 30 primeiras células
    é marcada como estável.
  - Pareto: rodado de novo com os dados regenerados. Os 4 distritos do centro continuam na frente 1 (Sé e
    República passaram a dominar 4 distritos em vez de 5), e as microrregiões não mudaram.
  - Simulador: diária, ocupação e receita idênticas antes e depois da regeneração dos dados.
- **Relatório final e slides:** ainda não estão no repositório.
- **Marco:** relatório final entregue e Apresentação 3 (2026-12-10).
