"""Score composto de investimento por distrito x perfil (Fase 3) com incerteza e sensibilidade.

Uso (na raiz do repositório, depois de modelagem/leonardo/scripts/run_hedonic_model.py):
  python modelagem/leonardo/scripts/run_investment_score.py
  python modelagem/leonardo/scripts/run_investment_score.py --weights 0.4 0.3 0.3 --risk-col crime_patrimonial_100k
  python modelagem/leonardo/scripts/run_investment_score.py --room-types "Entire home/apt" "Private room"

Pesos na ordem retorno turismo risco (normalizados para somar 1). O desenho do score, o que ele
NÃO é (não é um ROI em reais) e a leitura das tabelas estão em modelagem/leonardo/docs/score-investimento.md.

Entrada:
  data/processed/listings_aggregated.csv
  data/processed/listings_oof_predictions.csv     (modelagem/leonardo/scripts/run_hedonic_model.py)
Saída (outputs/score/):
  celulas_distrito_perfil.csv     todas as células, com score ou motivo de exclusão
  ranking_score.csv               células elegíveis: score, intervalo, estabilidade, alertas
  top_por_perfil.csv              as `--top-n` melhores de cada perfil
  sensibilidade_pesos_perfil.csv  Monte Carlo de pesos: Spearman e sobreposição do top-N
  sensibilidade_cenarios.csv      cenários (cesta de crime, denominador, mínimo da célula...)
  parametros.json                 parâmetros usados nesta rodada
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # raiz do repositório

from modelagem.leonardo import hedonic as h  # noqa: E402
from modelagem.leonardo import score as sc  # noqa: E402

DATA = Path("data/processed/listings_aggregated.csv")
OOF = Path("data/processed/listings_oof_predictions.csv")
OUT = Path("outputs/score")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--data", type=Path, default=DATA)
    p.add_argument("--oof", type=Path, default=OOF)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--room-types", nargs="+", default=list(sc.DEFAULT_ROOM_TYPES))
    p.add_argument("--weights", type=float, nargs=3, metavar=("RETORNO", "TURISMO", "RISCO"))
    p.add_argument("--risk-col", default="crime_total_100k")
    p.add_argument("--appeal-col", default="poidens_total")
    p.add_argument("--normalization", choices=["percentil", "minmax"], default="percentil")
    p.add_argument("--min-cell-n", type=int, default=20)
    p.add_argument("--n-boot", type=int, default=300)
    p.add_argument("--n-draws", type=int, default=2000)
    p.add_argument("--top-n", type=int, default=10)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()

    header = pd.read_csv(a.data, nrows=0).columns
    if a.risk_col not in header:
        crime_cols = [c for c in header if "crime" in c.lower() or "popul" in c.lower()]
        p.error(
            f"a coluna de risco '{a.risk_col}' não existe em {a.data}. "
            f"Colunas com 'crime'/'popul' no arquivo: {crime_cols}. Use --risk-col com uma delas "
            "ou regenere o arquivo (notebooks/aggregation.ipynb) para ter as taxas por 100 mil."
        )
    weights = dict(zip(sc.COMPONENTS, a.weights)) if a.weights else dict(sc.DEFAULT_WEIGHTS)
    extra = ["room_type", "accommodates"] + sc.DISTRITO_COLS_REQUIRED
    optional = sc.DISTRITO_COLS_OPTIONAL + [a.risk_col]
    df = h.load_listings(a.data, extra=extra, optional=optional)
    oof = pd.read_csv(a.oof, usecols=["id", "receita_esperada"])
    listings = sc.attach_predictions(df, oof)

    res = sc.run_score_pipeline(
        listings,
        room_types=a.room_types,
        weights=weights,
        risk_col=a.risk_col,
        appeal_col=a.appeal_col,
        normalization=a.normalization,
        min_cell_n=a.min_cell_n,
        n_boot=a.n_boot,
        n_draws=a.n_draws,
        top_n=a.top_n,
        seed=a.seed,
    )
    cells, scored, final = res["cells"], res["scored"], res["final"]
    w_prof, scen = res["weight_profiles"], res["scenarios"]

    a.out.mkdir(parents=True, exist_ok=True)
    scored.sort_values(["perfil", "rank_perfil"]).to_csv(
        a.out / "celulas_distrito_perfil.csv", index=False, encoding="utf-8-sig"
    )
    final.to_csv(a.out / "ranking_score.csv", index=False, encoding="utf-8-sig")
    final[final["rank_perfil"] <= a.top_n].to_csv(
        a.out / "top_por_perfil.csv", index=False, encoding="utf-8-sig"
    )
    w_prof.to_csv(a.out / "sensibilidade_pesos_perfil.csv", index=False, encoding="utf-8-sig")
    scen.to_csv(a.out / "sensibilidade_cenarios.csv", index=False, encoding="utf-8-sig")
    (a.out / "parametros.json").write_text(json.dumps(res["params"], indent=2, ensure_ascii=False))

    print(f"{len(cells)} células distrito x perfil | {int(scored['elegivel'].sum())} elegíveis")
    print("\nMotivos de exclusão:")
    print(scored.loc[~scored["elegivel"], "motivo_exclusao"].value_counts().to_string())
    cols = ["distrito", "score", "score_p05", "score_p95", "n_anuncios", "estavel"]
    for perfil, g in final.groupby("perfil"):
        print(f"\nTop {a.top_n} — {perfil}")
        print(g.head(a.top_n)[cols].round(1).to_string(index=False))
    print("\nEstabilidade a pesos aleatórios (por perfil):")
    print(w_prof.round(2).to_string(index=False))
    print(f"\nTabelas em {a.out}")


if __name__ == "__main__":
    main()
