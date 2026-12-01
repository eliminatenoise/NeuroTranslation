"""Triangulate two synchronized pixel tracks into the metric coordinate frame of their calibration."""
from dataclasses import dataclass
import numpy as np

@dataclass
class Camera:
    intrinsic: np.ndarray
    radial: np.ndarray
    rotation: np.ndarray
    translation: np.ndarray
    pixel_scale: float=1.
    pixel_origin: float=0.

    def __post_init__(self):
        self.intrinsic=np.asarray(self.intrinsic,dtype=float)
        self.rotation=np.asarray(self.rotation,dtype=float)
        self.translation=np.asarray(self.translation,dtype=float).reshape(3)
        self.radial=np.asarray(self.radial,dtype=float).reshape(2)
        if self.intrinsic.shape!=(3,3) or self.rotation.shape!=(3,3) or not all(np.isfinite(a).all() for a in
            (self.intrinsic,self.rotation,self.translation,self.radial,self.pixel_scale,self.pixel_origin)):
            raise ValueError('Expected finite calibration values')
        if self.pixel_scale<=0 or np.max(abs(self.rotation.T@self.rotation-np.eye(3)))>1e-6 or abs(np.linalg.det(self.rotation)-1)>1e-6:
            raise ValueError('Expected positive pixel scale and a proper camera rotation')
        self.inverse=np.linalg.inv(self.intrinsic)
        self.center=-self.translation@self.rotation.T

    def project(self,xyz):
        cam=np.asarray(xyz,dtype=float)@self.rotation+self.translation
        z=cam[...,2];good=np.isfinite(cam).all(-1)&(z>0)
        xy=cam[...,:2]/np.where(good,z,1.)[...,None]
        r2=(xy**2).sum(-1);factor=1+self.radial[0]*r2+self.radial[1]*r2*r2
        h=np.concatenate((xy*factor[...,None],np.ones_like(z)[...,None]),-1)
        p=h@self.intrinsic
        out=(p[...,:2]/p[...,2:]-self.pixel_origin)*self.pixel_scale
        return np.where(good[...,None],out,np.nan)

    def rays(self,pixels):
        pixels=np.asarray(pixels,dtype=float)
        xy=pixels/self.pixel_scale+self.pixel_origin
        h=np.concatenate((xy,np.ones_like(xy[...,:1])),-1)@self.inverse
        distorted=h[...,:2]/h[...,2:]
        rd=np.linalg.norm(distorted,axis=-1)
        valid=np.isfinite(rd);r=np.where(valid,rd,0.)
        k1,k2=self.radial
        with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
            for _ in range(8):
                r2=r*r;g=r*(1+k1*r2+k2*r2*r2)-rd
                deriv=1+3*k1*r2+5*k2*r2*r2
                r-=g/np.where(abs(deriv)>1e-12,deriv,np.nan)
            valid&=(r>=0)&(abs(r*(1+k1*r*r+k2*r**4)-rd)<1e-8)
            xy=distorted*np.where(rd>1e-14,r/np.maximum(rd,1e-14),1.)[...,None]
        vec=np.concatenate((xy,np.ones_like(xy[...,:1])),-1)@self.rotation.T
        vec/=np.linalg.norm(vec,axis=-1,keepdims=True)
        return np.where(valid[...,None],vec,np.nan)

def reconstruct(p1,p2,c1,c2,max_error_px=12.,min_angle_degrees=2.):
    """Return the midpoint of the two closest ray points, validity and maximum reprojection residual."""
    a=c1.rays(p1);b=c2.rays(p2);w=c1.center-c2.center
    cosine=(a*b).sum(-1);den=1.-cosine**2
    good=np.isfinite(den)&(den>=np.sin(np.deg2rad(min_angle_degrees))**2)
    d=a@w;e=b@w
    den=np.where(good,den,1.)
    t=(cosine*e-d)/den;u=(e-cosine*d)/den
    xyz=(c1.center+a*t[...,None]+c2.center+b*u[...,None])*.5
    error=np.maximum(np.linalg.norm(c1.project(xyz)-p1,axis=-1),np.linalg.norm(c2.project(xyz)-p2,axis=-1))
    good&=(t>0)&(u>0)&np.isfinite(error)&(error<=max_error_px)
    return np.where(good[...,None],xyz,np.nan),good,error

def demo_cameras():
    # Two illustrative, calibrated 640 by 480 cameras. World axes are in millimetres.
    center=np.array([0.,0.,900.]);ks=np.array([[650.,0.,0.],[0.,650.,0.],[320.,240.,1.]])
    cameras=[]
    for origin in ([-2600.,-3200.,1500.],[2500.,-2900.,1650.]):
        o=np.asarray(origin);forward=center-o;forward/=np.linalg.norm(forward)
        right=np.cross(forward,[0.,0.,1.]);right/=np.linalg.norm(right)
        down=np.cross(forward,right);rot=np.column_stack((right,down,forward))
        cameras.append(Camera(ks,[.015,-.003],rot,-o@rot))
    return cameras
