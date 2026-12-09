# Dicionário de dados: saídas da modelagem (Fase 3)

Gerado por `modelagem/leonardo/scripts/run_hedonic_model.py` / `modelagem/leonardo/notebooks/modelagem_hedonica.ipynb`
e `modelagem/leonardo/scripts/run_investment_score.py` / `modelagem/leonardo/notebooks/score_investimento.ipynb`.
Desenho: `modelagem/leonardo/docs/modelagem-hedonica.md` e `modelagem/leonardo/docs/score-investimento.md`.
`data/processed/` fica fora do git; as tabelas de `outputs/` são versionadas.

## `data/processed/listings_oof_predictions.csv`

Uma linha por anúncio (os mesmos ids de `listings_aggregated.csv`). As predições são **fora da dobra**
(agrupadas por anfitrião): o anúncio e todos os anúncios do mesmo anfitrião ficaram fora do treino.

| Coluna | Significado |
|---|---|
| `id` | Id do anúncio |
| `p_active` | P(ocupação estimada > 0) |
| `mu_logrev` | E[log da receita estimada \| ativo], do regressor do estágio 2 |
| `fold` | Dobra em que o anúncio foi previsto |
| `receita_esperada` | `p_active × exp(mu_logrev) × fator de Duan` (R$/ano, estimada) |

## `outputs/modelagem/`

| Arquivo | Conteúdo |
|---|---|
| `ablacao_host.csv`, `ablacao_distrito.csv` | Ablação cumulativa por bloco de variáveis no estágio 2: `bloco_adicionado`, `n_features`, `esquema_cv`, `n`, `r2`, `mae_log`, `spearman` |
| `baselines.csv` | Médias por célula, sem modelo, com as mesmas métricas e os dois esquemas de validação |
| `metricas_modelo_final.csv` | Estágio 2 (`r2`, `mae_log`, `spearman`), estágio 1 (`taxa_ativos`, `auc`, `brier`) e `smear` (fator de Duan) |
| `calibracao_decis.csv` | Por decil da receita esperada: `n`, `esperada`, `observada` (inativo = 0), `razao` |

## `outputs/score/`

`celulas_distrito_perfil.csv` traz todas as células distrito × perfil. `ranking_score.csv` traz só as células
elegíveis, com as mesmas colunas mais incerteza e estabilidade.

| Coluna | Significado |
|---|---|
| `distrito`, `perfil` | Chave da célula; perfil = `room_type \| faixa de capacidade` (`1-2`, `3-4`, `5+`) |
| `n_anuncios`, `n_ativos` | Anúncios e anúncios ativos na célula |
| `receita_esperada` | Média da receita esperada fora da dobra na célula (R$/ano, estimada) |
| `receita_obs`, `n_obs` | Média da receita estimada observada (inativo = 0) e número de anúncios com valor conhecido |
| `iptu_venal_m2_median`, `crime_*`, `poidens_total`, `poi_total`, `crime_source`, `regiao5` | Colunas do distrito (ver `docs/data-dictionary-aggregation.md`); `crime_km2` = taxa × população / 1e5 / área |
| `crime_imputado`, `poi_zero` | Sinais de qualidade (crime herdado do distrito mais próximo; distrito com 0 POIs no OSM) |
| `retorno_log`, `turismo_log`, `risco_log` | Componentes brutos |
| `pct_retorno`, `pct_turismo`, `pct_risco` | Componentes normalizados dentro do perfil (em `pct_risco`, risco menor dá valor maior) |
| `score`, `rank_perfil` | Score de 0 a 100 e posição dentro do perfil (1 = melhor) |
| `retorno_rel` | `receita_esperada / iptu_venal_m2_median` (só para exibição) |
| `elegivel`, `motivo_exclusao` | Se a célula tem score e, se não tem, por quê |
| `score_p05/p50/p95`, `rank_p05/p95`, `prob_top10_bootstrap` | Bootstrap dos anúncios dentro da célula |
| `rank_pesos_p05/mediana/p95`, `freq_top10_pesos` | Monte Carlo com pesos aleatórios |
| `n_cenarios_aplicaveis`, `freq_top10_cenarios` | Cenários aplicados e parcela deles em que a célula fica no top 10 |
| `alerta_amostra`, `estavel` | `n_anuncios < 30`; estável = bootstrap ≥ 0,5, pesos ≥ 0,8 e cenários ≥ 0,8 |

`sensibilidade_pesos_perfil.csv` traz, por perfil, a mediana e o p05 do Spearman e da sobreposição do top 10 com o
ranking base quando os pesos são sorteados. `sensibilidade_cenarios.csv` traz, por cenário e perfil, o Spearman e a
sobreposição do top 10 com o ranking base. `parametros.json` guarda os parâmetros da rodada.
(O `top10` nos nomes das colunas segue o `--top-n`.)
