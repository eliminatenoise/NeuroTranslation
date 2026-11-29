import numpy as np
C=22
TRI=np.triu_indices(C)

def unpack(a):
    v=np.empty((*a.shape[:-1],C,C),np.float64)
    v[...,TRI[0],TRI[1]]=a;v[...,TRI[1],TRI[0]]=a
    return v

def spect(a,h,baseline=False):
    if baseline:
        pre=a[:,:4];return np.concatenate((pre.mean(1),pre[:,2:].mean(1)-pre[:,:2].mean(1)),axis=1).reshape(len(a),-1)
    pre=a[:,:4].mean(1);post=a[:,4:4+2*h]
    half=post.shape[1]//2
    return np.concatenate((post.mean(1)-pre,post[:,half:].mean(1)-post[:,:half].mean(1)),axis=1).reshape(len(a),-1)

def cov_features(d,ix,h,method,projection):
    later=unpack(d['cov'][ix,h]);earlier=unpack(d['cov'][ix,0])
    def features(cov):
        if method=='csp':
            variances=np.einsum('bif,nbij,bjf->nbf',projection,cov,projection,optimize=True)
            return np.log(np.maximum(variances,1e-10)).reshape(len(ix),-1)
        data=.9*cov+.1*np.eye(C)/C
        norm=projection[None]@data@projection[None]
        vals,vecs=np.linalg.eigh(norm)
        matrix=(vecs*np.log(np.maximum(vals,1.e-9))[...,None,:])@vecs.swapaxes(-1,-2)
        upper=matrix[...,TRI[0],TRI[1]]
        upper*=np.where(TRI[0]==TRI[1],1.,np.sqrt(2))
        return upper.reshape(len(ix),-1)
    post=features(later)
    pre=features(earlier)
    return np.concatenate((post,post-pre),axis=1)
