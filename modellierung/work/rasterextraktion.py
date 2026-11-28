from pathlib import Path
from rasterio.transform import rowcol
import numpy as np,pandas as pd,rasterio
ROOT=Path(__file__).resolve().parents[2]
P=pd.read_csv(ROOT/'eingangsdaten_modell/magst_logger/LOGGER_CELL_ASSIGNMENT.csv');rows=[]
for site,code in [('doesen','DOS'),('langtalkar','HLT')]:
 with rasterio.open(ROOT/f'eingangsdaten_modell/{code}/topographie/terr__elevation.tif') as ds:
  pts=P[P.site==site];rr,cc=rowcol(ds.transform,pts.x_original.to_numpy(),pts.y_original.to_numpy());assert np.array_equal(rr,pts.row_0) and np.array_equal(cc,pts.col_0)
  a=ds.read(1)
  for p in pts.itertuples():rows.append(dict(site=site,point=p.point,row=int(p.row_0),col=int(p.col_0),x_original=p.x_original,y_original=p.y_original,cell_x=p.raster_cell_x,cell_y=p.raster_cell_y,elevation_m=float(a[int(p.row_0),int(p.col_0)])))
q=pd.DataFrame(rows);q.to_csv(ROOT/'modellierung/run/RASTEREXTRAKTION.csv',index=False);print(q.to_string(index=False))
