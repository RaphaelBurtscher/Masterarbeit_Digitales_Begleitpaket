"""Reproduzierbare Abbildungen der beiden verschachtelten Sensitivitätsprüfungen."""
from pathlib import Path
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import grafikstil
ROOT=Path(__file__).resolve().parents[2];R=ROOT/'modellierung/run';O=ROOT/'ergebnisse/publikation';O.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
S=pd.read_csv(R/'SCHNEE_SENSITIVITAET_ZUSAMMENFASSUNG.csv');M=pd.read_csv(R/'SCHNEE_SENSITIVITAET_MODELLGUETE.csv')
for kind,variants,labels,name in [('threshold',[('DJF',.8),('DJF',1.),('DJF',1.2)],['0,8 m','1,0 m','1,2 m'],'Schwelle'),('window',[(w,1.) for w in ['DJF','NDJF','DJFM','NDJFM']],['DJF','NDJF','DJFM','NDJFM'],'Zeitfenster')]:
 fig,axs=plt.subplots(2,2,figsize=(12.8,7.2));fig.subplots_adjust(left=.11,right=.92,top=.95,bottom=.10,wspace=.55,hspace=.55)
 for k,(ax,metric) in enumerate(zip(axs.flat,['mean_snow_days','mean_fraction','LOLO','LOYO'])):
  vals=[]
  for w,t in variants:
   q=S[(S.site=='Gesamt')&(S.window==w)&(S.threshold_m==t)] if k<2 else M[(M.window==w)&(M.threshold_m==t)&(M.validation==metric)]
   vals.append(float(q.iloc[0][metric if k<2 else 'RMSE'])*(100 if k==1 else 1))
  y=np.arange(len(labels));ax.barh(y,vals,height=.24,color=['#bf7336' if v==('DJF',1.) else '#247991' for v in variants]);ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,max(vals)*1.22);ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0);ax.grid(axis='x',alpha=.13);ax.set_axisbelow(True)
  ax.set_xlabel(['Mittlere Tage ≥1 m' if kind=='window' else 'Mittlere Tage ≥ Schwelle','Mittlerer Anteil (%)','RMSE LOLO (°C)','RMSE LOYO (°C)'][k])
  for i,v in enumerate(vals):ax.text(v+max(vals)*.025,i,(f'{v:.3f}' if k>1 else f'{v:.1f}').replace('.',','),va='center',fontsize=10)
  ax.text(-.12,1.04,'('+chr(97+k)+')',transform=ax.transAxes,fontsize=12)
 for ext in ['png','pdf']:fig.savefig(O/f'Sensitivitaet_{name}.{ext}',dpi=300,facecolor='white')
 plt.close(fig)
# Selection frequencies, restricted to actually active candidates selected at least once.
q=pd.read_csv(R/'full/NESTED_SELECTIONS.csv');q=q[q.stage=='Topographie + Klima + Schneedecke'];features=sorted(set('|'.join(q.features).split('|')));fig,axs=plt.subplots(1,2,figsize=(12.8,6.5));fig.subplots_adjust(left=.24,right=.92,bottom=.13,wspace=.7)
for ax,scheme in zip(axs,['LOLO','LOYO']):
 sub=q[q.validation==scheme];values=[sum(f in row.split('|') for row in sub.features) for f in features];ax.barh(range(len(features)),values,height=.3,color='#247991');ax.set_yticks(range(len(features)),features);ax.invert_yaxis();ax.set_xlabel(scheme+': Zahl äußerer Trainingsbestände');ax.set_xlim(0,len(sub)+2)
 for i,v in enumerate(values):ax.text(v+.15,i,str(v),va='center')
fig.savefig(O/'Auswahlhaeufigkeit_aktuell.png',dpi=300,facecolor='white');plt.close(fig)
