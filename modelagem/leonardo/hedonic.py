"""Modelo hedonico de receita esperada por anuncio (Fase 3).

A receita estimada do Inside Airbnb e 0 para quem nao teve avaliacao nos ultimos 12 meses
(``estimated_occupancy_l365d == 0``). Por isso o modelo tem dois estagios:

    E[receita] = P(ativo) x E[receita | ativo]

- estagio 1: classificador de ``ativo`` (ocupacao estimada > 0);
- estagio 2: regressor de ``log(receita)`` nos anuncios ativos e com preco;
- ``E[receita | ativo]`` volta da escala log com o fator de Duan (``smearing_factor``).

Decisoes de desenho (documentadas em modelagem/leonardo/docs/modelagem-hedonica.md):

1. Features ex-ante. So entram atributos do imovel, localizacao, contexto do distrito e
   vizinhanca. Ficam FORA: preco, avaliacoes, notas, disponibilidade e atributos do host
   (sao resultado da operacao, nao o que um investidor controla). ``minimum_nights`` tambem
   fica fora: a ocupacao estimada e ``2 x avaliacoes_12m x max(3, minimum_nights)``, entao
   usa-lo ensinaria o artefato da formula.
2. Crime NAO e feature. O risco entra no score por decisao de negocio (docs/eda-espacial.md,
   secao 5) e isso mantem a sensibilidade do score ao crime isolada da receita.
3. Defasagem espacial sem vazamento. A media dos k vizinhos mais proximos usa so anuncios de
   OUTROS hosts e so o conjunto de treino da dobra (nunca o alvo do proprio anuncio nem o de
   anuncios da dobra de teste).
4. Validacao agrupada (por host ou por distrito), nunca aleatoria: o mesmo host/predio em
   treino e teste infla o R2.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import brier_score_loss, mean_absolute_error, r2_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.neighbors import KDTree

CITY_CENTER = (-23.5505, -46.6333)  # Praca da Se, igual a eda_agregado.ipynb
EARTH_RADIUS_M = 6_371_008.8

REQUIRED_COLS = [
    "id",
    "host_id",
    "latitude",
    "longitude",
    "distrito",
    "room_type",
    "property_type",
    "accommodates",
    "bedrooms",
    "beds",
    "bathrooms",
    "bathrooms_text",
    "amenities",
    "price_num",
    "estimated_occupancy_l365d",
    "estimated_revenue_l365d",
    "iptu_venal_m2_median",
    "iptu_idade_median",
    "iptu_share_apto",
    "poidens_total",
]

PROPERTY_COLS = ["accommodates", "bedrooms", "beds", "bathrooms"]
DISTRICT_COLS = ["iptu_venal_m2_median", "iptu_idade_median", "iptu_share_apto", "poidens_total"]

# mesmos grupos de eda_agregado.ipynb (soma das densidades poidens_<categoria>)
POI_GROUPS = {
    "atracoes": [
        "tourism_attraction",
        "tourism_museum",
        "tourism_gallery",
        "tourism_artwork",
        "tourism_viewpoint",
        "tourism_theme_park",
        "tourism_aquarium",
        "tourism_information",
        "historic",
    ],
    "hospedagem": [
        "tourism_hotel",
        "tourism_hostel",
        "tourism_guest_house",
        "tourism_motel",
        "tourism_apartment",
        "tourism_camp_site",
        "tourism_camp_pitch",
        "tourism_wilderness_hut",
    ],
    "comida_noite": ["amenity_restaurant", "amenity_bar", "amenity_cafe", "amenity_nightclub"],
    "cultura": ["amenity_cinema", "amenity_theatre"],
    "verde_lazer": [
        "leisure_park",
        "leisure_garden",
        "leisure_dog_park",
        "leisure_nature_reserve",
        "leisure_stadium",
    ],
}

CAPACITY_BINS = [0, 1, 2, 3, 4, 6, np.inf]
CAPACITY_LABELS = ["1", "2", "3", "4", "5-6", "7+"]

LAG_COLS = [
    "lag_logrev_k10",
    "lag_logrev_k50",
    "lag_logprice_k10",
    "lag_active_k10",
    "lag_dist_k10",
]

CATEGORICAL_COLS = {"room_type_cat", "property_type_cat"}


# ---------------------------------------------------------------------------------------------
# carga e alvos
# ---------------------------------------------------------------------------------------------
def load_listings(path, extra=(), optional=()):
    """Le so as colunas necessarias de listings_aggregated.csv (192 colunas, ~42 mil linhas).

    Usa REQUIRED_COLS, as densidades de POI (`poidens_*`), `extra` (obrigatorias) e `optional`
    (lidas so se existirem). O CSV tem quebras de linha dentro de `description`; por isso nunca
    conte linhas com `wc -l`.
    """
    header = pd.read_csv(path, nrows=0).columns
    wanted = set(REQUIRED_COLS) | set(extra) | set(optional)
    keep = [c for c in header if c in wanted or c.startswith("poidens_")]
    df = pd.read_csv(path, usecols=keep, low_memory=False)
    check_columns(df, extra=extra)
    return df


def check_columns(df, extra=()):
    """Falha cedo, com mensagem clara, se faltar alguma coluna de listings_aggregated.csv."""
    missing = [c for c in list(REQUIRED_COLS) + list(extra) if c not in df.columns]
    if missing:
        raise KeyError(f"colunas ausentes em listings_aggregated.csv: {missing}")


def active_flag(df):
    """1 se a ocupacao estimada e > 0 (avaliacao em 12 meses), 0 se nao, NaN se desconhecida."""
    occ = pd.to_numeric(df["estimated_occupancy_l365d"], errors="coerce")
    return (occ > 0).astype(float).where(occ.notna())


def observed_revenue(df):
    """Receita estimada observada, contando 0 para anuncios sem ocupacao.

    NaN quando ha ocupacao mas o preco nao existe (a receita e preco x ocupacao).
    """
    occ = pd.to_numeric(df["estimated_occupancy_l365d"], errors="coerce")
    rev = pd.to_numeric(df["estimated_revenue_l365d"], errors="coerce")
    return rev.where(occ > 0, 0.0).where(occ.notna())


def log_revenue_active(df):
    """log(receita) nos anuncios ativos e com receita positiva; NaN no resto."""
    occ = pd.to_numeric(df["estimated_occupancy_l365d"], errors="coerce")
    rev = pd.to_numeric(df["estimated_revenue_l365d"], errors="coerce")
    ok = (occ > 0) & (rev > 0)
    return np.log(rev.where(ok))


def log_price(df):
    price = pd.to_numeric(df["price_num"], errors="coerce")
    return np.log(price.where(price > 0))


# ---------------------------------------------------------------------------------------------
# geografia
# ---------------------------------------------------------------------------------------------
def haversine_km(lat, lon, lat0, lon0):
    la, lo, la0, lo0 = (np.radians(np.asarray(v, dtype=float)) for v in (lat, lon, lat0, lon0))
    a = np.sin((la - la0) / 2) ** 2 + np.cos(la) * np.cos(la0) * np.sin((lo - lo0) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(a))


def local_xy(lat, lon, lat0=CITY_CENTER[0]):
    """Projecao equirretangular local (metros). Boa para os ~60 km de extensao de Sao Paulo."""
    lat = np.asarray(lat, dtype=float)
    lon = np.asarray(lon, dtype=float)
    x = EARTH_RADIUS_M * np.radians(lon) * np.cos(np.radians(lat0))
    y = EARTH_RADIUS_M * np.radians(lat)
    return np.column_stack([x, y])


# ---------------------------------------------------------------------------------------------
# features do anuncio
# ---------------------------------------------------------------------------------------------
def parse_amenities(value):
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _slug(name):
    ascii_name = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_name.lower()).strip("_")[:30] or "x"


def amenity_matrix(amenities, top_k=30):
    """Comodidades: matriz 0/1 das `top_k` mais frequentes e contagem total por anuncio.

    Ordem e nomes das colunas sao deterministicos (frequencia, depois nome).
    """
    sets = [set(map(str, parse_amenities(v))) for v in amenities]
    counts = Counter(a for s in sets for a in s)
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:top_k]
    cols, used = {}, set()
    for name, _ in ordered:
        col = "am_" + _slug(name)
        while col in used:  # slugs iguais (acentos, pontuacao): desambigua
            col += "_"
        used.add(col)
        cols[col] = np.fromiter((name in s for s in sets), dtype=np.int8, count=len(sets))
    matrix = pd.DataFrame(cols, index=amenities.index)
    return matrix, np.array([len(s) for s in sets])


def _category_codes(series, top=None):
    """Codigos inteiros por frequencia (empates por nome); categorias raras viram 'Outros'."""
    s = series.astype("object").where(series.notna(), "NA").astype(str)
    counts = s.value_counts()
    if top is not None and len(counts) > top:
        keep = set(counts.index[:top])
        s = s.where(s.isin(keep), "Outros")
        counts = s.value_counts()
    order = sorted(counts.index, key=lambda c: (-counts[c], c))
    mapping = {c: float(i) for i, c in enumerate(order)}
    return s.map(mapping).astype(float)


def poi_group_density(df):
    """Soma das densidades por grupo de POI, so com as colunas que existem no arquivo."""
    out = {}
    for group, names in POI_GROUPS.items():
        cols = [f"poidens_{n}" for n in names if f"poidens_{n}" in df.columns]
        if cols:
            out[f"poidens_{group}"] = df[cols].sum(axis=1)
    return pd.DataFrame(out, index=df.index)


def build_design(df, amenity_top_k=30, property_top=20):
    """Features ex-ante (sem defasagem espacial). Devolve (X, blocos).

    `blocos` mapeia nome do bloco -> colunas de X, na ordem do ablacao cumulativo; o bloco
    'vizinhanca' (LAG_COLS) e calculado por dobra e entra depois, em `cross_val_oof`.
    """
    check_columns(df)
    X = pd.DataFrame(index=df.index)
    for c in PROPERTY_COLS:
        X[c] = pd.to_numeric(df[c], errors="coerce")
    text = df["bathrooms_text"].astype("object").where(df["bathrooms_text"].notna(), "")
    X["bath_shared"] = text.astype(str).str.contains("shared", case=False).astype(int)
    X["bath_private"] = text.astype(str).str.contains("private", case=False).astype(int)
    X["room_type_cat"] = _category_codes(df["room_type"])
    X["property_type_cat"] = _category_codes(df["property_type"], top=property_top)
    imovel = list(X.columns)

    am, n_am = amenity_matrix(df["amenities"], top_k=amenity_top_k)
    X["n_amenities"] = n_am
    X = pd.concat([X, am], axis=1)
    amenities = ["n_amenities"] + list(am.columns)

    X["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    X["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    X["dist_centro_km"] = haversine_km(X["latitude"], X["longitude"], *CITY_CENTER)
    localizacao = ["latitude", "longitude", "dist_centro_km"]

    for c in DISTRICT_COLS:
        X[c] = pd.to_numeric(df[c], errors="coerce")
    groups = poi_group_density(df)
    X = pd.concat([X, groups], axis=1)
    distrito = list(DISTRICT_COLS) + list(groups.columns)

    blocos = {
        "imovel": imovel,
        "amenities": amenities,
        "localizacao": localizacao,
        "distrito": distrito,
    }
    return X, blocos


# ---------------------------------------------------------------------------------------------
# defasagem espacial (vizinhos de OUTROS hosts, so do conjunto de referencia)
# ---------------------------------------------------------------------------------------------
@dataclass
class SpatialData:
    """Arrays posicionais (mesma ordem de `df`) usados para calcular as defasagens."""

    xy: np.ndarray
    host: np.ndarray
    logrev: np.ndarray
    logprice: np.ndarray
    active: np.ndarray


def make_spatial_data(df):
    host = pd.factorize(df["host_id"])[0].astype(np.int64)
    missing = host < 0  # host desconhecido nunca e "o mesmo host" de outro anuncio
    host[missing] = host.max(initial=-1) + 1 + np.arange(missing.sum())
    return SpatialData(
        xy=local_xy(df["latitude"], df["longitude"]),
        host=host,
        logrev=log_revenue_active(df).to_numpy(dtype=float, copy=True),
        logprice=log_price(df).to_numpy(dtype=float, copy=True),
        active=active_flag(df).to_numpy(dtype=float, copy=True),
    )


def _knn_other_hosts(xy_ref, host_ref, vals_ref, xy_q, host_q, ks, with_dist=False, chunk=4000):
    """Media de `vals_ref` dos k vizinhos mais proximos que NAO sao do mesmo host.

    Consulta mais vizinhos do que o necessario (`3 * max(ks) + 50`) e descarta os do mesmo
    host (inclui o proprio anuncio quando ele esta na referencia). Se sobrarem menos de k
    validos, usa os que sobraram; se nao sobrar nenhum, devolve NaN.
    Devolve {k: media} e, se `with_dist`, tambem {"dist": distancia media (m) dos k = min(ks)}.
    """
    n_q = len(xy_q)
    out = {k: np.full(n_q, np.nan) for k in ks}
    if with_dist:
        out["dist"] = np.full(n_q, np.nan)
    if len(xy_ref) == 0 or n_q == 0:
        return out
    k_query = min(len(xy_ref), 3 * max(ks) + 50)
    tree = KDTree(xy_ref)
    k_dist = min(ks)
    for start in range(0, n_q, chunk):
        sl = slice(start, min(start + chunk, n_q))
        dist, idx = tree.query(xy_q[sl], k=k_query)
        dist = dist.reshape(len(xy_q[sl]), -1)
        idx = idx.reshape(len(xy_q[sl]), -1)
        valid = host_ref[idx] != host_q[sl][:, None]
        cum = np.cumsum(valid, axis=1, dtype=np.int32)
        vals = vals_ref[idx]
        for k in ks:
            sel = valid & (cum <= k)
            cnt = sel.sum(axis=1)
            total = (vals * sel).sum(axis=1)
            out[k][sl] = np.where(cnt > 0, total / np.maximum(cnt, 1), np.nan)
            if with_dist and k == k_dist:
                out["dist"][sl] = np.where(
                    cnt > 0, (dist * sel).sum(axis=1) / np.maximum(cnt, 1), np.nan
                )
    return out


def lag_frame(sd, ref_idx, query_idx):
    """LAG_COLS dos anuncios `query_idx` usando SOMENTE `ref_idx` como vizinhos.

    Posicoes inteiras em `sd`. Para o conjunto de treino use ref = query = treino (o proprio
    host fica de fora); para o de teste use ref = treino, query = teste.
    """
    ref_idx = np.asarray(ref_idx)
    query_idx = np.asarray(query_idx)
    xy_q, host_q = sd.xy[query_idx], sd.host[query_idx]

    def block(values, ks, with_dist=False):
        keep = ref_idx[np.isfinite(values[ref_idx])]
        return _knn_other_hosts(
            sd.xy[keep], sd.host[keep], values[keep], xy_q, host_q, ks, with_dist=with_dist
        )

    rev = block(sd.logrev, (10, 50))
    price = block(sd.logprice, (10,))
    act = block(sd.active, (10,), with_dist=True)
    return pd.DataFrame(
        {
            "lag_logrev_k10": rev[10],
            "lag_logrev_k50": rev[50],
            "lag_logprice_k10": price[10],
            "lag_active_k10": act[10],
            "lag_dist_k10": np.log1p(act["dist"]),
        }
    )


# ---------------------------------------------------------------------------------------------
# modelos e validacao cruzada agrupada
# ---------------------------------------------------------------------------------------------
def _hgb_params(max_iter, seed):
    return dict(
        max_iter=max_iter,
        learning_rate=0.05,
        max_leaf_nodes=31,
        min_samples_leaf=40,
        l2_regularization=1.0,
        early_stopping=False,  # sem particao aleatoria interna: vazaria host/predio
        random_state=seed,
    )


def _cat_mask(cols):
    mask = np.array([c in CATEGORICAL_COLS for c in cols])
    return mask if mask.any() else None


def group_codes(df, scheme):
    """Grupos da validacao: 'host' (padrao) ou 'distrito' (estresse espacial)."""
    if scheme == "host":
        return pd.factorize(df["host_id"])[0]
    if scheme == "distrito":
        return pd.factorize(df["distrito"])[0]
    raise ValueError("scheme deve ser 'host' ou 'distrito'")


def cross_val_oof(
    df,
    X,
    feature_cols,
    scheme="host",
    n_splits=5,
    stages=("clf", "reg"),
    max_iter=250,
    seed=42,
    sd=None,
):
    """Predicoes fora da dobra (OOF) de P(ativo) e E[log receita | ativo] para TODOS os anuncios.

    As colunas de LAG_COLS em `feature_cols` sao calculadas dentro de cada dobra, so com o
    treino (sem vazamento). Devolve DataFrame indexado como `df` com p_active, mu_logrev, fold.
    """
    n = len(df)
    groups = group_codes(df, scheme)
    if len(np.unique(groups)) < n_splits:
        raise ValueError("menos grupos do que dobras")
    use_lag = any(c in LAG_COLS for c in feature_cols)
    base_cols = [c for c in feature_cols if c not in LAG_COLS]
    if use_lag and sd is None:
        sd = make_spatial_data(df)
    y_reg = log_revenue_active(df).to_numpy(dtype=float)
    y_clf = active_flag(df).to_numpy(dtype=float)

    p_act = np.full(n, np.nan)
    mu = np.full(n, np.nan)
    fold_id = np.full(n, -1)
    Xb = X[base_cols].reset_index(drop=True)
    for fold, (tr, te) in enumerate(GroupKFold(n_splits).split(np.zeros(n), groups=groups)):
        Xtr, Xte = Xb.iloc[tr], Xb.iloc[te]
        if use_lag:
            Xtr = pd.concat([Xtr.reset_index(drop=True), lag_frame(sd, tr, tr)], axis=1)
            Xte = pd.concat([Xte.reset_index(drop=True), lag_frame(sd, tr, te)], axis=1)
        cols = list(Xtr.columns)
        # a ordem das colunas segue feature_cols (lags no fim, como em LAG_COLS)
        cols = [c for c in feature_cols if c in cols]
        Xtr, Xte = Xtr[cols], Xte[cols]
        cat = _cat_mask(cols)
        if "reg" in stages:
            ok = np.isfinite(y_reg[tr])
            reg = HistGradientBoostingRegressor(
                categorical_features=cat, **_hgb_params(max_iter, seed)
            )
            reg.fit(Xtr[ok], y_reg[tr][ok])
            mu[te] = reg.predict(Xte)
        if "clf" in stages:
            ok = np.isfinite(y_clf[tr])
            clf = HistGradientBoostingClassifier(
                categorical_features=cat, **_hgb_params(max_iter, seed)
            )
            clf.fit(Xtr[ok], y_clf[tr][ok].astype(int))
            p_act[te] = clf.predict_proba(Xte)[:, 1]
        fold_id[te] = fold
    return pd.DataFrame({"p_active": p_act, "mu_logrev": mu, "fold": fold_id}, index=df.index)


def smearing_factor(y, mu):
    """Fator de Duan: media de exp(residuo) nos anuncios com alvo (corrige exp(E[log y]) < E[y])."""
    y, mu = np.asarray(y, dtype=float), np.asarray(mu, dtype=float)
    ok = np.isfinite(y) & np.isfinite(mu)
    return float(np.exp(y[ok] - mu[ok]).mean()) if ok.any() else 1.0


def expected_revenue(p_active, mu_logrev, smear):
    """E[receita] = P(ativo) x exp(mu) x fator de Duan (R$/ano estimados)."""
    return np.asarray(p_active, dtype=float) * np.exp(np.asarray(mu_logrev, dtype=float)) * smear


def regression_metrics(df, mu):
    """R2, MAE (log) e Spearman de E[log receita | ativo] nos anuncios ativos com receita."""
    y = log_revenue_active(df).to_numpy(dtype=float)
    mu = np.asarray(mu, dtype=float)
    ok = np.isfinite(y) & np.isfinite(mu)
    return {
        "n": int(ok.sum()),
        "r2": float(r2_score(y[ok], mu[ok])),
        "mae_log": float(mean_absolute_error(y[ok], mu[ok])),
        "spearman": float(spearmanr(y[ok], mu[ok])[0]),
    }


def classification_metrics(df, p_active):
    y = active_flag(df).to_numpy(dtype=float)
    p = np.asarray(p_active, dtype=float)
    ok = np.isfinite(y) & np.isfinite(p)
    return {
        "n": int(ok.sum()),
        "taxa_ativos": float(y[ok].mean()),
        "auc": float(roc_auc_score(y[ok], p[ok])),
        "brier": float(brier_score_loss(y[ok], p[ok])),
    }


def calibration_by_decile(df, expected, n_bins=10):
    """Receita esperada media vs receita observada media (0 para inativos) por decil de predicao."""
    obs = observed_revenue(df).to_numpy(dtype=float)
    exp_ = np.asarray(expected, dtype=float)
    ok = np.isfinite(obs) & np.isfinite(exp_)
    frame = pd.DataFrame({"esperada": exp_[ok], "observada": obs[ok]})
    frame["decil"] = pd.qcut(frame["esperada"].rank(method="first"), n_bins, labels=False) + 1
    tab = frame.groupby("decil").agg(
        n=("esperada", "size"), esperada=("esperada", "mean"), observada=("observada", "mean")
    )
    tab["razao"] = tab["esperada"] / tab["observada"].replace(0, np.nan)
    return tab


def add_capacity_bucket(df):
    return pd.cut(
        pd.to_numeric(df["accommodates"], errors="coerce"),
        CAPACITY_BINS,
        labels=CAPACITY_LABELS,
    ).astype(object)


def cascade_baseline_mu(df, levels, scheme="host", n_splits=5, min_support=5):
    """Baseline sem modelo: media de log receita da celula mais fina com >= min_support (treino).

    `levels` vai do nivel mais grosso ao mais fino (cada item e uma lista de colunas de `df`).
    """
    y = log_revenue_active(df).to_numpy(dtype=float)
    n = len(df)
    groups = group_codes(df, scheme)
    mu = np.full(n, np.nan)
    d = df.reset_index(drop=True)
    for tr, te in GroupKFold(n_splits).split(np.zeros(n), groups=groups):
        ok = np.isfinite(y[tr])
        train = d.iloc[tr][ok].assign(_y=y[tr][ok])
        test = d.iloc[te]
        pred = pd.Series(train["_y"].mean(), index=test.index)
        for keys in levels:
            st = train.groupby(keys, observed=True)["_y"].agg(["mean", "size"])
            st = st.loc[st["size"] >= min_support, "mean"].rename("_m")
            pred = test[keys].join(st, on=keys)["_m"].fillna(pred)
        mu[te] = pred.to_numpy()
    return mu


def baseline_table(df, n_splits=5):
    """Baselines sem modelo (medias por celula) nos dois esquemas de CV, com as mesmas metricas."""
    d = df.assign(acc_b=add_capacity_bucket(df))
    cascades = {
        "perfil: room_type > room_type x capacidade": [["room_type"], ["room_type", "acc_b"]],
        "perfil + distrito": [
            ["room_type"],
            ["room_type", "acc_b"],
            ["distrito", "room_type"],
            ["distrito", "room_type", "acc_b"],
        ],
    }
    rows = []
    for scheme in ("host", "distrito"):
        for name, levels in cascades.items():
            mu = cascade_baseline_mu(d, levels, scheme, n_splits)
            rows.append({"baseline": name, "esquema_cv": scheme, **regression_metrics(df, mu)})
    return pd.DataFrame(rows)


def ablation_table(df, X, blocos, scheme="host", n_splits=5, max_iter=250, seed=42, sd=None):
    """R2 do estagio 2 acumulando blocos de features: imovel -> amenities -> ... -> vizinhanca."""
    if sd is None:
        sd = make_spatial_data(df)
    order = list(blocos.items()) + [("vizinhanca", list(LAG_COLS))]
    rows, cols = [], []
    for nome, bloco_cols in order:
        cols = cols + list(bloco_cols)
        oof = cross_val_oof(
            df, X, cols, scheme, n_splits, stages=("reg",), max_iter=max_iter, seed=seed, sd=sd
        )
        m = regression_metrics(df, oof["mu_logrev"])
        rows.append({"bloco_adicionado": nome, "n_features": len(cols), "esquema_cv": scheme, **m})
    return pd.DataFrame(rows).set_index("bloco_adicionado")


def run_oof_pipeline(df, amenity_top_k=30, scheme="host", n_splits=5, max_iter=250, seed=42):
    """Pipeline completo: design -> OOF (2 estagios, modelo completo) -> receita esperada.

    Devolve (predicoes, info). `predicoes` tem id, p_active, mu_logrev, receita_esperada, fold,
    indexado como `df`; `info` traz o fator de Duan e as metricas dos dois estagios.
    """
    X, blocos = build_design(df, amenity_top_k=amenity_top_k)
    cols = [c for cols_ in blocos.values() for c in cols_] + list(LAG_COLS)
    oof = cross_val_oof(df, X, cols, scheme, n_splits, max_iter=max_iter, seed=seed)
    smear = smearing_factor(log_revenue_active(df), oof["mu_logrev"])
    oof["receita_esperada"] = expected_revenue(oof["p_active"], oof["mu_logrev"], smear)
    oof.insert(0, "id", df["id"].to_numpy())
    info = {
        "smear": smear,
        "features": cols,
        "regressao": regression_metrics(df, oof["mu_logrev"]),
        "classificacao": classification_metrics(df, oof["p_active"]),
    }
    return oof, info
