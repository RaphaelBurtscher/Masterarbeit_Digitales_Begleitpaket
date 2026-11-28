"""Datenbasierte ergänzende Abbildungen und vollständige Jahreskarten.
Die freigegebenen Word-/PPTX-Layouts und handbearbeiteten Schemata bleiben separat erhalten.
"""
from pathlib import Path
import json
import numpy as np,pandas as pd,rasterio
from rasterio.warp import reproject,Resampling
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import grafikstil
from matplotlib.colors import TwoSlopeNorm,LinearSegmentedColormap
from matplotlib.dates import YearLocator,DateFormatter,MonthLocator
from matplotlib.ticker import FuncFormatter
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];RUN=ROOT/'modellierung/run';OUT=ROOT/'ergebnisse/abbildungen_reproduziert';OUT.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
D=pd.read_csv(RUN/'full/MODEL_TABLE.csv');P=pd.read_csv(RUN/'full/PREDICTIONS.csv');S=json.loads((RUN/'full/SELECTED_MODELS.json').read_text());stage=list(S)[-1];features=S[stage];labels=['Höhenlage','Rauigkeit','SON-Anteil','MAAT','DJF-Anteil'];pts=pd.read_csv(ROOT/'eingangsdaten_modell/magst_logger/LOGGER_CELL_ASSIGNMENT.csv')
cmap=LinearSegmentedColormap.from_list('MAGST',['#203e83','#247eac','#4cb4bd','#b4d4b9','#f0e5a9','#fffbea']);norm=TwoSlopeNorm(vmin=-6,vcenter=0,vmax=5)
manifest=[]
def save(fig,name):
 fig.savefig(OUT/(name+'.png'),dpi=300,facecolor='white',bbox_inches='tight');fig.savefig(OUT/(name+'.pdf'),facecolor='white',bbox_inches='tight');plt.close(fig);manifest.append(name)
def read(p):
 with rasterio.open(p) as ds:return ds.read(1,masked=True).astype(float).filled(np.nan),ds.profile.copy(),ds.bounds
# Coefficients and a single correlation triangle.
c=pd.read_csv(RUN/'full/diagnostics'/f'COEFFICIENTS_{stage}.csv').set_index('feature').loc[features];sd=D[features].std(ddof=1);v=c.coefficient*sd
fig,axs=plt.subplots(1,2,figsize=(13,6));fig.subplots_adjust(left=.12,right=.94,bottom=.23,wspace=.4)
ax=axs[0];ax.errorbar(v,range(5),xerr=np.array([v-c.CI95_low*sd,c.CI95_high*sd-v]),fmt='o',capsize=3,color='#416d80');ax.set_yticks(range(5),labels);ax.invert_yaxis();ax.axvline(0,color='#aaa',lw=1);ax.set_xlabel('Temperaturbeitrag je Standardabweichung (°C)')
a=D[features].corr().to_numpy();ax=axs[1];im=ax.imshow(np.ma.masked_where(np.triu(np.ones((5,5),bool),1),a),vmin=-1,vmax=1,cmap='RdBu_r');ax.set_xticks(range(5),labels,rotation=45,ha='right');ax.set_yticks(range(5),labels)
for i in range(5):
 for j in range(i+1):ax.text(j,i,f'{a[i,j]:.2f}'.replace('.',','),ha='center',va='center',color='white' if abs(a[i,j])>.6 else 'black')
fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.06,pad=.32);save(fig,'Koeffizienten_Korrelationsdreieck')
sel=pd.read_csv(RUN/'full/NESTED_SELECTIONS.csv');sel=sel[sel.stage==stage];fig,ax=plt.subplots(figsize=(12.8,6));fig.subplots_adjust(bottom=.2)
for k,(sc,color) in enumerate([('LOLO','#416d80'),('LOYO','#b3813a')]):
 q=sel[sel.validation==sc];values=[100*q.features.str.split('|',regex=False).apply(lambda x:f in x).mean() for f in features];bars=ax.bar(np.arange(5)+(k-.5)*.18,values,width=.15,color=color,label=f'{sc} (n={len(q)})')
 for b,v in zip(bars,values):ax.text(b.get_x()+b.get_width()/2,v+1,f'{v:.1f}'.replace('.',','),ha='center',fontsize=8)
ax.set_xticks(range(5),labels);ax.set_ylim(0,115);ax.set_ylabel('Anteil äußerer Trainingsbestände (%)');ax.legend(frameon=False,ncol=2);save(fig,'Auswahlhaeufigkeit_final')
for sc in ['LOLO','LOYO']:
 fig,axs=plt.subplots(1,2,squeeze=False,figsize=(12.8,5));fig.subplots_adjust(hspace=.3,wspace=.3)
 for row,analysis in enumerate(['Gesamtes Auswahlverfahren']):
  q=P[(P.stage==stage)&(P.validation==sc)&(P.analysis==analysis)]
  for site,color in [('doesen','#b3813a'),('langtalkar','#416d80')]:
   g=q[q.site==site];axs[row,0].scatter(g.MAGST,g.prediction,s=12,c=color,label='DÖS' if site=='doesen' else 'HLT');axs[row,1].scatter(g.MAGST,g.prediction-g.MAGST,s=12,c=color)
  axs[row,0].plot([-5,6],[-5,6],color='#aaa',lw=.8);axs[row,0].set(xlim=(-5,6),ylim=(-5,6),xlabel='MAGST gemessen (°C)',ylabel='MAGST vorhergesagt (°C)');axs[row,1].axhline(0,color='#aaa',lw=.8);axs[row,1].set(xlim=(-5,6),ylim=(-4,4),xlabel='MAGST gemessen (°C)',ylabel='Vorhersage − Messung (°C)')
 axs[0,0].legend(frameon=False);save(fig,sc+'_Vorhersagen_Residuen')
# Same four examples: full decade and selected winter, without selecting different examples after validation.
daily=pd.read_csv(Path(__file__).resolve().parents[2]/'eingangsdaten_modell/amundsen/AMUNDSEN_POINT_DAILY.csv',parse_dates=['date']);gst=pd.read_csv(ROOT/'eingangsdaten_modell/magst_logger/MAGST_DAILY_RAW_LONG.csv',usecols=['site','point','date','temperature_C'],parse_dates=['date']);examples=['HLC-CO','HLC-MI-S','DOV-RT','DOV-FI'];fig,axs=plt.subplots(4,2,figsize=(18,12));fig.subplots_adjust(wspace=.28,hspace=.28,bottom=.1)
for row,point in enumerate(examples):
 g=daily[daily.point==point].sort_values('date');s=gst[gst.point==point].set_index('date').temperature_C;g=g.copy();g['GST']=g.date.map(s)
 for col in [0,1]:
  h=g if col==0 else g[g.date.between('2021-11-01','2022-04-30')];ax=axs[row,col];ax2=ax.twinx();ax.plot(h.date,h.GST,color='#53616b',lw=.7);ax2.plot(h.date,h.snow_depth,color='#2781a3',lw=.7)
  if col==1:ax.plot(h.date,h.temp_C,color='#d3a87d',lw=.5)
  for year in (range(2015,2025) if col==0 else [2021]):ax.axvspan(pd.Timestamp(year,12,1),pd.Timestamp(year+1,3,1),color='#e8e8e8',zorder=-1)
  ax2.axhline(1,color='#be8b2e',lw=.7,ls='--');ax.set_ylim(-25,25 if col==0 else 10);ax2.set_ylim(0,5 if col==0 else 2.5);ax.set_ylabel('GST (°C)' if col==0 else 'Temperatur (°C)');ax2.set_ylabel('Schneehöhe (m)',color='#2781a3');ax.text(.02,.9,point,transform=ax.transAxes,fontsize=9,bbox=dict(facecolor='white',edgecolor='none',alpha=.7));ax.set_xlim(h.date.min(),h.date.max())
  if row<3:ax.tick_params(labelbottom=False)
  else:ax.xaxis.set_major_locator(YearLocator() if col==0 else MonthLocator());ax.xaxis.set_major_formatter(DateFormatter('%Y' if col==0 else '%m/%Y'))
fig.text(.5,.025,'Dunkelgrau: GST gemessen. Blau: Schneehöhe simuliert. Rechts zusätzlich hellbraun: Lufttemperatur simuliert. Grau: DJF.',ha='center');save(fig,'Logger_Dekade_und_Winter_2021_22')
# All annual map panels and all input/area panels, from canonical GeoTIFFs.
for code,site in [('HLT','langtalkar'),('DOS','doesen')]:
 ortho=Image.open(ROOT/f'eingangsdaten_modell/kartographie/Orthofoto_{code}.jpg');pp=pts[pts.site==site].sort_values('point')
 for start in range(2015,2025,2):
  fig,axs=plt.subplots(1,2,figsize=(12.8,6.4))
  for ax,y in zip(axs,[start,start+1]):
   a,pr,b=read(ROOT/f'ergebnisse/karten/{code}/M3_MAGST_HY{y}_{y+1}.tif');extent=[b.left,b.right,b.bottom,b.top];ax.imshow(ortho,extent=extent);im=ax.imshow(a,extent=extent,cmap=cmap,norm=norm,alpha=.61);ax.text(.02,.97,f'HY {y}/{y+1}',va='top',transform=ax.transAxes,fontsize=9,bbox=dict(facecolor='white',edgecolor='none',alpha=.7));ax.ticklabel_format(useOffset=False,style='plain');ax.tick_params(labelsize=7);ax.set_xlabel('Rechtswert (m)');ax.set_ylabel('Hochwert (m)')
  fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),ax=axs,orientation='horizontal',fraction=.04,pad=.15,label='MAGST (°C)');save(fig,f'Jahreskarten_{code}_{start}_{start+2}')
# Paired panels with comparable scales. Source masks stay visible as missing cells.
def paired(name,sources,cm='viridis',vmin=None,vmax=None):
 fig,axs=plt.subplots(1,2,figsize=(12.8,6.4));arrays=[read(p) for p in sources]
 lo=min(np.nanmin(x[0]) for x in arrays) if vmin is None else vmin;hi=max(np.nanmax(x[0]) for x in arrays) if vmax is None else vmax
 for ax,(a,pr,b),code in zip(axs,arrays,['HLT','DOS']):
  im=ax.imshow(a,extent=[b.left,b.right,b.bottom,b.top],cmap=cm,vmin=lo,vmax=hi);ax.ticklabel_format(useOffset=False,style='plain');ax.tick_params(labelsize=7);ax.set_xlabel('Rechtswert (m)');ax.set_ylabel('Hochwert (m)');ax.text(.02,.97,code,va='top',transform=ax.transAxes,bbox=dict(facecolor='white',edgecolor='none'))
 fig.colorbar(im,ax=axs,orientation='horizontal',fraction=.04,pad=.15);save(fig,name)
for short in ['elevation','slope_deg','northness','roughness_3x3','tpi_100m','solar_share_djf','solar_share_mam','solar_share_jja','solar_share_son']:
 paired('Statisch_'+short,[ROOT/f'eingangsdaten_modell/{c}/topographie/terr__{short}.tif' for c in ['HLT','DOS']])
for y in range(2015,2025):
 for var in ['clim__maat','snow_frac_djf']:paired(var+f'_{y}',[ROOT/f'eingangsdaten_modell/{c}/dynamisch/amundsen/HY{y}_{y+1}/{var}.tif' for c in ['HLT','DOS']],vmin=0 if var=='snow_frac_djf' else -8,vmax=1 if var=='snow_frac_djf' else 4)
for var in ['AOA_Jahre','MinMax_Jahre','AOA_alle10Jahre','MinMax_alle10Jahre']:
 paired(var,[ROOT/f'ergebnisse/karten/{c}/{var}.tif' for c in ['HLT','DOS']],vmin=0,vmax=10 if var.endswith('Jahre') and not var.endswith('10Jahre') else 1)
# ESA count-band ratios and quality rules, never a new satellite classification.
for code in ['HLT','DOS']:
 base=ROOT/f'eingangsdaten_modell/{code}';_,pr,b=read(base/'topographie/terr__elevation.tif');months={}
 for year in range(2015,2026):
  folder=base/'dynamisch/esa'/str(year)
  with rasterio.open(folder/'N_snow_obs_month_r.tif') as snow,rasterio.open(folder/'N_valid_obs_month_r.tif') as valid:
   for band,month in enumerate(range(13-snow.count,13),1):
    a=snow.read(band,masked=True).astype(float).filled(np.nan);v=valid.read(band,masked=True).astype(float).filled(np.nan);ratio=np.full(a.shape,np.nan);np.divide(a,v,out=ratio,where=np.isfinite(a)&np.isfinite(v)&(a>=0)&(a<=v)&(v>=3));dst=np.full((375,375),np.nan,dtype='float32');reproject(ratio,dst,src_transform=snow.transform,src_crs=snow.crs,src_nodata=np.nan,dst_transform=pr['transform'],dst_crs=pr['crs'],dst_nodata=np.nan,resampling=Resampling.nearest);months[year,month]=dst
 arrays=[]
 for y in range(2015,2025):
  a=np.mean([months.get((yy,mm),np.full((375,375),np.nan)) for yy,mm in [(y,12),(y+1,1),(y+1,2)]],axis=0);arrays.append(a);p=ROOT/f'ergebnisse/esa_djf/{code}/HY{y}_{y+1}.tif';p.parent.mkdir(parents=True,exist_ok=True);pp=pr.copy();pp.update(driver='GTiff',count=1,dtype='float32',nodata=-9999,compress='deflate')
  with rasterio.open(p,'w',**pp) as ds:ds.write(np.where(np.isfinite(a),a,-9999).astype('float32'),1)
 count=np.isfinite(arrays).sum(axis=0);p=ROOT/f'ergebnisse/esa_djf/{code}/Verfuegbare_Winter.tif'
 with rasterio.open(p,'w',**pp) as ds:ds.write(count.astype('float32'),1)
for y in range(2015,2025):paired('ESA_DJF_'+str(y),[ROOT/f'ergebnisse/esa_djf/{c}/HY{y}_{y+1}.tif' for c in ['HLT','DOS']],vmin=0,vmax=1)
paired('ESA_Verfuegbarkeit',[ROOT/f'ergebnisse/esa_djf/{c}/Verfuegbare_Winter.tif' for c in ['HLT','DOS']],vmin=0,vmax=10)
(OUT/'ABBILDUNGSINDEX.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print('Erstellt:',len(manifest),'ergänzende datenbasierte Abbildungen und ESA-Raster.',flush=True)
