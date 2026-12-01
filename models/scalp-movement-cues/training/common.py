from pathlib import Path
import json
import os
import sys
import numpy as np
from scipy.special import expit

from settings import read,save,sha,SEED,split
H=Path(os.environ.get('NEUROTRANSLATE_CUE_WORK','.')).resolve()
HERE=H/'fit'
CACHE=H
ROLE=split()
CONDITIONS=('fist_movement','fist_imagery','hands_feet_movement','hands_feet_imagery')

def load_role(role,keys=None):
    dataset='graz' if role=='external' else 'physionet'
    ids=range(1,10) if role=='external' else ROLE[role]
    proof=read(H/'source'/(dataset+'-features.json'))
    known={r['person']:r for r in proof['records']}
    parts=[]
    default={'common','cov','full','central','outer','valid','person','family','imagery','repeat','run','onset','duration','y','artifact'}
    fields=default if keys is None else set(keys)|{'valid','person','family','imagery','repeat','run','onset','duration','y','artifact'}
    for person in ids:
        if person not in known:continue
        p=CACHE/'features'/dataset/f'{person:03d}.npz'
        if sha(p)!=known[person]['fingerprint']:raise ValueError(f'Prepared participant {person} changed.')
        with np.load(p,allow_pickle=False) as doc:parts.append({k:doc[k] for k in fields if k in doc.files})
    data={k:np.concatenate([d[k] for d in parts]) for k in parts[0]}
    data['kind']=2*data['family']+data['imagery']
    return data

def eligible(d,h):
    return d['valid'][:,:4+2*h].all(1)

def balanced_weights(person,y):
    w=np.zeros(len(y),float)
    for p in np.unique(person):
        which=np.flatnonzero(person==p)
        classes=np.unique(y[which])
        for label in classes:
            idx=which[y[which]==label];w[idx]=1/(len(classes)*len(idx))
    return w/w.sum()

def probabilities(logits):
    return np.clip(expit(logits),1.e-7,1-1.e-7)

def metrics(y,person,p):
    y=np.asarray(y);p=np.clip(p,1.e-7,1-1.e-7);rows={}
    for s in np.unique(person):
        which=person==s;a=y[which];q=p[which];groups=np.unique(a)
        if len(groups)<2:continue
        # Half credit for a probability exactly equal to chance.
        correct=np.where(q==.5,.5,(q>.5)==a)
        loss=-a*np.log(q)-(1-a)*np.log1p(-q)
        out=[float(np.mean([v[a==g].mean() for g in groups])) for v in (correct,loss,(q-a)**2)]
        rows[str(int(s))]={'n':int(which.sum()),'n_first':int((a==0).sum()),'n_second':int((a==1).sum()),
                           'balanced_accuracy':out[0],'log_loss':out[1],'brier':out[2]}
    keys=('balanced_accuracy','log_loss','brier')
    return {'trials':int(len(y)),'people':len(rows),'mean':{k:float(np.mean([v[k] for v in rows.values()])) for k in keys},'per_person':rows}

def by_condition(d,p,h):
    m=eligible(d,h)
    return {CONDITIONS[k]:metrics(d['y'][m&(d['kind']==k)],d['person'][m&(d['kind']==k)],p[m&(d['kind']==k)])
            for k in np.unique(d['kind'][m]) if np.isfinite(p[m&(d['kind']==k)]).all()}

def average(scores,key):
    return float(np.mean([q['mean'][key] for q in scores.values()]))
