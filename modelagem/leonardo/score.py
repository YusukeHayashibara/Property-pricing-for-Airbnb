"""Score composto de investimento por distrito x perfil (Fase 3).

Cadeia causal do projeto:  custo -> receita -> apelo turistico -> risco de crime -> score.

Para cada celula (distrito x perfil) o score combina tres componentes, cada um normalizado
DENTRO do perfil (os perfis nao sao comparaveis entre si, porque a area do imovel nao e
observada):

- retorno : log(receita esperada do modelo hedonico) - log(IPTU venal por m2). E um indice
            RELATIVO de receita por unidade de custo fiscal, nao um ROI em reais: o IPTU e valor
            fiscal (abaixo do mercado) e o FipeZAP so tem serie da cidade inteira (um fator unico
            nao muda nenhum ranking);
- turismo : log(1 + densidade de POIs por km2) (OSM, ate haver Google Places);
- risco   : crime (por padrao total por 100 mil habitantes); entra como PENALIDADE.

    score = 100 x (w_retorno x r + w_turismo x t + w_risco x (1 - k))

onde r, t e k sao as normalizacoes (percentil por padrao) dentro do perfil. Os pesos sao uma
decisao do time e por isso ha incerteza propagada (bootstrap), sensibilidade aos pesos e a
cenarios (cesta de crime, denominador, tamanho minimo da celula, normalizacao...).
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

from modelagem.leonardo.hedonic import active_flag, observed_revenue

COMPONENTS = ("retorno", "turismo", "risco")
DEFAULT_WEIGHTS = {"retorno": 0.50, "turismo": 0.25, "risco": 0.25}
DEFAULT_ROOM_TYPES = ("Entire home/apt",)
CAPACITY_BINS = [0, 2, 4, np.inf]
CAPACITY_LABELS = ["1-2", "3-4", "5+"]

DISTRITO_COLS_REQUIRED = [
    "iptu_venal_m2_median",
    "poidens_total",
    "poi_total",
    "crime_source",
    "area_km2",
]
# lidas se existirem; a coluna de risco escolhida (`risk_col`) precisa estar entre elas ou no
# arquivo, e `crime_km2` so e derivada quando ha taxa e populacao
DISTRITO_COLS_OPTIONAL = [
    "crime_total_100k",
    "crime_patrimonial_100k",
    "crime_violento_100k",
    "populacao_2022",
    "regiao5",
]

DEFAULT_SCENARIOS = {
    "crime_patrimonial": {"risk_col": "crime_patrimonial_100k"},
    "crime_violento": {"risk_col": "crime_violento_100k"},
    "crime_por_km2": {"risk_col": "crime_km2"},
    "sem_crime_imputado": {"exclude_imputed": True},
    "sem_distritos_sem_poi": {"exclude_no_poi": True},
    "celula_min_10": {"min_cell_n": 10},
    "celula_min_30": {"min_cell_n": 30},
    "normalizacao_minmax": {"normalization": "minmax"},
    "pesos_iguais": {"weights": {"retorno": 1 / 3, "turismo": 1 / 3, "risco": 1 / 3}},
    "retorno_dominante": {"weights": {"retorno": 0.70, "turismo": 0.15, "risco": 0.15}},
    "risco_dominante": {"weights": {"retorno": 0.30, "turismo": 0.20, "risco": 0.50}},
    "sem_risco": {"weights": {"retorno": 0.60, "turismo": 0.40, "risco": 0.0}},
}


# ---------------------------------------------------------------------------------------------
# perfil e tabela de celulas
# ---------------------------------------------------------------------------------------------
def normalize_weights(weights):
    """Vetor de pesos na ordem de COMPONENTS, nao negativo e somando 1."""
    unknown = set(weights) - set(COMPONENTS)
    if unknown:
        raise ValueError(f"componentes desconhecidos: {sorted(unknown)}")
    w = np.array([float(weights.get(c, 0.0)) for c in COMPONENTS])
    if (w < 0).any() or w.sum() <= 0:
        raise ValueError("pesos devem ser nao negativos e somar mais que 0")
    return w / w.sum()


def add_profile(listings, room_types=DEFAULT_ROOM_TYPES):
    """Perfil = tipo de quarto + faixa de capacidade (ex.: 'Entire home/apt | 3-4').

    NaN fora de `room_types` ou sem capacidade. Falha se nenhum anuncio casar com `room_types`.
    """
    present = listings["room_type"].isin(room_types)
    if not present.any():
        raise ValueError(
            f"nenhum anuncio com room_type em {list(room_types)}; "
            f"valores existentes: {sorted(listings['room_type'].dropna().unique())}"
        )
    cap = pd.cut(
        pd.to_numeric(listings["accommodates"], errors="coerce"),
        CAPACITY_BINS,
        labels=CAPACITY_LABELS,
    ).astype(object)
    room = listings["room_type"].astype(object).where(listings["room_type"].notna(), "?")
    band = cap.where(cap.notna(), "?")
    perfil = room.astype(str) + " | " + band.astype(str)
    return perfil.where(present & cap.notna())


def attach_predictions(listings, oof):
    """Junta `receita_esperada` (OOF) aos anuncios pelo `id`, validando a correspondencia."""
    if listings["id"].duplicated().any() or oof["id"].duplicated().any():
        raise ValueError("ids duplicados em listings ou nas predicoes")
    merged = listings.merge(oof[["id", "receita_esperada"]], on="id", how="left", validate="1:1")
    if merged["receita_esperada"].isna().any():
        raise ValueError("ha anuncios sem predicao: rode o modelo no mesmo arquivo de anuncios")
    return merged


def distrito_table(listings):
    """Uma linha por distrito com as variaveis distritais (constantes dentro do distrito)."""
    missing = [c for c in DISTRITO_COLS_REQUIRED if c not in listings.columns]
    if missing:
        raise KeyError(f"colunas ausentes: {missing}")
    # opcionais conhecidos + qualquer outra coluna `crime_*` carregada (permite --risk-col custom)
    extra = [
        c
        for c in listings.columns
        if c not in DISTRITO_COLS_REQUIRED
        and (c in DISTRITO_COLS_OPTIONAL or c.startswith("crime_"))
    ]
    cols = DISTRITO_COLS_REQUIRED + extra
    g = listings.groupby("distrito")[cols]
    if (g.nunique(dropna=False).max() > 1).any():
        warnings.warn("colunas distritais nao sao constantes dentro do distrito; usando a 1a linha")
    tab = g.first()
    if {"crime_total_100k", "populacao_2022"} <= set(tab.columns):
        # mesmo calculo de eda_espacial.ipynb: taxa x populacao / 1e5 / area
        tab["crime_km2"] = tab["crime_total_100k"] * tab["populacao_2022"] / 1e5 / tab["area_km2"]
    return tab


def build_cells(listings, room_types=DEFAULT_ROOM_TYPES):
    """Tabela distrito x perfil. `listings` deve ter `receita_esperada` (ver attach_predictions)."""
    d = listings.copy()
    d["perfil"] = add_profile(d, room_types)
    d["_ativo"] = active_flag(d)
    d["_obs"] = observed_revenue(d)
    d = d[d["perfil"].notna()]
    cells = (
        d.groupby(["distrito", "perfil"])
        .agg(
            n_anuncios=("id", "size"),
            n_ativos=("_ativo", "sum"),
            receita_esperada=("receita_esperada", "mean"),
            receita_obs=("_obs", "mean"),
            n_obs=("_obs", "count"),
        )
        .reset_index()
    )
    cells = cells.merge(distrito_table(listings).reset_index(), on="distrito", how="left")
    cells["crime_imputado"] = cells["crime_source"].eq("nearest-imputed")
    cells["poi_zero"] = cells["poi_total"].fillna(0).eq(0)
    return cells


# ---------------------------------------------------------------------------------------------
# normalizacao e score
# ---------------------------------------------------------------------------------------------
def _norm_array(values, method="percentil"):
    """Normaliza para [0, 1] (maior = melhor). Mesma funcao no score base e no bootstrap."""
    x = np.asarray(values, dtype=float)
    if method == "percentil":
        return rankdata(x, method="average") / len(x)
    if method == "minmax":
        lo, hi = np.percentile(x, [5, 95])
        if hi <= lo:
            return np.full(len(x), 0.5)
        return (np.clip(x, lo, hi) - lo) / (hi - lo)
    raise ValueError("normalization deve ser 'percentil' ou 'minmax'")


def _components(frame, risk_col, appeal_col):
    """Componentes brutos (maior = melhor para retorno/turismo; maior = pior para risco)."""
    retorno = np.log(frame["receita_esperada"].to_numpy(float)) - np.log(
        frame["iptu_venal_m2_median"].to_numpy(float)
    )
    turismo = np.log1p(frame[appeal_col].to_numpy(float))
    risco = np.log1p(frame[risk_col].to_numpy(float))
    return retorno, turismo, risco


def eligibility(
    cells,
    risk_col="crime_total_100k",
    appeal_col="poidens_total",
    min_cell_n=20,
    exclude_imputed=False,
    exclude_no_poi=False,
):
    """Serie 'motivo' (vazia se elegivel) e mascara booleana de celulas elegiveis."""
    for col in (risk_col, appeal_col):
        if col not in cells.columns:
            ignore = {"crime_source", "crime_imputado"}
            crime_like = [c for c in cells.columns if "crime" in c and c not in ignore]
            raise ValueError(
                f"coluna '{col}' ausente. Colunas de crime disponiveis: {crime_like}. "
                "Use --risk-col/RISK_COL com uma delas ou regenere listings_aggregated.csv "
                "(notebooks/aggregation.ipynb) para incluir as taxas por 100 mil habitantes."
            )
    motivo = pd.Series("", index=cells.index, dtype=object)
    rev = pd.to_numeric(cells["receita_esperada"], errors="coerce")
    iptu = pd.to_numeric(cells["iptu_venal_m2_median"], errors="coerce")
    rules = [
        (cells["n_anuncios"] < min_cell_n, f"n < {min_cell_n} anuncios"),
        (~(rev > 0), "sem receita esperada"),
        (~(iptu > 0), "sem IPTU"),
        (~np.isfinite(pd.to_numeric(cells[risk_col], errors="coerce")), "sem crime"),
        (~np.isfinite(pd.to_numeric(cells[appeal_col], errors="coerce")), "sem POI"),
    ]
    if exclude_imputed:
        rules.append((cells["crime_imputado"], "crime imputado"))
    if exclude_no_poi:
        rules.append((cells["poi_zero"], "distrito sem POI"))
    for mask, text in rules:
        motivo = motivo.where(~mask | motivo.ne(""), text)
    return motivo, motivo.eq("")


def score_cells(
    cells,
    weights=None,
    risk_col="crime_total_100k",
    appeal_col="poidens_total",
    normalization="percentil",
    min_cell_n=20,
    exclude_imputed=False,
    exclude_no_poi=False,
    min_cells_perfil=5,
):
    """Score 0-100 por celula, normalizado dentro de cada perfil. Celulas inelegiveis ficam NaN."""
    w = normalize_weights(weights or DEFAULT_WEIGHTS)
    out = cells.copy()
    motivo, ok = eligibility(out, risk_col, appeal_col, min_cell_n, exclude_imputed, exclude_no_poi)
    for c in ("retorno_log", "turismo_log", "risco_log", "pct_retorno", "pct_turismo"):
        out[c] = np.nan
    out["pct_risco"] = np.nan
    out["score"] = np.nan
    out["rank_perfil"] = np.nan
    for _, idx in out[ok].groupby("perfil").groups.items():
        if len(idx) < min_cells_perfil:
            motivo.loc[idx] = f"perfil com < {min_cells_perfil} celulas elegiveis"
            continue
        frame = out.loc[idx]
        r, t, k = _components(frame, risk_col, appeal_col)
        pr, pt = _norm_array(r, normalization), _norm_array(t, normalization)
        pk = _norm_array(-k, normalization)  # menor risco = maior componente
        out.loc[idx, ["retorno_log", "turismo_log", "risco_log"]] = np.column_stack([r, t, k])
        out.loc[idx, "pct_retorno"] = pr
        out.loc[idx, "pct_turismo"] = pt
        out.loc[idx, "pct_risco"] = pk
        out.loc[idx, "score"] = 100.0 * (w[0] * pr + w[1] * pt + w[2] * pk)
    out["motivo_exclusao"] = motivo
    out["elegivel"] = out["score"].notna()
    out["rank_perfil"] = out.groupby("perfil")["score"].rank(ascending=False, method="min")
    out["retorno_rel"] = out["receita_esperada"] / out["iptu_venal_m2_median"]
    return out


# ---------------------------------------------------------------------------------------------
# incerteza: bootstrap dos anuncios dentro de cada celula
# ---------------------------------------------------------------------------------------------
def bootstrap_cell_revenue(listings, n_boot=300, seed=0, room_types=DEFAULT_ROOM_TYPES):
    """Medias bootstrap (reamostrando anuncios dentro da celula) da receita esperada.

    Devolve DataFrame com indice (distrito, perfil) e `n_boot` colunas.
    """
    d = listings.copy()
    d["perfil"] = add_profile(d, room_types)
    d = d[d["perfil"].notna()]
    rng = np.random.default_rng(seed)
    keys, rows = [], []
    for key, grp in d.groupby(["distrito", "perfil"], sort=True):
        vals = grp["receita_esperada"].to_numpy(float)
        draws = rng.integers(0, len(vals), size=(n_boot, len(vals)))
        keys.append(key)
        rows.append(vals[draws].mean(axis=1))
    index = pd.MultiIndex.from_tuples(keys, names=["distrito", "perfil"])
    return pd.DataFrame(np.vstack(rows), index=index)


def score_uncertainty(
    scored,
    boot,
    weights=None,
    normalization="percentil",
    top_n=10,
):
    """Intervalo do score e do ranking quando so a receita esperada varia (bootstrap).

    Retorna, por celula elegivel: score e posicao (p05/p50/p95) e a probabilidade de ficar no
    top `top_n` do perfil. Turismo e risco ficam fixos (sao constantes do distrito).
    """
    w = normalize_weights(weights or DEFAULT_WEIGHTS)
    rows = []
    for perfil, frame in scored[scored["elegivel"]].groupby("perfil"):
        keys = list(zip(frame["distrito"], frame["perfil"]))
        mat = boot.loc[keys].to_numpy(float)  # celulas x B
        log_cost = np.log(frame["iptu_venal_m2_median"].to_numpy(float))
        mat = np.log(np.maximum(mat, 1e-12)) - log_cost[:, None]
        pt, pk = frame["pct_turismo"].to_numpy(float), frame["pct_risco"].to_numpy(float)
        scores = np.empty_like(mat)
        for b in range(mat.shape[1]):
            pr = _norm_array(mat[:, b], normalization)
            scores[:, b] = 100.0 * (w[0] * pr + w[1] * pt + w[2] * pk)
        ranks = rankdata(-scores, axis=0, method="min")
        q = np.percentile(scores, [5, 50, 95], axis=1)
        rq = np.percentile(ranks, [5, 95], axis=1)
        rows.append(
            pd.DataFrame(
                {
                    "distrito": frame["distrito"].to_numpy(),
                    "perfil": perfil,
                    "score_p05": q[0],
                    "score_p50": q[1],
                    "score_p95": q[2],
                    "rank_p05": rq[0],
                    "rank_p95": rq[1],
                    "prob_top_n_bootstrap": (ranks <= top_n).mean(axis=1),
                }
            )
        )
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


# ---------------------------------------------------------------------------------------------
# sensibilidade: pesos (Monte Carlo) e cenarios
# ---------------------------------------------------------------------------------------------
def weight_sensitivity(scored, n_draws=2000, seed=0, top_n=10, alpha=1.0):
    """Sorteia pesos ~ Dirichlet(alpha) e mede a estabilidade do ranking dentro de cada perfil.

    Devolve (por_celula, por_perfil). `por_celula`: posicao mediana, p05/p95 e a frequencia no
    top `top_n`. `por_perfil`: Spearman e sobreposicao do top `top_n` com o ranking base.
    """
    rng = np.random.default_rng(seed)
    W = rng.dirichlet(np.full(len(COMPONENTS), alpha), size=n_draws)  # S x 3
    cell_rows, prof_rows = [], []
    for perfil, frame in scored[scored["elegivel"]].groupby("perfil"):
        C = frame[["pct_retorno", "pct_turismo", "pct_risco"]].to_numpy(float)  # m x 3
        draws = C @ W.T  # m x S
        ranks = rankdata(-draws, axis=0, method="min")
        base_rank = rankdata(-frame["score"].to_numpy(float), method="min")
        rq = np.percentile(ranks, [5, 50, 95], axis=1)
        cell_rows.append(
            pd.DataFrame(
                {
                    "distrito": frame["distrito"].to_numpy(),
                    "perfil": perfil,
                    "rank_pesos_p05": rq[0],
                    "rank_pesos_mediana": rq[1],
                    "rank_pesos_p95": rq[2],
                    "freq_top_n_pesos": (ranks <= top_n).mean(axis=1),
                }
            )
        )
        rb = base_rank - base_rank.mean()
        rd = ranks - ranks.mean(axis=0)
        denom = np.sqrt((rb**2).sum() * (rd**2).sum(axis=0))
        spearman = (rb[:, None] * rd).sum(axis=0) / denom
        top_base = base_rank <= top_n
        overlap = ((ranks <= top_n) & top_base[:, None]).sum(axis=0) / max(top_base.sum(), 1)
        prof_rows.append(
            {
                "perfil": perfil,
                "n_celulas": len(frame),
                "spearman_mediana": float(np.median(spearman)),
                "spearman_p05": float(np.percentile(spearman, 5)),
                f"sobreposicao_top{top_n}_mediana": float(np.median(overlap)),
                f"sobreposicao_top{top_n}_p05": float(np.percentile(overlap, 5)),
            }
        )
    by_cell = pd.concat(cell_rows, ignore_index=True) if cell_rows else pd.DataFrame()
    return by_cell, pd.DataFrame(prof_rows)


def scenario_comparison(cells, base_kwargs=None, scenarios=None, top_n=10):
    """Compara cada cenario com o score base (mesmas celulas elegiveis nos dois).

    Devolve (resumo, frequencia). `resumo`: Spearman e sobreposicao do top `top_n` por cenario e
    perfil. `frequencia`: em quantos cenarios aplicaveis cada celula fica no top `top_n`.
    """
    base_kwargs = dict(base_kwargs or {})
    scenarios = DEFAULT_SCENARIOS if scenarios is None else scenarios
    base = score_cells(cells, **base_kwargs)
    summary, hits, applicable = [], pd.Series(0.0, index=base.index), pd.Series(0, index=base.index)
    for name, override in scenarios.items():
        kwargs = {**base_kwargs, **override}
        risk_col = kwargs.get("risk_col", "crime_total_100k")
        if risk_col not in cells.columns:
            summary.append({"cenario": name, "perfil": "(todos)", "observacao": f"sem {risk_col}"})
            continue
        sc = score_cells(cells, **kwargs)
        in_top = sc["rank_perfil"] <= top_n
        hits = hits + in_top.astype(float)
        applicable = applicable + sc["elegivel"].astype(int)
        for perfil, b in base[base["elegivel"]].groupby("perfil"):
            s = sc.loc[b.index]
            both = s["elegivel"]
            if both.sum() < 3:
                continue
            rho = spearmanr(b.loc[both, "score"], s.loc[both, "score"])[0]
            top_b = set(b.loc[b["rank_perfil"] <= top_n, "distrito"])
            top_s = set(s.loc[s["rank_perfil"] <= top_n, "distrito"])
            summary.append(
                {
                    "cenario": name,
                    "perfil": perfil,
                    "n_celulas_comuns": int(both.sum()),
                    "spearman_vs_base": float(rho),
                    f"sobreposicao_top{top_n}": len(top_b & top_s) / max(len(top_b), 1),
                    "observacao": "",
                }
            )
    freq = base[["distrito", "perfil"]].copy()
    freq["n_cenarios_aplicaveis"] = applicable.to_numpy()
    freq["freq_top_n_cenarios"] = (hits / applicable.replace(0, np.nan)).to_numpy()
    return pd.DataFrame(summary), freq[base["elegivel"].to_numpy()]


def final_ranking(scored, uncertainty, weight_cells, scenario_freq, top_n=10):
    """Tabela final: score, intervalo, estabilidade e alertas de qualidade por celula elegivel."""
    keys = ["distrito", "perfil"]
    out = scored[scored["elegivel"]].merge(uncertainty, on=keys, how="left")
    out = out.merge(weight_cells, on=keys, how="left").merge(scenario_freq, on=keys, how="left")
    out["alerta_amostra"] = out["n_anuncios"] < 30
    out["estavel"] = (
        (out["prob_top_n_bootstrap"] >= 0.5)
        & (out["freq_top_n_pesos"] >= 0.8)
        & (out["freq_top_n_cenarios"] >= 0.8)
    )
    out = out.rename(
        columns={
            "prob_top_n_bootstrap": f"prob_top{top_n}_bootstrap",
            "freq_top_n_pesos": f"freq_top{top_n}_pesos",
            "freq_top_n_cenarios": f"freq_top{top_n}_cenarios",
        }
    )
    return out.sort_values(["perfil", "rank_perfil"]).reset_index(drop=True)


def run_score_pipeline(
    listings,
    room_types=DEFAULT_ROOM_TYPES,
    weights=None,
    risk_col="crime_total_100k",
    appeal_col="poidens_total",
    normalization="percentil",
    min_cell_n=20,
    n_boot=300,
    n_draws=2000,
    top_n=10,
    seed=0,
    scenarios=None,
):
    """Roda tudo: celulas -> score -> incerteza -> sensibilidades -> ranking final.

    `listings` precisa de `receita_esperada` (attach_predictions). Devolve um dicionario com
    cells, scored, uncertainty, weight_cells, weight_profiles, scenarios, scenario_freq, final e
    params (para registrar a rodada).
    """
    weights = dict(weights or DEFAULT_WEIGHTS)
    types = tuple(room_types)
    kw = dict(
        weights=weights,
        risk_col=risk_col,
        appeal_col=appeal_col,
        normalization=normalization,
        min_cell_n=min_cell_n,
    )
    cells = build_cells(listings, types)
    scored = score_cells(cells, **kw)
    boot = bootstrap_cell_revenue(listings, n_boot, seed, types)
    unc = score_uncertainty(scored, boot, weights, normalization, top_n)
    w_cells, w_prof = weight_sensitivity(scored, n_draws, seed, top_n)
    scen, scen_freq = scenario_comparison(cells, kw, scenarios, top_n)
    final = final_ranking(scored, unc, w_cells, scen_freq, top_n)
    params = {**kw, "room_types": list(types), "n_boot": n_boot, "n_draws": n_draws}
    params.update({"top_n": top_n, "seed": seed})
    return {
        "cells": cells,
        "scored": scored,
        "uncertainty": unc,
        "weight_cells": w_cells,
        "weight_profiles": w_prof,
        "scenarios": scen,
        "scenario_freq": scen_freq,
        "final": final,
        "params": params,
    }
