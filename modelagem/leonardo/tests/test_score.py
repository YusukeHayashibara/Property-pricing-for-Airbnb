import numpy as np
import pandas as pd
import pytest
from scipy.stats import rankdata

from modelagem.leonardo import hedonic as h
from modelagem.leonardo import score as sc
from modelagem.leonardo.tests.synthetic import make_listings

PERFIL = "Entire home/apt | 3-4"


def make_cells(n=8, perfil=PERFIL, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "distrito": [f"D{i}" for i in range(n)],
            "perfil": perfil,
            "n_anuncios": rng.integers(25, 200, n),
            "n_ativos": 10,
            "receita_esperada": rng.uniform(5_000, 40_000, n),
            "receita_obs": 1.0,
            "n_obs": 10,
            "iptu_venal_m2_median": rng.uniform(40, 200, n),
            "crime_total_100k": rng.uniform(500, 5_000, n),
            "crime_patrimonial_100k": rng.uniform(400, 4_000, n),
            "crime_violento_100k": rng.uniform(100, 1_000, n),
            "crime_km2": rng.uniform(10, 500, n),
            "poidens_total": rng.uniform(0, 40, n),
            "poi_total": rng.integers(0, 300, n),
            "crime_source": ["dp-direct"] * (n - 2) + ["nearest-imputed"] * 2,
            "crime_imputado": [False] * (n - 2) + [True] * 2,
            "poi_zero": [False] * n,
        }
    )


# ---------------------------------------------------------------- pesos e normalizacao
def test_normalize_weights():
    w = sc.normalize_weights({"retorno": 2, "turismo": 1, "risco": 1})
    assert w.tolist() == [0.5, 0.25, 0.25]
    assert sc.normalize_weights({"retorno": 1}).tolist() == [1.0, 0.0, 0.0]
    with pytest.raises(ValueError):
        sc.normalize_weights({"retorno": -1, "turismo": 2})
    with pytest.raises(ValueError):
        sc.normalize_weights({"retorno": 0})
    with pytest.raises(ValueError):
        sc.normalize_weights({"foo": 1})


def test_norm_array_percentil_e_minmax():
    x = np.array([5.0, 1.0, 3.0, 3.0])
    assert sc._norm_array(x, "percentil").tolist() == (rankdata(x) / 4).tolist()
    assert pd.Series(x).rank(pct=True).tolist() == sc._norm_array(x, "percentil").tolist()
    mm = sc._norm_array(np.arange(101.0), "minmax")
    assert mm.min() == 0.0 and mm.max() == 1.0 and np.all(np.diff(mm) >= 0)
    assert sc._norm_array(np.ones(4), "minmax").tolist() == [0.5] * 4
    with pytest.raises(ValueError):
        sc._norm_array(x, "zscore")


# ---------------------------------------------------------------- perfil
def test_add_profile_faixas_nan_e_erro():
    d = pd.DataFrame(
        {
            "room_type": ["Entire home/apt"] * 5 + ["Private room", None],
            "accommodates": [1, 2, 3, 4, 5, 2, 2],
        }
    )
    d.loc[1, "accommodates"] = np.nan
    got = sc.add_profile(d)
    assert got.iloc[0] == "Entire home/apt | 1-2"
    assert pd.isna(got.iloc[1])  # sem capacidade
    assert got.iloc[2] == got.iloc[3] == "Entire home/apt | 3-4"
    assert got.iloc[4] == "Entire home/apt | 5+"
    assert pd.isna(got.iloc[5]) and pd.isna(got.iloc[6])  # fora de room_types
    both = sc.add_profile(d, ("Entire home/apt", "Private room"))
    assert both.iloc[5] == "Private room | 1-2"
    with pytest.raises(ValueError, match="Entire home/apt"):
        sc.add_profile(d, ("Hotel room",))


# ---------------------------------------------------------------- elegibilidade e score
def test_elegibilidade_motivos():
    c = make_cells(6)
    c.loc[0, "n_anuncios"] = 3
    c.loc[1, "receita_esperada"] = np.nan
    c.loc[2, "iptu_venal_m2_median"] = 0
    c.loc[3, "crime_total_100k"] = np.nan
    motivo, ok = sc.eligibility(c, min_cell_n=20)
    assert motivo[0].startswith("n < 20")
    assert motivo[1] == "sem receita esperada" and motivo[2] == "sem IPTU"
    assert motivo[3] == "sem crime"
    assert ok.tolist() == [False] * 4 + [True] * 2
    _, ok = sc.eligibility(c, min_cell_n=20, exclude_imputed=True)
    assert ok.sum() == 0  # as duas elegiveis restantes sao as de crime imputado


def test_score_formula_exata_com_um_componente():
    c = make_cells(8)
    s = sc.score_cells(c, weights={"retorno": 1}, min_cell_n=1)
    retorno = np.log(c["receita_esperada"]) - np.log(c["iptu_venal_m2_median"])
    assert np.allclose(s["score"], 100 * retorno.rank() / len(c))
    s = sc.score_cells(c, weights={"turismo": 1}, min_cell_n=1)
    assert np.allclose(s["score"], 100 * c["poidens_total"].rank() / len(c))
    s = sc.score_cells(c, weights={"risco": 1}, min_cell_n=1)  # menos crime = melhor
    assert np.allclose(s["score"], 100 * (-c["crime_total_100k"]).rank() / len(c))
    assert s["score"].between(0, 100).all()
    assert s["rank_perfil"].min() == 1 and s["rank_perfil"].max() == len(c)


def test_score_monotonia():
    c = make_cells(10)
    base = sc.score_cells(c, min_cell_n=1).set_index("distrito")["score"]
    mais_receita = c.copy()
    mais_receita.loc[0, "receita_esperada"] *= 100
    assert (
        sc.score_cells(mais_receita, min_cell_n=1).set_index("distrito")["score"]["D0"]
        >= base["D0"]
    )
    mais_crime = c.copy()
    mais_crime.loc[0, "crime_total_100k"] *= 100
    assert (
        sc.score_cells(mais_crime, min_cell_n=1).set_index("distrito")["score"]["D0"] <= base["D0"]
    )
    mais_poi = c.copy()
    mais_poi.loc[0, "poidens_total"] += 1000
    assert sc.score_cells(mais_poi, min_cell_n=1).set_index("distrito")["score"]["D0"] >= base["D0"]


def test_normalizacao_dentro_do_perfil():
    a, b = make_cells(8, PERFIL, 1), make_cells(8, "Entire home/apt | 5+", 2)
    b["distrito"] = [f"E{i}" for i in range(8)]
    juntos = sc.score_cells(pd.concat([a, b], ignore_index=True), min_cell_n=1)
    so_a = sc.score_cells(a, min_cell_n=1)
    assert np.allclose(juntos.loc[juntos["perfil"] == PERFIL, "score"], so_a["score"])


def test_perfil_com_poucas_celulas_fica_sem_score():
    c = make_cells(4)
    s = sc.score_cells(c, min_cell_n=1, min_cells_perfil=5)
    assert s["score"].isna().all() and not s["elegivel"].any()
    assert s["motivo_exclusao"].str.startswith("perfil com < 5").all()


def test_minmax_e_pesos_extremos_validos():
    c = make_cells(12)
    s = sc.score_cells(c, normalization="minmax", min_cell_n=1)
    assert s["score"].between(0, 100).all()
    s = sc.score_cells(c, risk_col="crime_km2", min_cell_n=1)
    assert s["elegivel"].all()


# ---------------------------------------------------------------- pipeline com dados sinteticos
@pytest.fixture(scope="module")
def pipeline():
    df = make_listings(n=2500, n_distritos=16, seed=5)
    oof, _ = h.run_oof_pipeline(df, n_splits=3, max_iter=15)
    listings = sc.attach_predictions(df, oof)
    cells = sc.build_cells(listings)
    return df, oof, listings, cells


def test_attach_predictions_valida_ids(pipeline):
    df, oof, listings, _ = pipeline
    assert len(listings) == len(df)
    with pytest.raises(ValueError, match="sem predicao"):
        sc.attach_predictions(df, oof.iloc[:-1])
    with pytest.raises(ValueError, match="duplicados"):
        sc.attach_predictions(df, pd.concat([oof, oof.iloc[:1]]))


def test_build_cells_contagens_e_flags(pipeline):
    df, _, listings, cells = pipeline
    assert cells["perfil"].str.startswith("Entire home/apt").all()
    alvo = df[df["room_type"] == "Entire home/apt"]
    assert cells["n_anuncios"].sum() == alvo["accommodates"].notna().sum()
    assert (cells["n_ativos"] <= cells["n_anuncios"]).all()
    assert cells["crime_imputado"].any() and cells["poi_zero"].any()
    esp = listings.merge(cells, on="distrito")  # distrito x perfil unico
    assert not cells.duplicated(["distrito", "perfil"]).any() and len(esp) > 0
    assert (cells["crime_km2"] > 0).all()


def test_bootstrap_reprodutivel_e_centrado(pipeline):
    _, _, listings, cells = pipeline
    b1 = sc.bootstrap_cell_revenue(listings, n_boot=60, seed=1)
    b2 = sc.bootstrap_cell_revenue(listings, n_boot=60, seed=1)
    pd.testing.assert_frame_equal(b1, b2)
    assert b1.shape == (len(cells), 60)
    cell_mean = cells.set_index(["distrito", "perfil"])["receita_esperada"]
    ratio = b1.mean(axis=1) / cell_mean.loc[b1.index]
    assert ratio.between(0.9, 1.1).all()


def test_incerteza_e_estabilidade(pipeline):
    _, _, listings, cells = pipeline
    scored = sc.score_cells(cells, min_cell_n=15)
    boot = sc.bootstrap_cell_revenue(listings, n_boot=80, seed=2)
    unc = sc.score_uncertainty(scored, boot, top_n=3)
    assert len(unc) == int(scored["elegivel"].sum())
    assert (unc["score_p05"] <= unc["score_p50"]).all() and (
        unc["score_p50"] <= unc["score_p95"]
    ).all()
    assert unc["prob_top_n_bootstrap"].between(0, 1).all()
    assert (unc["rank_p05"] <= unc["rank_p95"]).all()

    by_cell, by_prof = sc.weight_sensitivity(scored, n_draws=200, top_n=3)
    assert by_cell["freq_top_n_pesos"].between(0, 1).all()
    assert (by_cell["rank_pesos_p05"] <= by_cell["rank_pesos_p95"]).all()
    assert by_prof["spearman_mediana"].between(-1, 1).all()


def test_sensibilidade_pesos_ranking_identico_quando_componentes_iguais():
    c = make_cells(10)
    scored = sc.score_cells(c, min_cell_n=1)
    for col in ("pct_turismo", "pct_risco"):
        scored[col] = scored["pct_retorno"]  # qualquer peso gera o mesmo ranking
    scored["score"] = 100 * scored["pct_retorno"]  # o score base tambem usa so esse ranking
    by_cell, by_prof = sc.weight_sensitivity(scored, n_draws=100, top_n=3)
    assert (by_cell["rank_pesos_p05"] == by_cell["rank_pesos_p95"]).all()
    assert by_prof["spearman_mediana"].iloc[0] == pytest.approx(1.0)
    assert by_prof["spearman_p05"].iloc[0] == pytest.approx(1.0)


def test_cenarios_e_ranking_final(pipeline):
    _, _, listings, cells = pipeline
    kw = {"min_cell_n": 15}
    scenarios = {
        "igual_ao_base": {},
        "sem_risco": {"weights": {"retorno": 0.6, "turismo": 0.4}},
        "inexistente": {"risk_col": "crime_nao_existe"},
    }
    summary, freq = sc.scenario_comparison(cells, kw, scenarios, top_n=3)
    same = summary[summary["cenario"] == "igual_ao_base"]
    assert np.allclose(same["spearman_vs_base"], 1.0)
    assert (same["sobreposicao_top3"] == 1.0).all()
    assert (
        summary.loc[summary["cenario"] == "inexistente", "observacao"].str.startswith("sem ").all()
    )
    assert freq["n_cenarios_aplicaveis"].eq(2).all()  # o cenario inexistente nao conta

    scored = sc.score_cells(cells, **kw)
    boot = sc.bootstrap_cell_revenue(listings, n_boot=40, seed=3)
    unc = sc.score_uncertainty(scored, boot, top_n=3)
    wc, _ = sc.weight_sensitivity(scored, n_draws=100, top_n=3)
    final = sc.final_ranking(scored, unc, wc, freq, top_n=3)
    assert len(final) == int(scored["elegivel"].sum())
    assert {"score", "score_p05", "freq_top3_pesos", "estavel", "alerta_amostra"} <= set(final)
    assert final.groupby("perfil")["rank_perfil"].apply(lambda r: r.is_monotonic_increasing).all()


def test_cenario_sem_crime_imputado_remove_celulas(pipeline):
    _, _, _, cells = pipeline
    base = sc.score_cells(cells, min_cell_n=15)
    sem = sc.score_cells(cells, min_cell_n=15, exclude_imputed=True)
    assert sem["elegivel"].sum() < base["elegivel"].sum()
    assert not sem.loc[sem["elegivel"], "crime_imputado"].any()


def test_run_score_pipeline_chaves_e_consistencia(pipeline):
    _, _, listings, _ = pipeline
    res = sc.run_score_pipeline(listings, min_cell_n=15, n_boot=30, n_draws=100, top_n=3, seed=7)
    assert {"cells", "scored", "uncertainty", "weight_cells", "weight_profiles"} <= set(res)
    assert {"scenarios", "scenario_freq", "final", "params"} <= set(res)
    assert len(res["final"]) == int(res["scored"]["elegivel"].sum())
    assert res["params"]["top_n"] == 3 and res["params"]["min_cell_n"] == 15
    again = sc.run_score_pipeline(listings, min_cell_n=15, n_boot=30, n_draws=100, top_n=3, seed=7)
    pd.testing.assert_frame_equal(res["final"], again["final"])  # reprodutivel com a mesma seed


def test_colunas_opcionais_ausentes_nao_quebram(pipeline):
    _, _, listings, _ = pipeline
    old = listings.drop(
        columns=["crime_patrimonial_100k", "crime_violento_100k", "populacao_2022", "regiao5"]
    )
    cells = sc.build_cells(old)
    assert "crime_km2" not in cells.columns  # sem populacao nao ha como derivar
    assert sc.score_cells(cells, min_cell_n=15)["elegivel"].any()
    summary, freq = sc.scenario_comparison(cells, {"min_cell_n": 15}, top_n=3)
    skipped = summary[summary["observacao"].fillna("").str.startswith("sem ")]
    assert {"crime_patrimonial", "crime_violento", "crime_por_km2"} <= set(skipped["cenario"])
    assert len(freq) == int(sc.score_cells(cells, min_cell_n=15)["elegivel"].sum())


def test_coluna_de_risco_customizada_entra_nas_celulas(pipeline):
    _, _, listings, _ = pipeline
    custom = listings.assign(crime_bruto=listings["crime_total_100k"] * 2.0)
    cells = sc.build_cells(custom)
    assert "crime_bruto" in cells.columns
    s = sc.score_cells(cells, risk_col="crime_bruto", min_cell_n=15)
    base = sc.score_cells(cells, min_cell_n=15)
    assert np.allclose(s["score"].fillna(-1), base["score"].fillna(-1))  # so a ordem importa


def test_coluna_de_risco_ausente_da_erro_claro(pipeline):
    _, _, listings, _ = pipeline
    old = listings.drop(columns=["crime_total_100k", "populacao_2022"])
    cells = sc.build_cells(old)
    with pytest.raises(ValueError, match="crime_total_100k.*Colunas de crime disponiveis") as err:
        sc.score_cells(cells)
    assert "crime_source" not in str(err.value)  # nao e coluna de risco: nao deve ser sugerida
    ok = sc.score_cells(cells, risk_col="crime_patrimonial_100k", min_cell_n=15)
    assert ok["elegivel"].any()  # usar outra coluna de risco que exista funciona
