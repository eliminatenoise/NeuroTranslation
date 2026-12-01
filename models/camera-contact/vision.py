import numpy as np
import torch
from torch.nn import functional as F

def patches(rgb):
    """Six statistics in each of 8×6 spatial cells. Values depend only on this image."""
    def group(x):
        return x.reshape(len(x),6,9,8,12,-1).mean(axis=(2,4))
    results=[]
    for a in range(0,len(rgb),128):
        x=rgb[a:a+128].astype('f4')/255.;y=x@np.array([.299,.587,.114],'f4')
        mean=group(y[...,None]);std=np.sqrt(np.maximum(0,group(y[...,None]**2)-mean**2))
        dx=np.abs(np.diff(y,axis=2,append=y[:,:,-1:]))
        dy=np.abs(np.diff(y,axis=1,append=y[:,-1:,:]))
        results.append(np.concatenate([group(x),std,group(dx[...,None]),group(dy[...,None])],axis=3).reshape(len(x),288))
    return np.concatenate(results)
@torch.inference_mode()
def embed(model,cfg,frames,shape):
    x=torch.from_numpy(np.ascontiguousarray(frames)).permute(0,3,1,2).to(torch.float32)/255
    x=F.interpolate(x,size=shape,mode='bicubic',align_corners=False,antialias=True).clamp(0,1)
    x=(x-torch.tensor(cfg['image_mean'])[None,:,None,None])/torch.tensor(cfg['image_std'])[None,:,None,None]
    tokens=model(pixel_values=x).last_hidden_state
    patches=tokens[:,1:].reshape(len(x),shape[0]//14,shape[1]//14,-1)
    # Spatial halves preserve coarse lateral information as well as global appearance.
    middle=patches.shape[2]//2
    return torch.stack([tokens[:,0],patches[:,:,:middle].mean((1,2)),patches[:,:,middle:].mean((1,2))],1).numpy()
