"""Tabellen A.1 und A.2 aus archivierten Tagespaaren berechnen."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "eingangsdaten_modell/anhang_vergleich"
OUTPUT = ROOT / "ergebnisse/tabellen"


def paired_metrics(data, prediction, reference):
    pairs = data[[prediction, reference]].dropna()
    error = pairs[prediction] - pairs[reference]
    return dict(n=len(pairs), Bias=error.mean(), MAE=error.abs().mean(),
                RMSE=np.sqrt(error.pow(2).mean()), r=pairs[prediction].corr(pairs[reference]))


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    sites = ("langtalkar", "doesen")
    air = [
        dict(site=site, **paired_metrics(pd.read_csv(INPUT / f"AWS_DAILY_{site}.csv"), "temp", "measured_temp_C"))
        for site in sites
    ]
    snow = pd.read_csv(INPUT / "SNOWGRID_PAIRED_CELL_DAILY.csv")
    assert not snow.duplicated(["site", "cell_id", "date"]).any()
    depth = [
        dict(site=site, **paired_metrics(snow[snow.site.eq(site)], "openamundsen_depth_m", "snowgrid_depth_m"))
        for site in sites
    ]
    pd.DataFrame(air).to_csv(OUTPUT / "A1_AWS_Temperatur.csv", index=False)
    pd.DataFrame(depth).to_csv(OUTPUT / "A2_SNOWGRID_Schneehoehe.csv", index=False)


if __name__ == "__main__":
    main()
