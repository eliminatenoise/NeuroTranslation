"""Forecast spatial movement from pose history, with optional paired muscle measurements."""
import numpy as np
import torch
from torch import nn
from camera_model import CameraMotion

MUSCLES=('right tibialis anterior','right soleus','right medial gastrocnemius','right vastus medialis',
         'right rectus femoris','right semitendinosus','right gluteus maximus','right gluteus medius')

def muscle_features(rms_volts, median_volts, joint):
    valid=np.isfinite(rms_volts)&(rms_volts>=0)
    values=np.log1p(np.where(valid,rms_volts,0.)/np.asarray(median_volts)[None,None,:])
    side=np.where(np.asarray(joint)%2==1,1.,-1.)[:,None]*valid.any(2)
    return np.concatenate((np.minimum(values,8.),valid,side[:,:,None]),axis=-1).astype('float32')

class SpatialMotion(CameraMotion):
    def __init__(self,ridge,width=32):
        super().__init__(ridge,width)
        self.muscle_projection=nn.Linear(17,width,bias=False)
        nn.init.zeros_(self.muscle_projection.weight)

    def forward(self,features,vectors,joint,muscle=None):
        hidden=self.input(features)
        if muscle is not None:hidden=hidden+self.muscle_projection(muscle)
        for block in self.blocks:hidden=block(hidden)
        coefficients=self.ridge[joint//2]+.75*torch.tanh(self.gains(self.norm(hidden)))
        return (coefficients.unsqueeze(-1)*vectors).sum((1,2))
