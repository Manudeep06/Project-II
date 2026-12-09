"""Feature drift, performance drift and safe replay-assisted adaptation."""
from __future__ import annotations
import numpy as np, pandas as pd
from scipy.spatial.distance import jensenshannon
from sklearn.base import clone

def psi(reference,current,bins=10):
    r=np.asarray(reference,float); c=np.asarray(current,float); edges=np.unique(np.quantile(r,np.linspace(0,1,bins+1)))
    if len(edges)<3:return 0.0
    a=np.histogram(r,bins=edges)[0]/max(len(r),1); b=np.histogram(c,bins=edges)[0]/max(len(c),1); a=np.clip(a,1e-6,None); b=np.clip(b,1e-6,None); return float(np.sum((b-a)*np.log(b/a)))

def js_divergence(reference,current,bins=20):
    lo=min(np.min(reference),np.min(current)); hi=max(np.max(reference),np.max(current));
    if lo==hi:return 0.0
    a=np.histogram(reference,bins=bins,range=(lo,hi))[0]+1e-9; b=np.histogram(current,bins=bins,range=(lo,hi))[0]+1e-9; return float(jensenshannon(a/a.sum(),b/b.sum())**2)

def drift_report(reference,current,features):
    return pd.DataFrame([{"feature":f,"psi":psi(reference[f],current[f]),"js":js_divergence(reference[f],current[f])} for f in features])

def replay_adapt(model,X_old,y_old,X_new,y_new,replay_size=500,seed=42):
    rng=np.random.default_rng(seed); n=min(replay_size,len(X_old)); idx=rng.choice(len(X_old),n,replace=False); X=np.concatenate([np.asarray(X_old)[idx],np.asarray(X_new)]); y=np.concatenate([np.asarray(y_old)[idx],np.asarray(y_new)]); updated=clone(model); updated.fit(X,y); return updated
