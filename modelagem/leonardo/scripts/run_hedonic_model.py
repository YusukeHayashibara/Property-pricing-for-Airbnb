"""Modelo hedônico de receita esperada (Fase 3): validação, ablação e predições fora da dobra.

Uso (na raiz do repositório):
  python modelagem/leonardo/scripts/run_hedonic_model.py                  # tudo, ~10-20 min
  python modelagem/leonardo/scripts/run_hedonic_model.py --skip-ablation  # só predições + métricas finais
  python modelagem/leonardo/scripts/run_hedonic_model.py --max-iter 60    # rápido, para conferir o pipeline

O modelo tem dois estágios (P(ativo) e E[log receita | ativo]); a lógica está em modelagem/leonardo/hedonic.py
e o desenho (features ex-ante, defasagem espacial sem vazamento, validação por host) em
modelagem/leonardo/docs/modelagem-hedonica.md.

Entrada:
  data/processed/listings_aggregated.csv
Saída:
  data/processed/listings_oof_predictions.csv       (id, p_active, mu_logrev, fold, receita)
  outputs/modelagem/metricas_modelo_final.csv       (regressão, classificação e fator de Duan)
  outputs/modelagem/calibracao_decis.csv            (receita esperada vs observada por decil)
  outputs/modelagem/baselines.csv                   (médias por célula, sem modelo)
  outputs/modelagem/ablacao_host.csv                (R² acumulando blocos de features, CV por host)
  outputs/modelagem/ablacao_distrito.csv            (idem, CV por distrito: estresse espacial)
"""

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # raiz do repositório

from modelagem.leonardo import hedonic as h  # noqa: E402

DATA = Path("data/processed/listings_aggregated.csv")
OOF = Path("data/processed/listings_oof_predictions.csv")
OUT = Path("outputs/modelagem")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--data", type=Path, default=DATA)
    p.add_argument("--oof", type=Path, default=OOF)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--n-splits", type=int, default=5)
    p.add_argument("--max-iter", type=int, default=250)
    p.add_argument("--amenity-top-k", type=int, default=30)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--skip-ablation", action="store_true")
    a = p.parse_args()

    t0 = time.time()
    df = h.load_listings(a.data)
    print(
        f"{len(df):,} anúncios, {df['host_id'].nunique():,} hosts, "
        f"{df['distrito'].nunique()} distritos"
    )
    a.out.mkdir(parents=True, exist_ok=True)

    if not a.skip_ablation:
        X, blocos = h.build_design(df, amenity_top_k=a.amenity_top_k)
        sd = h.make_spatial_data(df)
        for scheme in ("host", "distrito"):
            tab = h.ablation_table(df, X, blocos, scheme, a.n_splits, a.max_iter, a.seed, sd)
            tab.to_csv(a.out / f"ablacao_{scheme}.csv", encoding="utf-8-sig")
            print(f"\nAblação (CV por {scheme}) — R² de log receita | ativo:")
            print(tab[["n_features", "n", "r2", "mae_log", "spearman"]].round(3).to_string())
        base = h.baseline_table(df, a.n_splits)
        base.to_csv(a.out / "baselines.csv", index=False, encoding="utf-8-sig")
        print("\nBaselines sem modelo:")
        print(base.round(3).to_string(index=False))

    oof, info = h.run_oof_pipeline(df, a.amenity_top_k, "host", a.n_splits, a.max_iter, a.seed)
    oof.to_csv(a.oof, index=False)
    metrics = pd.DataFrame(
        [
            {"estagio": "regressao", **info["regressao"]},
            {"estagio": "classificacao", **info["classificacao"]},
            {"estagio": "fator_de_duan", "smear": info["smear"]},
        ]
    )
    metrics.to_csv(a.out / "metricas_modelo_final.csv", index=False, encoding="utf-8-sig")
    calib = h.calibration_by_decile(df, oof["receita_esperada"])
    calib.to_csv(a.out / "calibracao_decis.csv", encoding="utf-8-sig")
    print("\nModelo final (CV por host):")
    print(metrics.round(3).to_string(index=False))
    print("\nCalibração por decil (receita esperada vs observada, R$/ano):")
    print(calib.round(2).to_string())
    print(f"\nPredições em {a.oof}  |  tabelas em {a.out}  |  {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
