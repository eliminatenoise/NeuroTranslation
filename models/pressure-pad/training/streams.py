from collections import defaultdict
import numpy as np
from study import H,read,sha
LEADS=(0,1,3)
MODES=["image","pressure","both"]

class Bank:
    def __init__(self,roles,kind='aligned'):
        source=read(H/'model/INTAKE.json')['entries']
        self.records=[];images=[];grids=[];elapsed=[];speed=[];valids=[];self.rows=[];starts=[]
        idx=0
        for r in source:
            if r['role'] not in roles:continue
            raw=H/'records'/(r['id']+'.npz')
            if sha(raw)!=r['prepared_sha256']:raise ValueError('Training file differs: '+r['id'])
            with np.load(raw,allow_pickle=False)as f:
                clock=f['clock'];grid=f['grid_N'].reshape(-1,40).astype('f4')
                sums=grid.sum(1);good=np.isfinite(sums)&np.isfinite(f['total_N'])
                assert np.allclose(sums[good],f['total_N'][good],rtol=2.e-5,atol=2.e-5)
                for view in r['views']:
                    n=len(clock);x=f['image_'+kind];v=f['change_'+kind]
                    ok=f[f'v{view}_valid'] if f'v{view}_valid' in f else np.ones(n,bool)
                    assert len(x)==len(grid)==len(v)==len(ok)
                    group=len(self.records)
                    self.records.append({'id':r['id'],'person':r['person'],'task':r['task'],'side':r['side'],'role':r['role'],'view':view,'start':idx,'length':n})
                    images.append(x);grids.append(grid);speed.append(v);elapsed.append(clock-clock[0]);valids.append(ok);starts.append(idx)
                    for t in range(3,n):
                        if np.max(abs(np.diff(clock[t-3:t+1])-1/3))>.015:continue
                        leads=[]
                        for lead in LEADS:
                            z=t+lead
                            leads.append(idx+z if z<n and abs(clock[z]-clock[t]-lead/3)<.02 and np.isfinite(grid[z]).all() else -1)
                        if any(z>=0 for z in leads):self.rows.append([group,t,idx+t,*leads,int(np.all(ok[t-3:t+1])),int(np.isfinite(grid[t-3:t+1]).all())])
                    idx+=n
        if not self.rows:raise ValueError('No matched forecasting windows for '+str(roles))
        self.rows=np.asarray(self.rows,dtype='i8');self.x=np.concatenate(images);self.grid=np.concatenate(grids);self.elapsed=np.concatenate(elapsed)
        self.speed=np.concatenate(speed);self.valid=np.concatenate(valids);n=len(self.rows);weights=np.zeros(n)
        groups=defaultdict(list)
        for i,r in enumerate(self.records):groups[r['person']].append(i)
        for person,indices in groups.items():
            for i in indices:
                m=self.rows[:,0]==i;weights[m]=1/(len(groups)*len(indices)*max(1,m.sum()))
        self.weights=weights/weights.sum()
    def batch(self,idx):
        row=self.rows[idx];times=row[:,2,None]+np.arange(-3,1);future=row[:,3:6]
        target=self.grid[np.maximum(0,future)].copy();target[future<0]=np.nan
        image=self.x[times].copy();image[:,0,:,10]=0.
        return image,self.grid[times],target
    def select(self,mode):
        return np.flatnonzero((self.rows[:,6].astype(bool) if mode!=1 else True)&(self.rows[:,7].astype(bool) if mode!=0 else True))
    def targets(self):return self.batch_targets(self.rows[:,3:6])
    def batch_targets(self,future):
        targets=self.grid[np.maximum(future,0)].copy();targets[future<0]=np.nan;return targets
