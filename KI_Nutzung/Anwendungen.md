# Anwendungen der KI-Unterstützung

Die Prompts und Antworten sind für die Dokumentation gekürzt und sinngemäß wiedergegeben. Die Codeausschnitte zeigen die jeweils besprochene Umsetzung.

## 1. Jahreswerte und Datenverknüpfung

**Skript.** `daten.py` · Notebook 01.

**Prompt.** Wie berechne ich die jährliche Bodenoberflächentemperatur aus einer Tagesliste, wenn das hydrologische Jahr im Oktober beginnt und mindestens 330 gültige Tage vorliegen müssen?

**Antwort und Codehilfe.** Leite das Startjahr zuerst vom Datum ab. Gruppiere anschließend nach Gebiet, Logger und Startjahr. Prüfe doppelte Tageswerte separat, da sie sonst die Abdeckung und das Mittel verzerren können.

```python
daily["hydro_start"] = daily.date.dt.year - daily.date.dt.month.lt(10).astype(int)
annual = daily.groupby(["site", "point", "hydro_start"]).temperature_C.agg(
    temperature="mean", valid_days="count"
)
annual = annual.loc[annual.valid_days.ge(330)]
```

Im Paket wird zusätzlich die vollständige Kalenderabdeckung der archivierten openAMUNDSEN-Punktreihen geprüft. Siehe Notebook 01 und `daten.py`.

## 2. Loggerkoordinaten und Rasterwerte

**Skript.** `rasterextraktion.py` · Notebook 02.

**Bezug.** Beispiel 2 der Masterarbeit, S. 99.

**Prompt.** Wie ermittle ich mit Rasterio Zeile und Spalte einer Loggerposition und überprüfe die Zuordnungstabelle?

**Antwort und Codehilfe.** Prüfe zuerst das gemeinsame Koordinatenreferenzsystem. Für ein einzelnes Koordinatenpaar geht `dataset.index(x, y)`. Für mehrere Koordinaten verwende `rowcol` und vergleiche die nullbasierten Ergebnisindizes.

```python
from rasterio.transform import rowcol
rows, cols = rowcol(dataset.transform, logger["x"], logger["y"])
assert np.array_equal(rows, logger["row_reference"])
assert np.array_equal(cols, logger["col_reference"])
```

Die 21 Zuordnungen wurden geprüft. Siehe Notebook 02 und `rasterextraktion.py`.

## 3. OLS-Schätzung mit NumPy

**Skript.** `ols_core.py` · Notebook 03.

**Bezug.** Beispiel 1 der Masterarbeit, S. 98.

**Prompt.** Wie schätze ich die Koeffizienten und erkenne, ob sie eindeutig bestimmbar sind?

**Antwort und Codehilfe.** Ergänze für den Achsenabschnitt eine Eins-Spalte. `lstsq` liefert auch den Rang der Matrix. Der Rang muss der Anzahl der Spalten entsprechen.

```python
design = np.column_stack([np.ones(len(x)), x])
beta, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
if rank != design.shape[1]:
    raise ValueError("Die Designmatrix hat keinen vollen Rang.")
```

Im Paket erfolgt die Schätzung mit standardisierten Prädiktoren. Anschließend werden die Koeffizienten rücktransformiert. Siehe Notebook 03, `ols_core.py` und das Rechenbeispiel DOV-FI.

## 4. Verschachtelte Gruppenvalidierung

**Skript.** `modell.py` · Notebook 03.

**Prompt.** Wie schließe ich bei innerer Prädiktorenauswahl aus, dass der äußere Testlogger oder das äußere Testjahr an der Auswahl beteiligt ist?

**Antwort und Codehilfe.** Lege für jeden äußeren Durchlauf zuerst Trainings- und Testmaske fest. Übergib nur die Trainingszeilen an die innere Auswahl. Berechne den abschließenden RMSE aus allen äußeren Vorhersagefehlern gemeinsam.

```python
for group in np.unique(outer_groups):
    test = outer_groups == group
    train = data.loc[~test]
    features = select_using_inner_lolo(train)
    beta = fit(train, features)[0]
    prediction[test] = predict(data.loc[test], features, beta)
```

`select_using_inner_lolo` steht hier für den Auswahlablauf. Seine Umsetzung befindet sich in `modell.py` und `ols_core.py`.

## 5. Schnee-Sensitivität und fehlende Messtage

**Skript.** `schnee_sensitivitaet.py` · Notebook 04.

**Prompt.** Wie kann ich bei mehreren Schneeschwellen denselben inneren Auswahlprozess verwenden und zugleich die jeweilige Bezugsdauer korrekt berücksichtigen?

**Antwort und Codehilfe.** Wähle die Tage des Fensters zuerst. Der Anteil ist der Mittelwert der Wahrheitswerte für die Schwellenbedingung. Ersetze je Variante nur den Schneeanteil. Prüfe die Ergänzung erneut innerhalb jedes äußeren Trainingsbestands. Für fehlende GST-Tage ziehe Indizes ohne Zurücklegen und protokolliere den Startwert.

```python
window_values = daily.loc[daily.date.dt.month.isin([12, 1, 2]), "snow_depth"]
fraction = window_values.ge(1.0).mean()
rng = np.random.default_rng(20261115)
omitted = rng.choice(season_values, size=n_missing, replace=False)
```

Siehe Notebook 04, `schnee_sensitivitaet.py` und `messtage.py`.

## 6. Karten und Anwendungsbereich

**Skript.** `karten.py` · Notebook 05.

**Prompt.** Wie verwende ich dieselbe Regressionsgleichung auf vielen Rasterzellen und wie kann ich die Ähnlichkeit zum Trainingsbestand prüfen?

**Antwort und Codehilfe.** Richte die Prädiktoren auf demselben Gitter aus und verwende dieselbe Spaltenreihenfolge wie bei der Schätzung. Standardisiere für die Distanzprüfung mit den Trainingsparametern und trenne diese Prüfung von der Rastervorhersage.

```python
estimate = beta[0] + np.einsum("...j,j->...", predictor_stack, beta[1:])
standardized = (target_predictors - train_mean) / train_std
```

Siehe Notebook 05, `karten.py` und `aoa.py`. Details zur Gewichtung und Nachbarsuche stehen im Notebook.

## 7. Grafiken und CSV-Exporte

**Skript.** `publikationsgrafiken.py` · Notebook 06.

**Prompt.** Wie erstelle ich nachvollziehbare Modellvergleichsgrafiken und Tabellen, die sich nach einem Neulauf direkt aktualisieren?

**Antwort und Codehilfe.** Verwende dieselbe Ergebnis-CSV für Abbildung und Tabelle. Filtere auf das jeweilige Prüfschema und zeige Einheiten und Datenbasis. Gruppiere Residuen nach Logger oder Jahr.

```python
outer = scores.loc[scores["analysis"].eq("Gesamtes Auswahlverfahren")]
table = outer.pivot(index="stage", columns="validation", values="RMSE")
table.to_csv(output / "RMSE_nach_Stufe.csv")
```

Siehe Notebooks 06 und 07. Beim Abgabeabgleich zählen die in der Arbeit ausgewiesenen drei Nachkommastellen.

## 8. openAMUNDSEN-Lauf und TIFF-Prüfung

**Skript.** `modelllauf.py` · Notebook openAMUNDSEN-Start.

**Prompt.** Wie starte ich beide vorhandenen openAMUNDSEN-Konfigurationen auf einem anderen Rechner und prüfe die Jahresprädiktoren gegen die archivierten Eingaben?

**Antwort und Codehilfe.** Löse relative Pfade gegen den Ordner des Laufskripts auf. Starte mit einem Kurzlauf in einem eigenen Ausgabeverzeichnis. Prüfe beim vollständigen Lauf Tagesabdeckung, Gitter, Einheit und den Schwellenvergleich. Erst danach vergleiche die aggregierten Werte mit dem archivierten Stand.

```python
config = oa.read_config(config_path)
model = oa.OpenAmundsen(config)
model.initialize()
model.run()
```

Die Pfadauflösung erfolgt davor in `openamundsen/modelllauf.py`. Die Aggregationsprüfung steht in Notebook 08 und `pruefe_openamundsen_tifs.py`.

## 9. Ergänzender Tagespaarvergleich

**Skript.** `anhang_vergleich.py` · Notebook 07.

**Prompt.** Wie berechne ich Bias, MAE und RMSE für gepaarte Tageswerte aus einer Stationsmessung und einer Simulation?

**Antwort und Codehilfe.** Verwende nur Tage mit gültigem Paar und berechne Simulation minus Referenz. Beim SNOWGRID-Vergleich ist die Paarung pro Zelle und Datum zu prüfen.

```python
pairs = daily[[simulation, reference]].dropna()
error = pairs[simulation] - pairs[reference]
rmse = np.sqrt(error.pow(2).mean())
```

Siehe Notebook 07 und `anhang_vergleich.py`.

## 10. Teilprozesse zuverlässig starten

**Skript.** `workflow.py` · Notebook 00.

**Prompt.** Wie stelle ich sicher, dass alle Schritte die Python-Umgebung des Notebooks verwenden und ein Fehler den Ablauf stoppt?

**Antwort und Codehilfe.** Starte jedes Skript mit dem aktiven Interpreter und aktiviere die Rückgabecodeprüfung. So kann ein fehlgeschlagener Schritt keine Folgeausgaben aus alten Zwischendateien erzeugen.

```python
subprocess.run([sys.executable, str(work / name)], cwd=work, check=True)
```

## 11. Vorhersage für DOV-FI zerlegen

**Skript.** `rechenbeispiel.py` · Notebook 03.

**Prompt.** Wie zeige ich für den zurückgehaltenen Logger, welche Terme zur Vorhersage beitragen?

**Antwort und Codehilfe.** Schätze die Koeffizienten auf den Trainingszeilen des zugehörigen Folds und multipliziere die Testwerte mit den Koeffizienten in derselben Reihenfolge. Addiere den Achsenabschnitt genau einmal.

```python
terms = beta[1:] * test_row[features].to_numpy(float)
prediction = beta[0] + terms.sum()
```

## 12. Messende im hydrologischen Jahr prüfen

**Skript.** `messtage.py` · Notebook 04.

**Prompt.** Warum darf ich bei einem verkürzten Messende im September nicht einfach nach Monat und Tag filtern?

**Antwort und Codehilfe.** Oktober bis Dezember gehören zum Startkalenderjahr und müssen vollständig erhalten bleiben. Wende den Stichtag auf den Teil des hydrologischen Jahres im Folgekalenderjahr an.

```python
monthday = dates.dt.month * 100 + dates.dt.day
retained = dates.dt.year.eq(hydro_start) | monthday.le(limit)
```

## 13. Trainingsdistanzen ohne denselben Logger bestimmen

**Skript.** `aoa.py` · Notebook 05.

**Prompt.** Wie vermeide ich, dass eine Trainingszeile bei der Bestimmung des Anwendungsbereichs ein anderes Jahr desselben Loggers als nächsten Nachbarn erhält?

**Antwort und Codehilfe.** Setze alle paarweisen Distanzen mit derselben Loggerkennung auf unendlich und bestimme anschließend das Minimum je Zeile. Führe die Normierung und Schwellenberechnung wie im Skript durch.

```python
distances[logger[:, None] == logger[None, :]] = np.inf
nearest_other_logger = distances.min(axis=1)
```

## 14. Rasterwerte an Loggerzellen kontrollieren

**Skript.** `pruefen.py` · Notebook 05.

**Prompt.** Wie prüfe ich, ob die 10-m-Karte dieselben Modellwerte liefert wie die direkte OLS-Vorhersage an den Loggern?

**Antwort und Codehilfe.** Prüfe zuerst Rasterform, Auflösung und CRS. Lies danach die gespeicherten Zellen anhand ihrer Zeilen- und Spaltenindizes und vergleiche mit der OLS-Vorhersage desselben Jahres.

```python
mapped = raster.read(1)[rows, cols]
assert np.max(np.abs(mapped - prediction)) < 1e-5
```

## 15. Zentralen Einstieg für die Abbildungen behalten

**Skript.** `abbildungen.py` · Notebook 06.

**Prompt.** Wie kann ein kurzes Einstiegsskript die bestehende Auswertung aus demselben Ordner starten?

**Antwort und Codehilfe.** Leite den Pfad relativ zum Einstiegsskript ab. Führe die Zieldatei mit `runpy` aus, sodass der Einstieg unabhängig vom aktuellen Arbeitsverzeichnis bleibt.

```python
target = Path(__file__).with_name('publikationsgrafiken.py')
runpy.run_path(str(target), run_name='__main__')
```

## 16. Doppelte Legenden vermeiden

**Skript.** `grafikstil.py` · Notebook 06.

**Prompt.** Wie kann ich identische Legendeneinträge aus mehreren Teilgrafiken zu einer gemeinsamen Legende zusammenfassen?

**Antwort und Codehilfe.** Sammle die Handles und Labels der Teilgrafiken. Behalte beim ersten Auftreten eines Labels das zugehörige Handle und baue daraus die gemeinsame Legende.

```python
unique = {}
for handle, label in entries:
    unique.setdefault(label, handle)
fig.legend(list(unique.values()), list(unique), loc='lower center')
```

## 17. Modellstufen anhand der Ergebnistabellen darstellen

**Skript.** `publikationsgrafiken.py` · Notebook 06.

**Prompt.** Wie verhindere ich, dass die Reihenfolge der Modellstufen im Diagramm von der Reihenfolge im Modellvergleich abweicht?

**Antwort und Codehilfe.** Lege die fachliche Reihenfolge vorab fest. Wähle für das Prüfschema und die Bewertungsart die passenden Zeilen und ordne den RMSE anschließend anhand der Stufennamen.

```python
rmse = subset.set_index('stage').loc[stages, 'RMSE']
ax.barh(stages, rmse)
```

## 18. Koeffizientenbeiträge auf einer gemeinsamen Skala zeigen

**Skript.** `postprocessing_vollstaendig.py` · Notebook 06.

**Prompt.** Wie stelle ich Prädiktoreffekte vergleichbar dar, wenn Höhenlage in Metern und der Schneeindikator als Anteil vorliegt?

**Antwort und Codehilfe.** Multipliziere jeden Koeffizienten in Originaleinheiten mit der Standardabweichung seines Prädiktors. Der Wert entspricht der modellierten MAGST-Änderung pro Standardabweichung bei konstanten übrigen Prädiktoren.

```python
spread = data[features].std(ddof=1)
effect_per_sd = coefficients.loc[features, 'coefficient'] * spread
```

## 19. Schneevarianten in fester Reihenfolge darstellen

**Skript.** `sensitivitaetsgrafiken.py` · Notebook 06.

**Prompt.** Wie verhindere ich, dass eine andere Reihenfolge im CSV die Beschriftung der Sensitivitätsgrafik verschiebt?

**Antwort und Codehilfe.** Definiere die Reihenfolge von Winterfenster und Schneehöhenschwelle im Plot. Hole für jede Kombination und jedes Prüfschema genau einen RMSE und verwende die passende Beschriftung.

```python
row = scores[(scores.window == window) & (scores.threshold_m == threshold) & (scores.validation == scheme)]
value = float(row['RMSE'].item())
```

## 20. Maschinenlesbare Ergebnistabellen exportieren

**Skript.** `tabellen_exportdaten.py` · Notebook 07.

**Prompt.** Wie exportiere ich Ergebnistabellen so, dass auch andere Programme sie verlässlich einlesen können?

**Antwort und Codehilfe.** Verwende eine stabile Spaltenreihenfolge und aussagekräftige Dateinamen. Schreibe den DataFrame ohne seinen technischen Zeilenindex und ersetze nicht darstellbare unendliche Werte durch fehlende Werte.

```python
clean = table.replace([np.inf, -np.inf], np.nan)
clean.to_csv(output_dir / 'Modelltabelle.csv', index=False)
```

## 21. Kennzahlen aus Einzelvorhersagen nachrechnen

**Skript.** `abschlusspruefung.py` · Notebook 07.

**Prompt.** Wie prüfe ich unabhängig von der ausgegebenen Kennzahlentabelle, ob der RMSE korrekt gespeichert wurde?

**Antwort und Codehilfe.** Filtere die Einzelvorhersagen auf Stichprobe, Stufe, Prüfverfahren und Bewertungsart. Prüfe zuerst die erwartete Fallzahl und berechne den RMSE aus den einzelnen Residuen.

```python
assert len(predictions) == expected_n
error = predictions.prediction - predictions.MAGST
assert abs(np.sqrt(np.mean(error**2)) - saved_rmse) < 1e-10
```

## 22. Auf der Genauigkeit der Masterarbeit vergleichen

**Skript.** `abgabevergleich.py` · Notebook 07.

**Prompt.** Wie vergleiche ich die maschinell berechneten RMSE-Werte mit den auf drei Nachkommastellen gedruckten Tabellenwerten?

**Antwort und Codehilfe.** Führe jede berechnete Zeile mit ihrem fachlich zugehörigen Referenzwert zusammen und runde erst für den Abgleich. Bewahre ungerundete Werte für weitere Berechnungen auf.

```python
matches = np.isclose(np.round(calculated_rmse, 3), reported_rmse, atol=1e-9, rtol=0)
```

## 23. Tages-TIFFs vor der Aggregation absichern

**Skript.** `pruefe_openamundsen_tifs.py` · Notebook 08.

**Prompt.** Wie stelle ich sicher, dass aus lokalen Tagesrastern keine Jahreswerte mit falscher Einheit oder einem verschobenen Gitter entstehen?

**Antwort und Codehilfe.** Vergleiche das vollständige Datumssoll sowie Form, Transformation und CRS mit dem Referenzgitter. Nutze die angegebene Temperatureinheit und rechne Kelvin nur bei dieser Einheit in Grad Celsius um.

```python
assert raster.transform == reference.transform
assert raster.crs == reference.crs
if temperature_unit == 'K':
    temperatures = temperatures - 273.15
```
