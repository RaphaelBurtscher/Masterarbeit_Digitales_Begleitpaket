"""Aufbau der Modelltabelle aus den gelieferten Eingangsprodukten."""
from pathlib import Path
import numpy as np,pandas as pd,rasterio
from rasterio.warp import reproject,Resampling
ROOT=Path(__file__).resolve().parents[2]
STATIC={'elevation_m':'elevation','slope_deg':'slope_deg','northness':'northness','eastness':'eastness','mean_curvature_30m_1perm':'curvature_mean_30m','plan_curvature_30m_1perm':'curvature_plan_30m','profile_curvature_30m_1perm':'curvature_profile_30m','roughness_3x3_m':'roughness_3x3','TRI_Riley_3x3_m':'tri_riley_3x3','TPI_030m':'tpi_030m','TPI_100m':'tpi_100m','TPI_300m':'tpi_300m'}
SITES={'doesen':'DOS','langtalkar':'HLT'};KEY=['site','point','hydro_start']
def read(p):
 with rasterio.open(p) as s:return s.read(1,masked=True).astype(float).filled(np.nan),s.profile

def main():
 inp=ROOT/'eingangsdaten_modell';run=ROOT/'modellierung/run';run.mkdir(exist_ok=True,parents=True)
 raw=pd.read_csv(inp/'magst_logger/MAGST_DAILY_RAW_LONG.csv',parse_dates=['date']);pts=pd.read_csv(inp/'magst_logger/LOGGER_CELL_ASSIGNMENT.csv')
 assert not raw.duplicated(['site','point','date']).any() and not pts.duplicated(['site','point']).any()
 raw=raw[(raw.date>='2015-10-01')&(raw.date<='2025-09-30')].copy();raw['hydro_start']=raw.date.dt.year-(raw.date.dt.month<10).astype(int)
 q=raw.groupby(KEY).temperature_C.agg(MAGST='mean',MAGST_n_valid_days='count').reset_index();q['MAGST_expected_days']=[(pd.Timestamp(y+1,10,1)-pd.Timestamp(y,10,1)).days for y in q.hydro_start];q['MAGST_coverage']=q.MAGST_n_valid_days/q.MAGST_expected_days
 q=q.merge(pts,on=['site','point'],how='left',validate='many_to_one');q['model_use']=(q.MAGST_n_valid_days>=330)&q.row_0.notna();q['reason']=np.where(q.row_0.isna(),'excluded_logger',np.where(q.MAGST_n_valid_days<330,'below330days',''))
 q.to_csv(run/'MAGST_LOGGER_YEAR_ALL_QC.csv',index=False);q[~q.model_use].to_csv(run/'MAGST_EXCLUSIONS.csv',index=False);d=q[q.model_use].copy().reset_index(drop=True);d[['row_0','col_0']]=d[['row_0','col_0']].astype(int)
 daily=pd.read_csv(inp/'amundsen/AMUNDSEN_POINT_DAILY.csv',parse_dates=['date']);daily['hydro_start']=daily.date.dt.year-(daily.date.dt.month<10).astype(int);assert not daily.duplicated(['site','point','date']).any()
 for key,g in daily.groupby(KEY):
  assert set(g.date)==set(pd.date_range(f'{key[2]}-10-01',f'{key[2]+1}-09-30')),key
  assert np.isfinite(g[['temp_C','snow_depth']]).all().all(),key
 vals=daily.groupby(KEY).temp_C.mean().rename('clim__maat').reset_index();winter=daily[daily.date.dt.month.isin([12,1,2])];wr=[]
 for key,g in winter.groupby(KEY):
  r=dict(zip(KEY,key));r['snow_mean_djf']=g.snow_depth.mean();r['DJF_days']=len(g)
  for t in [.2,.4,.6,.8,1.,1.2]:r[f'days_{t:.1f}']=int((g.snow_depth>=t).sum());r[f'pct_{t:.1f}']=100*r[f'days_{t:.1f}']/len(g)
  r['snow_frac_djf']=r['days_1.0']/len(g);wr.append(r)
 d=d.merge(vals,on=KEY,validate='one_to_one').merge(pd.DataFrame(wr),on=KEY,validate='one_to_one');audit=[]
 for site,area in SITES.items():
  base=inp/area;ix=d.index[d.site==site];rr=d.loc[ix,'row_0'].astype(int);cc=d.loc[ix,'col_0'].astype(int)
  with rasterio.open(base/'topographie/terr__elevation.tif') as ref:profile=ref.profile.copy()
  for name,short in STATIC.items():a,_=read(base/'topographie'/f'terr__{short}.tif');d.loc[ix,name]=a[rr,cc]
  for name,file in [('solar_annual','solar_rad_annual')]+[(f'solar_share_{s}',f'solar_share_{s}') for s in ['djf','mam','jja','son']]:a,_=read(base/'topographie'/f'terr__{file}.tif');d.loc[ix,name]=a[rr,cc]
  for s,mm in {'djf':[12,1,2],'mam':[3,4,5],'jja':[6,7,8],'son':[9,10,11]}.items():a=np.sum([read(base/'topographie'/f'terr__solar_rad_month_{m:02}.tif')[0] for m in mm],axis=0);d.loc[ix,'solar_abs_'+s]=a[rr,cc]
  months={}
  for y in range(2015,2026):
   folder=base/'dynamisch/esa'/str(y)
   with rasterio.open(folder/'N_snow_obs_month_r.tif') as snow,rasterio.open(folder/'N_valid_obs_month_r.tif') as valid:
    assert (snow.count,snow.shape,snow.crs,snow.transform)==(valid.count,valid.shape,valid.crs,valid.transform)
    for band,m in enumerate(range(13-snow.count,13),1):
     a=snow.read(band,masked=True).astype(float).filled(np.nan);b=valid.read(band,masked=True).astype(float).filled(np.nan);ok=np.isfinite(a)&np.isfinite(b)&(a>=0)&(b>=0)&(a<=b);ratio=np.full(a.shape,np.nan);np.divide(a,b,out=ratio,where=ok&(b>=3));dst=np.full((375,375),np.nan,dtype='float32')
     reproject(ratio,dst,src_transform=snow.transform,src_crs=snow.crs,src_nodata=np.nan,dst_transform=profile['transform'],dst_crs=profile['crs'],dst_nodata=np.nan,resampling=Resampling.nearest);months[y,m]=dst;audit.append(dict(site=site,year=y,month=m,band=band,source_bands=snow.count,usable_model_cells=int(np.isfinite(dst).sum())))
  for i in ix:
   r=d.loc[i];v=[months.get((y,m),np.full((375,375),np.nan))[int(r.row_0),int(r.col_0)] for y,m in [(int(r.hydro_start),12),(int(r.hydro_start)+1,1),(int(r.hydro_start)+1,2)]];d.loc[i,'esa_djf']=np.mean(v);d.loc[i,'esa_djf_valid_months']=np.isfinite(v).sum()
 d=d.sort_values(KEY).reset_index(drop=True);d.to_csv(run/'MODEL_TABLE.csv',index=False);d.to_csv(run/'MODEL_TABLE_ALL.csv',index=False);pd.DataFrame(audit).to_csv(run/'ESA_MONTH_AUDIT.csv',index=False)
 ref=pd.read_csv(ROOT/'modellierung/referenz/MODELLTABELLE_FINAL.csv');joint=d.merge(ref,on=KEY,suffixes=('_new','_ref'),validate='one_to_one');records=[];assert len(joint)==len(d)==len(ref)==196
 for c in ['MAGST','MAGST_n_valid_days']+list(STATIC)+['solar_annual']+[f'solar_{t}_{s}' for s in ['djf','mam','jja','son'] for t in ['abs','share']]+['clim__maat','snow_frac_djf','snow_mean_djf','esa_djf']:
  a=joint[c+'_new'].to_numpy(float);b=joint[c+'_ref'].to_numpy(float);mask=np.isfinite(a)&np.isfinite(b);delta=float(np.max(np.abs(a[mask]-b[mask]))) if mask.any() else 0.;same=bool(np.array_equal(np.isfinite(a),np.isfinite(b)));records.append(dict(variable=c,max_abs_difference=delta,missing_masks_equal=same,match=same and delta<1e-6))
 pd.DataFrame(records).to_csv(run/'REFERENZABGLEICH.csv',index=False);assert all(r['match'] for r in records),records
 print('Modelltabelle rekonstruiert und abgeglichen:',len(d),'Zeilen;',d.esa_djf.notna().sum(),'ESA-verfügbar.',flush=True)
if __name__=='__main__':main()
