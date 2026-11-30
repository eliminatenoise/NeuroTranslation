"""Refit a named attention network from its verified numerical training and development recordings."""
import argparse,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parent
def digest(path):
    with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);source=ap.add_mutually_exclusive_group(required=True)
    source.add_argument('--data',type=Path);source.add_argument('--fetch',action='store_true')
    ap.add_argument('--edition',choices=['strict','expanded'],default='expanded');ap.add_argument('--work',type=Path,required=True)
    ap.add_argument('--threads',type=int,default=3);ap.add_argument('--variant',choices=['aligned-inherit','aligned-fresh','aligned-static','crop-inherit'],default='aligned-inherit')
    args=ap.parse_args();work=args.work.resolve();work.mkdir(exist_ok=True,parents=True)
    if args.threads<1:ap.error('Choose at least one CPU thread.')
    info=json.loads((ROOT/'model.json').read_text())['training'];file=args.data or work/'pressure-pad-training.zip'
    if args.fetch and not file.exists():
        with tempfile.NamedTemporaryFile(dir=work,delete=False)as f:
            tmp=Path(f.name)
            try:
                with urlopen(info['url'],timeout=100)as r:
                    while chunk:=r.read(2**20):f.write(chunk)
                f.flush()
                if digest(tmp)!=info['sha256']:raise ValueError('Training data differ from this model.')
            except BaseException:tmp.unlink(missing_ok=True);raise
        tmp.replace(file)
    if digest(file)!=info['sha256']:ap.error('Training data differ from this model.')
    output=work/'model/fits'/args.variant
    if output.exists()and any(output.iterdir()):ap.error('Choose a new work folder to preserve the previous fit.')
    with ZipFile(file)as z:
        prefix='NeuroTranslate-Pressure-Pad-Training/'+args.edition+'/'
        members=[entry for entry in z.infolist()if entry.filename.startswith(prefix)];assert members
        for member in members:
            rel=Path(member.filename.removeprefix(prefix))
            if rel.is_absolute()or '..'in rel.parts:raise ValueError('Unexpected training member path.')
            dest=work/rel;dest.parent.mkdir(exist_ok=True,parents=True);body=z.read(member)
            if dest.exists()and dest.read_bytes()!=body:ap.error('The work folder contains a different input: '+str(rel))
            if not dest.exists():dest.write_bytes(body)
    for kind in ['aligned','crop']:
        sourcefile=ROOT/'editions'/args.edition/('projection-'+kind+'.npz')
        target=work/'model'/sourcefile.name
        if target.exists()and digest(target)!=digest(sourcefile):ap.error('A different projection already exists in the work folder.')
        if not target.exists():target.write_bytes(sourcefile.read_bytes())
    env={**os.environ,'NEUROTRANSLATE_PAD_WORK':str(work),'OMP_NUM_THREADS':str(args.threads),'MKL_NUM_THREADS':str(args.threads),'OPENBLAS_NUM_THREADS':'1'}
    subprocess.run([sys.executable,'-B',ROOT/'training/fit.py',args.variant],env=env,check=True)
    print('Saved weights, training history and development results in',output)
if __name__=='__main__':main()
