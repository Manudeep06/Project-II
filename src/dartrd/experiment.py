"""End-to-end reproducible experiment runner."""
from __future__ import annotations
import json, platform
from dataclasses import asdict,dataclass
from pathlib import Path
import numpy as np, pandas as pd, sklearn
from .data import load_events
from .evaluation import classification,damage_at_detection,false_alerts
from .features import FEATURES,build_matrix
from .models import make_model
from .splits import audit,chronological,family_disjoint,random_grouped,temporal_family

STRATEGIES={"random":random_grouped,"chronological":chronological,"family":family_disjoint,"temporal_family":temporal_family}
@dataclass
class Config:
 data:str; output:str="experiments/latest"; strategy:str="temporal_family"; model:str="logistic"; horizons:tuple[int,...]=(10,25,50,100); seed:int=42; threshold:float=.5

def run(cfg:Config):
    events=load_events(cfg.data); split=STRATEGIES[cfg.strategy](events); problems=audit(events,split)
    if problems: raise ValueError(f"Split audit failed: {problems}")
    matrix=build_matrix(events,list(cfg.horizons)); train=matrix[matrix.execution_id.isin(split.train)]; test=matrix[matrix.execution_id.isin(split.test)]; model=make_model(cfg.model,cfg.seed).fit(train[FEATURES],train.label); score=model.predict_proba(test[FEATURES])[:,1]; predictions=test[["execution_id","horizon","decision_time_ms","label","family","workload"]].copy(); predictions["score"]=score
    final=predictions.sort_values("horizon").groupby("execution_id").tail(1); metrics=classification(final.label,final.score,cfg.threshold); damage=damage_at_detection(events,predictions,cfg.threshold); false=false_alerts(predictions,matrix,cfg.threshold)
    out=Path(cfg.output); out.mkdir(parents=True,exist_ok=True); predictions.to_csv(out/"predictions.csv",index=False); damage.to_csv(out/"damage.csv",index=False); false.to_csv(out/"false_alerts.csv",index=False)
    manifest={"config":asdict(cfg),"metrics":metrics,"split":{"train":sorted(split.train),"validation":sorted(split.validation),"test":sorted(split.test)},"environment":{"python":platform.python_version(),"pandas":pd.__version__,"numpy":np.__version__,"sklearn":sklearn.__version__},"scientific_status":"synthetic outputs are software validation only"}; (out/"manifest.json").write_text(json.dumps(manifest,indent=2,default=str)); return manifest
