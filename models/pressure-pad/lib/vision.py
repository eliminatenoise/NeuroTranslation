import numpy as np
import torch
from torch.nn import functional as F
WIDTH,HEIGHT=196,112

def positions(rows,cols):
    x=.1+.8*(np.arange(cols)+.5)/cols;y=.1+.8*(np.arange(rows)+.5)/rows
    xx,yy=np.meshgrid(x,y);return torch.from_numpy((2*np.stack([xx,yy],-1)-1).astype('f4'))

@torch.inference_mode()
def descriptors(net,images,cfg):
    if images.ndim!=4 or images.shape[1:]!=(HEIGHT,WIDTH,3) or images.dtype!=np.uint8:raise ValueError('Fixed input must be RGB at 196×112 pixels.')
    x=torch.from_numpy(np.ascontiguousarray(images)).permute(0,3,1,2).float()/255
    x=(x-torch.tensor(cfg['image_mean'])[None,:,None,None])/torch.tensor(cfg['image_std'])[None,:,None,None]
    v=net(pixel_values=x).last_hidden_state
    patch=v[:,1:].transpose(1,2).reshape(len(x),-1,HEIGHT//14,WIDTH//14)
    local=F.grid_sample(patch,positions(10,16)[None].expand(len(x),-1,-1,-1),align_corners=False)
    reg=F.avg_pool2d(local,2).flatten(2).transpose(1,2)
    return v[:,0].numpy(),reg.contiguous().numpy()

def image_observations(images):
    edges_x=np.rint(WIDTH*(.1+.8*np.linspace(0,1,9))).astype(int)
    edges_y=np.rint(HEIGHT*(.1+.8*np.linspace(0,1,6))).astype(int)
    pixels=images.astype('f4')/255.;gray=pixels@np.array([.299,.587,.114],'f4')
    dx=np.abs(np.diff(gray,axis=2,append=gray[:,:,-1:]));dy=np.abs(np.diff(gray,axis=1,append=gray[:,-1:,:]))
    difference=np.abs(np.diff(gray,axis=0,prepend=gray[:1]))
    parts=[]
    for y1,y2 in zip(edges_y,edges_y[1:]):
        for x1,x2 in zip(edges_x,edges_x[1:]):
            a=pixels[:,y1:y2,x1:x2];g=gray[:,y1:y2,x1:x2]
            feat=np.column_stack([a.mean((1,2)),a.std((1,2)),dx[:,y1:y2,x1:x2].mean((1,2)),dy[:,y1:y2,x1:x2].mean((1,2)),g.min((1,2)),g.max((1,2)),difference[:,y1:y2,x1:x2].mean((1,2))])
            parts.append(feat)
    return np.stack(parts,axis=1).astype('f4')
def project(local,glob,color,p):
    reg=np.clip(((local-p['regional_center'])@p['regional_axes'])/p['regional_sd'],-8,8)
    g=np.clip(((glob-p['global_center'])@p['global_axes'])/p['global_sd'],-8,8)
    c=np.clip((color-p['color_center'])/p['color_sd'],-8,8)
    return np.concatenate([c,reg,np.broadcast_to(g[:,None,:],(len(g),40,g.shape[-1]))],axis=2).astype('f4')

def warp_corners(image,corners):
    import cv2
    corners=np.asarray(corners,dtype='f4')
    if corners.shape!=(4,2) or not np.isfinite(corners).all() or not cv2.isContourConvex(corners) or abs(cv2.contourArea(corners))<4:
        raise ValueError('Four ordered, distinct pad corners must enclose a convex area.')
    height,width=image.shape[:2]
    if height<2 or width<2:raise ValueError('The raw camera image needs at least two rows and two columns.')
    frame=np.float32([[-.5,-.5],[width-.5,-.5],[width-.5,height-.5],[-.5,height-.5]])
    overlap,_=cv2.intersectConvexConvex(corners,frame)
    if not np.isfinite(overlap) or overlap<=0:
        raise ValueError('The projected pressure pad is outside the camera image. Supply a visible pad or withhold the forecast.')
    dest=((np.float32([[1,0],[1,1],[0,1],[0,0]])*.8+.1)*[WIDTH,HEIGHT]-.5).astype('f4')
    aligned=cv2.getPerspectiveTransform(corners.astype('f4'),dest)
    lo=corners.min(0);hi=corners.max(0);gap=(hi-lo)*.125;lo=lo-gap;hi=hi+gap
    src=np.float32([lo,[hi[0],lo[1]],hi,[lo[0],hi[1]]])
    box=cv2.getPerspectiveTransform(src,np.float32([[0,0],[WIDTH-1,0],[WIDTH-1,HEIGHT-1],[0,HEIGHT-1]]))
    return tuple(cv2.warpPerspective(image,m,(WIDTH,HEIGHT),flags=cv2.INTER_LINEAR) for m in (aligned,box))
