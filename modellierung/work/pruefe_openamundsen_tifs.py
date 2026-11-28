"""Lokale Tages-TIFFs unabhängig aggregieren und gegen den eingefrorenen Stand prüfen.

Beispiel: python pruefe_openamundsen_tifs.py --projekt /media/lydia/"Raff´s"/perm_model
Kein Schreiben in Rohdaten oder freigegebene Eingangs-/Ergebnisraster.
"""
from __future__ import annotations
import argparse,calendar,json,re,sys,hashlib,traceback
from pathlib import Path
from datetime import date,timedelta
import numpy as np
import pandas as pd
import rasterio

KEY=['site','point','hydro_start']
SITES={'DOS':'doesen','HLT':'langtalkar'}
WINDOWS={'DJF':{12,1,2},'NDJF':{11,12,1,2},'DJFM':{12,1,2,3},'NDJFM':{11,12,1,2,3}}
PATTERNS={'temp':re.compile(r'^(?:temp|temperature|air_temperature|tas)_daily_mean_(\d{4}-\d{2}-\d{2})T',re.I),
          'snow':re.compile(r'^(?:snowdepth|snow_depth)_daily_mean_(\d{4}-\d{2}-\d{2})T',re.I)}

def days_in_hy(y):
 d=date(y,10,1);end=date(y+1,10,1)
 while d<end:yield d;d+=timedelta(days=1)

def index_files(folder,kind,first,last):
 if not folder.is_dir():raise ValueError(f'Rohdatenordner fehlt: {folder}')
 found={}
 for p in sorted(folder.rglob('*')):
  if p.suffix.lower() not in {'.tif','.tiff'}:continue
  m=PATTERNS[kind].match(p.name)
  if not m:continue
  d=date.fromisoformat(m[1])
  if not first<=d<last:continue
  dates=re.findall(r'(\d{4}-\d{2}-\d{2})T',p.name)
  if len(dates)>1 and dates[0]!=dates[1]:raise ValueError(f'Keine Tagesdatei: {p}')
  if d in found:raise ValueError(f'Doppelter {kind}-Tag {d}: {found[d]} und {p}')
  found[d]=p
 return found

def read_day(path,profile,kind,unit):
 with rasterio.open(path) as ds:
  if ds.count!=1:raise ValueError(f'Nicht genau ein Band: {path}')
  if (ds.crs,ds.shape,ds.transform)!=(profile['crs'],(profile['height'],profile['width']),profile['transform']):
   raise ValueError(f'Gitter/CRS stimmt nicht mit dem 10-m-Referenzraster überein: {path}. Keine automatische Verschiebung oder Resampling.')
  a=ds.read(1,masked=True).astype('float64').filled(np.nan)
  # Honor declared GDAL scale and offset; log is explicit in the file audit.
  scale=float(ds.scales[0]);offset=float(ds.offsets[0]);a=a*scale+offset
  tags={**ds.tags(),**ds.tags(1)};metaunit=str(ds.units[0] or tags.get('units') or tags.get('unit') or '').strip().lower()
 if not np.isfinite(a).all():raise ValueError(f'NoData oder nicht endliche Werte im Modellgitter: {path}')
 if kind=='snow':
  if metaunit and metaunit not in {'m','meter','metre','meters','metres'}:raise ValueError(f'Schneeeinheit ist nicht Meter ({metaunit}): {path}')
  if a.min() < -1e-8 or a.max()>100:raise ValueError(f'Unplausible Schneehöhe in m: {path}')
 else:
  k_units={'k','kelvin','degree_kelvin','degrees_kelvin'};c_units={'c','°c','degc','celsius','degree_celsius','degrees_celsius'}
  if metaunit and metaunit not in k_units|c_units:raise ValueError(f'Unbekannte Temperatureinheit {metaunit}: {path}')
  if metaunit in k_units and unit!='K' or metaunit in c_units and unit!='C':raise ValueError(f'Temperatureinheit in TIFF ({metaunit}) widerspricht --temperature-unit {unit}: {path}')
  if unit=='K':a=a-273.15
  if a.min() < -100 or a.max()>65:raise ValueError(f'Temperatur außerhalb -100 bis 65 °C. Einheit prüfen: {path}')
 return a,metaunit,scale,offset

def save_raster(path,a,profile):
 path.parent.mkdir(parents=True,exist_ok=True);pr=profile.copy();pr.update(driver='GTiff',count=1,dtype='float32',nodata=-9999,compress='deflate')
 with rasterio.open(path,'w',**pr) as ds:ds.write(a.astype('float32'),1)

def compare(a,b,tol):
 a=np.asarray(a,float);b=np.asarray(b,float);mask=np.isfinite(a)&np.isfinite(b);same=np.array_equal(np.isfinite(a),np.isfinite(b));diff=np.abs(a[mask]-b[mask]);return dict(n=int(mask.sum()),max_abs_difference=float(diff.max()) if diff.size else None,missing_masks_equal=bool(same),different_values=int((diff>tol).sum()),tolerance=tol,match=bool(same and diff.size and (diff<=tol).all()))

def audit(args):
 root=Path(args.projekt).expanduser().resolve();out=Path(args.output).expanduser().resolve() if args.output else root/'ergebnisse/pruefung_openamundsen'
 raw=Path(args.raw_root).expanduser().resolve() if args.raw_root else root/'openamundsen'
 if root==out or raw==out or raw in out.parents:raise ValueError('Ausgabe darf nicht im Rohdatenordner oder im Projektstamm liegen.')
 out.mkdir(parents=True,exist_ok=True)
 for name in ['ZUSAMMENFASSUNG.json','ABGESCHLOSSEN.txt']:
  (out/name).unlink(missing_ok=True)
 frozen=root/'modellierung/referenz/MODELLTABELLE_FINAL.csv';ref=pd.read_csv(frozen);pts=pd.read_csv(root/'eingangsdaten_modell/magst_logger/LOGGER_CELL_ASSIGNMENT.csv')
 if ref.duplicated(KEY).any() or pts.duplicated(['site','point']).any():raise ValueError('Doppelte Referenzschlüssel.')
 rows=[];daily_rows=[];raster_checks=[];file_audit=[]
 first=date(args.hydro_start,10,1);last=date(args.hydro_end+1,10,1)
 for code in args.sites:
  site=SITES[code];folder=raw/code/'ausgaben/vollstaendig/ergebnisse'
  files={k:index_files(folder,k,first,last) for k in PATTERNS}
  expected=set(d for y in range(args.hydro_start,args.hydro_end+1) for d in days_in_hy(y))
  for kind,ff in files.items():
   missing=sorted(expected-set(ff))
   if missing:raise ValueError(f'{code}/{kind}: {len(missing)} fehlende Tages-TIFFs, zuerst {missing[:5]}. Kein Interpolieren oder verkürzter Nenner.')
  with rasterio.open(root/f'eingangsdaten_modell/{code}/topographie/terr__elevation.tif') as ds:profile=ds.profile.copy()
  pp=pts[pts.site==site].sort_values('point');rr=pp.row_0.to_numpy(int);cc=pp.col_0.to_numpy(int)
  if pp.empty:raise ValueError(f'Keine Logger für {code}')
  # Check original point coordinates against the stored cell indices.
  xx,yy=rasterio.transform.rowcol(profile['transform'],pp.x_original.to_numpy(),pp.y_original.to_numpy())
  if not np.array_equal(xx,rr) or not np.array_equal(yy,cc):raise ValueError('Loggerkoordinaten und Rasterindizes widersprechen einander.')
  for y in range(args.hydro_start,args.hydro_end+1):
   dates=list(days_in_hy(y));shape=(profile['height'],profile['width']);sum_temp=np.zeros(shape,float);counts=np.zeros(shape,np.uint16);sum_djf=np.zeros(shape,float)
   wcounts={w:np.zeros(shape,np.uint16) for w in WINDOWS};wn={w:0 for w in WINDOWS};thcounts={t:np.zeros(shape,np.uint16) for t in [.8,1.,1.2]}
   for d in dates:
    arrays={}
    for kind in PATTERNS:
     p=files[kind][d];arrays[kind],mu,scale,offset=read_day(p,profile,kind,args.temperature_unit)
     file_audit.append(dict(area=code,date=d.isoformat(),variable=kind,path=str(p.relative_to(raw)),size=p.stat().st_size,mtime_ns=p.stat().st_mtime_ns,metadata_unit=mu,scale=scale,offset=offset))
    t,s=arrays['temp'],arrays['snow'];sum_temp+=t;counts+=1
    for w,months in WINDOWS.items():
     if d.month in months:wcounts[w]+=(s>=1.);wn[w]+=1
    if d.month in WINDOWS['DJF']:
     sum_djf+=s
     for threshold in thcounts:thcounts[threshold]+=(s>=threshold)
    for idx,p in enumerate(pp.itertuples()):daily_rows.append(dict(site=site,point=p.point,hydro_start=y,date=d.isoformat(),snow_depth=float(s[rr[idx],cc[idx]]),temp_C=float(t[rr[idx],cc[idx]])))
   maat=sum_temp/len(dates);frac=wcounts['DJF']/wn['DJF'];dst=out/'neu_berechnete_raster'/code/f'HY{y}_{y+1}'
   for variable,a in [('clim__maat',maat),('snow_frac_djf',frac)]:
    save_raster(dst/(variable+'.tif'),a,profile)
    prior=root/f'eingangsdaten_modell/{code}/dynamisch/amundsen/HY{y}_{y+1}/{variable}.tif'
    if not prior.is_file():raise ValueError(f'Archiviertes Vergleichsraster fehlt: {prior}')
    with rasterio.open(prior) as ds:
     if (ds.shape,ds.crs,ds.transform)!=(shape,profile['crs'],profile['transform']):raise ValueError(f'Archiviertes Vergleichsgitter abweichend: {prior}')
     b=ds.read(1,masked=True).astype(float).filled(np.nan)
    raster_checks.append(dict(area=code,hydro_start=y,variable=variable,**compare(a,b,args.temp_tolerance if variable=='clim__maat' else args.fraction_tolerance)))
   for idx,p in enumerate(pp.itertuples()):
    r,c=rr[idx],cc[idx];row=dict(site=site,point=p.point,hydro_start=y,clim__maat=float(maat[r,c]),snow_frac_djf=float(frac[r,c]),snow_mean_djf=float(sum_djf[r,c]/wn['DJF']),DJF_days=wn['DJF'])
    for w in WINDOWS:row['sens_snow_frac_'+w.lower()]=float(wcounts[w][r,c]/wn[w])
    for threshold,a in thcounts.items():row[f'days_{threshold:.1f}']=int(a[r,c]);row[f'pct_{threshold:.1f}']=float(100*a[r,c]/wn['DJF'])
    rows.append(row)
   print(f'{code} HY {y}/{y+1}: {len(dates)} Tagespaare, {wn["DJF"]} DJF-Tage',flush=True)
 derived=pd.DataFrame(rows);daily=pd.DataFrame(daily_rows);derived.to_csv(out/'DYNAMISCHE_PRAEDIKTOREN_NEU.csv',index=False);daily.to_csv(out/'AMUNDSEN_POINT_DAILY_NEU.csv',index=False)
 wanted=ref[ref.site.isin([SITES[c] for c in args.sites])&ref.hydro_start.between(args.hydro_start,args.hydro_end)].copy()
 if wanted.empty:raise ValueError('Keine finalen Modellzeilen im gewählten Prüfbereich.')
 joint=wanted.merge(derived,on=KEY,suffixes=('_ref','_neu'),validate='one_to_one',how='left',indicator=True)
 if not joint['_merge'].eq('both').all():raise ValueError('Nicht alle finalen Modellzeilen wurden rekonstruiert.')
 checks=[];details=[]
 for variable in ['clim__maat','snow_frac_djf','snow_mean_djf','DJF_days','days_0.8','days_1.0','days_1.2','pct_0.8','pct_1.0','pct_1.2']:
  if variable not in wanted:continue
  tolerance=args.temp_tolerance if variable=='clim__maat' else 0 if variable.startswith('days_') or variable=='DJF_days' else args.fraction_tolerance
  checks.append(dict(variable=variable,**compare(joint[variable+'_neu'],joint[variable+'_ref'],tolerance)))
  for _,r in joint.iterrows():details.append({k:r[k] for k in KEY}|dict(variable=variable,reference=r[variable+'_ref'],rebuilt=r[variable+'_neu'],difference=r[variable+'_neu']-r[variable+'_ref'],tolerance=tolerance,match=bool(abs(r[variable+'_neu']-r[variable+'_ref'])<=tolerance)))
 existing=root/'eingangsdaten_modell/amundsen/AMUNDSEN_POINT_DAILY.csv';daily_checks=[]
 if existing.is_file():
  q=pd.read_csv(existing);q=q[q.site.isin([SITES[c] for c in args.sites])&q.hydro_start.between(args.hydro_start,args.hydro_end)];dk=['site','point','hydro_start','date']
  if q.duplicated(dk).any():raise ValueError('Doppelte archivierte Tageswerte.')
  m=daily.merge(q,on=dk,suffixes=('_neu','_ref'),how='outer',validate='one_to_one',indicator=True)
  if not m['_merge'].eq('both').all():raise ValueError('Tagesreihen besitzen unterschiedliche Schlüssel oder Abdeckung.')
  for variable,tol in [('temp_C',args.temp_tolerance),('snow_depth',args.fraction_tolerance)]:daily_checks.append(dict(variable=variable,**compare(m[variable+'_neu'],m[variable+'_ref'],tol)))
 for name,data in [('RASTER_ABGLEICH.csv',raster_checks),('MODELLTABELLE_ABGLEICH.csv',checks),('MODELLTABELLE_DETAILS.csv',details),('TAGESREIHEN_ABGLEICH.csv',daily_checks),('DATEI_AUDIT.csv',file_audit)]:pd.DataFrame(data).to_csv(out/name,index=False)
 all_checks=checks+raster_checks+daily_checks;passed=all(c['match'] for c in all_checks)
 report=dict(status='BESTANDEN' if passed else 'ABWEICHUNGEN',temperature_input_unit=args.temperature_unit,temperature_output_unit='°C',snow_unit='m',threshold_m=1.,winter='DJF',hydro_start=args.hydro_start,hydro_end=args.hydro_end,sites=args.sites,model_rows=len(wanted),point_years_rebuilt=len(derived),daily_point_rows=len(daily),checks=len(all_checks),failed_checks=sum(not c['match'] for c in all_checks),reference_sha256=hashlib.sha256(frozen.read_bytes()).hexdigest(),raw_folder=str(raw),notes='Keine neue openAMUNDSEN-Simulation. Vollständige Tagesabdeckung und identisches 10-m-Gitter vorausgesetzt; keine Interpolation, kein Resampling. Mittelhöhe nur Diagnose, kein aktiver Prädiktor.')
 (out/'ZUSAMMENFASSUNG.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');(out/'ABGESCHLOSSEN.txt').write_text(report['status']+'\n',encoding='utf-8');return report

def main(argv=None):
 default_root=Path(__file__).resolve().parents[2]
 if not (default_root/'modellierung').is_dir():default_root=Path(__file__).resolve().parent/'perm_model'
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--projekt',default=str(default_root));ap.add_argument('--raw-root',help='Pfad zum Ordner openamundsen (nicht zum Unterordner HLT/DOS)');ap.add_argument('--output');ap.add_argument('--temperature-unit',choices=['K','C'],default='K',help='Einheit der täglichen Temperatur-TIFFs, openAMUNDSEN normalerweise Kelvin. Keine stillschweigende Schätzung.');ap.add_argument('--hydro-start',type=int,default=2015);ap.add_argument('--hydro-end',type=int,default=2024);ap.add_argument('--sites',nargs='+',choices=list(SITES),default=list(SITES));ap.add_argument('--temp-tolerance',type=float,default=1e-5);ap.add_argument('--fraction-tolerance',type=float,default=1e-6);a=ap.parse_args(argv)
 if a.hydro_start>a.hydro_end or min(a.temp_tolerance,a.fraction_tolerance)<0:ap.error('Ungültiger Zeitraum oder negative Toleranz.')
 try:report=audit(a)
 except Exception as e:
  out=Path(a.output).expanduser().resolve() if a.output else Path(a.projekt).expanduser().resolve()/'ergebnisse/pruefung_openamundsen';raw=Path(a.raw_root).expanduser().resolve() if a.raw_root else Path(a.projekt).expanduser().resolve()/'openamundsen'
  if out!=raw and raw not in out.parents and out!=Path(a.projekt).resolve():
   out.mkdir(parents=True,exist_ok=True);(out/'ZUSAMMENFASSUNG.json').write_text(json.dumps(dict(status='NICHT_ABGESCHLOSSEN',error=str(e)),indent=2,ensure_ascii=False),encoding='utf-8')
  print('PRÜFUNG NICHT ABGESCHLOSSEN:',e,file=sys.stderr);return 2
 print(json.dumps(report,indent=2,ensure_ascii=False));return 0 if report['status']=='BESTANDEN' else 1
if __name__=='__main__':raise SystemExit(main())
