"""Train and select recurrent attention using only fitting and official development recordings."""
from pathlib import Path
from time import monotonic
import argparse,os,sys
import numpy as np
import torch
from safetensors.torch import load_file,save_file
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lib'))
from streams import Bank,MODES
from net import PadNet,objective,values
from metrics import auc_by_record
from study import H,ROOT,SEED,read,save,sha
OPTIONS={'aligned-inherit':('aligned',True,False),'aligned-fresh':('aligned',False,False),'crop-inherit':('crop',True,False),'aligned-static':('aligned',True,True)}
def setup():
    torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS','3')));torch.set_num_interop_threads(1)
def variables(bank,idx,mode,static=False):
    x,p,y=bank.batch(idx)
    if static:
        x=np.repeat(x[:,-1:],4,axis=1);x[:,:,:,10]=0.
    return [torch.from_numpy(np.ascontiguousarray(v))for v in (x,p,mode,y)]
@torch.inference_mode()
def predict(net,bank,idx,mode,depth,static=False):
    net.eval();out=[]
    for start in range(0,len(idx),160):
        selected=idx[start:start+160];b=variables(bank,selected,np.full(len(selected),mode,'i8'),static)
        out.append(values(net(*b[:3],depth)).numpy())
    return np.concatenate(out)
def evaluate(net,dev,depth,static):
    scores=[]
    for mode in range(3):
        idx=dev.select(mode);prediction=predict(net,dev,idx,mode,depth,static)
        scores.append(float(auc_by_record(dev,idx,prediction[:,1,0])))
    return float(np.average(scores,weights=[.7,.15,.15])),scores
def fit(name):
    setup();reg=H/'model/fits'/name;reg.mkdir(parents=True,exist_ok=True)
    if (reg/'FIT.json').exists():
        cfg=read(reg/'FIT.json');assert sha(reg/cfg['weights'])==cfg['weights_sha256'];return
    torch.manual_seed(SEED);rng=np.random.default_rng(SEED);kind,inherit,static=OPTIONS[name]
    bank=Bank(['fit'],kind);dev=Bank(['development'],kind);net=PadNet()
    if inherit:
        checkpoint=ROOT/'starting/camera-temporal.safetensors'
        source=load_file(str(checkpoint))
        block={key.removeprefix('blocks.'):v for key,v in source.items()if key.startswith('blocks.')}
        net.blocks.load_state_dict(block,strict=True)
    opt=torch.optim.AdamW(net.parameters(),lr=.0012,weight_decay=.012);best={d:(-1.,0)for d in [1,2,4]};history=[];epoch=0
    schedule=[1,1,2,2,2,4,4];begin=monotonic();steps=max(22,int(np.ceil(len(bank.rows)/112)))
    while True:
        epoch+=1;net.train();losses=[]
        for j in range(steps):
            idx=rng.choice(len(bank.rows),48,p=bank.weights);m=rng.integers(0,3,len(idx));a,p,m,y=variables(bank,idx,m,static)
            depth=schedule[int(rng.integers(len(schedule)))];loss=objective(net(a,p,m,depth),y,m)
            opt.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.5);opt.step();losses.append(float(loss.detach()))
        if epoch%3:continue
        scores={}
        for d in best:
            score,each=evaluate(net,dev,d,static);scores[d]=[score,each]
            if score>best[d][0]+.0008:
                best[d]=(score,epoch);save_file({key:v.detach().contiguous()for key,v in net.state_dict().items()},str(reg/f'pass-{d}.safetensors'))
        age=epoch-max(v[1]for v in best.values())
        if age in (9,15):
            for group in opt.param_groups:group['lr']*=.5
        history.append({'epoch':epoch,'loss':np.mean(losses),'scores':scores});print(name,epoch,{d:round(v[0],4)for d,v in scores.items()},flush=True)
        if epoch>=21 and age>=18:break
    tested=[]
    def check(d,source):
        net.load_state_dict(load_file(str(reg/f'pass-{source}.safetensors')));s,each=evaluate(net,dev,d,static)
        tested.append({'depth':d,'source':source,'score':s,'validation_auc_by_mode':each})
    for d,s in [(1,1),(2,2),(4,4),(6,4),(8,4)]:check(d,s)
    while tested[-1]['score']>max(r['score']for r in tested[:-1])+.002:check(tested[-1]['depth']+4,4)
    best_score=max(r['score']for r in tested);selection=min((r for r in tested if r['score']>=best_score-.002),key=lambda r:r['depth'])
    w=f"pass-{selection['source']}.safetensors"
    save(reg/'FIT.json',{'name':name,'kind':kind,'static':static,'inherited_temporal_blocks':inherit,'parameters':sum(v.numel()for v in net.parameters()),'precision':'FP32',
        'fit_people':len({r['person']for r in bank.records}),'development_people':len({r['person']for r in dev.records}),'fit_records':len(bank.records),'development_records':len(dev.records),
        'input_plan':sha(H/'model/PLAN.json'),'intake':sha(H/'model/INTAKE.json'),'projection':sha(H/'model'/('projection-'+kind+'.npz')),'depth':selection['depth'],'weights':w,'weights_sha256':sha(reg/w),
        'rank':'At each depth the shared checkpoint is selected using 70% image-only, 15% elapsed pad and 15% fused within-recording development AUC. The deployed readout is then chosen separately by allowed input using the image/contact study plan.',
        'development_grid':tested,'epochs':epoch,'history':history,'elapsed_s':monotonic()-begin})
def restore(name):
    root=H/'model/fits'/name;cfg=read(root/'FIT.json');w=root/cfg['weights'];assert sha(w)==cfg['weights_sha256']
    net=PadNet();net.load_state_dict(load_file(str(w)));return net.eval(),cfg
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('variant',choices=OPTIONS);fit(ap.parse_args().variant)
