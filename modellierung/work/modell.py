from pathlib import Path
import sys,json,itertools,contextlib,io
import numpy as np,pandas as pd
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[2]
from ols_core import score_candidates,choose,fit,predict,groups,metrics,cross_predict,diagnostics
from daten import STATIC
OUT=ROOT/'modellierung/run';OUT.mkdir(exist_ok=True,parents=True)
D=pd.read_csv(OUT/'MODEL_TABLE.csv');keys=['site','point','hydro_start']
def candidates():
 cols=list(STATIC)+['solar_annual']+['solar_abs_'+s for s in ['djf','mam','jja','son']]+['solar_share_'+s for s in ['djf','mam','jja','son']];out=[]
 for n in [1,2,3]:
  for c in itertools.combinations(cols,n):
   if sum(f.startswith('solar_') for f in c)>1 or not any(f in STATIC for f in c):continue
   if sum('curvature' in f for f in c)>1:continue
   if 'roughness_3x3_m' in c and 'TRI_Riley_3x3_m' in c:continue
   out.append(c)
 return out
OA=['snow_frac_djf'];ESA=['esa_djf'];ST=['Topographie','Topographie + Klima','Topographie + Klima + Schneedecke','Topographie + Klima + Schnee + ESA']
def score(d,cs):
 with contextlib.redirect_stdout(io.StringIO()):return score_candidates(d,cs)
def subsets(base,pool):return [base+c for n in range(len(pool)+1) for c in itertools.combinations(pool,n)]
def select(d,include_esa):
 t=score(d,candidates())
 c1=choose(t)
 t=score(d,[c1,c1+('clim__maat',)])
 c2=choose(t)
 t=score(d,[c2,c2+('snow_frac_djf',)])
 c3=choose(t);res=[c1,c2,c3]
 if include_esa:
  t=score(d,[c3,c3+('esa_djf',)])
  res.append(choose(t))
 return dict(zip(ST,res))
with threadpool_limits(limits=1):
 for label,d,esa in [('full',D,False),('esa_common',D.dropna(subset=ESA).reset_index(drop=True),True)]:
  dest=OUT/label;dest.mkdir(exist_ok=True);d.to_csv(dest/'MODEL_TABLE.csv',index=False);chosen=select(d,esa);(dest/'SELECTED_MODELS.json').write_text(json.dumps(chosen,indent=2));rows=[];ps=[];sels=[];folds=[];diags=[]
  (dest/'diagnostics').mkdir(exist_ok=True)
  for st,c in chosen.items():
   diags.append(diagnostics(d,c,st,dest/'diagnostics'))
  for scheme in ['LOLO','LOYO']:
   g=groups(d,scheme);pred={s:np.full(len(d),np.nan) for s in chosen}
   for i,f in enumerate(np.unique(g)):
    tr=g!=f;te=~tr;res=select(d[tr].reset_index(drop=True),esa)
    for st,c in res.items():
     b,_,_=fit(d[tr],c);pr=predict(d[te],c,b);pred[st][te]=pr;sels.append(dict(stage=st,validation=scheme,fold=str(f),features='|'.join(c),n_train=int(tr.sum()),n_test=int(te.sum())));folds.append(dict(stage=st,validation=scheme,fold=str(f),**metrics(d.MAGST.to_numpy()[te],pr)))
    print(label,scheme,i+1,len(np.unique(g)),flush=True)
   for st,pr in pred.items():
    assert np.isfinite(pr).all();rows.append(dict(stage=st,validation=scheme,analysis='Gesamtes Auswahlverfahren',**metrics(d.MAGST,pr)));q=d[keys+['MAGST']].copy();q['prediction']=pr;q['stage']=st;q['validation']=scheme;q['analysis']='Gesamtes Auswahlverfahren';ps.append(q)
  pd.DataFrame(rows).to_csv(dest/'MODEL_METRICS.csv',index=False);pd.concat(ps).to_csv(dest/'PREDICTIONS.csv',index=False);pd.DataFrame(sels).to_csv(dest/'NESTED_SELECTIONS.csv',index=False);pd.DataFrame(folds).to_csv(dest/'FOLD_METRICS.csv',index=False);(dest/'DIAGNOSTICS.json').write_text(json.dumps(diags,indent=2));print(label,chosen,pd.DataFrame(rows).to_string(index=False),flush=True)
