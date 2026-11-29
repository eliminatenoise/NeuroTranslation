"""Download the public PhysioNet source files and verify the training windows."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
from urllib.request import Request,urlopen
import os
import numpy as np
from recordings import physionet_file
BASE='https://physionet.org/files/eegmmidb/1.0.0/'
ROOT=Path(__file__).resolve().parent
def sha(p):
    with p.open('rb') as f:return file_digest(f,'sha256').hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True)
    p.add_argument('--raw',type=Path,help='Existing source directory containing S001 through S109.')
    p.add_argument('--fetch',action='store_true',help='Fetch missing files from PhysioNet.')
    p.add_argument('--person',type=int,action='append',choices=range(1,110));p.add_argument('--workers',type=int,default=4)
    a=p.parse_args();raw=a.raw or a.work/'raw';out=a.work/'features/physionet';out.mkdir(parents=True,exist_ok=True)
    info=a.work/'source';info.mkdir(exist_ok=True);manifest=json.loads((ROOT/'source-files.json').read_text())
    def process(person):
        allrows=[];sources=[]
        for run in range(3,15):
            n=f'S{person:03d}/S{person:03d}R{run:02d}.edf';f=raw/n
            if not f.exists():
                if not a.fetch:raise FileNotFoundError(f'Provide {n} or add --fetch.')
                f.parent.mkdir(exist_ok=True,parents=True);stage=f.with_suffix('.partial')
                with urlopen(Request(BASE+n,headers={'User-Agent':'NeuroTranslate public cue model'}),timeout=60) as r:stage.write_bytes(r.read())
                if sha(stage)!=manifest[n]:raise ValueError('Source checksum mismatch '+n)
                os.replace(stage,f)
            if sha(f)!=manifest[n]:raise ValueError('Source checksum mismatch '+n)
            d,_=physionet_file(f);allrows.append(d);sources.append(n)
        dst=out/f'{person:03d}.npz';temp=out/f'{person:03d}.partial.npz'
        np.savez_compressed(temp,**{k:np.concatenate([d[k] for d in allrows]) for k in allrows[0]});os.replace(temp,dst)
        return {'person':person,'fingerprint':sha(dst),'files':sources}
    if a.workers<1:p.error('Choose at least one worker.')
    with ThreadPoolExecutor(a.workers) as pool:rows=list(pool.map(process,sorted(set(a.person or range(1,110)))))
    old=info/'physionet-features.json';inventory={}
    if old.is_file():inventory={v['person']:v for v in json.loads(old.read_text())['records']}
    inventory.update({v['person']:v for v in rows})
    temp=old.with_suffix('.partial');temp.write_text(json.dumps({'records':[inventory[k] for k in sorted(inventory)]},indent=2)+'\n');os.replace(temp,old)
    print('Prepared',len(rows),'participants.')
if __name__=='__main__':main()
