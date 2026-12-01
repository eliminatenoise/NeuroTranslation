import argparse
from pathlib import Path
import data
import fit
if __name__=="__main__":
    p=argparse.ArgumentParser(description="Refit the three-horizon compact model from the companion training windows.")
    p.add_argument("--data",required=True,type=Path);p.add_argument("--output",required=True,type=Path)
    p.add_argument("--source",choices=list(fit.SOURCES),default="pooled");p.add_argument("--threads",type=int,default=4)
    a=p.parse_args()
    data.DATA_DIR=a.data.resolve();fit.HERE=a.output.resolve()
    if fit.HERE==data.HERE or (fit.HERE/(a.source+".safetensors")).exists():p.error("Choose a fresh output folder.")
    fit.HERE.mkdir(exist_ok=True,parents=True)
    fit.train(a.source,a.threads)
