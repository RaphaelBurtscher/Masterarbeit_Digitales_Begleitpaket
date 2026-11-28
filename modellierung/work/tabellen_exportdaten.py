"""Gemeinsame tabellarische Exportdaten aus aktuellen kanonischen Ergebnisdateien."""
from pathlib import Path
import json,re
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[2];RUN=ROOT/'modellierung/run';OUT=ROOT/'ergebnisse/tabellen';OUT.mkdir(exist_ok=True,parents=True)

def typed(v):
 if v is None:return None
 if isinstance(v,(float,np.floating)) and not np.isfinite(v):return None
 if isinstance(v,np.generic):return v.item()
 if not isinstance(v,str):return v
 s=v.strip().replace('−','-')
 if s in {'–','—',''}:return None
 if re.fullmatch(r'-?\d+(?:,\d+)?',s):return float(s.replace(',','.')) if ',' in s else int(s)
 return v
sheets=[]
def add(name,df,source,kind='Daten'):
 df=df.replace([np.inf,-np.inf],np.nan);values=[list(df.columns)]+[[typed(v) for v in row] for row in df.itertuples(index=False,name=None)]
 sheets.append(dict(name=name,values=values,source=source,kind=kind));df.to_csv(OUT/(name+'.csv'),index=False)
for n,path in [('Modelltabelle','MODEL_TABLE.csv'),('Ergebnisse','full/MODEL_METRICS.csv'),('Koeffizienten','full/diagnostics/COEFFICIENTS_Topographie + Klima + Schneedecke.csv'),('Pruefvorhersagen','full/PREDICTIONS.csv'),('Auswahl_je_Fold','full/NESTED_SELECTIONS.csv'),('Fehler_je_Fold','full/FOLD_METRICS.csv'),('Anwendungsbereich','full/OUTER_SUPPORT_METRICS.csv'),('AOA_Pruefvorhersagen','full/OUTER_SUPPORT_PREDICTIONS.csv'),('ESA_Modelltabelle','esa_common/MODEL_TABLE.csv'),('ESA_Ergebnisse','esa_common/MODEL_METRICS.csv'),('ESA_Vorhersagen','esa_common/PREDICTIONS.csv'),('ESA_Auswahl','esa_common/NESTED_SELECTIONS.csv'),('ESA_Monatspruefung','ESA_MONTH_AUDIT.csv'),('Flaechenstatistik','full/MAP_STATS.csv'),('Sensitivitaet_Modellguete','SCHNEE_SENSITIVITAET_MODELLGUETE.csv'),('Sensitivitaet_Tage','SCHNEE_SENSITIVITAET_ZUSAMMENFASSUNG.csv'),('Sensitivitaet_Loggerjahre','SCHNEE_SENSITIVITAET_LOGGERJAHRE.csv'),('Sensitivitaet_Vorhersagen','SCHNEE_SENSITIVITAET_VORHERSAGEN.csv'),('Sensitivitaet_Koeffizienten','SCHNEE_SENSITIVITAET_KOEFFIZIENTEN.csv'),('Modelltabelle_Referenzabgleich','REFERENZABGLEICH.csv')]:
 add(n,pd.read_csv(RUN/path),'modellierung/run/'+path)
# All four ESA stage coefficient tables, in one view.
ff=list((RUN/'esa_common/diagnostics').glob('COEFFICIENTS_*.csv'));add('ESA_Koeffizienten',pd.concat([pd.read_csv(p) for p in ff],ignore_index=True),'modellierung/run/esa_common/diagnostics/COEFFICIENTS_*.csv')
q=pd.read_csv(RUN/'full/PREDICTIONS.csv');stage=list(json.loads((RUN/'full/SELECTED_MODELS.json').read_text()))[-1]
for sc,col,name in [('LOLO','point','Fehler_je_Logger'),('LOYO','hydro_start','Fehler_je_Jahr')]:
 rr=[]
 for (analysis,key),g in q[(q.validation==sc)&(q.stage==stage)].groupby(['analysis',col]):
  e=g.prediction-g.MAGST;rr.append(dict(analysis=analysis,group=key,n=len(g),Bias=e.mean(),MAE=abs(e).mean(),RMSE=np.sqrt(np.mean(e**2))))
 add(name,pd.DataFrame(rr),'vollständige Hauptmodell-Prüfvorhersagen; Fehler = Vorhersage − Messung')

for filename in ["MESSTAGE_SAISON.csv", "MESSTAGE_VERKUERZT.csv"]:
 add(filename.removesuffix(".csv"),pd.read_csv(RUN/filename),"modellierung/run/"+filename)
print(len(sheets),"neu berechnete CSV-Tabellen:",OUT)
