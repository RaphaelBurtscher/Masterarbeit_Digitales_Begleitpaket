"""Publikationsgrafiken aus endgültigen Ergebnissen; keine erneute Modellwahl.
Aufruf nach workflow.py oder separat. Einheitliche Karten ohne/mit AOA.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import rasterio
from PIL import Image,ImageChops
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import grafikstil
from matplotlib.colors import LinearSegmentedColormap,TwoSlopeNorm
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import Patch
ROOT=Path(__file__).resolve().parents[2]; RUN=ROOT/'modellierung/run'; OUT=ROOT/'ergebnisse/publikation';OUT.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'hatch.linewidth':.35,'svg.fonttype':'none'})
C=['#1e708c','#c46a2d'];FMT=lambda v:f'{v:.3f}'.replace('.',',')
def save(fig,name):
 fig.savefig(OUT/(name+'.png'),dpi=300,facecolor='white');fig.savefig(OUT/(name+'.pdf'),facecolor='white');plt.close(fig)
 if name in ['Hauptkarten','Hauptkarten_AOA','Detailkarten']:
  im=Image.open(OUT/(name+'.png')).convert('RGB');bg=Image.new('RGB',im.size,'white');bb=ImageChops.difference(im,bg).point(lambda v:255 if v>15 else 0).getbbox();bb=(max(bb[0]-25,0),max(bb[1]-25,0),min(bb[2]+25,im.width),min(bb[3]+25,im.height));im.crop(bb).save(OUT/(name+'.jpg'),quality=96,subsampling=0)
M=pd.read_csv(RUN/'full/MODEL_METRICS.csv');E=pd.read_csv(RUN/'esa_common/MODEL_METRICS.csv')
analyses=['Gesamtes Auswahlverfahren'];stages=list(M.stage.unique());labels=['Statisch','+ MAAT','+ Modellschnee']
for sample,table,labs in [('full',M,labels),('esa_common',E,labels+['+ ESA-Angebot'])]:
 fig,axs=plt.subplots(2,2,figsize=(12.8,7.2));fig.subplots_adjust(left=.16,right=.94,bottom=.12,top=.94,wspace=.64,hspace=.52)
 for row,metric in enumerate(['RMSE','MAE']):
  for col,scheme in enumerate(['LOLO','LOYO']):
   ax=axs[row,col];y=np.arange(len(labs));sts=list(table.stage.unique())
   for j,analysis in enumerate(analyses):
    vals=table[(table.validation==scheme)&(table.analysis==analysis)].set_index('stage').loc[sts,metric].to_numpy();yy=y
    ax.barh(yy,vals,height=.17,color=C[j],label='Verschachtelt');
    for pos,v in zip(yy,vals):ax.text(v+.025,pos,FMT(v),va='center',fontsize=9)
   ax.set_yticks(y,labs);ax.invert_yaxis();ax.set_xlim(0,1.85 if sample=='esa_common' else 1.6);ax.set_xlabel(metric+' (°C)');ax.set_title(scheme,loc='left',fontsize=12);ax.xaxis.set_major_formatter(FuncFormatter(lambda x,pos:f'{x:g}'.replace('.',',')));ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0);ax.grid(axis='x',alpha=.13);ax.set_axisbelow(True)
 
 save(fig,'Stufenvergleich_'+sample)
P=pd.read_csv(RUN/'full/PREDICTIONS.csv');P=P[P.stage==stages[-1]]
fig,axs=plt.subplots(1,2,figsize=(12.8,7.2));fig.subplots_adjust(left=.16,right=.94,bottom=.14,top=.95,wspace=.55)
chart_groups={}
for ax,scheme,metric,col in [(axs[0],'LOLO','Bias','point'),(axs[1],'LOYO','RMSE','hydro_start')]:
 keys=sorted(P[col].unique());yy=np.arange(len(keys));chart_groups[scheme]={}
 for j,analysis in enumerate(analyses):
  q=P[(P.validation==scheme)&(P.analysis==analysis)];v=q.groupby(col).apply(lambda z: float((z.prediction-z.MAGST).mean()) if metric=='Bias' else float(np.sqrt(np.mean((z.prediction-z.MAGST)**2))),include_groups=False).reindex(keys)
  chart_groups[scheme][analysis]=v.tolist();ax.barh(yy,v,height=.18,color=C[j]);
 ax.set_yticks(yy,[str(v) if col=='point' else f'{v}/{str(v+1)[2:]}' for v in keys]);ax.invert_yaxis();ax.set_xlabel(metric+' (°C)');ax.set_title(scheme,loc='left');ax.axvline(0,color='#555',lw=.6);ax.grid(axis='x',alpha=.13);ax.set_axisbelow(True);ax.spines[['left','top','right']].set_visible(False);ax.tick_params(axis='y',length=0);ax.xaxis.set_major_formatter(FuncFormatter(lambda x,pos:f'{x:g}'.replace('.',',')))
 chart_groups[scheme]['categories']=[str(v) if col=='point' else f'{v}/{str(v+1)[2:]}' for v in keys]
save(fig,'Fehlergruppen')
# Consistent, restrained map palette based on the supplied earlier colour scale.
cmap=LinearSegmentedColormap.from_list('MAGST_Boeckli', ['#203e83','#247eac','#4cb4bd','#b4d4b9','#f0e5a9','#fffbea']);norm=TwoSlopeNorm(vmin=-6,vcenter=0,vmax=5)
pts=pd.read_csv(ROOT/'eingangsdaten_modell/magst_logger/LOGGER_CELL_ASSIGNMENT.csv');D=pd.read_csv(RUN/'full/MODEL_TABLE.csv');means=D.groupby(['site','point']).MAGST.mean()
def read(p):
 with rasterio.open(p) as ds:return ds.read(1),ds.bounds
meta={}
for code,site in [('HLT','langtalkar'),('DOS','doesen')]:
 a,b=read(ROOT/f'ergebnisse/karten/{code}/M3_MAGST_Mittel_HY2015_2024.tif');z,_=read(ROOT/f'eingangsdaten_modell/{code}/topographie/terr__elevation.tif');ao,_=read(ROOT/f'ergebnisse/karten/{code}/AOA_Jahre.tif');ortho=Image.open(ROOT/f'eingangsdaten_modell/kartographie/Orthofoto_{code}.jpg');pp=pts[pts.site==site].sort_values('point').reset_index(drop=True)
 meta[code]=dict(a=a,b=b,z=z,ao=ao,ortho=ortho,pp=pp,site=site)
# Same geographic width and height for both detail panels.
width=2200.;height=1600.
for mode in ['Hauptkarten','Hauptkarten_AOA','Detailkarten']:
 fig=plt.figure(figsize=(11.69,8.27));axs=[fig.add_axes([.055,.30,.425,.60]),fig.add_axes([.53,.30,.425,.60])]
 for k,(ax,code) in enumerate(zip(axs,['HLT','DOS'])):
  m=meta[code];b=m['b'];ext=[b.left,b.right,b.bottom,b.top];x=np.linspace(b.left+5,b.right-5,375);y=np.linspace(b.top-5,b.bottom+5,375)
  ax.imshow(m['ortho'],extent=ext);ax.imshow(m['a'],extent=ext,cmap=cmap,norm=norm,alpha=.61,interpolation='nearest')
  if mode=='Detailkarten':
   p=m['pp'];cx=(p.x_original.min()+p.x_original.max())/2;cy=(p.y_original.min()+p.y_original.max())/2;ax.set_xlim(cx-width/2,cx+width/2);ax.set_ylim(cy-height/2,cy+height/2)
  # Die gelieferten Orthofotos enthalten bereits die Höhenlinien der Kartenvorlage.
  ax.contour(x,y,m['a'],levels=[0],colors='black',linewidths=.35,alpha=.65)
  if mode=='Hauptkarten_AOA':ax.contourf(x,y,np.where(m['ao']<10,1,np.nan),levels=[.5,1.5],colors='none',hatches=['////'])
  for i,r in m['pp'].iterrows():
   value=means.loc[(m['site'],r.point)];ax.scatter(r.x_original,r.y_original,s=22,c=[cmap(norm(value))],edgecolors='#222',linewidth=.55,zorder=8)
   ax.annotate(str(i+1),(r.x_original,r.y_original),xytext=(4,4 if i%2==0 else -9),textcoords='offset points',fontsize=6.4,color='#111',zorder=9,bbox=dict(facecolor='white',edgecolor='none',alpha=.75,pad=.3))
  ax.set_aspect('equal');ax.tick_params(labelsize=6,length=2);ax.ticklabel_format(useOffset=False,style='plain');ax.set_xlabel('Rechtswert (m)',fontsize=7);ax.set_ylabel('Hochwert (m)',fontsize=7)
  ax.text(.01,1.025,'(a) HLT' if k==0 else '(b) DÖS',transform=ax.transAxes,fontsize=10)
  ax.text(.955,.96,'N',ha='center',va='center',transform=ax.transAxes,fontsize=8);ax.annotate('',xy=(.955,.94),xytext=(.955,.86),xycoords='axes fraction',arrowprops=dict(facecolor='black',edgecolor='black',width=1.4,headwidth=6,headlength=7))
  xl=ax.get_xlim();yl=ax.get_ylim();length=500 if mode=='Detailkarten' else 1000;sx=xl[0]+.07*(xl[1]-xl[0]);sy=yl[0]+.06*(yl[1]-yl[0]);ax.plot([sx,sx+length],[sy,sy],color='black',lw=2);ax.text(sx+length/2,sy+.015*(yl[1]-yl[0]),f'{length} m',ha='center',fontsize=6,bbox=dict(facecolor='white',edgecolor='none',alpha=.65,pad=.3))
  lines=[]
  for i,r in m['pp'].iterrows():lines.append(f'{i+1:02d}  {r.point}  {means.loc[(m["site"],r.point)]:+.2f} °C'.replace('.',','))
  for j,line in enumerate(lines):
   col=j//6;row=j%6;fig.text((.055 if k==0 else .53)+col*.215,.255-row*.022,line,fontsize=6.8)
 cax=fig.add_axes([.28,.065,.44,.016]);cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax,orientation='horizontal',ticks=[-6,-3,0,2.5,5]);cb.ax.set_xticklabels(['≤ −6','−3','0','2,5','≥ 5']);cb.ax.tick_params(labelsize=8);cb.set_label('MAGST (°C): Fläche modelliert, Kreise gemessen',fontsize=8)
 if mode=='Hauptkarten_AOA':fig.text(.5,.108,'Schraffur: mindestens ein Jahr außerhalb der multivariaten AOA. Temperaturwerte bleiben vollständig berechnet.',ha='center',fontsize=7)
 save(fig,mode)
# Record exactly the values displayed by native slide charts.
manifest={'full':M.to_dict(orient='records'),'esa_common':E.to_dict(orient='records'),'groups':chart_groups,'map_alpha':.61,'map_years':'2015/16–2024/25','aoa_hatching':'AOA_Jahre < 10'}
(OUT/'GRAFIKWERTE.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
print(OUT)
