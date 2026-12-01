"""Choose a newly trained hand forecast using development participants only."""
from itertools import combinations_with_replacement
from pathlib import Path
import sys
import numpy as np
from data import HERE,MODES,load,read,save,sha,select,anchor,fast_risk

def main(scope):
    paths=[HERE/'attention'/(scope+'-fresh')]
    if scope=='all':paths.append(HERE/'attention/all-inherited')
    rows=[(read(f/'FIT.json'),f) for f in paths]
    chosen,folder=min(rows,key=lambda v:v[0]['results'][str(v[0]['depth'])][0])
    linear=HERE/'linear'/scope;fit=read(linear/'FIT.json')
    d=load('development');known=fit['known']
    if scope=='unseen':d=select(d,np.isin(d['key'][:,4],read(HERE/'UNSEEN-MOVEMENTS.json')['unseen_development']))
    weights={}
    with np.load(linear/'development.npz') as l,np.load(folder/'development.npz') as c,np.load(linear/'template.npz') as t:
        if not np.array_equal(d['key'],l['key']) or not np.array_equal(d['key'],c['key']):raise ValueError('Development recordings differ')
        for mode in MODES:
            components=[l[mode],c[mode],anchor(d,t['values'],mode,known),np.zeros_like(c[mode])]
            candidates=[]
            for pick in combinations_with_replacement(range(4),4):
                w=[pick.count(i)/4 for i in range(4)]
                pred=sum(v*weight for v,weight in zip(components,w) if weight)
                candidates.append((fast_risk(d,pred),w))
            weights[mode]=min(candidates)[1]
    weight=folder/f"depth-{chosen['depth']}.safetensors"
    save(HERE/('chosen-'+scope+'.json'),{'scope':scope,'known':known,'depth':chosen['depth'],'blend':weights,'damping':fit['damping'],
        'attention_file':str(weight.relative_to(HERE)),'attention_sha256':sha(weight),'template_sha256':sha(linear/'template.npz')})
if __name__=='__main__':main(sys.argv[1])
