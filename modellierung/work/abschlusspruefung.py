"""Unabhängige Rechenkontrollen des gespeicherten statistischen Modellstands."""
from pathlib import Path
import json,hashlib
import numpy as np,pandas as pd,rasterio
from ols_core import fit,predict,metrics
R=Path(__file__).resolve().parents[2];RUN=R/'modellierung/run';D=pd.read_csv(RUN/'MODEL_TABLE.csv');features=json.loads((RUN/'full/SELECTED_MODELS.json').read_text());last=list(features)[-1];checks=[]
assert len(D)==196 and D[['site','point']].drop_duplicates().shape[0]==21 and D.hydro_start.nunique()==10
assert not D.duplicated(['site','point','hydro_start']).any() and D.MAGST_n_valid_days.ge(330).all()
expected=['elevation_m','roughness_3x3_m','solar_share_son','clim__maat','snow_frac_djf'];assert features[last]==expected
ref=pd.read_csv(R/'modellierung/referenz/MODELLTABELLE_FINAL.csv');j=D.merge(ref,on=['site','point','hydro_start'],suffixes=('_neu','_ref'),validate='one_to_one');assert len(j)==len(ref)==196
for c in ['MAGST']+expected:
 a=j[c+'_neu'].to_numpy(float);b=j[c+'_ref'].to_numpy(float);delta=float(np.max(abs(a-b)));assert delta<1e-6,(c,delta);checks.append(dict(check='Modelltabelle',variable=c,max_abs_difference=delta))
for sample,n in [('full',196),('esa_common',70)]:
 M=pd.read_csv(RUN/sample/'MODEL_METRICS.csv');P=pd.read_csv(RUN/sample/'PREDICTIONS.csv')
 for r in M.itertuples():
  q=P[(P.stage==r.stage)&(P.validation==r.validation)&(P.analysis==r.analysis)];assert len(q)==n;got=metrics(q.MAGST,q.prediction)
  for k in ['RMSE','MAE','Bias','R2']:assert abs(got[k]-getattr(r,k))<1e-10,(sample,k)
 checks.append(dict(check='Pruefkennzahlen_neu_berechnet',sample=sample,rows=n,combinations=len(M)))
b,_,_=fit(D,expected);maxerr=0.
for (site,y),g in D.groupby(['site','hydro_start']):
 code='DOS' if site=='doesen' else 'HLT'
 with rasterio.open(R/f'ergebnisse/karten/{code}/M3_MAGST_HY{y}_{y+1}.tif') as ds:
  assert ds.crs.to_epsg()==31258 and ds.shape==(375,375) and ds.res==(10.,10.);a=ds.read(1)[g.row_0.astype(int),g.col_0.astype(int)]
 maxerr=max(maxerr,float(np.max(abs(a-predict(g,expected,b)))))
assert maxerr<1e-5;checks.append(dict(check='Kartenpunkte_vs_OLS',max_abs_difference=maxerr))
# Independently recompute every snow-sensitivity count and both MAAT and DJF from archived daily points.
daily=pd.read_csv(Path(__file__).resolve().parents[2]/'eingangsdaten_modell/amundsen/AMUNDSEN_POINT_DAILY.csv',parse_dates=['date']);assert not daily.duplicated(['site','point','date']).any();assert np.isfinite(daily[['temp_C','snow_depth']]).all().all()
for key,g in daily.groupby(['site','point','hydro_start']):
 assert set(g.date)==set(pd.date_range(f'{key[2]}-10-01',f'{key[2]+1}-09-30'))
 q=D[(D.site==key[0])&(D.point==key[1])&(D.hydro_start==key[2])]
 if q.empty:continue
 w=g[g.date.dt.month.isin([12,1,2])];r=q.iloc[0];assert abs(g.temp_C.mean()-r.clim__maat)<1e-8;assert abs((w.snow_depth>=1).mean()-r.snow_frac_djf)<1e-12
checks.append(dict(check='Archivierte_Tagesreihen',point_days=len(daily),model_rows=len(D)))
report=dict(status='BESTANDEN',checks=checks,raw_tiff_check='LOKAL_NOCH_AUSZUFUEHREN',notes='Originale openAMUNDSEN-Tages-TIFFs liegen nur beim Nutzer; nicht durch archivierte Punktreihen ersetzt.')
(R/'dokumentation/ABSCHLUSSPRUEFUNG.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print(json.dumps(report,indent=2,ensure_ascii=False))
