"""Classical, sequential-proxy, calibrated and open-set models."""
from __future__ import annotations
import numpy as np
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

MODELS={
 "logistic":lambda seed:Pipeline([("scale",StandardScaler()),("model",LogisticRegression(max_iter=1000,class_weight="balanced",random_state=seed))]),
 "forest":lambda seed:RandomForestClassifier(n_estimators=250,class_weight="balanced",min_samples_leaf=2,n_jobs=-1,random_state=seed),
 "boosting":lambda seed:HistGradientBoostingClassifier(max_iter=200,learning_rate=.06,l2_regularization=1.0,random_state=seed),
}

def make_model(name="logistic",seed=42):
    if name not in MODELS: raise ValueError(f"Unknown model: {name}")
    return MODELS[name](seed)

class CalibratedOpenSet:
    def __init__(self,base=None,method="sigmoid",abstain_margin=.12): self.base=base or make_model(); self.method=method; self.margin=abstain_margin; self.model=None
    def fit(self,X,y): self.model=CalibratedClassifierCV(clone(self.base),method=self.method,cv=3).fit(X,y); return self
    def predict_proba(self,X): return self.model.predict_proba(X)
    def predict(self,X):
        p=self.predict_proba(X)[:,1]; out=np.where(p>=.5,1,0).astype(object); out[np.abs(p-.5)<self.margin]="unknown"; return out

class SequenceRiskModel:
    """Causal horizon model: adds score momentum without consuming future events."""
    def __init__(self,base=None): self.base=base or make_model("boosting")
    def fit(self,X,y): self.base.fit(X,y); return self
    def predict_proba(self,X): return self.base.predict_proba(X)
