# data/

Os dados brutos, intermediários, processados e externos **não são versionados** (ver `.gitignore`); só
`data/reference/` é. Esta página diz de onde vem cada arquivo e o que o regenera.

| Caminho | Conteúdo | Origem |
|---|---|---|
| `raw/Airbnb/` | `listings.csv`, `calendar.csv`, `reviews.csv`, `neighbourhoods.csv` | Inside Airbnb, São Paulo, coleta de 14 a 16 de junho de 2026 |
| `raw/IPTU-SP/iptu_2025.zip` | Cadastro do IPTU 2025 (~3,8 milhões de linhas) | Prefeitura de São Paulo |
| `raw/ISP/*.csv` | Arquivos mensais de crime da SSP-SP, de janeiro a dezembro de 2025 | SSP-SP (a pasta mantém o nome antigo, "ISP") |
| `processed/ISP/dados_criminais_sao_paulo_2025.csv` | Contagem consolidada de crimes por DP, tipo de crime e mês (2024 e 2025) | `notebooks/initialAnalysis/crime_analysis.ipynb`. Em algumas máquinas a pasta se chama `SSP/`; o notebook de agregação e os scripts aceitam as duas |
| `processed/IPTU-SP/iptu_2025_clean.zip` | IPTU limpo | `notebooks/initialAnalysis/iptu_analysis.ipynb` (algumas máquinas têm `processed/IPTU/iptu_2025_clean.csv`) |
| `processed/Airbnb/listings_clean.csv` | Anúncios limpos | `notebooks/initialAnalysis/airbnb_analysis.ipynb` |
| `external/distrito_municipal.geojson`, `quadra_fiscal.gpkg` | Polígonos dos distritos (96) e das quadras fiscais (64 mil) | WFS do GeoSampa (`geoportal:distrito_municipal`, `geoportal:quadra_fiscal`) |
| `external/quadra_to_distrito.csv` | Tabela quadra fiscal → distrito | Estudo de agregação espacial (`notebooks/initialAnalysis/spatial_aggregation_study.ipynb`) |
| `external/dp_to_distrito.csv` | Primeira versão de DP → distrito (geocodificada) | Estudo de agregação espacial. **Substituída** por `reference/dp_distrito_crosswalk.csv` |
| `external/dp_distrito_crosswalk.csv` | Correspondência DP → distrito usada na última agregação | Gerada por `notebooks/aggregation.ipynb` |
| `external/poi_by_distrito*.csv` | POIs do OpenStreetMap por distrito | Gerados por `notebooks/aggregation.ipynb` (Overpass); substituem o Google Places enquanto não houver chave |
| `external/populacao_distrito_2022.csv` | Moradores por distrito, IBGE Censo 2022 | `python scripts/fetch_population_distrito.py` |
| `processed/listings_aggregated.csv` | 1 linha por anúncio, 192 colunas | `notebooks/aggregation.ipynb` |
| `processed/distrito_features.csv` | 1 linha por distrito, 113 colunas | `notebooks/aggregation.ipynb` |
| `processed/listings_oof_predictions.csv` | Receita esperada fora da dobra por anúncio (estágios 1 e 2 do modelo hedônico) | `python modelagem/leonardo/scripts/run_hedonic_model.py` ou `modelagem/leonardo/notebooks/modelagem_hedonica.ipynb`; colunas em `modelagem/leonardo/docs/data-dictionary-modelagem.md` |
| `processed/modelo/modelo.joblib` | Simulador treinado (diária, ocupação, custo) | `modelagem/yusuke/notebooks/modelagem.ipynb` |
| `processed/distrito_crime_iptu_receita_pico1.csv`, `_pico2.csv` | Uma linha por distrito com IPTU (mediana e picos do venal/m²), crime e receita | `modelagem/yusuke/notebooks/dataset_crime_iptu_receita.ipynb` |
| `processed/distrito_escolha*.csv` | Tabela por distrito e resultado da ordenação Pareto | `modelagem/yusuke/notebooks/escolha_bairros.ipynb` |
| `processed/microrregioes_centro*.csv` | Tabela por célula de 400 m no centro e resultado da ordenação Pareto | `modelagem/yusuke/notebooks/microrregioes_centro.ipynb` |
| `reference/dp_distrito_crosswalk.csv` | Correspondência DP → distrito **revisada**, com a evidência de cada linha | Versionada; ver `docs/crime-crosswalk-review.md` |
| `reference/bairros_*.csv` | Sinônimos e lista de bloqueio para padronizar nomes de bairro | Versionadas; usadas por `src/bairros.py` |
| `raw/Airbnb/photos/{id}.jpg` | Fotos de capa do piloto (294), lado maior de 512 px | `python scripts/fetch_airbnb_covers.py` (os padrões reproduzem o piloto: os 300 menores ids com ≥ 20 avaliações e nota ≥ 4,0; 6 retornam HTTP 404) |
| `raw/Airbnb/photos_manifest.csv` | Uma linha por capa baixada: url, status, erro, data | `scripts/fetch_airbnb_covers.py` |
| `raw/Airbnb/photos_amostra/{id}.jpg` | Fotos de capa da amostra estratificada de 200 anúncios | `notebooks/imageAnalysis/foto_vs_review.ipynb`. Ficam separadas de `photos/`, cujo conteúdo define o piloto |
| `raw/StreetView/{id}_{heading}.jpg` | Google Street View em 4 direções (0/90/180/270), 640×640, só panoramas "© Google" | `python scripts/fetch_streetview.py --ids-arquivo …` (precisa de `GOOGLE_MAPS_API_KEY` no `.env`; cada imagem é cobrada) |
| `raw/StreetView/manifest.csv` · `uso.csv` | Panorama, data da captura, distância até o anúncio, copyright · uma linha por imagem cobrada | `scripts/fetch_streetview.py` |
| `interim/amostra_reviews.csv` · `amostra_reviews_ids.txt` | A amostra estratificada de 200 anúncios (grupo, tipo) · os ids dela, um por linha | `notebooks/imageAnalysis/foto_vs_review.ipynb` (`src/amostra_reviews.py`); o `.txt` alimenta o `fetch_streetview.py` |
| `processed/Airbnb/amostra_reviews_textos.csv` | Por anúncio: avaliação mais negativa e mais positiva, avaliação sobre as fotos, polaridade do texto | `notebooks/imageAnalysis/foto_vs_review.ipynb` |
| `processed/Airbnb/amostra_clusters.csv` | Por anúncio: cluster e coordenadas UMAP das capas e do Street View, preço, preço ajustado | `notebooks/imageAnalysis/clusters_amostra.ipynb` |
| `processed/Airbnb/amostra_clip_*.npz` · `amostra_dino*_streetview.npz` | Caches de embeddings de imagem (CLIP, DINOv2), invalidados quando um arquivo de imagem muda | `notebooks/imageAnalysis/clusters_amostra.ipynb` |

## Como regenerar as tabelas agregadas

1. Coloque os arquivos brutos acima em `raw/` e rode os notebooks de análise inicial que gravam em `processed/`.
2. `python scripts/fetch_population_distrito.py` (precisa de internet).
3. Rode `notebooks/aggregation.ipynb` do começo ao fim. Ele grava `listings_aggregated.csv` e
   `distrito_features.csv`. Dicionário das colunas: `docs/data-dictionary-aggregation.md`.

Os notebooks seguintes (`eda_agregado`, `eda_espacial`, imagens e textos, e a modelagem) leem esses CSVs.
Rode a agregação de novo depois de baixar mudanças que mexam nela.

## Como regenerar a amostra de imagens

1. Rode `notebooks/imageAnalysis/foto_vs_review.ipynb`: ele sorteia a amostra estratificada, baixa as capas
   (trocando os anúncios cuja foto retorna 404) e grava `interim/amostra_reviews*.csv`.
2. `python scripts/fetch_streetview.py --ids-arquivo data/interim/amostra_reviews_ids.txt` (e `--revisar` depois
   de qualquer mudança no filtro de panoramas). A consulta de metadados é gratuita; cada imagem é cobrada, com
   limite diário dado por `--max-imagens`.
3. Rode `notebooks/imageAnalysis/clusters_amostra.ipynb`.

As coordenadas do Inside Airbnb são deslocadas em até ~150 m, então o Street View mostra o entorno do anúncio, não
a fachada.
