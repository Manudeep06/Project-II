"""Canonical event validation and safe synthetic research data."""
from __future__ import annotations
import hashlib, random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import pandas as pd

REQUIRED={"execution_id","sample_sha256","timestamp_utc","relative_time_ms","process_id","event_type","object_id","bytes_written","label","family","collection_date","workload"}
MODIFY={"FILE_WRITE","FILE_CREATE","FILE_RENAME","FILE_DELETE"}

def validate_events(df:pd.DataFrame)->pd.DataFrame:
    missing=REQUIRED-set(df.columns)
    if missing: raise ValueError(f"Missing columns: {sorted(missing)}")
    out=df.copy(); out["timestamp_utc"]=pd.to_datetime(out.timestamp_utc,utc=True); out["collection_date"]=pd.to_datetime(out.collection_date)
    if (out.relative_time_ms<0).any() or (out.bytes_written<0).any(): raise ValueError("Negative time or byte count")
    if (~out.sample_sha256.astype(str).str.fullmatch(r"[0-9a-fA-F]{64}")).any(): raise ValueError("Invalid SHA-256")
    if ((out.label==1)&out.family.isna()).any(): raise ValueError("Ransomware rows require family")
    keys=["execution_id","relative_time_ms","process_id","event_type","object_id"]
    out=out.drop_duplicates(keys).sort_values(["execution_id","relative_time_ms"],kind="stable").reset_index(drop=True)
    return out

def _sha(s:str)->str: return hashlib.sha256(s.encode()).hexdigest()

def generate_synthetic(n_benign:int=80,n_ransomware:int=100,seed:int=42,events:int=100)->pd.DataFrame:
    """Generate event records only. No files are touched or encrypted."""
    rng=random.Random(seed); rows=[]; base=date(2023,1,1)
    benign=["office","backup","archive","sync","build","media","encryption"]
    families=["alpha_sim","beta_sim","gamma_sim","delta_sim","epsilon_sim"]
    for i in range(n_benign+n_ransomware):
        malicious=i>=n_benign; family=families[(i-n_benign)%len(families)] if malicious else None
        workload="ransomware" if malicious else benign[i%len(benign)]
        family_delay=families.index(family)*150 if family else 0
        day=base+timedelta(days=family_delay+rng.randint(0,260) if malicious else rng.randint(0,950))
        eid=f"exec-{i:05d}"; sha=_sha(f"{eid}-{family}-{seed}"); start=datetime.combine(day,datetime.min.time(),tzinfo=timezone.utc)
        for j in range(events):
            if j==0: et="PROCESS_START"
            elif malicious and j>12: et=rng.choices(["FILE_WRITE","FILE_RENAME","FILE_CREATE","FILE_READ"],[.55,.2,.1,.15])[0]
            elif workload in {"backup","archive","sync","encryption"}: et=rng.choices(["FILE_READ","FILE_WRITE","FILE_CREATE","FILE_RENAME"],[.35,.35,.2,.1])[0]
            else: et=rng.choices(["FILE_OPEN","FILE_READ","FILE_WRITE"],[.35,.45,.2])[0]
            t=j*rng.randint(25,85); write=rng.randint(1024,131072) if et in {"FILE_WRITE","FILE_CREATE"} else 0
            eb=rng.uniform(2,6); ea=rng.uniform(6.8,8) if malicious and et in MODIFY else rng.uniform(2,7.5)
            rows.append({"execution_id":eid,"sample_sha256":sha,"timestamp_utc":start+timedelta(milliseconds=t),"relative_time_ms":t,"process_id":f"p-{eid}","event_type":et,"object_id":f"file-{j%30}" if et.startswith("FILE") else f"proc-{eid}","bytes_written":write,"entropy_before":eb,"entropy_after":ea,"label":int(malicious),"family":family,"collection_date":day,"workload":workload})
    return validate_events(pd.DataFrame(rows))

def load_events(path:str|Path)->pd.DataFrame:
    p=Path(path); df=pd.read_parquet(p) if p.suffix==".parquet" else pd.read_csv(p)
    return validate_events(df)
