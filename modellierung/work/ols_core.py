"""Reproducible grouped OLS selection. NumPy/pandas/SciPy/Matplotlib only."""
from pathlib import Path
import json, hashlib, itertools, time, platform, sys
import numpy as np
import pandas as pd
from scipy import stats

CONFIG={'max_static_terms':3,'vif_limit':5.0,'selection':'pooled inner LOLO RMSE','static_rule':'at least one terrain term, at most one radiation term','initial_snow_terms':1,'nested_inner':'LOLO for all outer schemes','randomness':'none'}

def metrics(y,p):
 e=np.asarray(p)-np.asarray(y);ss=((y-np.mean(y))**2).sum()
 return dict(n=len(y),R2=1-(e@e)/ss,RMSE=np.sqrt(np.mean(e**2)),MAE=np.mean(abs(e)),Bias=np.mean(e))

def groups(d,scheme):
 if scheme=='LOLO':return (d.site.astype(str)+'::'+d.point.astype(str)).to_numpy()
 if scheme=='LOYO':return d.hydro_start.to_numpy()
 raise ValueError('Unknown validation scheme: '+str(scheme))

def fit(d,features):
 x=d[list(features)].to_numpy(float);mu=x.mean(0);sd=x.std(0);sd[sd==0]=1
 z=np.column_stack([np.ones(len(d)),(x-mu)/sd]);y=d.MAGST.to_numpy(float)
 b,_,rank,_=np.linalg.lstsq(z,y,rcond=None)
 if rank!=z.shape[1]:raise ValueError('rank deficient fit')
 raw=np.r_[b[0]-np.dot(mu,b[1:]/sd),b[1:]/sd]
 return raw,z,b

def predict(d,features,b):return np.column_stack([np.ones(len(d)),d[list(features)].to_numpy(float)])@b

def score_candidates(d,candidates,scheme='LOLO',vif_limit=5):
 from threadpoolctl import threadpool_limits
 started=time.perf_counter()
 print(f'Kandidatensuche: {len(candidates)} Varianten, {len(d)} Zeilen, innere {scheme}',flush=True)
 # Tiny batched matrices: prevent costly BLAS thread oversubscription.
 with threadpool_limits(limits=1,user_api='blas'):
  result=_score_candidates(d,candidates,scheme,vif_limit)
 print(f'Kandidatensuche beendet: {time.perf_counter()-started:.1f} s',flush=True)
 return result

def _score_candidates(d,candidates,scheme='LOLO',vif_limit=5):
 """All candidates: sufficient statistics, batched solves, no held-out targets in fits."""
 names=sorted(set(itertools.chain.from_iterable(candidates))); idx={s:i+1 for i,s in enumerate(names)}
 x=d[names].to_numpy(float);mu=x.mean(0);sd=x.std(0);sd[sd==0]=1
 X=np.column_stack([np.ones(len(d)),(x-mu)/sd]);y=d.MAGST.to_numpy(float)
 XX=X.T@X;XY=X.T@y; yy=y@y;g=groups(d,scheme)
 folds=[]
 for group in np.unique(g):
  t=g==group;xt=X[t];yt=y[t];folds.append((XX-xt.T@xt,XY-xt.T@yt,xt.T@xt,xt.T@yt,yt@yt,len(d)-t.sum()))
 rows=[]
 for size in sorted(set(map(len,candidates))):
  subset=[c for c in candidates if len(c)==size]
  for start in range(0,len(subset),4000):
   sub=subset[start:start+4000];inds=np.array([[0]+[idx[s] for s in c] for c in sub]);loss=np.zeros(len(sub));bad=np.zeros(len(sub),bool);maxv=np.ones(len(sub));worstcond=np.zeros(len(sub))
   for xx,xy,txx,txy,tyy,ntrain in folds+[(XX,XY,np.zeros_like(XX),np.zeros_like(XY),0,len(d))]:
    A=xx[inds[:,:,None],inds[:,None,:]];rhs=xy[inds]
    # Centered predictor covariance: VIF diag(C)*diag(inv(C)). Affine-invariant.
    C=A[:,1:,1:]-A[:,1:,0,None]*A[:,None,0,1:]/ntrain
    eigen=np.linalg.eigvalsh(C);valid=eigen[:,0]>np.maximum(eigen[:,-1],1)*1e-10
    vf=np.full(len(sub),np.inf);co=np.full(len(sub),np.inf)
    if valid.any():
     inv=np.linalg.inv(C[valid]);vf[valid]=(np.diagonal(C[valid],axis1=1,axis2=2)*np.diagonal(inv,axis1=1,axis2=2)).max(1);co[valid]=eigen[valid,-1]/eigen[valid,0]
    maxv=np.maximum(maxv,vf);worstcond=np.maximum(worstcond,co);bad|=~valid|(vf>vif_limit+1e-8)
    if valid.any():
     beta=np.linalg.solve(A[valid],rhs[valid,...,None])[...,0]
     T=txx[inds[valid,:,None],inds[valid,None,:]];r=txy[inds[valid]]
     loss[valid]+=tyy-2*np.einsum('bi,bi->b',beta,r)+np.einsum('bi,bij,bj->b',beta,T,beta)
   if len(candidates)>1000:print(f'  {size} Terme: {min(start+len(sub),len(subset))}/{len(subset)} Varianten geprüft',flush=True)
   for c,s,b,v,co in zip(sub,loss,bad,maxv,worstcond):rows.append({'features':'|'.join(c),'terms':len(c),'eligible':not b,'cv_RMSE':np.sqrt(max(s,0)/len(d)) if not b else np.nan,'max_training_VIF':v,'max_cov_condition':co})
 return pd.DataFrame(rows).sort_values(['cv_RMSE','terms','features'],na_position='last').reset_index(drop=True)

def choose(table,predicate=None):
 t=table[table.eligible]
 if predicate:t=t[t.features.map(lambda f:predicate(tuple(f.split('|'))))]
 if t.empty:raise RuntimeError('No eligible model; no fallback to invalid model.')
 return tuple(t.iloc[0].features.split('|'))

def static_candidates(static,maxterms=3):return [c for k in range(1,maxterms+1) for c in itertools.combinations(sorted(static),k)]

def static_ok(c):return any(not f.startswith('solar_') for f in c) and sum(f.startswith('solar_') for f in c)<=1

def cross_predict(d,features,scheme):
 pred=np.full(len(d),np.nan);g=groups(d,scheme);records=[]
 for fold in np.unique(g):
  tr=g!=fold;te=~tr;b,_,_=fit(d[tr],features);pred[te]=predict(d[te],features,b);records.append(dict(fold=str(fold),**metrics(d.MAGST.to_numpy()[te],pred[te])))
 return pred,records

def diagnostics(d,features,model,out):
 b,z,bz=fit(d,features);y=d.MAGST.to_numpy();p=z@bz;e=y-p;n,k=z.shape;inv=np.linalg.inv(z.T@z);h=np.einsum('ij,jk,ik->i',z,inv,z);sse=e@e;sigma=sse/(n-k)
 # Cluster-robust covariance by logger, finite sample correction (G/(G-1))*((n-1)/(n-k)).
 g=groups(d,'LOLO');meat=np.zeros((k,k));G=len(np.unique(g))
 for group in np.unique(g):a=z[g==group].T@e[g==group];meat+=np.outer(a,a)
 cov=inv@meat@inv*G/(G-1)*(n-1)/(n-k)
 mu=d[list(features)].to_numpy().mean(0);sd=d[list(features)].to_numpy().std(0);T=np.eye(k);T[0,1:]=-mu/sd;T[1:,1:]=np.diag(1/sd)
 rawcov=T@cov@T.T;se=np.sqrt(np.maximum(np.diag(rawcov),0));crit=stats.t.ppf(.975,G-1)
 corr=np.corrcoef(d[list(features)].to_numpy(),rowvar=False);vif=np.diag(np.linalg.inv(np.atleast_2d(corr))) if len(features)>1 else [1]
 coef=pd.DataFrame({'model':model,'feature':['Intercept']+list(features),'coefficient':b,'cluster_SE':se,'CI95_low':b-crit*se,'CI95_high':b+crit*se,'VIF':[np.nan]+list(vif),'cluster_df':G-1})
 coef.to_csv(out/f'COEFFICIENTS_{model}.csv',index=False)
 r=d[['site','point','hydro_start','MAGST']].copy();r['fitted']=p;r['residual_observed_minus_fitted']=e;r['leverage']=h;r['Cooks_D']=e**2/(k*sigma)*h/(1-h)**2;r['studentized_residual']=e/np.sqrt(sigma*(1-h));r.to_csv(out/f'DIAGNOSTICS_{model}.csv',index=False)
 return dict(model=model,features=list(features),raw_coefficients=b.tolist(),**metrics(y,p),adj_R2=1-(sse/((y-y.mean())@(y-y.mean())))*(n-1)/(n-k),AIC=n*(np.log(2*np.pi)+1+np.log(sse/n))+2*k,BIC=n*(np.log(2*np.pi)+1+np.log(sse/n))+k*np.log(n))
