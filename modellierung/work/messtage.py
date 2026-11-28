"""Sensitivität der Jahresmittel und der Gesamtgleichung nach Abschnitt 5.7.3."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ols_core import fit, predict

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "modellierung/run"
KEY = ["site", "point", "hydro_start"]
SEASONS = {"DJF": [12, 1, 2], "MAM": [3, 4, 5], "JJA": [6, 7, 8], "SON": [9, 10, 11]}


def main():
    model = pd.read_csv(RUN / "MODEL_TABLE.csv")
    complete = model[model.MAGST_n_valid_days.eq(model.MAGST_expected_days)]
    assert len(complete) == 175
    raw = pd.read_csv(ROOT / "eingangsdaten_modell/magst_logger/MAGST_DAILY_RAW_LONG.csv", parse_dates=["date"])
    raw["hydro_start"] = raw.date.dt.year - raw.date.dt.month.lt(10).astype(int)
    daily = raw.merge(complete[KEY], on=KEY, validate="many_to_one").sort_values("date")
    rng = np.random.default_rng(20261115)
    seasonal, truncated = [], []
    for key, group in daily.groupby(KEY):
        temp = group.temperature_C.to_numpy()
        n = len(temp)
        assert np.isfinite(temp).all() and n in (365, 366)
        full_mean = temp.mean()
        for season, months in SEASONS.items():
            values = temp[group.date.dt.month.isin(months)]
            for missing in (5, 10, 15, 20, 25, 30, 35, 36):
                removed = np.array([rng.choice(values, missing, replace=False).sum() for _ in range(1000)])
                delta = (missing * full_mean - removed) / (n - missing)
                seasonal.append((season, missing, delta.mean()))
        monthday = group.date.dt.month * 100 + group.date.dt.day
        limit = 901 if key[0] == "langtalkar" else 826
        # October to December belong to the starting calendar year.
        retained = group.date.dt.year.eq(key[2]) | monthday.le(limit)
        truncated.append((*key, temp[retained].mean() - full_mean))
    means = pd.DataFrame(seasonal, columns=["season", "missing_days", "delta_C"])
    means.groupby(["missing_days", "season"]).delta_C.mean().unstack().to_csv(RUN / "MESSTAGE_SAISON.csv")
    pd.DataFrame(truncated, columns=KEY + ["delta_C"]).to_csv(RUN / "MESSTAGE_VERKUERZT.csv", index=False)
    features = json.loads((RUN / "full/SELECTED_MODELS.json").read_text())["Topographie + Klima + Schneedecke"]
    a = fit(model, features)[0]
    b = fit(model[model.hydro_start.ne(2024)], features)[0]
    diff = np.abs(predict(model, features, b) - predict(model, features, a))
    result = {"max_abs_C": float(diff.max()), "median_abs_C": float(np.median(diff))}
    (RUN / "MESSTAGE_KONTROLLFIT.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    main()
