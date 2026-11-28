"""Einheitliche Publikationsgrafiken aus den endgültigen Ergebnisdateien."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).with_name("publikationsgrafiken.py")),run_name="__main__")
