# Prüfstand der Paketreproduktion

**25.11.2026, erneut geprüft am 28.11.2026**

- Die stufenweise Auswahl folgt Abschnitt 5.5.1 der Abgabe. Die statische Kombination wird zuerst gewählt. MAAT, Modellschnee und ESA werden anschließend einzeln als Erweiterungen geprüft. Für Tabelle 14 werden alle Stufen auf 70 gemeinsamen Zeilen bewertet.
- Die sechs Varianten des openAMUNDSEN-Schneeindikators für die Sensitivitätsanalyse verwenden dieselben 196 Messstellenjahre. Der separate ESA/Sentinel-2-Indikator wird in Tabelle 14 geprüft. Die Basisstufe stammt für jede Variante aus dem jeweils zugehörigen äußeren Training. Der Schneeanteil wird für dieses Training erneut geprüft.
- Der Abgabeabgleich umfasst 28 RMSE-Werte aus den Tabellen 8, 12, 13 und 14. Hauptstufe 3 erreicht 1,049 °C bei LOLO und 0,836 °C bei LOYO. In Tabelle 14 ergeben Stufen 3 und 4 bei LOYO 1,115 und 1,161 °C.
- Tabelle A.1 und A.2 lassen sich aus den mitgelieferten Paarwerten nachrechnen. DOV-FI liefert für 2017/18 rund 1,8318 °C und über zehn Testjahre rund 0,467 °C RMSE.
- Die Monte-Carlo-Simulation zu Anhang F verwendet den dokumentierten Startwert, 175 vollständige Messstellenjahre und 1.000 Ziehungen je Kombination. Die Reihenfolge der Zufallsziehungen wurde rekonstruiert. Einzelne Einträge können in der dritten Nachkommastelle von der gedruckten Tabelle abweichen. Die mittlere Abweichung bei verkürztem Messende beträgt −0,37 °C in HLT und −0,51 °C in DÖS. Für 2023/24 ergeben sich −0,17 und −0,32 °C. Der Kontrollfit ergibt 0,061 °C als maximale und 0,018 °C als mediane absolute Differenz auf gedruckter Genauigkeit.
- Die 44 ESA-GeoTIFFs wurden verlustfrei komprimiert. Pixelwerte, Masken, Rasterbezug, Bandzahl und primäre Metadaten wurden geprüft.
- openAMUNDSEN 1.1.6 wurde für beide Gebiete mit den gelieferten Eingaben über zwei Tage getestet. Je Gebiet entstanden zwei Tages-TIFFs pro Variable. Die vollständige Simulation mit elf Jahren stündlicher Zeitschritte und der Vergleich sämtlicher neu erzeugter Tagesprodukte mit den Archivwerten stehen noch aus.
