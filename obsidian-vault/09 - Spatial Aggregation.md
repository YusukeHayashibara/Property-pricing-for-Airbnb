---
date: 2026-09-07
tags: [decision, aggregation]
---

# Estratégia de agregação espacial

Responde à pergunta central da Fase 1, vinda de [[Inside Airbnb]]:

> Como juntar os anúncios do Inside Airbnb às regiões de custo e risco de São Paulo?

E às perguntas relacionadas em [[ITBI]] (granularidade da fonte de custo), [[ISP]] (as áreas das delegacias não
coincidem) e [[FipeZAP]] (índice por bairro ou da cidade).

> #decision (2026-09-07): a unidade espacial comum do pipeline é o **distrito** (São Paulo tem 96). Toda fonte é
> normalizada para uma chave `distrito` antes de construir qualquer variável. Registrado em [[05 - Methodology]].

> **Situação em 2026-12-09:** a agregação está concluída. `notebooks/aggregation.ipynb` gera
> `listings_aggregated.csv` (42.354 × 192) e `distrito_features.csv` (96 × 113), regenerados em 2026-12-08 com a
> correspondência revisada e a população. As duas modelagens rodam sobre essas tabelas. O que ainda está em aberto
> está no checklist abaixo.

## Para o grupo — o que revisar

Esta nota é o registro completo de como escolhemos a unidade espacial. Leia e conteste se o raciocínio não se
sustentar. Estrutura:

1. **Por que o distrito** — o argumento e as unidades descartadas.
2. **O problema do crime** — o ponto fraco e as duas formas de tratá-lo.
3. **Chave de junção, fonte por fonte** — como cada base chega ao `distrito`.
4. **Resultados do estudo (2026-09-07)** — as junções foram rodadas; os números estão aqui.
5. **Próximos passos** e **o que ainda falta**.

> **Decisão a ratificar na próxima reunião:** distrito como unidade do pipeline e tratamento **A** do crime
> (imputar a taxa da DP) como padrão até a Fase 2 dizer o contrário. Se ninguém objetar, está decidido.

### Como foi decidido

Um estudo curto de viabilidade (2026-09-07): o notebook descartável
`notebooks/initialAnalysis/spatial_aggregation_study.ipynb`, feito na branch `feature/spatial-aggregation`,
testou se as junções funcionam; os resultados estão nesta nota. Especificação:
`docs/specs/2026-09-07-spatial-aggregation.md`. Nenhum código em `src/` foi escrito nessa etapa.

---

## Por que o distrito é a unidade certa

As quatro bases falam três vocabulários espaciais incompatíveis, e só uma tem geometria:

| Base | Chave espacial que expõe | Geometria |
|---|---|---|
| [[Inside Airbnb]] `listings.csv` | `neighbourhood_cleansed` = um dos 96 **distritos**; `neighbourhood_group_cleansed` = uma das 32 subprefeituras | latitude / longitude ✔ |
| [[ITBI]] → **IPTU-SP** `iptu_2025.csv` | `logradouro` + `numero_imovel`, `bairro` (vocabulário próprio do IPTU), `cep`, `numero_contribuinte` (SQL = setor-quadra-lote) | nenhuma |
| [[ISP]] → **SSP-SP** | `DP` → `bairro` derivado (≈ 94 rótulos de delegacia), contagens anuais | nenhuma |
| [[FipeZAP]] | índice da cidade, no máximo algumas macrozonas de SP | nenhuma |

A unidade precisa cumprir quatro condições ao mesmo tempo. Só o distrito cumpre:

1. **Tem geometria oficial.** O GeoSampa publica o shapefile dos 96 distritos. Subprefeitura e área de DP perdem
   resolução demais ou não têm limite publicado.
2. **Bate nativamente com a fonte de receita.** O Inside Airbnb já rotula cada anúncio com o distrito
   (`neighbourhood_cleansed`); basta validar com ponto no polígono.
3. **Amostra suficiente por unidade.** ≈ 42 mil anúncios em 96 distritos. A distribuição é assimétrica (milhares
   no centro, dezenas na periferia), mas as medianas são estimáveis em todos. Uma unidade mais fina (setor
   censitário, grade) deixaria a maioria das células com poucos anúncios e sem dado de crime.
4. **O crime pode ser mapeado para ele.** ≈ 94 DPs para 96 distritos, quase 1:1. Uma correspondência manual
   DP → distrito é viável e pequena.

Também é **defensável no relatório**: o distrito é uma unidade padrão de análise urbana de São Paulo.

### Unidades consideradas e descartadas

- **Subprefeitura (32)** — grossa demais; apaga a variação de preço da qual o modelo hedônico depende.
- **Setor censitário / grade regular** — fina demais; a amostra do Airbnb por célula despenca e não há crime
  nesse nível. (Mais tarde, a grade de 400 m voltou só para o centro, onde há anúncios suficientes; veja
  [[05 - Methodology]].)
- **Área de DP (≈ 94)** — guiada pelo dado de crime, mas a SSP-SP não publica um shapefile limpo das delegacias.
- **CEP** — nativo do IPTU, mas Airbnb e crime ainda precisariam de um mapeamento por CEP; só muda o problema de
  lugar.

---

## O teto de granularidade é dado pelo crime

As áreas das DPs não se encaixam nos distritos: algumas DPs cobrem mais de um distrito, alguns distritos são
atendidos por mais de uma DP. É a restrição mais apertada de toda a junção.

Dois tratamentos aceitáveis:

- **(A) Imputar a taxa da DP ao distrito** — cada distrito recebe a taxa da sua DP principal. Simples, mantém o
  distrito, introduz erro ecológico nas fronteiras.
- **(B) Agregar no conflito** — onde uma DP cobre vários distritos, juntar esses distritos numa unidade. Menos
  unidades, sem erro ecológico, menos resolução.

Padrão: (A). Com a correspondência revisada, A e B correlacionam em ρ = 0,94, então a escolha pouco muda o
ranking.

---

## Chave de junção, fonte por fonte

### Inside Airbnb — receita
- Usar `neighbourhood_cleansed` direto.
- Validar com ponto no polígono (`latitude`, `longitude`) contra o shapefile de distritos do GeoSampa.
- Os atributos do imóvel (`room_type`, `bedrooms`, `accommodates`, `bathrooms`, …) alimentam o perfil, não a
  chave espacial.

### IPTU-SP — custo
- **Rota escolhida (validada no estudo): `numero_contribuinte` (SQL) → `quadra_fiscal` → distrito.** Os 6
  primeiros dígitos são setor fiscal + quadra; juntam-se aos polígonos `quadra_fiscal` do GeoSampa (64 mil), pega-se
  um ponto representativo de cada quadra e faz-se ponto no polígono para o distrito. Mapeia **99,94%** das 3,8
  milhões de linhas, cobre os 96 distritos e **não precisa de geocodificação**. Tabela em cache:
  `data/external/quadra_to_distrito.csv`.
- Descartadas: a rota por `cep` (não foi necessária) e por `bairro` (texto livre, ≈ 96 mil valores sujos, 14% de
  acerto).
- Sinal de custo por distrito: venal/m² filtrado para finalidade residencial, como mediana e, nos distritos
  bimodais, pelos dois picos. O valor é **fiscal**, não de mercado; as modelagens o usam só em escala relativa.

### SSP-SP — risco
- Correspondência **DP → distrito** revisada (94 linhas), `data/reference/dp_distrito_crosswalk.csv`.
- Contagens convertidas em **taxa por 100 mil moradores** (IBGE 2022).
- Só ocorrências (as categorias "Nº DE VÍTIMAS" são retiradas para não contar duas vezes).
- Cesta de crimes ainda em aberto em [[ISP]].

### FipeZAP — nível de preço
- O índice de SP é da cidade, então **não pode** ser custo por distrito.
- Um fator único só mudaria o nível em reais, não os rankings. Não é usado em nenhuma das modelagens (o simulador
  usou um fator até 2026-12-09; veja [[FipeZAP]]).

### POIs — turismo
- OSM (Overpass) por distrito, no lugar do Google Places, que não foi integrado. Veja
  [[Google Places - TripAdvisor]].

---

## Resultados do estudo (2026-09-07)

> #decision (2026-09-07): o distrito está **confirmado para custo e receita**. O crime é o elo fraco e precisa de
> uma correspondência feita à mão.

| Junção | Rota vencedora | Cobertura | Confiança |
|---|---|---|---|
| Airbnb → distrito | `neighbourhood_cleansed` como está | 100% (0 divergências com ponto no polígono, 0 pontos fora) | alta |
| IPTU → distrito | `numero_contribuinte`[:6] → polígono `quadra_fiscal` → ponto no polígono | 99,94% de 3,8 milhões de linhas, 96/96 distritos, **sem geocodificação** | alta |
| Crime → distrito | tabela `dp,distrito` feita à mão e revisada | no estudo, ≈ 71/96 distritos com DP (76 depois da revisão) | **baixa** no estudo |
| POI → distrito | OSM Overpass (provisório) | 69/96 não nulos no estudo (90/96 na base final), viés central | baixa |

## Saída da agregação (2026-09-08, branch `feature/final-aggregation`)

> #decision (2026-09-08, com o Yusuke): a **tabela de modelagem fica no nível do anúncio** — uma linha por anúncio,
> com crime, IPTU e POI do distrito como colunas. A tabela por distrito é a visão para EDA e mapas. As duas saem da
> mesma junção.

`notebooks/aggregation.ipynb` gera dois arquivos (fora do git):

| Arquivo | Grão | Linhas × colunas |
|---|---|---|
| `data/processed/listings_aggregated.csv` | 1 anúncio | 42.354 × 192 |
| `data/processed/distrito_features.csv` | 1 distrito | 96 × 113 |

Construídos **largos de propósito** (toda coluna derivável é mantida; a poda fica para a modelagem). Colunas por
distrito: meta (`regiao5/8`, `subprefeitura_cd`, `area_km2`), IPTU (`iptu_*`), crime por categoria + totais +
tendência + taxas por 100 mil (`crime_*`), POI por categoria + densidades (`poi_*` / `poidens_*`). Dicionário:
`docs/data-dictionary-aggregation.md`.

Notas das rotas:
- **A rota do `bairro` no IPTU está morta** — texto livre, ≈ 96 mil valores distintos sujos, 14% de acerto.
  #decision (2026-10-28): só para **EDA** (rankings por bairro em `iptu_analysis.ipynb`), o `bairro` é
  padronizado em `bairro_limpo` por `src/bairros.py`: acentos, pontuação e abreviações (JD/VL/STA/CJ HAB...)
  normalizados, sinônimos de grafia curados à mão (`data/reference/bairros_sinonimos.csv`) e não-bairros
  removidos (TORRE/BLOCO/ED/COND..., endereços, complementos, vazio; `data/reference/bairros_blocklist.csv`).
  ≈ 35% das linhas residenciais têm `bairro` vazio e ≈ 15% são complementos, então só ≈ 48% ficam com bairro.
  Candidatos a fusão vêm de `propor_sinonimos()` (regra de uma letra) e são revisados à mão — pares do tipo VILA
  MARIA/MARIANA nunca são fundidos automaticamente. A modelagem fica no `distrito`.
- **Crime:** os rótulos de DP *não* particionam os distritos. Casamento por nome cobre 48/94; geocodificação
  limitada pelo Nominatim chega a 85/94; 9 nomes informais foram mapeados à mão. No rascunho, A × B
  correlacionavam só em ρ ≈ 0,79; com a correspondência revisada, ρ = 0,94.
- **O nível do custo do IPTU precisa de calibração** — o valor é fiscal, não de mercado, e a
  junção está validada. Correção de 2026-12-09: `valor_terreno` e `valor_construcao` são valores unitários em R$/m²,
  então o valor venal é área × unitário. A mediana antiga (≈ R$ 60/m²) dividia o unitário pela área e estava
  errada; a mediana entre os distritos é de cerca de R$ 2.400/m².

Artefatos (fora do git, em `data/`): `data/external/{distrito_municipal.geojson, quadra_fiscal.gpkg,
quadra_to_distrito.csv, dp_to_distrito.csv, poi_by_distrito.csv, populacao_distrito_2022.csv}`.

---

## Passo a passo da execução

1. **Obter limites e tabelas de consulta** (`data/external/`)
   - GeoSampa WFS `geoportal:distrito_municipal` (96 polígonos).
   - GeoSampa WFS `geoportal:quadra_fiscal` (64 mil polígonos) → `quadra_to_distrito.csv`.
   - População por distrito (IBGE Censo 2022) — feito em 2026-11-03.
2. **Normalizar cada fonte para a chave `distrito`**
   - `airbnb`: `neighbourhood_cleansed` direto (100% = ponto no polígono).
   - `iptu`: `numero_contribuinte`[:6] → `quadra_fiscal` → distrito (99,94%); filtro residencial; venal/m² por
     distrito.
   - `crime`: correspondência `dp,distrito` revisada; só ocorrências; imputação dos 20 distritos sem DP; taxa por
     100 mil.
3. **Montar as tabelas** (`notebooks/aggregation.ipynb`)
   - Tabela de modelagem por anúncio e tabela por distrito.
   - Os perfis de imóvel e o grão final de cada modelagem ficam em `modelagem/` (o simulador trabalha por casa; o
     score, por distrito × perfil).
4. **Checagem de representatividade da Fase 2** (`notebooks/eda_espacial.ipynb`)
   - Moran / LISA em custo, receita e crime no distrito (PySAL). Feito em 2026-11-03.
   - Variância dentro × entre distritos: o distrito explica só ≈ 4% da receita dos anúncios. A modelagem desceu
     para o anúncio e a vizinhança.
5. **Modelagem** (`modelagem/`) — veja [[05 - Methodology]].

---

## O que ainda falta — checklist

- [ ] Decisão ratificada pelo grupo
- [x] Correspondência `dp,distrito` revisada (94 linhas) — 2026-11-03, veja `docs/crime-crosswalk-review.md`
- [ ] Regra de imputação para os distritos sem DP (20; hoje, o distrito mais próximo)
- [ ] Google Places (sem chave; o OSM fica e a ausência vira limitação declarada)
- [x] População por distrito (IBGE Censo 2022) e crime por 100 mil (`crime_*_100k`) — 2026-11-03
- [ ] Cesta de crimes decidida ([[ISP]]; provisório: total no score, violento no Pareto)
- [x] Janela de tempo do crime — irrelevante (ρ ≥ 0,99); proposta: 2025
- [x] FipeZAP — não usado (fora do score em 2026-11-30; fora do simulador em 2026-12-09)
- [x] Tabelas regeneradas com a correspondência revisada e a população — 2026-12-08
- [x] Notas [[ITBI]] e [[ISP]] sem o enquadramento do Rio (2026-11-03)
- [x] Código: a agregação ficou em `notebooks/aggregation.ipynb` com auxiliares em `src/`; a modelagem, em
  `modelagem/` (2026-12-08). Não foi construído um pacote `src/cleaning/`.

### Histórico

- **2026-09-07** — unidade escolhida e justificada; rotas validadas para Airbnb, IPTU e POI; camadas do GeoSampa
  em cache; `quadra_to_distrito.csv` e o rascunho `dp_to_distrito.csv`; estudo na `feature/spatial-aggregation`
  (PR #2).
- **2026-09-08** — grão decidido com o grupo (tabela por anúncio); `aggregation.ipynb` e as duas tabelas; dicionário
  `docs/data-dictionary-aggregation.md`.
- **2026-10-28** — agregação larga integrada à `main` (PR #3, e PR #4 com a padronização de bairros e correções na
  documentação). Pendências na branch `feature/aggregation-open-items` (`docs/notes/aggregation-open-items.md`).
- **2026-11-03** — correspondência revisada linha a linha (endereço da DP e nó no OSM → ponto no polígono): **22
  das 94 linhas (23%) do rascunho estavam erradas**; a cobertura direta passou de 71 para 76 distritos. A correção
  reorganiza o ranking de crime (Spearman 0,86 contra o rascunho; 22 distritos mudam ≥ 10 posições). População
  IBGE 2022 (96/96, 11.451.999 habitantes) e crime por 100 mil; distritos imputados herdam a *taxa* do vizinho.
  Sensibilidade do crime em `docs/crime-sensitivity.md`.
- **2026-11-03** — EDA espacial com PySAL (`notebooks/eda_espacial.ipynb`, `docs/eda-espacial.md`): todas as
  variáveis têm autocorrelação positiva (Moran de 0,30 para a receita a 0,77 para a densidade de anúncios),
  qualquer que seja a matriz de pesos; o crime não se associa ao prêmio de preço (Moran bivariado = 0,00) nem à
  receita depois de controlar pelos POIs; o distrito explica só 4% da variância da receita dos anúncios (η²).
  Ressalva: 20 distritos têm crime imputado.
- **2026-12-08** — tabelas regeneradas (42.354 × 192 e 96 × 113) e usadas pelas duas modelagens nos dados reais.

---

## Links

- [[05 - Methodology]] — registro de decisões
- [[01 - Project Overview]] — pergunta e produto
- [[04 - Timeline & Milestones]] — Fases 1 e 2
- Notas das fontes: [[Inside Airbnb]], [[ITBI]], [[ISP]], [[FipeZAP]], [[Google Places - TripAdvisor]]
- Notebooks de EDA: `notebooks/initialAnalysis/airbnb_analysis.ipynb`, `notebooks/initialAnalysis/iptu_analysis.ipynb`,
  `notebooks/initialAnalysis/crime_analysis.ipynb`
- Estudo: `notebooks/initialAnalysis/spatial_aggregation_study.ipynb`, especificação
  `docs/specs/2026-09-07-spatial-aggregation.md`
