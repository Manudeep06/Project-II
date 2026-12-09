"""Leakage-resistant execution-level split strategies."""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

@dataclass(frozen=True)
class Split:
    train:set[str]; validation:set[str]; test:set[str]; strategy:str

def table(events):
    return events.groupby("execution_id",as_index=False).agg(sample_sha256=("sample_sha256","first"),collection_date=("collection_date","first"),label=("label","first"),family=("family","first"),workload=("workload","first")).assign(collection_date=lambda x:pd.to_datetime(x.collection_date))

def random_grouped(events,seed=42):
    t=table(events); a=GroupShuffleSplit(n_splits=1,train_size=.7,random_state=seed); ti,ri=next(a.split(t,groups=t.sample_sha256)); rem=t.iloc[ri].reset_index(drop=True); b=GroupShuffleSplit(n_splits=1,train_size=.5,random_state=seed+1); vi,xi=next(b.split(rem,groups=rem.sample_sha256)); return Split(set(t.iloc[ti].execution_id),set(rem.iloc[vi].execution_id),set(rem.iloc[xi].execution_id),"random")

def chronological(events):
    t=table(events).sort_values(["collection_date","execution_id"]); d=sorted(t.collection_date.unique()); a=d[max(0,int(.7*len(d))-1)]; b=d[max(0,int(.85*len(d))-1)]; return Split(set(t[t.collection_date<=a].execution_id),set(t[(t.collection_date>a)&(t.collection_date<=b)].execution_id),set(t[t.collection_date>b].execution_id),"chronological")

def family_disjoint(events):
    t=table(events); mal=t[t.label==1]; ben=t[t.label==0].sort_values("collection_date"); fam=sorted(mal.family.dropna().unique());
    if len(fam)<3: raise ValueError("Need at least three families")
    a,b=int(.7*len(ben)),int(.85*len(ben)); return Split(set(mal[mal.family.isin(fam[:-2])].execution_id)|set(ben.iloc[:a].execution_id),set(mal[mal.family==fam[-2]].execution_id)|set(ben.iloc[a:b].execution_id),set(mal[mal.family==fam[-1]].execution_id)|set(ben.iloc[b:].execution_id),"family")

def temporal_family(events):
    t=table(events); mal=t[t.label==1]; ben=t[t.label==0]; first=mal.groupby("family").collection_date.min().sort_values();
    if len(first)<3: raise ValueError("Need at least three dated families")
    held=first.index[-1]; boundary=first.iloc[-1]; old=mal[(mal.family!=held)&(mal.collection_date<boundary)].sort_values("collection_date"); cut=old.collection_date.quantile(.8); return Split(set(old[old.collection_date<cut].execution_id)|set(ben[ben.collection_date<cut].execution_id),set(old[old.collection_date>=cut].execution_id)|set(ben[(ben.collection_date>=cut)&(ben.collection_date<boundary)].execution_id),set(mal[(mal.family==held)&(mal.collection_date>=boundary)].execution_id)|set(ben[ben.collection_date>=boundary].execution_id),"temporal_family")

def audit(events,s):
    t=table(events).set_index("execution_id"); errors=[]
    if s.train&s.validation or s.train&s.test or s.validation&s.test: errors.append("execution overlap")
    def vals(ids,col): return set(t.loc[list(ids),col].dropna()) if ids else set()
    if vals(s.train,"sample_sha256")&vals(s.test,"sample_sha256"): errors.append("hash overlap")
    if s.strategy in {"family","temporal_family"} and vals(set(t.loc[list(s.train)].query("label==1").index),"family")&vals(set(t.loc[list(s.test)].query("label==1").index),"family"): errors.append("family overlap")
    if s.strategy in {"chronological","temporal_family"} and t.loc[list(s.train)].collection_date.max()>=t.loc[list(s.test)].query("label==1").collection_date.min(): errors.append("temporal overlap")
    return errors
