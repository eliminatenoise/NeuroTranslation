"""Prepare the original optical and optional electrical source measurements."""
from argparse import ArgumentParser
from pathlib import Path
import re,sys
from zipfile import ZipFile
from hashlib import sha256
import numpy as np
from support import S,read,sha,write
from extract import cmu,ga,convert

def main():
    arg=ArgumentParser(description=__doc__);arg.add_argument('site',choices=('CMU','Georgia','Overground'));arg.add_argument('source',type=Path)
    arg.add_argument('--include-check',action='store_true',help='Also prepare the separately held source-test recordings.')
    a=arg.parse_args();source=a.source.resolve();local=Path(__file__).resolve().parent
    q=read(local/'cohort.json');S.mkdir(exist_ok=True,parents=True);write(S/'PROTOCOL.json',read(local/'protocol.json'))
    dest=S/'prepared'/a.site;dest.mkdir(exist_ok=True,parents=True)
    rows=[r for r in q['sources'][a.site] if a.include_check or r['role']!='check']
    archive=None;index={}
    if a.site=='Overground':
        if sha(source)!=q['overground_v8']:raise ValueError('Expected the original version-8 walking archive.')
        archive=ZipFile(source)
    else:
        for path in source.rglob('*.c3d'):
            if a.site=='CMU':key=path.stem
            else:
                ids=[part for part in path.parts if re.fullmatch('AB[0-9]+',part)]
                if not ids or path.name!='normal_walk_1.c3d':continue
                key=ids[-1]
            index.setdefault(key,[]).append(path)
    try:
        for r in rows:
            out=dest/r['file']
            if out.is_file() and sha(out)==r['prepared']:continue
            if a.site=='Overground':
                data=archive.read(r['member'])
                if sha256(data).hexdigest()!=r['source_sha256']:raise ValueError('Unexpected source bytes for '+r['clip'])
                x,emg=convert(data);items={'xyz':x,'rms_volts':emg}
            else:
                candidates=index.get(r['clip'],[]);src=next((p for p in candidates if sha(p)==r['source']),None)
                if src is None:raise ValueError('Missing or different source recording '+r['clip'])
                x,hz,ids=(cmu if a.site=='CMU' else ga)(src)
                if hz!=r['hz'] or [bool(k) for k in ids]!=r['available']:raise ValueError('Different marker definitions or sample rate')
                items={'xyz':x}
            temp=out.with_suffix('.staged')
            with temp.open('wb') as f:np.savez_compressed(f,**items)
            if sha(temp)!=r['prepared']:raise ValueError('Prepared bytes differ for '+r['clip']+'. Check the source and numerical environment.')
            temp.replace(out)
        manifest=dest/'manifest.json'
        if manifest.exists() and read(manifest)!=rows:
            prior=read(manifest)
            if not a.include_check or prior!=[r for r in rows if r['role']!='check']:raise ValueError('Source manifest differs')
            temp=dest/'manifest.added.json';write(temp,rows);temp.replace(manifest)
        else:write(manifest,rows)
        print(a.site,len(rows),'verified source recordings')
    finally:
        if archive is not None:archive.close()
if __name__=='__main__':
    from support import lock
    with lock('prepare-'+(sys.argv[1] if len(sys.argv)>1 and sys.argv[1] in ('CMU','Georgia','Overground') else 'help')):main()
