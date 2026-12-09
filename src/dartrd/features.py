"""Causal prefix construction and endpoint behavioural features."""
from __future__ import annotations
import numpy as np, pandas as pd
from .data import MODIFY

FEATURES=["event_count","elapsed_ms","unique_files","modified_files","bytes_written","write_rate","rename_rate","delete_rate","directory_rate","entropy_delta_mean","entropy_delta_max"]

def prefix(events:pd.DataFrame,*,max_events:int|None=None,max_ms:int|None=None)->pd.DataFrame:
    x=events.sort_values("relative_time_ms",kind="stable")
    if max_ms is not None: x=x[x.relative_time_ms<=max_ms]
    if max_events is not None: x=x.iloc[:max_events]
    return x.copy()

def extract(prefix_df:pd.DataFrame)->dict[str,float]:
    if prefix_df.empty: return {k:0.0 for k in FEATURES}
    n=len(prefix_df); elapsed=max(float(prefix_df.relative_time_ms.max()),1.0); types=prefix_df.event_type
    files=prefix_df[prefix_df.event_type.str.startswith("FILE")].object_id.dropna()
    mods=prefix_df[types.isin(MODIFY)].object_id.dropna()
    delta=(prefix_df.get("entropy_after",pd.Series(dtype=float))-prefix_df.get("entropy_before",pd.Series(dtype=float))).dropna()
    return {"event_count":n,"elapsed_ms":elapsed,"unique_files":files.nunique(),"modified_files":mods.nunique(),"bytes_written":float(prefix_df.bytes_written.sum()),"write_rate":float((types=="FILE_WRITE").sum()/n),"rename_rate":float((types=="FILE_RENAME").sum()/n),"delete_rate":float((types=="FILE_DELETE").sum()/n),"directory_rate":float((types=="DIRECTORY_ENUMERATE").sum()/n),"entropy_delta_mean":float(delta.mean()) if len(delta) else 0.0,"entropy_delta_max":float(delta.max()) if len(delta) else 0.0}

def build_matrix(events:pd.DataFrame,horizons:list[int])->pd.DataFrame:
    rows=[]
    for eid,g in events.groupby("execution_id",sort=False):
        meta=g.iloc[0]
        for h in horizons:
            p=prefix(g,max_events=h); r=extract(p); r.update(execution_id=eid,horizon=h,label=int(meta.label),family=meta.family,collection_date=meta.collection_date,workload=meta.workload,sample_sha256=meta.sample_sha256,decision_time_ms=int(p.relative_time_ms.max()) if len(p) else 0); rows.append(r)
    return pd.DataFrame(rows)
