"""Read one original archive at a time and rebuild the registered 20 Hz observation streams."""
import argparse,os,sys
from pathlib import Path
from tempfile import TemporaryDirectory,NamedTemporaryFile
from urllib.request import urlopen,Request
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from protocol import H,CACHE,read,save,sha
from convert import exercise,members

def get(spec,archives,temp,fetch,keep):
    path=archives/spec['name']
    if path.exists():
        if sha(path)!=spec['sha256']:raise ValueError('Incorrect source archive: '+str(path))
        return path
    if not fetch:raise FileNotFoundError(str(path)+' is missing. Supply the file or pass --fetch.')
    path=path if keep else temp/spec['name']
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=path.parent,delete=False) as tmp:file=Path(tmp.name)
    try:
        with urlopen(Request(spec['url'],headers={'User-Agent':'NinaPro hand model reproduction'}),timeout=120) as response,file.open('wb') as out:
            while b:=response.read(2**20):out.write(b)
        if sha(file)!=spec['sha256']:raise ValueError('Downloaded file differs from the reference archive.')
        file.replace(path)
    finally:file.unlink(missing_ok=True)
    return path

def main():
    p=argparse.ArgumentParser();p.add_argument('--archives',type=Path,required=True);p.add_argument('--db',type=int);p.add_argument('--participant',type=int);p.add_argument('--fetch',action='store_true');p.add_argument('--keep-downloads',action='store_true');a=p.parse_args()
    manifest=read(H/'source/sources.json');CACHE.mkdir(parents=True,exist_ok=True)
    selected=[r for r in manifest if (not a.db or r['db']==a.db) and (not a.participant or r['person']==a.participant)]
    if not selected:raise ValueError('Participant code was not listed in the chosen collection.')
    for r in selected:
        db,who=r['db'],r['person'];rows=read(H/'source/people'/f'{db}-{who:02d}.json')['exercises']
        if all((CACHE/'streams'/str(db)/f"{who:02d}-{row['exercise']}.npz").is_file() and sha(CACHE/'streams'/str(db)/f"{who:02d}-{row['exercise']}.npz")==row['stream_sha256'] for row in rows):
            print('Verified existing stream',db,who,flush=True);continue
        with TemporaryDirectory(dir=CACHE,prefix='download-') as folder:
            scratch=Path(folder);raw=get(r['original'],a.archives,scratch,a.fetch,a.keep_downloads)
            cal=get(r['calibration'],a.archives,scratch,a.fetch,a.keep_downloads) if db!=1 else None
            originals=members(raw);calibrated=members(cal) if cal else {}
            for wanted in rows:
                n=wanted['exercise'];sources=calibrated.get(n)
                result=exercise(db,who,n,raw,originals[n],cal,sources)
                if any(result[key]!=wanted[key] for key in ['source_member_sha256','calibrated_member_sha256','stream_sha256']):raise ValueError('Record did not reproduce for '+str((db,who,n)))
        print('Prepared',db,who,flush=True)
if __name__=='__main__':main()
