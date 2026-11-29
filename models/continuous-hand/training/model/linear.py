"""Fit simple time-forward forecasts and stream-specific physical baselines with development-only choices."""
from pathlib import Path
import argparse
import warnings
import numpy as np
from records import H,SEED,LEADS,MODES,PIP,OUTS,load_streams,flags,group_stat,save,read,sha
HERE=H/'model/linear';PENALTIES=(.01,.1,1.)
DAMP=np.asarray([.6,.4,.2],'f4')

def pick(stream,limit):
    ids=stream.issues()
    if len(ids)<=limit:return ids
    rng=np.random.default_rng(SEED+stream.db*10000+stream.person*53+stream.ex)
    return np.asarray([chunk[rng.integers(len(chunk))] for chunk in np.array_split(ids,limit)],'i4')

def slope(s,ids,window=2):
    return np.nan_to_num((s.data[ids]-s.data[ids-window])/window)[:,None,:]*LEADS[None,:,None]

def supported(s,mode):
    f=flags(mode)
    if mode=='middle' and s.kind=='force':return False
    return bool(f[0] or (s.has_emg and f[1]) or (s.has_acc and f[2]))

def initial(s,ids,mode):
    z=(slope(s,ids)*DAMP[None,:,None]).astype('f4')
    if not flags(mode)[0]:return np.zeros_like(z)
    if mode=='middle':
        z[:,:,np.array(sorted(set(range(18))-set(PIP)))]=0
    return z

def matrix(s,ids,mode):
    x=s.features(ids,mode)
    ch=PIP if mode=='middle' else OUTS[s.kind]
    pieces=[]
    if flags(mode)[0]:
        steps=x[:,:,18+ch];rel=x[:,:,ch]
        pieces+=[steps[:,-1],steps[:,-3:].mean(1),steps.mean(1),rel[:,0],rel[:,2]-2*rel[:,4]+rel[:,6],
                 x[:,-1,36+ch]]
    if flags(mode)[1]:
        el=x[:,:,54:77];pieces+=[el[:,-1],el[:,-3:].mean(1),el.mean(1),el[:,-1]-el[:,0]]
    if flags(mode)[2]:
        a=x[:,:,77:82];pieces+=[a[:,-1],a.mean(1),a[:,-1]-a[:,0]]
    return np.column_stack((np.ones(len(x)),*pieces)).astype('f8')
def weights_for(files):
    src={}
    for s in files:src[s.db]=src.get(s.db,0)+1
    return {id(s):1/(len(src)*src[s.db]) for s in files}
def fit_ridge(records,kind,mode):
    files=[s for s in records if s.kind==kind and supported(s,mode)]
    if not files:return None
    weights=weights_for(files);outs=OUTS[kind];coords=[]
    stat=None
    for s in files:
        ids=pick(s,2048)
        data=matrix(s,ids,mode);target=(s.answers(ids)-initial(s,ids,mode))[:,:,outs].reshape(len(ids),-1)
        k=data.shape[1];o=target.shape[1]
        if stat is None:stat=[np.zeros((o,k,k),'f8'),np.zeros((o,k),'f8'),np.zeros(o,'f8')]
        G,b,mass=stat
        # Most targets share one availability vector; group those matrix products.
        sets={}
        for j in range(o):
            good=np.isfinite(target[:,j])
            if good.any():sets.setdefault(np.packbits(good).tobytes(),[]).append(j)
        for columns in sets.values():
            valid=np.isfinite(target[:,columns[0]]);ww=weights[id(s)]/valid.sum();v=data[valid]
            xx=v.T@v*ww;xy=(v.T@target[np.ix_(valid,columns)]*ww).T
            G[columns]+=xx;b[columns]+=xy;mass[columns]+=weights[id(s)]
        coords.append([s.db,s.person,s.ex,len(ids)])
    params={}
    for penalty in PENALTIES:
        coef=np.zeros_like(stat[1])
        for j,(g,r,m) in enumerate(zip(*stat,strict=True)):
            if not m:continue
            mean=g[0]/m;variance=np.maximum(np.diag(g)/m-mean**2,.002)
            reg=penalty*np.diag(variance);reg[0,0]=1.e-8
            coef[j]=np.linalg.solve(g/m+reg,r/m)
        params[penalty]=coef.T.copy()
    return params,coords

def predict(s,ids,mode,coef):
    ans=initial(s,ids,mode);ch=OUTS[s.kind]
    ans[:,:,ch]+=(matrix(s,ids,mode)@coef).reshape(len(ids),3,len(ch)).astype('f4')
    return ans
def error_time(y,v,kind):
    ch=PIP if kind=='motion' else OUTS['force'];diff=np.abs(y[:,:,ch].astype('f8')-v[:,:,ch]);ct=np.isfinite(diff).sum(2)
    avg=np.divide(np.nansum(diff,axis=2),ct,out=np.full(ct.shape,np.nan),where=ct>0)
    return np.nanmean(avg,axis=0)
def avg_cohorts(r):
    g=group_stat(r);return np.mean([x['value'] for x in g.values()])
def run(scope):
    dbs=(1,5) if scope=='old' else (1,5,2)
    fit=load_streams('fit',dbs);dev=load_streams('development',dbs)
    dest=HERE/scope;dest.mkdir(exist_ok=True,parents=True)
    if (dest/'FIT.json').exists():raise ValueError('Completed baseline fit')
    bank={};choice={};vel={}
    for kind in ('motion','force'):
        d=[s for s in dev if s.kind==kind]
        if not d:continue
        candidates={}
        for w in (1,2,4,7):
            for a in (0,.2,.4,.6,.8,1.0,1.2):
                items=[[],[],[]]
                for s in d:
                    ids=pick(s,1536);err=error_time(s.answers(ids),slope(s,ids,w)*a,kind)
                    for k in range(3):items[k].append((s.db,s.person,s.ex,float(err[k])))
                candidates[w,a]=[float(avg_cohorts(v)) for v in items]
        vel[kind]=[list(min(candidates,key=lambda p:(candidates[p][k],p[0],p[1]))) for k in range(3)]
        for mode in MODES:
            candidate=fit_ridge(fit,kind,mode)
            if candidate is None:continue
            reg,rows=candidate;scores={}
            for pen,coef in reg.items():
                values=[]
                for s in d:
                    if not supported(s,mode):continue
                    ix=pick(s,1536);e=error_time(s.answers(ix),predict(s,ix,mode,coef),kind)
                    values.append((s.db,s.person,s.ex,float(e[1])))
                scores[pen]=float(avg_cohorts(values))
            best=min(scores,key=lambda p:scores[p]);key=kind+'_'+mode
            bank[key]=reg[best];choice[key]={'penalty':best,'development':scores,'fit_rows':rows}
            print(scope,key,round(scores[best],4),flush=True)
    target=dest/'ridge.npz';np.savez_compressed(target,**bank)
    save(dest/'FIT.json',{'scope':scope,'coefficients':sha(target),'ridge':choice,'physical_window_and_damping':vel,'data_sources':dbs,
            'training':'Up to 2048 time-stratified grid issues per fitting file; equal source, person (one force or two movement files), exercise weight. Normalize by per-feature training variance via a generalized ridge penalty. Hold independent later measurements for assessment.'})
def physical_forecast(s,ids,settings):
    out=np.stack([slope(s,ids,int(w))[:,h]*a for h,(w,a) in enumerate(settings[s.kind])],axis=1)
    return out.astype('f4')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('scope',choices=('old','pooled'));run(a.parse_args().scope)
