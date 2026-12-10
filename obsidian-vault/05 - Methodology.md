# Método

Detalha a cadeia causal de [[01 - Project Overview]]:

```
custo → receita do Airbnb → atratividade turística → risco de crime → onde investir
```

## 1. Agregação

Coletar, georreferenciar e integrar: [[Inside Airbnb]], IPTU-SP ([[ITBI]]), SSP-SP ([[ISP]]), POIs do OSM
([[Google Places - TripAdvisor]]), GeoSampa e população do IBGE. Tudo vira uma chave `distrito`.

No código: `notebooks/aggregation.ipynb` gera as duas tabelas, com funções auxiliares em `src/` (bairros, fotos,
Street View). Detalhe completo em [[09 - Spatial Aggregation]]; dicionário em `docs/data-dictionary-aggregation.md`.

## 2. Interpretação visual

Mapas e gráficos (PySAL, seaborn) para mostrar que a base agregada é representativa, isto é, que juntar tudo no
distrito não apagou a variação espacial que importa.

No código: `notebooks/eda_espacial.ipynb` (Moran, LISA com FDR, Getis-Ord G*, Moran bivariado, `spreg`),
`notebooks/eda_agregado.ipynb`, `notebooks/initialAnalysis/` (distribuições por distrito) e
`notebooks/imageAnalysis/` (CLIP, DINOv2, Street View, texto das avaliações).

## 3. Modelagem

Duas modelagens independentes (`modelagem/README.md`):

- **Yusuke — quanto uma casa renderia e onde investir** (`modelagem/yusuke/`)
  - Simulador A–D (`modelo.py`, `notebooks/modelagem.ipynb`): [A] diária por gradient boosting quantílico com 63
    variáveis que o dono sabe informar; [B] foto (fora do modelo desde 2026-12-08); [C] ocupação pela distribuição
    de anúncios parecidos no distrito; [D] receita por Monte Carlo. O passo [E] (custo e yield) saiu em 2026-12-09.
  - Onde investir: ordenação não dominada (Pareto, DEAP) dos distritos por diária, ocupação, venal/m² e crime
    violento (`escolha_bairros.ipynb`), e grade de 400 m no centro (`microrregioes_centro.ipynb`).
- **Leonardo — receita esperada e score por distrito** (`modelagem/leonardo/`)
  - Modelo hedônico em dois estágios (`hedonic.py`, `docs/modelagem-hedonica.md`).
  - Score composto por distrito × perfil, com bootstrap, sorteio de pesos e cenários (`score.py`,
    `docs/score-investimento.md`).

## Registro de decisões

> Acrescente entradas datadas quando uma escolha de método for feita. Marque com #decision.

- #decision 2026-08-14: o escopo muda do Rio de Janeiro para **São Paulo**, porque os dados do Inside Airbnb são
  de São Paulo (confirmado na EDA `notebooks/initialAnalysis/airbnb_analysis.ipynb`: nomes de bairro e
  coordenadas batem com SP). Consequência: [[ITBI]] e [[ISP]] eram do Rio e precisaram de equivalentes.
- ~~#open-question 2026-08-14: possível mudança de "melhor imóvel para comprar" para "melhor anúncio existente",
  com imagens do Street View.~~ Resolvida em 2026-11-26 (veja abaixo).
- #decision 2026-09-07: **IPTU-SP** (cadastro do IPTU paulistano, `data/raw/IPTU-SP/`) é a fonte de custo, no
  lugar do ITBI / Data.Rio. EDA em `notebooks/initialAnalysis/iptu_analysis.ipynb`.
- #decision 2026-09-07: dados criminais da **SSP-SP** (`data/raw/ISP/`, 12 arquivos mensais de 2025) são a fonte
  de risco, no lugar do ISP-RJ. EDA em `notebooks/initialAnalysis/crime_analysis.ipynb`.
- #decision 2026-09-07: a unidade espacial comum do pipeline é o **distrito** (96 em São Paulo). Toda fonte é
  normalizada para uma chave `distrito`. Justificativa, chaves de junção e lacunas: [[09 - Spatial Aggregation]].
- #decision 2026-09-08: a tabela de modelagem fica **no nível do anúncio** (uma linha por anúncio, com IPTU,
  crime e POI do seu distrito como colunas). A tabela por distrito é a visão para EDA e mapas.
- #decision 2026-11-03: a correspondência delegacia → distrito passa a ser um **arquivo revisado e versionado**
  (`data/reference/dp_distrito_crosswalk.csv`, com evidência por linha). Verificação: endereço da DP + nó da DP no
  OSM → ponto no polígono do distrito. 22 das 94 linhas do rascunho estavam erradas. Limite conhecido: a sede da DP
  é um substituto para a área que ela atende (tratamento A). Detalhes: `docs/crime-crosswalk-review.md`.
- #decision 2026-11-03: **crime por 100 mil moradores**, com a população do Censo IBGE 2022 (`crime_total_100k`,
  `crime_violento_100k`, `crime_patrimonial_100k`). Distritos sem DP herdam a **taxa** do vizinho, nunca a
  contagem (dividir uma contagem imputada pela própria população poria Marsilac, com 11 mil habitantes, em 5º
  lugar em vez de 72º). Evidência: `docs/crime-sensitivity.md`.
- #open-question 2026-11-03: cesta de crimes (patrimônio × pessoa) e denominador (moradores × área; população
  flutuante do centro) dependem de decisão do grupo. A janela de tempo não importa (ρ ≥ 0,99).
- #decision 2026-11-03: a EDA espacial mostra que o distrito explica só ≈ 4% da variância da receita dos anúncios
  (η²), e o resíduo de preço por perfil ainda tem Moran ≈ 0,31 no nível do anúncio. Por isso a modelagem trabalha
  no anúncio e na vizinhança, não só no distrito. Detalhes: `docs/eda-espacial.md`.
- #decision 2026-11-19: os **picos** (modo baixo e alto) do venal/m² entram **só no custo do IPTU**: 20 dos 96
  distritos têm distribuição bimodal (`iptu_multimodal`). A receita do Airbnb fica na mediana, porque nenhum dos
  54 distritos com ≥ 30 anúncios tem dois picos. Notebooks: `notebooks/initialAnalysis/distribuicao_*.ipynb`,
  `modelagem/yusuke/notebooks/dataset_crime_iptu_receita.ipynb`.
- #decision 2026-11-26: **produto definido:** a partir dos atributos da casa (e, na proposta inicial, da foto),
  estimar quanto ela renderia no Airbnb. Só entram variáveis que o dono sabe informar (nada de avaliações, notas,
  histórico do anfitrião ou mínimo de noites). Encerra a pergunta aberta de 2026-08-14.
- #decision 2026-11-26: **onde investir sem pesos:** ordenação não dominada (Pareto) dos distritos por diária,
  ocupação, venal/m² e crime violento, só com distritos que têm ≥ 30 anúncios maduros e ativos (48). Com os dados
  de 2026-12-08, as frentes ficam {1: 30, 2: 15, 3: 2, 4: 1}; os que mais dominam outros são Liberdade, Bela
  Vista, Santa Cecília e Tatuapé. Depois, grade de 400 m em República, Sé, Liberdade e Bela Vista: 68 células,
  14 na frente 1; a C037 (República) domina 31 células.
- #decision 2026-11-30: o modelo hedônico de receita tem dois estágios, `E[receita] = P(ativo) × E[receita | ativo]`,
  porque a receita estimada é 0 para anúncios sem avaliação em 12 meses. Variáveis só **ex-ante** (sem preço,
  avaliações, notas, disponibilidade, atributos do anfitrião; `minimum_nights` fora porque entra na fórmula de
  ocupação estimada). **Crime não é variável do modelo** (entra no score como decisão de negócio). A defasagem
  espacial usa outros anfitriões e só a dobra de treino; a validação é agrupada por anfitrião (o distrito serve de
  teste de estresse espacial). Detalhes: `modelagem/leonardo/docs/modelagem-hedonica.md`.
- #decision 2026-11-30: o score de investimento é um **índice relativo por distrito × perfil, normalizado dentro
  de cada perfil** (percentil), não um ROI em reais e não comparável entre perfis (a área do imóvel não é
  observada; o IPTU é valor fiscal). Componentes: retorno = log(receita esperada) − log(IPTU/m²), turismo =
  log(1 + densidade de POIs), risco = crime por 100 mil como penalidade. Detalhes:
  `modelagem/leonardo/docs/score-investimento.md`.
- #decision 2026-11-30: **o FipeZAP não entra no score do Leonardo.** Ele só tem série para a cidade inteira; um
  fator único multiplica todos os custos igualmente e não muda nenhum ranking dentro de um perfil.
- #open-question 2026-11-30: padrões provisórios do score, a ratificar: pesos 0,50/0,25/0,25
  (retorno/turismo/risco), cesta de crime = total, denominador = por 100 mil moradores, imputação pelo distrito mais
  próximo para os 20 distritos sem DP, POIs do OSM (Google Places não integrado). A tabela de cenários
  (`outputs/score/sensibilidade_cenarios.csv`) mostra o quanto cada escolha pesa.
- #decision 2026-12-08: **a foto sai do simulador.** O ajuste do resíduo pelo embedding CLIP da capa piorou o erro
  mediano da diária (de 18,2% para 18,7%). Nos estudos de imagem, a foto explicou só ≈ 3% do resíduo; fica como
  piloto, que exigiria mais capas para escalar.
- #decision 2026-12-08: as duas modelagens rodaram nos **dados reais** regenerados (correspondência revisada e
  população). Simulador: R² ≈ 0,53 no log da diária, erro mediano ≈ 18%, receita sem viés (50,8% abaixo da
  mediana prevista) e cobertura de 85%. Hedônico: AUC ≈ 0,79 e R² ≈ 0,25 no log da receita dos ativos. Score:
  133 das 280 células com amostra suficiente. O código foi separado por autor em `modelagem/`.
- #open-question 2026-12-08: qual modelagem é a linha principal do relatório e como as duas se combinam.
- #decision 2026-12-09: **o passo [E] Investimento sai do simulador.** Ele convertia o venal/m² do IPTU em preço de
  mercado com um fator único (≈ 4,63 = R$ 11.500/m² do FipeZAP SP ÷ mediana do venal/m²), e daí calculava custo e
  yield em reais. O valor do FipeZAP estava marcado como aproximado e não tinha fonte no repositório, e o fator
  parecia alto, porque compara anúncios de apartamentos com o cadastro residencial inteiro. Também saiu o score
  0,7 × yield + 0,3 × crime, que contradizia a escolha sem pesos do Pareto. O simulador termina na receita; custo e
  crime ficam só em `escolha_bairros` e `microrregioes_centro`, pelo venal/m² direto. Com isso, **o FipeZAP não é
  usado em nenhuma das modelagens.**
