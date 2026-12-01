"""Prepare the verified public source archives and repeat the compact baseline and attention fits."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.request import Request,urlopen
from tempfile import NamedTemporaryFile

ROOT=Path(__file__).resolve().parent/'training'
def digest(path):
    with path.open('rb') as f:return file_digest(f,'sha256').hexdigest()
def fetch_one(cache,row,allow):
    path=cache/'raw'/row['group']/('%02d.zip'%row['person']);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if digest(path)!=row['sha256']:raise ValueError('Existing file has a different fingerprint: '+str(path))
        return
    if not allow:raise FileNotFoundError(str(path)+' is missing. Supply the checked file or use --fetch.')
    with NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        temp=Path(tmp.name)
    try:
        with urlopen(Request(row['url'],headers={'User-Agent':'Hand-forecast research source acquisition'}),timeout=60) as response,temp.open('wb') as out:
            while block:=response.read(1024*1024):out.write(block)
        if temp.stat().st_size!=row['bytes'] or digest(temp)!=row['sha256']:raise ValueError('Downloaded source fingerprint differs')
        temp.replace(path)
    finally:temp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=('prepare','fit'));p.add_argument('--fetch',action='store_true')
    p.add_argument('--cache',type=Path,default=ROOT/'data');p.add_argument('--scope',choices=('all','unseen'),default='all');p.add_argument('--threads',type=int,default=3)
    args=p.parse_args();cache=args.cache.resolve()
    if args.threads<1:p.error('Choose at least one CPU thread')
    thread=str(args.threads)
    env={**os.environ,'GLOVE_DATA':str(cache),'OPENBLAS_NUM_THREADS':thread,'OMP_NUM_THREADS':thread,'MKL_NUM_THREADS':thread}
    def run(path,*opts):subprocess.run([sys.executable,'-B',ROOT/path,*opts],check=True,env=env)
    if args.step=='prepare':
        rows=json.loads((ROOT/'source/ACQUIRED.json').read_text())['files']
        with ThreadPoolExecutor(4) as pool:list(pool.map(lambda r:fetch_one(cache,r,args.fetch),rows))
        run('source/prepare.py')
        result=json.loads((ROOT/'source/PACKETS.json').read_text())
        if result['failures'] or len(result['index'])!=37:raise RuntimeError('Some source recordings did not prepare')
    else:
        def ready(file, weights=None):
            if not file.is_file():return False
            info=json.loads(file.read_text())
            if weights:
                p=file.parent/('depth-'+str(info['depth'])+'.safetensors')
                if digest(p)!=info['checkpoint']:raise ValueError('The saved attention fit changed: '+str(p))
            return True
        if not ready(ROOT/'model/linear'/args.scope/'FIT.json'):run('model/statistical.py',args.scope)
        for init in (('fresh','inherited') if args.scope=='all' else ('fresh',)):
            if not ready(ROOT/'model/attention'/(args.scope+'-'+init)/'FIT.json',True):
                run('model/compact.py',args.scope,init)
        run('model/select_fit.py',args.scope)
if __name__=='__main__':main()
