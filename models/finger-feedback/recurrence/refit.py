"""Fit output heads from saved full-model states and select a depth on development data."""
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import os
import numpy as np

HERE=Path(__file__).resolve().parent
SCALE=np.array([25.]*15+[.5])


def checksum(file):
    with file.open("rb") as f:return file_digest(f,"sha256").hexdigest()


def design(data,split,depth,mode):
    near=data[split+"_local"][:,mode];hidden=data[f"{split}_depth{depth}"][:,mode]
    return np.column_stack((np.ones(len(near)),near,hidden))


def fit(data,depth,penalty):
    heads=[]
    for m in range(3):
        x=design(data,"fit",depth,m)
        residual=(data["fit_y"]-data["fit_anchor"][:,m])/SCALE
        pieces=[]
        for col,target in ((0,slice(0,15)),(1,slice(15,16))):
            mask=data["fit_mask"][:,col]
            a=x[mask];b=residual[mask,target]
            reg=np.eye(a.shape[1]);reg[0,0]=1e-8
            pieces.append(np.linalg.solve(a.T@a+penalty*reg,a.T@b))
        heads.append(np.concatenate(pieces,axis=1))
    return np.stack(heads).astype("f4")


def forecasts(data,split,depth,head):
    outputs=[]
    for m in range(3):
        # Match the single-history inference entry point at scoring time.
        residual=np.stack([row@head[m] for row in design(data,split,depth,m)])
        p=data[split+"_anchor"][:,m]+residual*SCALE
        p[:,:15]=np.clip(p[:,:15],0,180);p[:,15]=np.maximum(p[:,15],0)
        outputs.append(p)
    return np.stack(outputs)


def mean_scaled_error(data,split,prediction):
    people=data[split+"_key"][:,1];mask=data[split+"_mask"];guard=data[split+"_guard"]
    scores=[]
    for p in prediction:
        error=np.abs(data[split+"_y"]-p)
        for person in np.unique(people):
            who=people==person;angles=who&mask[:,0]&guard;band=who&mask[:,1]
            if not angles.any() or not band.any():raise ValueError("Each person needs both scored outcomes.")
            scores.extend([error[angles,:15].mean()/25,error[band,15].mean()/.5])
    return float(np.mean(scores))


def train(data,depths,penalties):
    weights={};grid=[]
    for d in depths:
        best=float("inf")
        for penalty in penalties:
            head=fit(data,d,penalty)
            error=mean_scaled_error(data,"development",forecasts(data,"development",d,head))
            grid.append({"depth":int(d),"penalty":float(penalty),"development_combined_error":error})
            if error<best:
                best=error;weights[str(d)]=head
    selected=min(grid,key=lambda row:row["development_combined_error"])
    return weights,grid,selected["depth"]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--features",type=Path,default=HERE/"fitting-states.npz")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--passes",type=int,nargs="+")
    p.add_argument("--penalties",type=float,nargs="+",default=[.03,.3,3.])
    args=p.parse_args()
    if args.features.resolve()==(HERE/"fitting-states.npz").resolve():
        published=json.loads((HERE/"checkpoint.json").read_text())
        if checksum(args.features)!=published["features_sha256"]:p.error("The supplied fitting states have changed.")
    if args.output.resolve()==HERE.resolve():p.error("Choose a new output directory to keep the supplied checkpoint.")
    with np.load(args.features,allow_pickle=False) as data:
        present=sorted(int(k.removeprefix("fit_depth")) for k in data if k.startswith("fit_depth"))
        depths=present if args.passes is None else args.passes
        if not depths or len(set(depths))!=len(depths) or any(d<1 or d not in present for d in depths):
            p.error("Choose distinct positive pass counts present in the states file. Use encode.py for another depth.")
        if any(not np.isfinite(x) or x<=0 for x in args.penalties):p.error("Use finite positive penalties.")
        heads,grid,selected=train(data,depths,args.penalties)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        stage=Path(tmp)/"checkpoint"
        stage.mkdir()
        np.savez(stage/"heads.npz",**heads)
        spec={"forecast_ms":300,"modes":["camera","band","all"],"selected_passes":selected,"fitted_passes":list(depths),
              "heads_sha256":checksum(stage/"heads.npz"),"features_sha256":checksum(args.features),
              "parent_research_sha256":checksum(HERE.parent/"research.json"),"development_grid":grid}
        (stage/"checkpoint.json").write_text(json.dumps(spec,indent=2,allow_nan=False)+"\n")
        try:
            os.rename(stage,args.output)
        except OSError:
            prior=args.output/"checkpoint.json";weights=args.output/"heads.npz"
            if not prior.is_file() or not weights.is_file() or json.loads(prior.read_text())!=spec or checksum(weights)!=spec["heads_sha256"]:
                raise ValueError("A different checkpoint or file occupies this output path. Choose another directory.")
    print(json.dumps({"selected_passes":selected,"fitted_passes":list(depths),"output":str(args.output)}))


if __name__=="__main__":main()
