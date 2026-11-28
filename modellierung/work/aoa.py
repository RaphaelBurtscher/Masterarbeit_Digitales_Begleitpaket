import numpy as np
from scipy.spatial.distance import cdist,pdist,squareform
def parameter(d,features):
 X=d[list(features)].to_numpy(float);mu=X.mean(0);sd=X.std(0,ddof=1);assert np.all(sd>0)
 z=(X-mu)/sd;b=np.linalg.lstsq(np.c_[np.ones(len(d)),z],d.MAGST.to_numpy(),rcond=None)[0];w=np.abs(b[1:]);w/=w.max();Z=z*w
 dist=squareform(pdist(Z));norm=dist.sum()/(len(d)*(len(d)-1));logger=(d.site+'::'+d.point).to_numpy();dist[logger[:,None]==logger[None,:]]=np.inf;train=dist.min(1)/norm;q1,q3=np.quantile(train,[.25,.75]);threshold=min(q3+1.5*(q3-q1),train.max())
 return dict(mu=mu,sd=sd,w=w,Z=Z,norm=norm,threshold=float(threshold),logger=logger,trainDI=train)
def evaluate(X,p,density=False):
 di=np.full(len(X),np.nan);den=np.zeros(len(X),int);ok=np.isfinite(X).all(1)
 for ix in np.array_split(np.where(ok)[0],max(1,int(ok.sum()/4000))):
  if not len(ix):continue
  dist=cdist((X[ix]-p['mu'])/p['sd']*p['w'],p['Z']);di[ix]=dist.min(1)/p['norm']
  if density:
   inside=dist<=p['threshold']*p['norm'];den[ix]=sum(inside[:,p['logger']==l].any(1) for l in np.unique(p['logger']))
 return di,den
