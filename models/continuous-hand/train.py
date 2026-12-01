"""Prepare verified NinaPro recordings and fit the hand attention model."""
import argparse
from pathlib import Path
import os,subprocess,sys
HERE=Path(__file__).resolve().parent;TRAIN=HERE/'training'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=('prepare','fit'))
    p.add_argument('--cache',type=Path,default=TRAIN/'data');p.add_argument('--archive-root',type=Path)
    p.add_argument('--fetch',action='store_true');p.add_argument('--keep-downloads',action='store_true')
    p.add_argument('--db',type=int,choices=(1,2,5));p.add_argument('--participant',type=int)
    p.add_argument('--variant',default='inherited',choices=('inherited','joint','db1','old','pooled','more-motion','force','autoregressive'));p.add_argument('--threads',type=int,default=3)
    a=p.parse_args()
    if a.threads<1:p.error('Choose a positive thread count.')
    if a.participant and not a.db:p.error('Use --db when selecting one participant.')
    cache=a.cache.expanduser().resolve();env={**os.environ,'HAND_DATA':str(cache),'OMP_NUM_THREADS':str(a.threads),'OPENBLAS_NUM_THREADS':str(a.threads),'MKL_NUM_THREADS':str(a.threads)}
    def call(path,*args):subprocess.run([sys.executable,'-B',TRAIN/path,*args],env=env,check=True)
    if a.step=='fit':
        if a.db or a.participant:p.error('The fit uses the full registered training and development split for the variant.')
        out=TRAIN/'model/fits'/a.variant
        if not (out/'FIT.json').exists():call('model/train.py',a.variant)
        call('assessment/select_fit.py',a.variant);print('Saved selection in',out)
    else:
        args=['--archives',str((a.archive_root or cache/'raw').expanduser().resolve())]
        if a.db:args+=['--db',str(a.db)]
        if a.participant:args+=['--participant',str(a.participant)]
        if a.fetch:args+=['--fetch']
        if a.keep_downloads:args+=['--keep-downloads']
        call('source/prepare.py',*args)
if __name__=='__main__':main()
