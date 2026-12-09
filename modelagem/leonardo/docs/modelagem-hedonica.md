# Modelo hedônico de receita esperada (Fase 3)

Código: `modelagem/leonardo/hedonic.py` (testes em `modelagem/leonardo/tests/test_hedonic.py`). Execução: `modelagem/leonardo/notebooks/modelagem_hedonica.ipynb`
(análise e figuras) ou `python modelagem/leonardo/scripts/run_hedonic_model.py` (só tabelas e predições).
Este documento descreve o **desenho** e como **ler** as saídas. Os resultados (R², calibração etc.) saem
das tabelas em `outputs/modelagem/` e não são repetidos aqui, para não ficarem desatualizados.

## O que o modelo estima

A receita esperada de um anúncio, como `E[receita] = P(ativo) × E[receita | ativo]`:

| Estágio | Alvo | Quem entra | Modelo |
|---|---|---|---|
| 1 | `ativo` = `estimated_occupancy_l365d > 0` | todos os anúncios | `HistGradientBoostingClassifier` |
| 2 | `log(estimated_revenue_l365d)` | ativos com preço | `HistGradientBoostingRegressor` |

`E[receita | ativo]` volta da escala log com o **fator de Duan** (média de `exp(resíduo)` nas predições
fora da dobra), porque `exp(E[log y])` subestima `E[y]`.

Por que dois estágios: a receita estimada é 0 para quem não teve avaliação em 12 meses. Um único modelo
misturaria "ser ativo" com "quanto fatura".

## Features (todas ex-ante)

| Bloco | Colunas |
|---|---|
| `imovel` | `accommodates`, `bedrooms`, `beds`, `bathrooms`, banheiro compartilhado/privativo, `room_type`, `property_type` (20 mais frequentes + "Outros") |
| `amenities` | nº de comodidades e flags das 30 mais frequentes |
| `localizacao` | latitude, longitude, distância à Praça da Sé |
| `distrito` | `iptu_venal_m2_median`, `iptu_idade_median`, `iptu_share_apto`, `poidens_total` e densidade por grupo de POI |
| `vizinhanca` | média de log receita (k = 10 e 50), de log preço (k = 10), parcela de ativos (k = 10) e distância média (k = 10) dos vizinhos |

**O que fica de fora, de propósito**

- **Preço, avaliações, notas, disponibilidade e atributos do host**: são resultado da operação, não algo
  que um investidor controla ou conhece antes de operar.
- **`minimum_nights`**: a ocupação estimada é `min(255, 2 × avaliações_12m × max(3, minimum_nights))`.
  Usá-lo ensinaria o artefato da fórmula.
- **Crime**: entra no score por decisão de negócio (`docs/eda-espacial.md`, seção 5: depois de controlar
  centralidade, crime não prediz receita). Mantê-lo fora do modelo isola a sensibilidade do score ao crime.

Um teste (`test_build_design_sem_colunas_de_resultado`) falha se alguma dessas colunas entrar na matriz.

## Sem vazamento

1. **Defasagem espacial**: os vizinhos vêm só do conjunto de treino da dobra e só de **outros hosts**
   (o próprio anúncio e os do mesmo host/prédio ficam de fora). Para o teste, os vizinhos são sempre do
   treino. Testes: `test_knn_outros_hosts_exclui_mesmo_host_e_usa_so_referencia` e
   `test_lag_sem_vazamento_do_alvo` (alterar o alvo do teste não muda nenhuma defasagem).
2. **Validação agrupada**, nunca aleatória: o mesmo host/prédio em treino e teste infla o R²
   (`eda_agregado.ipynb`, seção 14).
   - `host` (padrão e base das predições): o cenário de um anúncio novo num mercado que já existe.
   - `distrito`: estresse espacial. O modelo nunca viu o distrito do teste e a vizinhança só usa outros
     distritos, então é um **piso**, não o desempenho esperado.
3. Sem `early_stopping` interno (a partição aleatória interna vazaria host/prédio).

## Saídas e como ler

| Arquivo | Leitura |
|---|---|
| `ablacao_host.csv`, `ablacao_distrito.csv` | R² do estágio 2 acumulando blocos (imóvel → comodidades → localização → distrito → vizinhança). O ganho de cada linha é o que o bloco acrescenta. |
| `baselines.csv` | Médias por célula, sem modelo. **O modelo só se justifica se superar o melhor baseline** no mesmo esquema de CV. |
| `metricas_modelo_final.csv` | R², MAE (log) e Spearman do estágio 2; AUC e Brier do estágio 1; fator de Duan. |
| `calibracao_decis.csv` | Receita esperada vs observada por decil (inativos contam 0). `razao` perto de 1 = calibrado. |
| `04_moran_residuos.png` (notebook) | Moran I do log receita bruto e dos resíduos (baseline, modelo sem vizinhança, modelo completo). Um I ainda alto no modelo completo é estrutura espacial não capturada: declarar como limitação. |
| `data/processed/listings_oof_predictions.csv` | Predições fora da dobra por anúncio (ver `modelagem/leonardo/docs/data-dictionary-modelagem.md`). |

## Como rodar

```bash
python modelagem/leonardo/scripts/run_hedonic_model.py                 # completo (ablação + baselines + predições)
python modelagem/leonardo/scripts/run_hedonic_model.py --skip-ablation # só predições e métricas finais
python modelagem/leonardo/scripts/run_hedonic_model.py --max-iter 60   # rápido, para conferir o pipeline
pytest modelagem/leonardo/tests/test_hedonic.py
```

A ablação ajusta ~50 regressores; reduza `--max-iter` ou use `--skip-ablation` para iterar.

## Limitações

1. A receita é **estimada** (`preço cotado × ocupação derivada de avaliações`); o modelo prevê preço × volume
   de avaliações, não faturamento observado. O preço é uma cotação pontual (sobretudo estadias curtas).
2. "Ativo" = ter avaliação em 12 meses. Anúncios novos (o mercado é jovem: mais da metade começou em
   2025–26) tendem a aparecer como inativos.
3. As features distritais têm 96 valores distintos: não são 42 mil observações independentes.
4. POI vem do OSM (viés central) até haver Google Places.
