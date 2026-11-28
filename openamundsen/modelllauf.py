"""openAMUNDSEN-Läufe für Hinteres Langtal und Dösental starten."""
from argparse import ArgumentParser
from datetime import datetime, timedelta
from pathlib import Path

import openamundsen as oa

ROOT = Path(__file__).resolve().parent


def run(area, smoke=False):
    config = oa.read_config(ROOT / "konfiguration" / f"{area}.yml")
    config.input_data.grids.dir = str(ROOT / config.input_data.grids.dir)
    config.input_data.meteo.dir = str(ROOT / config.input_data.meteo.dir)
    output = ROOT / config.results_dir
    if smoke:
        output = output.parent / "kurztest"
        config.end_date = (datetime.fromisoformat(str(config.start_date)) + timedelta(hours=47)).isoformat(sep=" ")
    config.results_dir = str(output)
    model = oa.OpenAmundsen(config)
    model.initialize()
    model.run()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("gebiet", choices=("DOS", "HLT", "beide"))
    parser.add_argument("--kurztest", action="store_true")
    args = parser.parse_args()
    for area in ("DOS", "HLT") if args.gebiet == "beide" else (args.gebiet,):
        run(area, args.kurztest)
