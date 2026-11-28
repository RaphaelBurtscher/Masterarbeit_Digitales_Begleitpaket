"""Abgleich der auf drei Dezimalstellen veröffentlichten RMSE-Werte."""
from pathlib import Path

import numpy as np
import pandas as pd

RUN = Path(__file__).resolve().parents[1] / "run"
MODEL = "MODEL_METRICS.csv"


def main():
    results = []
    for table, sample, expected in [
        ("8", "full", {"LOLO": [1.311, 1.191, 1.049], "LOYO": [1.053, .984, .836]}),
        ("14", "esa_common", {"LOLO": [1.574, 1.441, 1.316, 1.287], "LOYO": [1.178, 1.178, 1.115, 1.161]}),
    ]:
        scores = pd.read_csv(RUN / sample / MODEL)
        scores = scores[scores.analysis.eq("Gesamtes Auswahlverfahren")]
        for scheme, values in expected.items():
            source = scores[scores.validation.eq(scheme)]
            results.extend(zip([table] * len(values), [scheme] * len(values), source.stage, values, source.RMSE, strict=True))
    scores = pd.read_csv(RUN / "SCHNEE_SENSITIVITAET_MODELLGUETE.csv")
    for table, window, threshold, lolo, loyo in [
        ("12", "DJF", .8, 1.062, .847), ("12", "DJF", 1., 1.049, .836),
        ("12", "DJF", 1.2, 1.060, .850), ("13", "DJF", 1., 1.049, .836),
        ("13", "NDJF", 1., 1.058, .839), ("13", "DJFM", 1., 1.045, .836),
        ("13", "NDJFM", 1., 1.050, .837),
    ]:
        for scheme, expected in [("LOLO", lolo), ("LOYO", loyo)]:
            row = scores[(scores.window == window) & (scores.threshold_m == threshold) & (scores.validation == scheme)]
            results.append((table, scheme, f"{window} / {threshold:g} m", expected, row.RMSE.item()))
    comparison = pd.DataFrame(results, columns=["Tabelle", "Validierung", "Variante", "RMSE_Abgabe", "RMSE_Berechnet"])
    comparison["stimmt_gerundet"] = np.isclose(comparison.RMSE_Berechnet.round(3), comparison.RMSE_Abgabe, rtol=0, atol=1e-9)
    comparison.to_csv(RUN / "ABGABEVERGLEICH_RMSE.csv", index=False)
    assert comparison.stimmt_gerundet.all(), comparison[~comparison.stimmt_gerundet]
    print(f"{len(comparison)} publizierte RMSE-Werte stimmen auf drei Nachkommastellen überein.")


if __name__ == "__main__":
    main()
