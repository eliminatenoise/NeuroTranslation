"""Select models and user-calibration settings on development participants before any held scores."""
from itertools import product
import time
import numpy as np
from common import HERE,H,CONDITIONS,load_role,eligible,balanced_weights,metrics,by_condition,average,save,sha
from adapt import BUDGETS,OPTIONS,calibrated,fit_projection

def pfile(group,name):
    with np.load(HERE/group/(name+'-dev.npz')) as f:return f['p']
def main():
    d=load_role('development',['common']);f=load_role('fit',['common'])
    model={n:pfile('linear',n) for n in ('common','csp','tangent','central','outer','pre','full')}
    model['pooled']=pfile('attention','pooled');model['wide_montage']=pfile('attention','full')
    model['specialists']=np.where((d['family']==0)[:,None],pfile('attention','fists'),pfile('attention','bilateral'))
    names=['common','csp','tangent','pooled','specialists']
    valid=eligible(d,2);ys=d['y'][valid];group=d['person'][valid];kind=d['kind'][valid];w=np.zeros(len(ys))
    for c in range(4):w[kind==c]=balanced_weights(group[kind==c],ys[kind==c])/4
    mat=np.column_stack([model[n][valid,1] for n in names]);grids=[]
    for counts in product(range(5),repeat=len(names)):
        if sum(counts)!=4:continue
        weights=np.asarray(counts)/4;score=mat@weights
        nll=float(-w@(ys*np.log(score)+(1-ys)*np.log1p(-score)))
        acc=float(w@np.where(score==.5,.5,(score>.5)==ys))
        grids.append((nll,-acc,np.count_nonzero(weights),weights.tolist()))
    best=min(grids);weights={n:v for n,v in zip(names,best[3]) if v}
    base=sum(model[n]*v for n,v in weights.items());model['mixture']=base
    bank=fit_projection(f);np.savez_compressed(HERE/'calibration.npz',**bank)
    possible={b:OPTIONS for b in BUDGETS}
    support=np.where(d['repeat']==0,d['y'],-1)
    scores,counts=calibrated(d,base,support,bank,possible);selection={};cal={}
    for b,entries in scores.items():
        mask=valid&(d['repeat']>0);q={}
        for name,p in entries.items():
            summary=[metrics(d['y'][mask&(d['kind']==c)],d['person'][mask&(d['kind']==c)],p[mask&(d['kind']==c),1])['mean'] for c in range(4)]
            q[name]={m:float(np.mean([s[m] for s in summary])) for m in summary[0]}
        selection[b]=min(q,key=lambda n:(q[n]['log_loss'],-q[n]['balanced_accuracy'],n!='fixed'));cal[b]=q
    stats={n:{str(h):by_condition(d,p[:,h-1],h) for h in (1,2,3)} for n,p in model.items()}
    save(HERE/'CHOICE.json',{'validity':'Development participants only. The 21 PhysioNet people and 9 Graz people are held.',
      'grid_steps':.25,'weights':weights,'calibration':selection,'calibration_projection':sha(HERE/'calibration.npz'),'calibration_grid':cal,
      'development_summary':{n:{q:s['mean'] for q,s in table['2'].items()} for n,table in stats.items()},
      'coefficients':{n:sha(HERE/'linear'/(n+'.npz')) for n in ('pre','outer','central','full',*names[:3])},
      'attention':{n:sha(HERE/'attention'/(n+'.safetensors')) for n in ('pooled','full','fists','bilateral','execution')},
      'protocol':sha(H/'PROTOCOL.json'),'selection_rule':sha(HERE/'SELECTION-RULES.json')})
    print('development',weights,selection,round(best[0],4),flush=True)
if __name__=='__main__':main()
