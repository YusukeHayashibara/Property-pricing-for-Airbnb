# Data dictionary — modeling outputs (Phase 3)

Produced by `modelagem/leonardo/scripts/run_hedonic_model.py` / `modelagem/leonardo/notebooks/modelagem_hedonica.ipynb` and
`modelagem/leonardo/scripts/run_investment_score.py` / `modelagem/leonardo/notebooks/score_investimento.ipynb`. Design: `modelagem/leonardo/docs/modelagem-hedonica.md`
and `modelagem/leonardo/docs/score-investimento.md`. `data/processed/` is git-ignored; `outputs/` tables are versioned.

## `data/processed/listings_oof_predictions.csv`

One row per listing (same ids as `listings_aggregated.csv`). Predictions are **out-of-fold** (grouped by
host): the listing and all listings of its host were outside the training set.

| Column | Meaning |
|---|---|
| `id` | listing id |
| `p_active` | P(estimated occupancy > 0) |
| `mu_logrev` | E[log estimated revenue \| active], from the stage-2 regressor |
| `fold` | fold in which the listing was predicted |
| `receita_esperada` | `p_active × exp(mu_logrev) × Duan factor` (R$/year, estimated) |

## `outputs/modelagem/`

| File | Content |
|---|---|
| `ablacao_host.csv`, `ablacao_distrito.csv` | cumulative feature-block ablation of stage 2: `bloco_adicionado`, `n_features`, `esquema_cv`, `n`, `r2`, `mae_log`, `spearman` |
| `baselines.csv` | cell-mean baselines without a model, same metrics, both CV schemes |
| `metricas_modelo_final.csv` | stage 2 (`r2`, `mae_log`, `spearman`), stage 1 (`taxa_ativos`, `auc`, `brier`), `smear` (Duan factor) |
| `calibracao_decis.csv` | per decile of expected revenue: `n`, `esperada`, `observada` (inactive = 0), `razao` |

## `outputs/score/`

`celulas_distrito_perfil.csv` — every distrito × profile cell. `ranking_score.csv` — eligible cells only,
with the same columns plus uncertainty and stability.

| Column | Meaning |
|---|---|
| `distrito`, `perfil` | cell key; profile = `room_type \| capacity band` (`1-2`, `3-4`, `5+`) |
| `n_anuncios`, `n_ativos` | listings and active listings in the cell |
| `receita_esperada` | mean out-of-fold expected revenue of the cell (R$/year, estimated) |
| `receita_obs`, `n_obs` | mean estimated revenue observed (inactive = 0) and listings with a known value |
| `iptu_venal_m2_median`, `crime_*`, `poidens_total`, `poi_total`, `crime_source`, `regiao5` | distrito columns (see `docs/data-dictionary-aggregation.md`); `crime_km2` = rate × population / 1e5 / area |
| `crime_imputado`, `poi_zero` | quality flags (crime inherited from nearest distrito; distrito with 0 OSM POIs) |
| `retorno_log`, `turismo_log`, `risco_log` | raw components |
| `pct_retorno`, `pct_turismo`, `pct_risco` | normalized components within the profile (`pct_risco` = lower risk is higher) |
| `score`, `rank_perfil` | score 0–100 and rank within the profile (1 = best) |
| `retorno_rel` | `receita_esperada / iptu_venal_m2_median` (display only) |
| `elegivel`, `motivo_exclusao` | whether the cell has a score and, if not, why |
| `score_p05/p50/p95`, `rank_p05/p95`, `prob_top10_bootstrap` | bootstrap of the listings within the cell |
| `rank_pesos_p05/mediana/p95`, `freq_top10_pesos` | random-weights Monte Carlo |
| `n_cenarios_aplicaveis`, `freq_top10_cenarios` | scenarios applied and share of them with the cell in the top 10 |
| `alerta_amostra`, `estavel` | `n_anuncios < 30`; stable = bootstrap ≥ 0.5, weights ≥ 0.8, scenarios ≥ 0.8 |

`sensibilidade_pesos_perfil.csv` — per profile: median and p05 Spearman and top-10 overlap with the base
ranking under random weights. `sensibilidade_cenarios.csv` — per scenario and profile: Spearman and
top-10 overlap with the base. `parametros.json` — parameters of the run.
(The `top10` in column names follows `--top-n`.)
