# Dicionário de dados: saídas da agregação

Gerado por `notebooks/aggregation.ipynb` (branch `feature/final-aggregation`).
Os dois arquivos ficam fora do git (`data/processed/`). Justificativa da unidade espacial:
`obsidian-vault/09 - Spatial Aggregation.md`.

Esta versão é **larga de propósito**: toda coluna que pode ser derivada é mantida. A seleção e a limpeza das
colunas ficam para as etapas seguintes.

## `data/processed/listings_aggregated.csv`

Uma linha por anúncio do Airbnb (**42.354 × 192**). É a tabela de modelagem:
todas as colunas não vazias de `listings.csv` + `price_num` + todas as colunas de `distrito_features.csv`,
juntadas pela chave `distrito`.

### Atributos do anúncio (~79 colunas)

Vêm direto do `listings.csv` do Inside Airbnb (13 colunas sempre vazias foram removidas: `host_since`,
`license`, `instant_bookable`, `neighbourhood`, …). O significado delas está no dicionário de dados do Inside
Airbnb. Colunas acrescentadas:

| Coluna | Significado |
|---|---|
| `price_num` | Diária em reais, extraída do texto da coluna `price` |
| `distrito` | Chave do distrito normalizada (maiúsculas, sem acento); é a chave de junção |

### Variáveis do distrito (113 colunas, constantes dentro de cada distrito)

**Metadados**

| Coluna | Significado |
|---|---|
| `regiao5`, `regiao8` | Macrorregião de São Paulo na divisão em 5 e em 8 regiões |
| `subprefeitura_cd` | Código da subprefeitura |
| `area_km2` | Área do distrito |

**IPTU-SP 2025:** só lotes residenciais, colunas `iptu_*` (13). São valores *venais* (fiscais), **abaixo do
mercado**. As modelagens os usam só em escala relativa (o FipeZAP, que daria o nível em reais, não é usado).

| Coluna | Significado |
|---|---|
| `iptu_n` | Número de lotes residenciais por trás das estatísticas |
| `iptu_venal_m2_median` / `_mean` / `_p25` / `_p75` | Valor venal por m² de área construída = `(area_terreno × fracao_ideal × valor_terreno + area_construida × valor_construcao × fator_obsolescencia) / area_construida` (os dois `valor_*` do cadastro já são R$/m²) |
| `iptu_terreno_m2_median` | Valor do terreno por m² de terreno |
| `iptu_constr_m2_median` | Valor da construção por m² construído |
| `iptu_venal_total_median` | Valor venal total por lote |
| `iptu_area_constr_median`, `iptu_area_terreno_median` | Áreas medianas (m²) |
| `iptu_idade_median` | Idade mediana do prédio (`ano − ano_construcao`) |
| `iptu_pavimentos_median` | Número mediano de pavimentos |
| `iptu_share_apto` | Parcela dos lotes que são apartamento ou flat |

**Crime (SSP-SP 2025):** colunas `crime_*` (~22). Média por DP das ocorrências (só ocorrências; as categorias
"Nº DE VÍTIMAS" ficam de fora).

| Coluna | Significado |
|---|---|
| `crime_<categoria>` | Contagem de 2025 para cada `NATUREZA2` (por exemplo `crime_furto_outros`, `crime_roubo_de_veiculo`, `crime_homicidio_doloso`, …) |
| `crime_total` | Soma de todas as categorias |
| `crime_patrimonial` | Categorias de furto e roubo |
| `crime_violento` | Homicídio, latrocínio, lesão seguida de morte, tentativa de homicídio, estupro e roubo |
| `crime_total_2024` | O mesmo total para 2024 (tendência) |
| `crime_n_dp` | Número de DPs mapeadas para o distrito |
| `populacao_2022` | Moradores, IBGE Censo 2022 (SIDRA 9923) |
| `crime_total_100k` / `crime_violento_100k` / `crime_patrimonial_100k` | Os três totais acima por 100 mil moradores. Calculados nos distritos com DP; os distritos sem DP herdam a **taxa** do vizinho, nunca a contagem (dividir uma contagem herdada pela população do próprio distrito infla os distritos pequenos). `violento` e `patrimonial` se sobrepõem (os dois incluem todo `roubo`), então não são somáveis. Ver `docs/crime-sensitivity.md` |
| `crime_source` | `dp-direct` ou `nearest-imputed` (distritos sem DP herdam a linha do distrito mais próximo; eram 25 na versão de 2026-09-08 e são **20** com a correspondência revisada) |

**POI (OpenStreetMap, no lugar do Google Places):** contagens `poi_*` e densidades por km² `poidens_*` (70). Um
par por categoria: `tourism_museum`, `tourism_attraction`, `tourism_hotel`, `tourism_viewpoint`, `historic`,
`leisure_park`, `amenity_restaurant`, `amenity_bar`, … mais `poi_total` / `poidens_total`.
Só 90 dos 96 distritos têm POIs no OSM; os outros 6 foram preenchidos com 0, o que pode ser falta de dado e não
ausência real de POIs.

## `data/processed/distrito_features.csv`

Uma linha por distrito (**96 × 113**), indexada por `distrito`. É o bloco de variáveis do distrito acima, sozinho.
Serve para a análise exploratória, os mapas e as verificações espaciais da Fase 2.

## Lacunas conhecidas

Situação em 2026-12-08:

- **Correspondência de crime (DP → distrito):** revisada em 2026-11-03 (`data/reference/dp_distrito_crosswalk.csv`,
  `docs/crime-crosswalk-review.md`). Os 20 distritos sem DP ainda usam a imputação pelo distrito mais próximo.
- **População:** resolvido. O crime agora também é dado como taxa por 100 mil moradores (`crime_*_100k`).
- **POI:** vem do OSM, não do Google Places.
- **IPTU:** o valor é fiscal, não um preço de mercado deflacionado.
- **Perfil do imóvel:** não existe na tabela agregada; cada modelagem monta o seu (ver `modelagem/`).
- **Colunas:** o conjunto é largo de propósito; cada etapa seguinte escolhe o que usa.
