from pathlib import Path
import pandas as pd
from dartrd.data import generate_synthetic
from dartrd.evaluation import classification,damage_at_detection
from dartrd.experiment import Config,run

def test_metrics_and_damage():
    assert classification([0,1,1],[.1,.8,.7])["f1"]==1.0
    e=generate_synthetic(2,4,events=20); ids=e[e.label==1].execution_id.unique(); s=pd.DataFrame([{"execution_id":i,"decision_time_ms":200,"score":.9} for i in ids]); assert len(damage_at_detection(e,s))==4

def test_end_to_end(tmp_path:Path):
    data=tmp_path/"events.csv"; out=tmp_path/"out"; generate_synthetic(50,80,events=35).to_csv(data,index=False); result=run(Config(data=str(data),output=str(out),strategy="temporal_family",model="logistic",horizons=(10,20,35))); assert "pr_auc" in result["metrics"]; assert (out/"manifest.json").exists()
