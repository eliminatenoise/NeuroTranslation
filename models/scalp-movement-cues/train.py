"""Refit the temporal and covariance-space methods on the published participant split."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--work',required=True,type=Path)
    parser.add_argument('--method',choices=('all','pooled','fists','bilateral','execution','full','common','csp','tangent'),default='all')
    parser.add_argument('--threads',type=int,default=4);a=parser.parse_args()
    if a.threads<1:parser.error('Thread count must be positive.')
    work=a.work.resolve();fit=work/'fit';fit.mkdir(exist_ok=True)
    expected=json.loads((ROOT/'training/PROTOCOL.json').read_text())['roles']
    ready={v['person'] for v in json.loads((work/'source/physionet-features.json').read_text())['records']}
    if not set(expected['fit']+expected['development'])<=ready:parser.error('Prepare all fitting and development participants before training.')
    shutil.copy2(ROOT/'training/PROTOCOL.json',work/'PROTOCOL.json');shutil.copy2(ROOT/'training/SELECTION-RULES.json',fit/'SELECTION-RULES.json')
    env=dict(os.environ,NEUROTRANSLATE_CUE_WORK=str(work),OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS=str(a.threads))
    def run(file,*args):subprocess.run([sys.executable,'-B',str(ROOT/'training'/file),*args],env=env,check=True)
    if a.method=='all':
        run('linear.py','common','full','central','outer','pre','csp','tangent')
        for name in ('pooled','full','fists','bilateral','execution'):run('attention.py',name,'--threads',str(a.threads))
        run('choose.py')
        run('pack.py')
    elif a.method in ('common','csp','tangent'):run('linear.py',a.method)
    else:run('attention.py',a.method,'--threads',str(a.threads))
if __name__=='__main__':main()
