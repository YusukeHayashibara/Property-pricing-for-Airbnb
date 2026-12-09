# Methodology

Expands on the causal chain in [[01 - Project Overview]]:

```
cost → Airbnb revenue → tourist appeal → crime risk → investment score
```

## 1. Aggregation

Collect + geocode + integrate: [[ITBI]], [[FipeZAP]], [[Inside Airbnb]], [[Google Places - TripAdvisor]], [[ISP]]. Work at the **region + property-profile** level (see [[01 - Project Overview]] for why).

Corresponds to `src/collection/` and `src/cleaning/` in the code repo.

## 2. Visual interpretation

Maps and charts (PySal, seaborn) to argue the aggregated data is representative for the purpose — i.e., that the microregion-level joins didn't wash out meaningful spatial variation.

Corresponds to `src/visualization/` and `notebooks/`.

## 3. Modeling

- **Hedonic revenue model** (scikit-learn) — estimate expected Airbnb revenue from property profile + location features.
- **Spatial analysis** (PySal: Moran's I / LISA) — detect spatial autocorrelation/clusters in price, revenue, crime.
- **Composite investment score** — combine cost, revenue, tourist appeal, and crime risk into a single rankable score per region + profile.

Corresponds to `modelagem/leonardo/hedonic.py` and `modelagem/leonardo/score.py` (design: `modelagem/leonardo/docs/modelagem-hedonica.md`, `modelagem/leonardo/docs/score-investimento.md`).

## Design decisions log

> Append dated entries here when a methodology choice is made (e.g., "2026-08-13: chose z-score normalization before combining score components because raw units differ by orders of magnitude"). Tag with #decision.

- #decision 2026-08-14: project scope shifted from Rio de Janeiro to **São Paulo**, since the Inside Airbnb data the team is working with is a São Paulo snapshot (confirmed via EDA in `notebooks/airbnb_analysis.ipynb` — neighborhood names and coordinates match São Paulo). Consequence: [[ITBI]] and [[ISP]] are Rio-specific and no longer fit; São Paulo equivalents still need to be found (open questions logged in those notes).
- #open-question 2026-08-14: not decided — possibly pivoting from "best property to buy for an Airbnb" to "best existing Airbnb listing/operation," adding Google Street View imagery as a signal, because ITBI/FipeZAP-style cost data lacks property attributes. See [[01 - Project Overview]] → "Possible pivot" for detail. Log the outcome here once the team decides.
- #decision 2026-09-07: **IPTU-SP** (São Paulo municipal IPTU / cadastro predial, `data/raw/IPTU-SP/`) is the cost source, replacing Rio's [[ITBI]] / Data.Rio. EDA in `notebooks/iptu_analysis.ipynb`. The [[ITBI]] note still needs updating.
- #decision 2026-09-07: **SSP-SP** crime data (`data/raw/ISP/`, 12 monthly files for 2025) is the risk source, replacing Rio's [[ISP]] / ISP-RJ. EDA in `notebooks/crime_analysis.ipynb`. The [[ISP]] note still needs updating.
- #decision 2026-09-07: the common spatial unit for the whole pipeline is the **distrito** (96 in São Paulo). Every source is normalized to a `distrito` key; the investment score is produced at `distrito × property-profile`. Full rationale, join keys, execution steps, and gaps: [[09 - Spatial Aggregation]].
- #decision 2026-11-03: the DP → distrito crosswalk is now a **reviewed, versioned file** (`data/reference/dp_distrito_crosswalk.csv`, evidence per row) instead of a geocoded draft + hand guesses. Verification: DP street address + OSM DP node → point-in-polygon against the distrito layer. 22 of 94 draft rows were wrong. Known limit: the DP *headquarters* location is a proxy for its catchment (treatment A). Details: `docs/crime-crosswalk-review.md`. Population by distrito added (IBGE 2022).
- #decision 2026-11-03: **crime per 100k residents** is computed from IBGE Censo 2022 population (`crime_total_100k`, `crime_violento_100k`, `crime_patrimonial_100k`). Distritos without a DP inherit the neighbour's **rate**, never its count (dividing an imputed count by the own population would put Marsilac, 11k inhabitants, in 5th place instead of 72nd). Evidence: `docs/crime-sensitivity.md`.
- #open-question 2026-11-03: crime basket (property vs person) and denominator (residents vs area, central floating population) need a team decision; the time window does not matter (ρ ≥ 0.99). See `docs/crime-sensitivity.md`.
- #decision 2026-11-30: the hedonic revenue model has two stages, `E[receita] = P(ativo) × E[receita | ativo]`, because estimated revenue is 0 for listings with no review in 12 months. Features are **ex-ante** only (no price, reviews, ratings, availability, host attributes; `minimum_nights` excluded because the estimated occupancy formula uses it). **Crime is not a model feature** (it enters the score as a business decision). Spatial lag uses other hosts and the training fold only; CV is grouped by host (distrito as a spatial stress test). Details: `modelagem/leonardo/docs/modelagem-hedonica.md`.
- #decision 2026-11-30: the investment score is a **relative index per distrito × profile, normalized within each profile** (percentile), not an ROI in reais and not comparable across profiles (property area is not observed; IPTU is fiscal value). Components: return = log(expected revenue) − log(IPTU/m²), tourism = log(1 + POI density), risk = crime per 100k as a penalty. Uncertainty by bootstrap; stability by random-weights Monte Carlo and scenarios. Details: `modelagem/leonardo/docs/score-investimento.md`.
- #decision 2026-11-30: **FipeZAP is not applied to the score.** It only has a city-wide series, so a single factor multiplies every cost the same way and cannot change any ranking within a profile; it would only set the level in R$. Proposed — ratify at the next sync.
- #open-question 2026-11-30: provisional defaults used by the code, to ratify: weights 0.50/0.25/0.25 (retorno/turismo/risco), crime basket = total, denominator = per 100k residents, nearest-distrito imputation for the 20 DP-less distritos, OSM POIs (Google Places not integrated), question answered as "which regions and profiles" rather than ranking properties for sale, Street View/photos kept outside the score as a complementary pilot. The scenario table (`outputs/score/sensibilidade_cenarios.csv`) shows how much each choice matters.
