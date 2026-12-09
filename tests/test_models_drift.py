import numpy as np,pandas as pd
from dartrd.drift import drift_report,psi,replay_adapt
from dartrd.models import CalibratedOpenSet,make_model

def test_models_and_open_set_fit():
    rng=np.random.default_rng(2); X=rng.normal(size=(120,5)); y=(X[:,0]+X[:,1]>0).astype(int)
    for name in ["logistic","forest","boosting"]: assert make_model(name).fit(X,y).predict_proba(X[:4]).shape==(4,2)
    assert len(CalibratedOpenSet().fit(X,y).predict(X[:5]))==5

def test_drift_and_adaptation():
    rng=np.random.default_rng(3); a=rng.normal(size=200); b=rng.normal(1,size=200); assert psi(a,b)>0
    assert len(drift_report(pd.DataFrame({"x":a}),pd.DataFrame({"x":b}),["x"]))==1
    X=rng.normal(size=(100,3)); y=(X[:,0]>0).astype(int); model=make_model().fit(X,y); assert replay_adapt(model,X,y,X[:20],y[:20]).predict_proba(X[:2]).shape==(2,2)
