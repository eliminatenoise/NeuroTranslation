"""Predict recorded movement and touch using nine elapsed samples from one of the three study instruments."""
import argparse,hashlib,json,os,sys
from pathlib import Path
from urllib.request import urlopen
import numpy as np
import torch
from safetensors.torch import load_file
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'training/model'),str(ROOT/'training')]
from contact import ContactNet,MODES,USE,SOURCES,observation,LEADS
from controls import design,linear_predict,physical_forecast,GROUPS
from vision import patches,embed

def digest(path):
    with open(path,'rb') as file:return hashlib.file_digest(file,'sha256').hexdigest()
def checked(root,name,expected):
    p=root/name
    if digest(p)!=expected:raise ValueError('File differs from the model manifest: '+str(name))
    return p
def vision_bundle(info,fetch=False):
    directory=Path(os.environ.get('NEUROTRANSLATE_VISION_DIR',str(ROOT/'vision'))).expanduser()
    for name,details in info['vision']['files'].items():
        p=directory/name
        if not p.exists() and fetch:
            directory.mkdir(exist_ok=True,parents=True);tmp=p.with_suffix(p.suffix+'.'+str(os.getpid())+'.part')
            try:
                with urlopen(details['url'],timeout=75) as source,tmp.open('wb') as f:
                    while b:=source.read(1024**2):f.write(b)
                if digest(tmp)!=details['sha256']:raise ValueError('The publisher file fingerprint differs.')
                os.replace(tmp,p)
            finally:tmp.unlink(missing_ok=True)
        if not p.exists():raise FileNotFoundError('Use the complete model ZIP or run predict.py --fetch-vision.')
        checked(directory,name,details['sha256'])
    return directory

class Predictor:
    def __init__(self,fit_dir=None):
        self.info=json.loads((ROOT/'model.json').read_text());self.scale=json.loads(checked(ROOT,'scales.json',self.info['scales']).read_text())
        self.custom=fit_dir is not None
        if self.custom:
            fit_dir=Path(fit_dir).resolve();cfg=json.loads((fit_dir/'FIT.json').read_text())
            self.feature=self.info['variant_features'][cfg['name']];weights=checked(fit_dir,cfg['file'],cfg['sha256'])
            self.passes=cfg['passes']
            if digest(ROOT/'scales.json')!=cfg['source_scale']:raise ValueError('Custom fit uses a different scaling file.')
        else:
            self.feature=self.info['feature'];self.passes=self.info['passes'];weights=checked(ROOT,'weights.safetensors',self.info['weights'])
        self.net=ContactNet(288 if self.feature=='grid' else 360,'fresh')
        self.net.load_state_dict(load_file(str(weights)));self.net.eval();self.dino=None
        self.controls=self.info['controls']
    def image_features(self,rgb):
        grid=np.clip((patches(rgb)-np.asarray(self.scale['grid_center'],'f4'))/np.asarray(self.scale['grid_scale'],'f4'),-8,8)
        if self.feature=='grid':return grid
        if self.dino is None:
            from transformers import Dinov2Model
            folder=vision_bundle(self.info)
            self.dino=Dinov2Model.from_pretrained(folder,local_files_only=True,attn_implementation='sdpa').eval()
            self.vcfg=json.loads((folder/'preprocessor_config.json').read_text())
            fname='projection-'+self.feature+'.npz'
            with np.load(checked(ROOT,fname,self.info['projections'][self.feature]),allow_pickle=False) as z:self.pc=(z['center'],z['axes'],z['scales'])
        c,pr,sd=self.pc
        fv=embed(self.dino,self.vcfg,rgb,tuple(map(int,self.feature.split('x'))))
        d=np.einsum('nkd,kdj->nkj',fv-c,pr,optimize=True)/sd
        return np.column_stack([grid,np.clip(d.reshape(len(grid),-1),-8,8)]).astype('f4')
    @torch.inference_mode()
    def predict(self,rgb,signals,domain,side,mode='rgb',method=None):
        if domain not in SOURCES or side not in ['left','right'] or mode not in MODES:raise ValueError('Choose a source, side and supported input mode.')
        method=method or ('attention' if self.custom else 'blend')
        if self.custom and method!='attention':raise ValueError('A new fit uses its own selected attention model. The shipped blend is calibrated for the published checkpoint.')
        if method not in ['raw','physical','linear','attention','blend']:raise ValueError('Choose a supported forecast method.')
        src=self.scale['sensors'][domain];sd=np.asarray(src['scale'],'f4');center=np.asarray(src['center'],'f4');m=MODES.index(mode);name=domain+'/'+mode
        signals=np.asarray(signals,'f4')
        if signals.shape!=(9,27) or np.isinf(signals).any():raise ValueError('Supply nine 27-field rows and use NaN for missing sensors.')
        if domain=='syn' and np.isfinite(signals[:,7:12]).any():raise ValueError('No per-digit tactile mapping is defined for SynData.')
        if domain=='gala' and np.isfinite(signals[:,16:]).any():raise ValueError('Those Galafinger auxiliary slots are unavailable.')
        features=np.zeros((9,288 if self.feature=='grid' else 360),'f4')
        if USE[m,0]:
            if rgb is None or rgb.shape!=(9,54,96,3) or rgb.dtype!=np.uint8:raise ValueError('Camera modes need nine RGB uint8 images of shape 54×96×3.')
            features=self.image_features(rgb)
        z=(signals-center)/sd;s,v=observation(z[None],features[None],np.array([m]));known=np.repeat(USE[m,1:],[5,7])
        def past(w):return np.where(known,z[-1-w,:12],np.nan)[None]
        last=past(0);hold=np.broadcast_to(np.nan_to_num(last,nan=0.)[:,None,:],(1,3,12)).copy()
        hand=np.asarray([int(side=='right')]);dom=np.asarray([SOURCES.index(domain)])
        att=self.net(torch.from_numpy(s),torch.from_numpy(v),torch.from_numpy(dom),torch.from_numpy(hand),self.passes).numpy()
        if method=='attention':a=att
        elif method=='raw':a=hold
        else:
            key=domain+'_'+mode;b={'last':last,'prior2':past(2),'prior4':past(4),'hold':hold,'x':design(s,v,hand)}
            with np.load(checked(ROOT,'ridge.npz',self.info['ridge']),allow_pickle=False) as coef:lin=linear_predict(b,coef[key])
            phys=physical_forecast(b,self.controls[key]['physical'])
            if method=='linear':a=lin
            elif method=='physical':a=phys
            else:
                experts=np.stack([hold,phys,lin,att],axis=1);wt=np.asarray(self.info['blends'][name],'f4');a=np.zeros_like(att)
                for j,sl in enumerate(GROUPS):a[:,:,sl]=np.einsum('nrhd,hr->nhd',experts[:,:,:,sl],wt[:,j,:],optimize=True)
        raw=a[0]*sd[:12]+center[:12]
        if domain=='syn':raw[:,7:12]=np.nan
        return raw

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--file',type=Path,default=ROOT/'example.npz')
    ap.add_argument('--source',choices=SOURCES,default='gala');ap.add_argument('--side',choices=['left','right'],default='right')
    ap.add_argument('--mode',choices=MODES,default='rgb');ap.add_argument('--method',choices=['raw','physical','linear','attention','blend'])
    ap.add_argument('--index',type=int,help='Last elapsed row (defaults to the last supplied row).');ap.add_argument('--fit-dir',type=Path)
    ap.add_argument('--fetch-vision',action='store_true',help='Download the pinned image encoder if absent.')
    args=ap.parse_args();torch.set_num_threads(max(1,int(os.environ.get('OMP_NUM_THREADS','2'))));torch.set_num_interop_threads(1)
    try:
        model=Predictor(args.fit_dir)
        if args.fetch_vision:vision_bundle(model.info,True)
        with np.load(args.file,allow_pickle=False) as data:
            clock=data['clock_ms'];i=len(clock)-1 if args.index is None else args.index
            if clock.ndim!=1 or not 8<=i<len(clock) or not np.isfinite(clock[i-8:i+1]).all() or not np.allclose(np.diff(clock[i-8:i+1]),100,rtol=0,atol=.01):raise ValueError('The chosen nine rows require consecutive 100 ms times.')
            sl=slice(i-8,i+1);rgb=None
            if 'rgb' in data:
                pictures=data['rgb']
                if len(pictures)!=len(clock):raise ValueError('Image and clock lengths differ.')
                rgb=pictures[sl]
            signals=np.full((9,27),np.nan,'f4')
            if 'signals' in data:
                v=data['signals']
                if len(v)!=len(clock):raise ValueError('Signal and clock lengths differ.')
                if v.ndim==3 and v.shape[1:]==(2,27):v=v[:,int(args.side=='right')]
                signals=v[sl]
        out=model.predict(rgb,signals,args.source,args.side,args.mode,args.method)
    except (ValueError,FileNotFoundError,KeyError) as e:ap.error(str(e))
    print(json.dumps({'source':args.source,'side':args.side,'input':args.mode,'issue_ms':float(clock[i]),'observed_sensor_values_in_window':{'movement':int(np.isfinite(signals[:,:5]).sum()) if USE[MODES.index(args.mode),1] else 0,'touch':int(np.isfinite(signals[:,5:12]).sum()) if USE[MODES.index(args.mode),2] else 0},'horizons_ms':[100,300,600],
       'measure':model.info['outputs'][args.source],'values':[[float(v) if np.isfinite(v) else None for v in row] for row in out]},indent=2,allow_nan=False))
if __name__=='__main__':main()
