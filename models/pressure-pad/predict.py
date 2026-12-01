"""Forecast a normal load on a calibrated pressure pad from four elapsed observations."""
from pathlib import Path
from urllib.request import urlopen
import argparse,hashlib,json,os,sys
import numpy as np
import torch
from safetensors.torch import load_file

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'lib'))
from net import PadNet,values
from vision import descriptors,image_observations,project,warp_corners
from physical import design,apply,direct
MODES=['image','pressure','both']

def check(path,expected):
    with path.open('rb')as stream:found=hashlib.file_digest(stream,'sha256').hexdigest()
    if found!=expected:raise ValueError('File differs from the release manifest: '+path.name)
    return path
def vision_files(manifest,fetch):
    directory=Path(os.environ.get('NEUROTRANSLATE_VISION_DIR',str(ROOT/'vision'))).expanduser()
    for name,info in manifest['vision']['files'].items():
        p=directory/name
        if not p.exists()and fetch:
            directory.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.'+str(os.getpid())+'.part')
            try:
                with urlopen(info['url'],timeout=90)as response,tmp.open('wb')as output:
                    while block:=response.read(1024**2):output.write(block)
                check(tmp,info['sha256']);os.replace(tmp,p)
            finally:tmp.unlink(missing_ok=True)
        if not p.exists():raise ValueError('Use the complete model download or add --fetch-vision for the verified image encoder.')
        check(p,info['sha256'])
    return directory
class Window:
    def __init__(self,image,grid,clock,change):
        self.x=image;self.grid=grid;self.elapsed=clock;self.speed=change
        self.rows=np.array([[0,3,3]],dtype='i8')
class Predictor:
    def __init__(self,root=ROOT,fetch=False):
        self.root=Path(root);self.manifest=json.loads((self.root/'model.json').read_text());self.fetch=fetch
        self.encoder=None;self.visual_cfg=None;self.models={};self.projections={};self.coefficients={};self.controls={}
    def feature_projection(self,edition,kind):
        base=self.root/'editions'/edition;key=(edition,kind)
        if key not in self.projections:
            name='projection-'+kind+'.npz';expected=self.manifest['editions'][edition]['files'][name]
            with np.load(check(base/name,expected),allow_pickle=False)as f:self.projections[key]=dict(f)
        return self.projections[key]
    @torch.inference_mode()
    def make_visual(self,images,edition,kind):
        if self.encoder is None:
            from transformers import Dinov2Model
            folder=vision_files(self.manifest,self.fetch)
            self.encoder=Dinov2Model.from_pretrained(folder,local_files_only=True,attn_implementation='sdpa').to(torch.float32).eval()
            self.visual_cfg=json.loads((folder/'preprocessor_config.json').read_text())
        c=image_observations(images);g,r=descriptors(self.encoder,images,self.visual_cfg)
        return project(r,g,c,self.feature_projection(edition,kind)),c[:,:,10].mean(1)
    def network(self,edition,name,fit_dir):
        profile=self.manifest['editions'][edition]
        if fit_dir:
            directory=Path(fit_dir);cfg=json.loads((directory/'FIT.json').read_text());fname=cfg['weights']
            key=('custom',str(directory.resolve()),cfg['weights_sha256'])
            if cfg['projection']!=profile['files']['projection-'+cfg['kind']+'.npz']:raise ValueError('This fit was trained with a different visual projection. Choose its matching edition.')
            path=directory/fname
        else:
            cfg=profile['networks'][name];path=self.root/'editions'/edition/cfg['file'];key=(edition,name)
        if key not in self.models:
            net=PadNet();net.load_state_dict(load_file(str(check(path,cfg['weights_sha256']))));self.models[key]=net.eval()
        return self.models[key],cfg
    def settings(self,edition,kind):
        key=edition,kind;s=self.manifest['editions'][edition]
        if key not in self.controls:
            n='controls/'+kind+'/FIT.json'
            self.controls[key]=json.loads(check(self.root/'editions'/edition/n,s['files'][n]).read_text())
        return self.controls[key]
    def predict(self,clock,photos,grid,mode='image',edition=None,method='selected',fit_dir=None):
        if mode not in MODES:raise ValueError('Choose image, pressure or both.')
        m=MODES.index(mode);edition=edition or self.manifest['defaults'][mode]
        if edition not in self.manifest['editions']:raise ValueError('Unknown model edition.')
        profile=self.manifest['editions'][edition];clock=np.asarray(clock,'f8')
        if clock.shape!=(4,) or not np.isfinite(clock).all() or clock.min()<0 or np.max(abs(np.diff(clock)-1/3))>.015:
            raise ValueError('Supply four elapsed times in seconds, one third of a second apart.')
        if grid is None and m!=0:raise ValueError('Pressure inputs require four measured arrays of 5 by 8 regional normal forces, in newtons.')
        if m==0:grid=np.zeros((4,40),'f4')
        else:
            grid=np.asarray(grid,'f4')
            if grid.shape not in [(4,5,8),(4,40)] or not np.isfinite(grid).all() or np.any(grid<0):raise ValueError('Supply finite, nonnegative regional forces in newtons.')
            grid=grid.reshape(4,40)
        if fit_dir and method!='selected':raise ValueError('A new fit uses its own trained network.')
        recipe={'custom':1.} if fit_dir else profile['selected'][mode] if method=='selected'else {method:1.}
        def frames_for(kind):
            frames=photos.get(kind) if photos else None
            if frames is None or frames.shape!=(4,112,196,3) or frames.dtype!=np.uint8:
                raise ValueError('Camera inputs require four calibrated RGB frames in each required representation.')
            return frames
        banks={}
        def bank(kind):
            if kind not in banks:
                if m!=1:
                    image,change=self.make_visual(frames_for(kind),edition,kind)
                else:image=np.zeros((4,40,47),'f4');change=np.zeros(4,'f4')
                banks[kind]=Window(image,grid,clock,change)
            return banks[kind]
        result=None;idx=np.array([0])
        with torch.inference_mode():
            for name,weight in recipe.items():
                if name in profile['networks'] or name=='custom':
                    net,cfg=self.network(edition,name,fit_dir);b=bank(cfg['kind']);x=b.x[None].copy()
                    x[:,0,:,10]=0.  # The first of the four RGB frames has no earlier optical observation in this window.
                    if cfg['static']:
                        x=np.repeat(x[:,-1:],4,axis=1);x[:,:,:,10]=0.
                    pred=values(net(torch.from_numpy(x),torch.from_numpy(grid[None]),torch.tensor([m]),cfg['depth'])).numpy()[0]
                elif name=='hold':
                    # A hold needs neither the camera nor any visual feature extraction.
                    b=Window(np.zeros((4,40,47),'f4'),grid,clock,np.zeros(4,'f4'))
                    pred=direct(b,idx,m,'hold',self.settings(edition,'aligned'))[0]
                elif '-linear-' in name:
                    kind,style=name.split('-linear-',1);cfg=self.settings(edition,kind)['fits'].get(mode+'/'+style)
                    if not cfg:raise ValueError('This method does not support the requested inputs.')
                    key=(edition,kind,mode,style)
                    if key not in self.coefficients:
                        path=self.root/'editions'/edition/'controls'/kind/cfg['file']
                        with np.load(check(path,cfg['sha256']),allow_pickle=False)as f:self.coefficients[key]=dict(f)
                    if style in ['time','motion-time']:
                        change=image_observations(frames_for(kind))[:,:,10].mean(1) if style=='motion-time' else np.zeros(4,'f4')
                        current_bank=Window(np.zeros((4,40,47),'f4'),grid,clock,change)
                    else:
                        current_bank=bank(kind)
                    pred=apply(design(current_bank,idx,style,m),self.coefficients[key])[0]
                else:raise ValueError('Choose one of the methods named in model.json.')
                result=weight*pred if result is None else result+weight*pred
        return edition,result
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--file',type=Path,default=ROOT/'example.npz')
    ap.add_argument('--index',type=int,help='Index of the final elapsed row; the default is the last row.')
    ap.add_argument('--mode',choices=MODES,default='image');ap.add_argument('--edition',choices=['strict','expanded'])
    ap.add_argument('--fit-dir',type=Path);ap.add_argument('--method',default='selected');ap.add_argument('--fetch-vision',action='store_true')
    args=ap.parse_args();torch.set_num_threads(max(1,int(os.environ.get('OMP_NUM_THREADS','2'))));torch.set_num_interop_threads(1)
    try:
        model=Predictor(fetch=args.fetch_vision)
        with np.load(args.file,allow_pickle=False)as z:
            time=z['clock_s'];i=len(time)-1 if args.index is None else args.index
            if time.ndim!=1 or not 3<=i<len(time):raise ValueError('Choose at least four existing clock rows.')
            cut=slice(i-3,i+1);grid=None;photos={}
            if 'pad_grid_N' in z and args.mode!='image':
                raw_grid=z['pad_grid_N']
                if len(raw_grid)!=len(time):raise ValueError('Pad and clock lengths differ.')
                grid=raw_grid[cut]
            if args.mode!='pressure' and args.method!='hold':
                if 'rgb'in z and 'corners_xy'in z:
                    rgb=z['rgb'];corners=z['corners_xy']
                    if rgb.ndim!=4 or rgb.shape[-1]!=3 or rgb.dtype!=np.uint8 or len(rgb)!=len(time):raise ValueError('Raw RGB frames must match the clock and use uint8 colour.')
                    if corners.shape==(4,2):corners=np.broadcast_to(corners,(len(time),4,2))
                    if corners.shape!=(len(time),4,2) or not np.isfinite(corners[cut]).all():raise ValueError('Supply four projected pad corners per camera frame.')
                    rect=[warp_corners(im,q)for im,q in zip(rgb[cut],corners[cut])]
                    photos={name:np.stack([v[j]for v in rect])for j,name in enumerate(['aligned','crop'])}
                else:
                    for k in ('aligned','crop'):
                        if k+'_rgb'in z:
                            a=z[k+'_rgb']
                            if len(a)!=len(time):raise ValueError('Camera and clock lengths differ.')
                            photos[k]=a[cut]
            edition,est=model.predict(time[cut],photos,grid,args.mode,args.edition,args.method,args.fit_dir)
    except (ValueError,KeyError,FileNotFoundError)as exc:ap.error(str(exc))
    leads=[0,1,3] if args.mode=='image'else [1,3]
    print(json.dumps({'edition':edition,'input_mode':args.mode,'last_elapsed_s':float(time[i]),'forecast':[
        {'lead_s':k/3,'probability_at_least_one_N':float(a[0]),'total_normal_force_N':float(a[1]),'regional_normal_force_N':a[2:].reshape(5,8).tolist()}
        for k,a in zip([0,1,3],est) if k in leads]},indent=2,allow_nan=False))
if __name__=='__main__':main()
