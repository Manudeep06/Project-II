"""Command-line interface."""
from __future__ import annotations
import argparse
from pathlib import Path
from .data import generate_synthetic
from .experiment import Config,run

def main():
    p=argparse.ArgumentParser(prog="dartrd"); sub=p.add_subparsers(dest="cmd",required=True)
    g=sub.add_parser("generate"); g.add_argument("--output",default="data/synthetic/events.csv"); g.add_argument("--seed",type=int,default=42)
    e=sub.add_parser("run"); e.add_argument("--data",required=True); e.add_argument("--output",default="experiments/latest"); e.add_argument("--strategy",choices=["random","chronological","family","temporal_family"],default="temporal_family"); e.add_argument("--model",choices=["logistic","forest","boosting"],default="logistic"); e.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    if a.cmd=="generate":
        out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); generate_synthetic(seed=a.seed).to_csv(out,index=False); print(out)
    else: print(run(Config(data=a.data,output=a.output,strategy=a.strategy,model=a.model,seed=a.seed))["metrics"])
if __name__=="__main__": main()
