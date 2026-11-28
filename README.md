# Digitales Begleitpaket zur Masterarbeit

> Dieses Repository zeigt die Notebooks, den Code und die Dokumentation. Für die Ausführung lade die vollständige ZIP-Datei unter [Releases](https://github.com/RaphaelBurtscher/Masterarbeit_Digitales_Begleitpaket/releases) herunter. Die folgende Anleitung bezieht sich auf den daraus entpackten Ordner.

**Raphael Burtscher · Quantitative Modellierung alpiner Permafrostverhältnisse · Hohe Tauern, 2015–2025**

Das Paket enthält zwei ausführbare Abläufe. Die statistische Reproduktion beginnt mit den archivierten Eingangsprodukten der Arbeit. Der openAMUNDSEN-Lauf erzeugt die vorgelagerten Tagesraster separat. So lässt sich das Rastermodell direkt nachrechnen, ohne zunächst elf Jahre stündlich zu simulieren.

## 1. Statistisches Rastermodell nachrechnen

Öffne den entpackten Ordner `perm_model` in VS Code. Erstelle eine Umgebung mit **Python 3.12** und installiere die Pakete aus `modellierung/work/requirements.txt`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r modellierung/work/requirements.txt
```

Wähle in VS Code den Kernel dieser Umgebung. Öffne [00_Start_und_Reproduktion.ipynb](modellierung/notebooks/00_Start_und_Reproduktion.ipynb) und führe alle Zellen aus. Alternativ starte den identischen Workflow im Terminal.

```powershell
.\.venv\Scripts\python.exe modellierung/work/workflow.py
```

| Ordner | Inhalt |
|---|---|
| `eingangsdaten_modell/` | Tagesmessungen, Loggerkoordinaten, statische Raster, ESA-Zählraster, annualisierte openAMUNDSEN-Raster, archivierte Tagespunktreihen sowie Vergleichsdaten für Anhang A |
| `modellierung/notebooks/` | Einstiegsnotebook und einzeln ausführbare Arbeitsschritte mit Daten, Funktionen, Ziel und Formeln |
| `modellierung/work/` | Python-Skripte und Abhängigkeiten |
| `modellierung/referenz/` | Referenz-Modelltabelle zum numerischen Abgleich |
| `openamundsen/` | Eingaben und Laufnotebook für beide Gebiete |
| `KI_Nutzung/` | [Anwendungen der KI-Unterstützung](KI_Nutzung/Anwendungen.md) mit gekürzten Prompts, Antworten und Codehilfen |

`modellierung/run/` und `ergebnisse/` werden beim Ausführen erzeugt. Die archivierte `AMUNDSEN_POINT_DAILY.csv` liegt unter `eingangsdaten_modell/amundsen/`. Raster und Diagramme werden neu erzeugt. Die Tabellen entstehen als CSV und lassen sich in Excel öffnen.

### Schrittweise Ausführung

1. **01–02** bauen die Modelltabelle auf und prüfen Loggerkoordinaten und Zellindizes.
2. **03** führt die Modellstufen und die vollständige verschachtelte Bewertung aus. Das Rechenbeispiel DOV-FI zeigt die Koeffizientenprodukte und die äußeren Vorhersagen.
3. **04** variiert Schneeschwellen und Zeitfenster, untersucht Auslassungen in den GST-Zeitreihen und zeigt den ESA-Vergleich aus Notebook 03.
4. **05–07** berechnen Karten, Grafiken und CSV-Tabellen. Die Datei `modellierung/run/ABGABEVERGLEICH_RMSE.csv` zeigt den numerischen Abgleich mit Tabellen 8 und 12–14 der Masterarbeit.

Die rechnerischen Grafiken dokumentieren den Modellablauf. Das gesetzte Layout der Abgabe und manuell gestaltete Abbildungen sind in der Masterarbeit dokumentiert.

## 2. Vorgelagerte openAMUNDSEN-Simulation neu rechnen

Verwende eine eigene Python-3.12-Umgebung mit `openamundsen/requirements.txt`. Das Paket enthält die Konfigurationen und die zugehörigen Gitter- und Meteodaten für DOS und HLT. Der Lauf nutzt openAMUNDSEN 1.1.6. Die Modellparameter stammen aus den mitgelieferten YAMLs. Die Dateipfade werden beim Start passend zum entpackten Projekt aufgelöst.

```powershell
py -3.12 -m venv .venv-oa
.\.venv-oa\Scripts\python.exe -m pip install -r openamundsen/requirements.txt
```

Öffne [00_Modelllauf.ipynb](openamundsen/00_Modelllauf.ipynb) mit diesem Kernel. Beide Gebiete sind ausgewählt. Mit `KURZTEST = True` rechnest du zwei Tage separat. Mit `KURZTEST = False` rechnest du vom 1.10.2014 bis zum 30.9.2025 stündlich, einschließlich Spin-up. Der vollständige Lauf beansprucht erheblich mehr Zeit und Speicherplatz. Die täglichen Temperatur- und Schneehöhen-TIFFs landen unter `openamundsen/{DOS,HLT}/ausgaben/vollstaendig/ergebnisse/`.

Sind diese TIFFs bereits lokal vorhanden, kann Notebook 08 sie direkt prüfen. Stelle dort den Pfad `ROHDATEN` auf den Ordner mit den Unterordnern DOS und HLT und verwende den statistischen Kernel. Die Prüfung leitet MAAT, DJF-Anteile und Punktwerte ab und schreibt den Vergleich separat. Ein neuer Physiklauf ersetzt die archivierten Eingaben des statistischen Rastermodells erst nach fachlichem Abgleich.

## 3. GitHub und Datenherkunft

Die Notebooks, Skripte und Dokumentation können direkt im Repository angezeigt werden. Die komplette entpackbare Fassung mit Daten kann als Release-Datei unter dem Repository der Arbeit bereitgestellt werden. Der GitHub-Download „Source code“ enthält nur die im Repository abgelegten Dateien. Die README des Repositorys sollte deshalb auf den vollständigen Release-Download verweisen. Ergebnisdateien und lokale TIFF-Serien sind in `.gitignore` aufgeführt.

Die Wetterstationsreihen stammen von GeoSphere Austria. GST und AWS stammen aus dem Permafrostmonitoring der Universität Graz. ESA-Zählraster wurden über Spatial Services auf Grundlage von Sentinel-2 und Sen2Cube.at bereitgestellt. Für Gelände- und Orthofotodaten gelten die Quellenangaben der Masterarbeit. Prüfe die Bedingungen zur öffentlichen Weitergabe der gelieferten Datensätze, bevor du das Datenarchiv öffentlich anhängst.
