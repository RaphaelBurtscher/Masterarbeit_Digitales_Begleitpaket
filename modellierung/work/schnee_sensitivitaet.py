"""Verschachtelte Schnee-Sensitivität je äußerer Trainingsaufteilung.
Keine Auswahl eines neuen Hauptfensters anhand der äußeren Fehler.
Schwelle bei DJF variieren; Fenster bei 1 m variieren; keine Kreuzsuche.
"""
from pathlib import Path
import json
import numpy as np,pandas as pd
from threadpoolctl import threadpool_limits
from ols_core import choose, fit, groups, metrics, predict, score_candidates
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'modellierung/run';KEY=['site','point','hydro_start']
WINDOWS={'DJF':[12,1,2],'NDJF':[11,12,1,2],'DJFM':[12,1,2,3],'NDJFM':[11,12,1,2,3]}
def main():
 daily=pd.read_csv(ROOT/'eingangsdaten_modell/amundsen/AMUNDSEN_POINT_DAILY.csv',parse_dates=['date']);D=pd.read_csv(OUT/'MODEL_TABLE.csv');chosen=json.loads((OUT/'full/SELECTED_MODELS.json').read_text());base=tuple(chosen['Topographie + Klima']);records=[]
 selections=pd.read_csv(OUT/'full/NESTED_SELECTIONS.csv',dtype={'fold':str})
 selections=selections[selections.stage=='Topographie + Klima'].set_index(['validation','fold']).features
 assert not daily.duplicated(['site','point','date']).any()
 for key,g in daily.groupby(KEY):
  expected=pd.date_range(f'{key[2]}-10-01',f'{key[2]+1}-09-30');assert set(g.date)==set(expected);assert np.isfinite(g.snow_depth).all()
  for window,months in WINDOWS.items():
   w=g[g.date.dt.month.isin(months)]
   for threshold in ([.8,1.,1.2] if window=='DJF' else [1.]):
    days=int((w.snow_depth>=threshold).sum());records.append(dict(zip(KEY,key))|dict(window=window,threshold_m=threshold,window_days=len(w),snow_days=days,snow_fraction=days/len(w)))
 allrows=pd.DataFrame(records);allrows.to_csv(OUT/'SCHNEE_SENSITIVITAET_ALLE_LOGGERJAHRE.csv',index=False)
 L=D[KEY+['MAGST']].merge(allrows,on=KEY,validate='one_to_many');assert len(L)==196*6;L.to_csv(OUT/'SCHNEE_SENSITIVITAET_LOGGERJAHRE.csv',index=False)
 summary=[];scores=[];preds=[];coefs=[]
 for (window,threshold),g in L.groupby(['window','threshold_m'],sort=False):
  for site,h in [('Gesamt',g)]+list(g.groupby('site')):
   ref=L[(L.window=='DJF')&(L.threshold_m==1.)][KEY+['snow_days','snow_fraction']];j=h.merge(ref,on=KEY,suffixes=('','_reference'),validate='one_to_one')
   summary.append(dict(window=window,threshold_m=threshold,site=site,n=len(h),mean_window_days=h.window_days.mean(),mean_snow_days=h.snow_days.mean(),mean_fraction=h.snow_fraction.mean(),median_snow_days=h.snow_days.median(),delta_days=(j.snow_days-j.snow_days_reference).mean(),delta_percentage_points=100*(j.snow_fraction-j.snow_fraction_reference).mean()))
  z=D.merge(g[KEY+['snow_fraction']],on=KEY,validate='one_to_one')
  with threadpool_limits(limits=1):
   features=choose(score_candidates(z,[base,base+('snow_fraction',)]))
   b,_,_=fit(z,features)
   coefs.append(dict(window=window,threshold_m=threshold,snow_coefficient=b[-1] if 'snow_fraction' in features else np.nan))
   for scheme in ['LOLO','LOYO']:
    membership=groups(z,scheme)
    pr=np.full(len(z),np.nan)
    for fold in np.unique(membership):
     train=membership!=fold
     train_base=tuple(selections.loc[scheme,str(fold)].split('|'))
     features=choose(score_candidates(z[train],[train_base,train_base+('snow_fraction',)]))
     b,_,_=fit(z[train],features)
     pr[~train]=predict(z[~train],features,b)
    assert np.isfinite(pr).all()
    scores.append(dict(window=window,threshold_m=threshold,validation=scheme,analysis='Verschachtelte Sensitivität',**metrics(z.MAGST,pr)))
    q=z[KEY+['MAGST']].copy()
    q['prediction']=pr;q['error_prediction_minus_observed']=pr-z.MAGST
    q['window']=window;q['threshold_m']=threshold;q['validation']=scheme
    preds.append(q)
 S=pd.DataFrame(scores)
 for metric in ['RMSE','MAE','Bias','R2']:
  ref=S[(S.window=='DJF')&(S.threshold_m==1.)].set_index('validation')[metric];S['delta_'+metric]=S[metric]-S.validation.map(ref)
 S.to_csv(OUT/'SCHNEE_SENSITIVITAET_MODELLGUETE.csv',index=False);pd.concat(preds).to_csv(OUT/'SCHNEE_SENSITIVITAET_VORHERSAGEN.csv',index=False);pd.DataFrame(summary).to_csv(OUT/'SCHNEE_SENSITIVITAET_ZUSAMMENFASSUNG.csv',index=False);pd.DataFrame(coefs).to_csv(OUT/'SCHNEE_SENSITIVITAET_KOEFFIZIENTEN.csv',index=False)
 # Enrich the canonical model table; the additional columns are never main candidates.
 for (w,t),g in L.groupby(['window','threshold_m']):
  if t!=1.:continue
  name='sens_snow_frac_'+w.lower();D=D.drop(columns=[name],errors='ignore').merge(g[KEY+['snow_fraction']].rename(columns={'snow_fraction':name}),on=KEY,validate='one_to_one')
 D.to_csv(OUT/'MODEL_TABLE.csv',index=False);D.to_csv(OUT/'MODEL_TABLE_ALL.csv',index=False)
 print(S.to_string(index=False),flush=True)
if __name__=='__main__':main()
