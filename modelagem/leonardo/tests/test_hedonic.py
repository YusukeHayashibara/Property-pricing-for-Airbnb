import json

import numpy as np
import pandas as pd
import pytest

from modelagem.leonardo import hedonic as h
from modelagem.leonardo.tests.synthetic import make_listings


@pytest.fixture(scope="module")
def df():
    return make_listings(n=1200, n_distritos=16, seed=3)


# ---------------------------------------------------------------- alvos
def test_alvos_ativo_receita_observada_e_log():
    d = pd.DataFrame(
        {
            "estimated_occupancy_l365d": [0.0, 10.0, 10.0, np.nan],
            "estimated_revenue_l365d": [np.nan, 100.0, np.nan, np.nan],
        }
    )
    assert h.active_flag(d).tolist()[:3] == [0.0, 1.0, 1.0]
    assert np.isnan(h.active_flag(d).iloc[3])
    obs = h.observed_revenue(d)
    assert obs.iloc[0] == 0.0  # sem ocupacao = receita 0, mesmo sem preco
    assert obs.iloc[1] == 100.0
    assert np.isnan(obs.iloc[2])  # ocupacao sem preco: desconhecida
    assert np.isnan(obs.iloc[3])
    lr = h.log_revenue_active(d)
    assert np.isnan(lr.iloc[0]) and np.isclose(lr.iloc[1], np.log(100.0))
    assert np.isnan(lr.iloc[2]) and np.isnan(lr.iloc[3])


def test_colunas_obrigatorias(df):
    with pytest.raises(KeyError, match="iptu_venal_m2_median"):
        h.check_columns(df.drop(columns=["iptu_venal_m2_median"]))


# ---------------------------------------------------------------- geografia
def test_local_xy_aproxima_haversine():
    lat = np.array([-23.55, -23.60, -23.45])
    lon = np.array([-46.63, -46.70, -46.55])
    xy = h.local_xy(lat, lon)
    for i, j in [(0, 1), (0, 2), (1, 2)]:
        planar = np.hypot(*(xy[i] - xy[j])) / 1000
        sphere = h.haversine_km(lat[i], lon[i], lat[j], lon[j])
        assert planar == pytest.approx(sphere, rel=0.01)


# ---------------------------------------------------------------- features
def test_amenity_matrix_ordem_json_invalido_e_slug():
    s = pd.Series(
        [
            json.dumps(["Wifi", "Pool", "Wi-fi"]),
            json.dumps(["Wifi"]),
            "isto nao e json",
            json.dumps(["Wifi", "Pool"]),
        ]
    )
    mat, n_am = h.amenity_matrix(s, top_k=3)
    assert list(mat.columns)[:2] == ["am_wifi", "am_pool"]  # por frequencia
    assert mat["am_wifi"].tolist() == [1, 1, 0, 1]
    assert mat["am_pool"].tolist() == [1, 0, 0, 1]
    assert n_am.tolist() == [3, 1, 0, 2]
    assert len(set(mat.columns)) == len(mat.columns)  # "Wifi" e "Wi-fi" nao colidem


def test_build_design_sem_colunas_de_resultado(df):
    X, blocos = h.build_design(df)
    proibidas = {
        "price_num",
        "minimum_nights",
        "number_of_reviews_ltm",
        "estimated_occupancy_l365d",
        "estimated_revenue_l365d",
        "host_id",
        "id",
    }
    assert not proibidas & set(X.columns)
    assert not any(c.startswith(("crime_", "review_scores", "availability")) for c in X.columns)
    todas = [c for cols in blocos.values() for c in cols]
    assert set(todas) == set(X.columns) and len(todas) == len(set(todas))
    assert not np.isinf(X.to_numpy(dtype=float)).any()
    assert X["room_type_cat"].notna().all()


def test_build_design_deterministico(df):
    a, _ = h.build_design(df)
    b, _ = h.build_design(df.sample(frac=1, random_state=0).sort_index())
    pd.testing.assert_frame_equal(a, b)


# ---------------------------------------------------------------- vizinhanca
def test_knn_outros_hosts_exclui_mesmo_host_e_usa_so_referencia():
    xy = np.array([[0.0, 0], [1, 0], [2, 0], [3, 0], [4, 0]])
    host = np.array([0, 0, 1, 2, 3])
    vals = np.array([10.0, 20, 30, 40, 50])
    # consulta no ponto 0, host 0: so entram os hosts 1, 2, 3 (valores 30, 40, 50)
    got = h._knn_other_hosts(xy, host, vals, xy[:1], np.array([0]), (2, 10), with_dist=True)
    assert got[2][0] == pytest.approx(35.0)
    assert got[10][0] == pytest.approx(40.0)  # sobram menos de k: usa os que ha
    assert got["dist"][0] == pytest.approx(2.5)  # distancia media dos k = min(ks) = 2
    # host desconhecido: o ponto vizinho de host 0 entra
    got = h._knn_other_hosts(xy, host, vals, xy[:1], np.array([99]), (2,))
    assert got[2][0] == pytest.approx(15.0)
    # todos do mesmo host: NaN
    got = h._knn_other_hosts(xy, np.zeros(5, int), vals, xy[:1], np.array([0]), (2,))
    assert np.isnan(got[2][0])
    # referencia vazia: NaN
    got = h._knn_other_hosts(xy[:0], host[:0], vals[:0], xy[:1], np.array([0]), (2,))
    assert np.isnan(got[2][0])


def test_lag_sem_vazamento_do_alvo(df):
    sd = h.make_spatial_data(df)
    n = len(df)
    groups = h.group_codes(df, "host")
    te = np.flatnonzero(groups % 4 == 0)
    tr = np.flatnonzero(groups % 4 != 0)
    base_te = h.lag_frame(sd, tr, te)
    base_tr = h.lag_frame(sd, tr, tr)
    assert list(base_te.columns) == h.LAG_COLS

    # alterar o alvo dos anuncios de TESTE nao muda nenhuma defasagem do teste nem do treino
    sd2 = h.make_spatial_data(df)
    sd2.logrev[te] = 99.0
    sd2.logprice[te] = 99.0
    sd2.active[te] = 1.0
    pd.testing.assert_frame_equal(base_te, h.lag_frame(sd2, tr, te))
    pd.testing.assert_frame_equal(base_tr, h.lag_frame(sd2, tr, tr))

    # alterar o alvo de um anuncio de treino nao muda a defasagem DELE (nem a dos do mesmo host)
    i = tr[np.isfinite(sd.logrev[tr])][0]
    sd3 = h.make_spatial_data(df)
    sd3.logrev[i] = 99.0
    after = h.lag_frame(sd3, tr, tr)
    same_host = np.flatnonzero(np.isin(tr, np.flatnonzero(sd.host == sd.host[i])))
    pos = np.flatnonzero(tr == i)
    assert after.loc[pos, "lag_logrev_k10"].iloc[0] == base_tr.loc[pos, "lag_logrev_k10"].iloc[0]
    for p in same_host:
        assert after.loc[p, "lag_logrev_k10"] == pytest.approx(
            base_tr.loc[p, "lag_logrev_k10"], nan_ok=True
        )
    # e, em contrapartida, ele passa a influenciar quem e vizinho de outro host
    assert not after.equals(base_tr)
    assert n == len(sd.xy)


# ---------------------------------------------------------------- validacao cruzada
@pytest.mark.parametrize("scheme", ["host", "distrito"])
def test_cross_val_oof_grupos_disjuntos_e_sem_nan(df, scheme):
    X, blocos = h.build_design(df)
    cols = blocos["imovel"] + blocos["localizacao"] + list(h.LAG_COLS)
    oof = h.cross_val_oof(df, X, cols, scheme=scheme, n_splits=3, max_iter=20)
    assert oof.index.equals(df.index)
    assert oof[["p_active", "mu_logrev"]].notna().all().all()
    assert oof["p_active"].between(0, 1).all()
    assert set(oof["fold"]) == {0, 1, 2}
    key = "host_id" if scheme == "host" else "distrito"
    assert (oof.groupby(df[key])["fold"].nunique() == 1).all()  # cada grupo em uma so dobra


def test_cross_val_oof_poucos_grupos(df):
    X, blocos = h.build_design(df)
    with pytest.raises(ValueError, match="menos grupos"):
        h.cross_val_oof(df, X, blocos["imovel"], scheme="distrito", n_splits=50, max_iter=5)


def test_oof_aprende_sinal_e_baseline(df):
    X, blocos = h.build_design(df)
    oof = h.cross_val_oof(df, X, blocos["imovel"] + blocos["distrito"], "host", 3, ("reg",), 60)
    m = h.regression_metrics(df, oof["mu_logrev"])
    assert m["r2"] > 0 and m["spearman"] > 0.2
    d = df.assign(acc_b=h.add_capacity_bucket(df))
    mu = h.cascade_baseline_mu(d, [["room_type"], ["distrito", "room_type"]], "host", 3)
    assert np.isfinite(mu).all()


def test_ablacao_tem_um_bloco_por_etapa(df):
    X, blocos = h.build_design(df)
    tab = h.ablation_table(df, X, blocos, n_splits=3, max_iter=15)
    assert list(tab.index) == ["imovel", "amenities", "localizacao", "distrito", "vizinhanca"]
    assert tab["n_features"].is_monotonic_increasing
    assert tab["n_features"].iloc[-1] == sum(map(len, blocos.values())) + len(h.LAG_COLS)


# ---------------------------------------------------------------- metricas e receita esperada
def test_smearing_e_receita_esperada():
    y = np.log(np.array([100.0, 200.0, 400.0, np.nan]))
    assert h.smearing_factor(y, y) == pytest.approx(1.0)
    mu = y - 0.5  # residuo constante 0,5 -> fator exp(0,5)
    assert h.smearing_factor(y, mu) == pytest.approx(np.exp(0.5))
    assert h.smearing_factor([np.nan], [np.nan]) == 1.0
    got = h.expected_revenue(np.array([0.5]), np.array([np.log(100.0)]), 2.0)
    assert got[0] == pytest.approx(100.0)


def test_calibracao_por_decil(df):
    exp_ = df["estimated_revenue_l365d"].fillna(0).to_numpy() + 1.0
    tab = h.calibration_by_decile(df, exp_)
    assert len(tab) == 10 and tab["n"].sum() == h.observed_revenue(df).notna().sum()
    assert tab["esperada"].is_monotonic_increasing


def test_pipeline_completo(df):
    oof, info = h.run_oof_pipeline(df, n_splits=3, max_iter=20)
    assert list(oof.columns) == ["id", "p_active", "mu_logrev", "fold", "receita_esperada"]
    assert oof["id"].tolist() == df["id"].tolist()
    assert (oof["receita_esperada"] > 0).all()
    assert info["smear"] >= 1.0  # exp(residuo) tem media >= 1 (Jensen)
    assert 0.5 < info["classificacao"]["auc"] <= 1.0
    assert set(info["features"]) >= set(h.LAG_COLS)


def test_baseline_table(df):
    tab = h.baseline_table(df, n_splits=3)
    assert len(tab) == 4 and set(tab["esquema_cv"]) == {"host", "distrito"}
    assert tab["n"].gt(0).all() and np.isfinite(tab["r2"]).all()


def test_load_listings_opcionais(df, tmp_path):
    path = tmp_path / "l.csv"
    df.assign(description="a\nb").to_csv(path, index=False)
    got = h.load_listings(path, extra=["room_type"], optional=["coluna_que_nao_existe", "regiao5"])
    assert "regiao5" in got.columns and "coluna_que_nao_existe" not in got.columns
    assert "description" not in got.columns and len(got) == len(df)
    with pytest.raises(KeyError, match="coluna_obrigatoria"):
        h.load_listings(path, extra=["coluna_obrigatoria"])
