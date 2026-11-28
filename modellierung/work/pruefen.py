from pathlib import Path
import json,numpy as np,pandas as pd,rasterio
from ols_core import fit,predict
ROOT=Path(__file__).resolve().parents[2];RUN=ROOT/'modellierung/run'
D=pd.read_csv(RUN/'MODEL_TABLE.csv');assert len(D)==196 and D[['site','point']].drop_duplicates().shape[0]==21
assert not D.duplicated(['site','point','hydro_start']).any() and D.MAGST_n_valid_days.ge(330).all()
C=D.dropna(subset=['esa_djf']);assert len(C)==70 and C[['site','point']].drop_duplicates().shape[0]==20
chosen=json.loads((RUN/'full/SELECTED_MODELS.json').read_text());features=chosen['Topographie + Klima + Schneedecke'];b,_,_=fit(D,features);delta=0.
for (site,y),g in D.groupby(['site','hydro_start']):
 code='DOS' if site=='doesen' else 'HLT'
 with rasterio.open(ROOT/f'ergebnisse/karten/{code}/M3_MAGST_HY{y}_{y+1}.tif') as ds:
  assert ds.crs.to_epsg()==31258 and ds.shape==(375,375) and ds.res==(10.,10.)
  a=ds.read(1)[g.row_0.astype(int),g.col_0.astype(int)];delta=max(delta,float(np.max(np.abs(a-predict(g,features,b)))))
assert delta<1e-5,delta
for sample,n in [('full',196),('esa_common',70)]:
 q=pd.read_csv(RUN/sample/'PREDICTIONS.csv');assert q.groupby(['stage','validation','analysis']).size().eq(n).all();assert np.isfinite(q.prediction).all()
 for f in (RUN/sample/'nested').rglob('0[1234].csv'):
  t=pd.read_csv(f);assert t[t.eligible].max_training_VIF.le(5+1e-8).all()
r=dict(status='BESTANDEN',main_rows=len(D),esa_rows=len(C),max_map_point_difference=delta);(ROOT/'dokumentation/ERGEBNISPRUEFUNG.json').write_text(json.dumps(r,indent=2));print(r)
