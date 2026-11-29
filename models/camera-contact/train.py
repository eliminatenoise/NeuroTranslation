"""Refit the selected recurrent model using the released recording- and task-split training data."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data',type=Path,help='Path to the optional training data ZIP.')
    ap.add_argument('--fetch',action='store_true',help='Download the version matching this model.')
    ap.add_argument('--work',type=Path,required=True,help='New or existing directory for verified data and fit outputs.')
    ap.add_argument('--threads',type=int,default=3)
    ap.add_argument('--variant',choices=['grid-inherit','grid-fresh','grid-frozen','dino-low','dino-high'],default='dino-low')
    args=ap.parse_args()
    if args.threads<1 or bool(args.data)==args.fetch:ap.error('Choose exactly one of --data or --fetch and at least one thread.')
    work=args.work.resolve();work.mkdir(parents=True,exist_ok=True)
    meta=json.loads((ROOT/'model.json').read_text())['training_data']
    archive=args.data or work/'training-data.zip'
    if args.fetch and not archive.exists():
        import tempfile
        with tempfile.NamedTemporaryFile(dir=work,delete=False) as local:
            temp=Path(local.name)
            try:
                from shutil import copyfileobj
                with urlopen(meta['url'],timeout=60) as response:copyfileobj(response,local)
                local.flush()
                if sha256(temp.read_bytes()).hexdigest()!=meta['sha256']:raise ValueError('Training download differs from this release.')
            except BaseException:
                temp.unlink(missing_ok=True)
                raise
        temp.replace(archive)
    if sha256(archive.read_bytes()).hexdigest()!=meta['sha256']:raise ValueError('The training archive does not match this release.')
    with ZipFile(archive) as z:
        for member in z.infolist():
            parts=Path(member.filename).parts
            if len(parts)<2 or parts[0]!='NeuroTranslate-Camera-Contact-Training' or '..' in parts:
                raise ValueError('Unexpected archive member.')
            path=work.joinpath(*parts[1:]);path.parent.mkdir(parents=True,exist_ok=True)
            if path.exists() and path.read_bytes()!=z.read(member):raise ValueError('A different local training input exists: '+path.name)
            if not path.exists():path.write_bytes(z.read(member))
    checkout=work/'model/fits'/args.variant
    if checkout.exists() and any(checkout.iterdir()):
        raise FileExistsError('Choose a fresh working directory to preserve the existing fit.')
    env=dict(os.environ,NEUROTRANSLATE_CONTACT_DATA=str(work),OMP_NUM_THREADS=str(args.threads),
             OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS=str(args.threads))
    subprocess.run([sys.executable,'-B',ROOT/'training/model/train_contact.py',args.variant],env=env,check=True)
    print('Saved the fit and validation results in',checkout)

if __name__=='__main__':main()
