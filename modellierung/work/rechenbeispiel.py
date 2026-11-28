"""Äußere LOLO-Auslassung DOV-FI als nachvollziehbare OLS-Rechnung."""
from pathlib import Path

import numpy as np
import pandas as pd

from ols_core import fit, metrics, predict

RUN = Path(__file__).resolve().parents[1] / "run"


def main():
    data = pd.read_csv(RUN / "full/MODEL_TABLE.csv")
    folds = pd.read_csv(RUN / "full/NESTED_SELECTIONS.csv")
    chosen = folds[
        folds.stage.eq("Topographie + Klima + Schneedecke")
        & folds.validation.eq("LOLO")
        & folds.fold.eq("doesen::DOV-FI")
    ]
    features = chosen.features.item().split("|")
    test = data.point.eq("DOV-FI")
    coefficients, _, _ = fit(data[~test], features)
    held = data[test].copy()
    out = held[["site", "point", "hydro_start", "MAGST"]].copy()
    out["prediction"] = predict(held, features, coefficients)
    out["error"] = out.prediction - out.MAGST
    out.to_csv(RUN / "DOV_FI_VORHERSAGEN.csv", index=False)
    selected = held.loc[held.hydro_start.eq(2017), features].iloc[0].to_numpy()
    terms = pd.DataFrame({"term": ["Konstante", *features], "coefficient": coefficients, "input": np.r_[1, selected]})
    terms["product"] = terms.coefficient * terms.input
    terms.to_csv(RUN / "DOV_FI_RECHENBEISPIEL.csv", index=False)
    print(metrics(out.MAGST, out.prediction))


if __name__ == "__main__":
    main()
