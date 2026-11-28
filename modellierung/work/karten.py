from pathlib import Path
import sys,json
import numpy as np,pandas as pd,rasterio
from threadpoolctl import threadpool_limits
from daten import ROOT
from aoa import parameter,evaluate
from ols_core import fit,metrics,groups
O=ROOT/'modellierung/run/full';D=pd.read_csv(O/'MODEL_TABLE.csv');chosen=json.loads((O/'SELECTED_MODELS.json').read_text());features=list(chosen.values())[-1];par=parameter(D,features);bounds=D[features].agg(['min','max']);stats=[]
(O/'AOA_CONFIG.json').write_text(json.dumps({'features':features,'normalisation':par['norm'],'threshold':par['threshold'],'weights':par['w'].tolist(),'grouping':'whole loggers','threshold_rule':'min(Q75+1.5IQR,max training DI)'},indent=2))
static={'elevation_m':'terr__elevation.tif','roughness_3x3_m':'terr__roughness_3x3.tif','solar_share_son':'terr__solar_share_son.tif'}
def read(p):
 with rasterio.open(p) as f:return f.read(1).astype(float),f.profile
with threadpool_limits(limits=1):
 for code,site in [('DOS','doesen'),('HLT','langtalkar')]:
  a={k:read(ROOT/f'eingangsdaten_modell/{code}/topographie/{v}')[0] for k,v in static.items()};_,profile=read(ROOT/f'eingangsdaten_modell/{code}/topographie/terr__elevation.tif');profile.update(driver='GTiff',dtype='float32',count=1,nodata=-9999,compress='deflate');folder=ROOT/'ergebnisse/karten'/code;folder.mkdir(parents=True,exist_ok=True);ys={st:[] for st in chosen};ao=[];mm=[]
  def save(name,v):
   with rasterio.open(folder/(name+'.tif'),'w',**profile) as f:f.write(np.where(np.isfinite(v),v,-9999).astype('float32'),1)
  for y in range(2015,2025):
   z={**a,**{k:read(ROOT/f'eingangsdaten_modell/{code}/dynamisch/amundsen/HY{y}_{y+1}/{k}.tif')[0] for k in ['clim__maat','snow_frac_djf']}}
   for i,(st,c) in enumerate(chosen.items(),1):
    b,_,_=fit(D,c);pred=np.c_[np.ones(375*375),np.column_stack([z[f].ravel() for f in c])]@b;ys[st].append(pred.reshape(375,375));save(f'M{i}_MAGST_HY{y}_{y+1}',ys[st][-1])
   X=np.column_stack([z[f].ravel() for f in features]);di,_=evaluate(X,par);inside=(di<=par['threshold']).reshape(375,375);minmax=((X>=bounds.loc['min'].to_numpy()-1e-5)&(X<=bounds.loc['max'].to_numpy()+1e-5)).all(1).reshape(375,375);ao.append(inside);mm.append(minmax);save(f'AOA_HY{y}_{y+1}',inside);save(f'MinMax_HY{y}_{y+1}',minmax);save(f'DI_HY{y}_{y+1}',di.reshape(375,375))
  for i,(st,arrs) in enumerate(ys.items(),1):save(f'M{i}_MAGST_Mittel_HY2015_2024',np.mean(arrs,axis=0))
  for name,arrs in [('AOA',ao),('MinMax',mm)]:save(name+'_Jahre',np.sum(arrs,axis=0));save(name+'_alle10Jahre',np.all(arrs,axis=0))
  mean=np.mean(list(ys.values())[-1],axis=0);stats.append(dict(site=site,mean_C=float(mean.mean()),fraction_le_0=float((mean<=0).mean()),AOA_fraction=float(np.all(ao,axis=0).mean()),minmax_fraction=float(np.all(mm,axis=0).mean()),AOA_mean_years=float(np.sum(ao,axis=0).mean()),minmax_mean_years=float(np.sum(mm,axis=0).mean())))
 pd.DataFrame(stats).to_csv(O/'MAP_STATS.csv',index=False)
 sels=pd.read_csv(O/'NESTED_SELECTIONS.csv');pred=pd.read_csv(O/'PREDICTIONS.csv');rec=[]
 for sc in ['LOLO','LOYO']:
  g=groups(D,sc)
  for fold in np.unique(g):
   tr=g!=fold;te=~tr;c=sels[(sels.validation==sc)&(sels.stage==list(chosen)[-1])&(sels.fold.astype(str)==str(fold))].iloc[0].features.split('|');par2=parameter(D[tr],c);di,_=evaluate(D.loc[te,c].to_numpy(),par2);q=D.loc[te,['site','point','hydro_start','MAGST']].merge(pred[(pred.stage==list(chosen)[-1])&(pred.validation==sc)&(pred.analysis=='Gesamtes Auswahlverfahren')][['site','point','hydro_start','prediction']],on=['site','point','hydro_start'],validate='one_to_one');q['DI']=di;q['threshold']=par2['threshold'];q['inside']=di<=par2['threshold'];q['validation']=sc;rec.append(q)
 q=pd.concat(rec);q.to_csv(O/'OUTER_SUPPORT_PREDICTIONS.csv',index=False);rr=[]
 for sc in ['LOLO','LOYO']:
  z=q[q.validation==sc]
  for label,mask in [('Alle',np.ones(len(z),bool)),('Innerhalb',z.inside),('Außerhalb',~z.inside)]:
   h=z.loc[mask]
   if len(h):rr.append(dict(validation=sc,subset=label,**metrics(h.MAGST,h.prediction)))
 pd.DataFrame(rr).to_csv(O/'OUTER_SUPPORT_METRICS.csv',index=False)
print(pd.DataFrame(stats).to_string(index=False))
