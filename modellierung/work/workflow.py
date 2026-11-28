"""Statistische Reproduktion mit den archivierten Modell-Eingaben."""
import argparse
from pathlib import Path
import subprocess
import sys

WORK = Path(__file__).resolve().parent
STEPS = (
    "daten.py", "rasterextraktion.py", "modell.py", "schnee_sensitivitaet.py",
    "messtage.py", "rechenbeispiel.py", "karten.py", "pruefen.py", "abbildungen.py",
    "sensitivitaetsgrafiken.py", "postprocessing_vollstaendig.py",
    "tabellen_exportdaten.py", "anhang_vergleich.py", "abschlusspruefung.py", "abgabevergleich.py",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nur-daten", action="store_true")
    args = parser.parse_args()
    for name in STEPS[:1] if args.nur_daten else STEPS:
        print(f"STARTE {name}", flush=True)
        subprocess.run([sys.executable, str(WORK / name)], cwd=WORK, check=True)
    print("Analyse abgeschlossen.")


if __name__ == "__main__":
    main()
