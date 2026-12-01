"""Create paired training and held-source examples without putting future information in the inputs."""
from collections import Counter
from hashlib import sha256
import sys
from pathlib import Path
import warnings
import numpy as np
from support import S,read,write,sha
from pose_features import features, LEAD

def entries(site,part):
    rows=read(S/'prepared'/site/'manifest.json')
    return [(S/'prepared'/site/r['file'],r) for r in rows if (r['role']=='check')==(part=='check')]

def interpolate(x,at):
    lower=np.floor(at).astype(int);upper=np.minimum(lower+1,len(x)-1);frac=(at-lower)[:,:,None,None]
    return np.where(frac<1e-8,x[lower],(1-frac)*x[lower]+frac*x[upper])

def encode(path,r,n):
    assert sha(path)==r['prepared']
    with np.load(path) as z:
        xyz=z['xyz'].astype(float)
        rms=z['rms_volts'] if 'rms_volts' in z else None
    rng=np.random.default_rng(int.from_bytes(sha256(('spatial-1/'+r['site']+'/'+r['clip']).encode()).digest()[:8],'little'))
    hz=r['hz'];lo=int(np.ceil(.30*hz));hi=len(xyz)-int(np.ceil(LEAD*hz))-1
    if hi<=lo:return None
    available=np.flatnonzero(r['available'])
    if len(available)<3:return None
    joints=np.resize(available,n);rng.shuffle(joints);frame=rng.integers(lo,hi,n)
    gaps=rng.uniform(1/53,1/17,(n,4))
    ts=np.column_stack((-np.cumsum(gaps[:,::-1],axis=1)[:,::-1],np.zeros(n)))
    at=frame[:,None]+np.column_stack((ts,np.full(n,LEAD)))*hz
    pos=interpolate(xyz,at);original=pos[:,:5]
    # The final point of the five is the integer issue frame. Earlier pose interpolation stays within that past.
    assert (np.ceil(at[:,:5]-1e-8)<=frame[:,None]).all()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        center=np.nanmean(original[:,-1],axis=1)
        scale=np.sqrt(np.nanmean(((original[:,-1]-center[:,None])**2).sum(-1),axis=1))
    noisy=np.arange(n)%2==1
    bias=rng.normal(size=(n,1,12,3))*.025
    noise=rng.normal(size=original.shape)*rng.uniform(.004,.045,(n,1,1,1))
    for t in range(1,5):noise[:,t]=.65*noise[:,t-1]+np.sqrt(1-.65**2)*noise[:,t]
    observed=original+(bias+noise)*(scale*noisy)[:,None,None,None]
    dropped=(rng.random((n,5,12))<.07)&noisy[:,None,None];observed[dropped]=np.nan
    f,v,radius,origin,safe=features(observed,ts,joints)
    idx=np.arange(n);target=pos[:,-1][idx,joints]
    y=(target-original[:,-1][idx,joints])/radius[:,None]
    end=(target-origin)/radius[:,None];safe&=np.isfinite(y).all(1)&np.isfinite(end).all(1)
    if rms is None:ms=np.full((n,5,8),np.nan,np.float32)
    else:ms=rms[np.floor(at[:,:5]+1e-8).astype(int)]
    return {k:np.asarray(value[safe],dtype=typ) for k,value,typ in
            [('f',f,np.float32),('v',v,np.float32),('y',y,np.float32),('endpoint',end,np.float32),('joint',joints,np.int8),
             ('rms',ms,np.float32),('radius',radius,np.float32),('noisy',noisy,bool),('issue',frame,np.int32)]}

def main(site,part):
    marker=S/f'WINDOWS-{site}-{part}.json'
    if marker.is_file():
        old=read(marker)
        assert old['implementation']==sha(__file__) and all(sha(S/'examples'/r['file'])==r['sha256'] for r in old['archives'].values())
        return
    rows=entries(site,part);meta={};counts=[]
    if site=='Overground' and part=='source':
        sig=[]
        for path,r in rows:
            if r['role']=='fit':
                with np.load(path) as z:sig.append(z['rms_volts'][::4])
        all_rms=np.concatenate(sig);v=np.nanmedian(np.where(all_rms>0,all_rms,np.nan),axis=0)
        assert np.isfinite(v).all() and (v>0).all()
        write(S/'MUSCLE-SCALE.json',dict(median_volts=v.tolist(),scope='Every fourth available time in fitting participant recordings only',
            participants=len({r['group'] for _,r in rows if r['role']=='fit'})))
    destination=S/'examples';destination.mkdir(exist_ok=True)
    for role in (['check'] if part=='check' else ['fit','tune']):
        selected=[(p,r) for p,r in rows if r['role']==role]
        chunks=[]
        for idx,(path,r) in enumerate(selected):
            n={'CMU':768,'Georgia':5472,'Overground':208}[site]
            d=encode(path,r,n)
            if d is None or not len(d['joint']):continue
            amount=len(d['joint']);d['clip']=np.full(amount,idx,np.int32)
            chunks.append(d);counts.append(dict(role=role,clip=r['clip'],group=r['group'],condition=r.get('condition','all'),count=amount,idx=idx))
        packet=destination/f'{site}-{role}.npz'
        with packet.with_suffix('.tmp').open('wb') as f:np.savez_compressed(f,**{k:np.concatenate([v[k] for v in chunks]) for k in chunks[0]})
        packet.with_suffix('.tmp').replace(packet)
        meta[role]=dict(file=packet.name,sha256=sha(packet),rows=sum(len(v['joint']) for v in chunks))
    write(S/f'WINDOWS-{site}-{part}.json',dict(protocol=sha(S/'PROTOCOL.json'),implementation=sha(__file__),archives=meta,clips=counts))
    print(site,part,{k:v['rows'] for k,v in meta.items()})
if __name__=='__main__':
    from support import lock
    if len(sys.argv)!=3 or sys.argv[1] not in ('CMU','Georgia','Overground') or sys.argv[2] not in ('source','check'):raise SystemExit('Supply the site and source or check.')
    with lock('windows-'+sys.argv[1]+'-'+sys.argv[2]):main(*sys.argv[1:])
