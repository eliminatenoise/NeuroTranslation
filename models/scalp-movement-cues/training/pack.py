"""Package the fitted study when the registered development recipe is reproduced."""
from pathlib import Path
import json
import shutil
import numpy as np
from safetensors.numpy import load_file,save_file
from common import HERE,H,read,save,sha
ROOT=Path(__file__).resolve().parents[1]
choice=read(HERE/'CHOICE.json')
# The published runner combines these three methods with these weights. Never silently apply
# its reported results to a different development choice or a different calibration rule.
configuration=read(ROOT/'MODEL.json')
if choice['weights']!=configuration['mixture'] or choice['calibration']!={'4':'bias','8':'ridge_4','all':'ridge_4'}:
    raise SystemExit('Fitting completed with a different development choice. Inspect fit/CHOICE.json and its component files.')
out=H/'checkpoint';out.mkdir(exist_ok=True);bank={}
for name in ('pooled','fists','bilateral'):
    for k,v in load_file(str(HERE/'attention'/(name+'.safetensors'))).items():bank[name+'.'+k]=v
    with np.load(HERE/'attention'/(name+'-scale.npz')) as z:
        for k in z.files:bank[name+'.scale.'+k]=z[k]
with np.load(HERE/'linear/tangent.npz') as z:
    for k in z.files:bank['tangent.'+k]=z[k]
weights=out/configuration['checkpoint'];save_file(bank,str(weights));shutil.copy2(HERE/'calibration.npz',out/'calibration.npz')
configuration['sha256']=sha(weights);configuration['calibration_sha256']=sha(out/'calibration.npz')
save(out/'MODEL.json',configuration);print('Saved',out)
