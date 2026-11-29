"""Bind the exact flexion conversions to the released calibrated hand measurements."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import re
import sys
import numpy as np
from scipy.io import loadmat
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from protocol import H,CACHE,sha,read,save
DIGITS=('index','middle','ring','little')
JOINTS=[d+' '+j for d in DIGITS for j in ('MCP','PIP','DIP')]
GAUGE=np.array([4,5,6,8,9,10,12,13,14,16,17,18])
LABEL=['MCP2_f','PIP2','DIP2','MCP3_f','PIP3','DIP3','MCP4_f','PIP4','DIP4','MCP5_f','PIP5','DIP5']
def matfiles(path):
    with ZipFile(path) as z:
        return [(n,z.getinfo(n).CRC,z.getinfo(n).file_size) for n in z.namelist() if n.lower().endswith('.mat') and not any(q.startswith('.') or q=='__MACOSX' for q in Path(n).parts)]
def exercise(name):
    m=re.search(r'(?:^|_)E([123])(?:_|\.mat$)',Path(name).name,re.I);return int(m[1]) if m else None
def files_by_exercise(path):
    rows={}
    for n,crc,size in matfiles(path):
        ex=exercise(n)
        if ex not in (2,3):continue
        if ex in rows:raise ValueError(f'Duplicate exercise {ex} in {path.name}')
        rows[ex]=n
    if set(rows)!={2,3}:raise ValueError(f'Expected exercises B and C in {path}')
    return rows
def loadmat_at(path,name,fields=None):
    with ZipFile(path) as z:return loadmat(BytesIO(z.read(name)),variable_names=fields,simplify_cells=True)
def columns(d):
    names=[str(v).split(':',1)[-1].strip() for v in d['order_of_angles']]
    if len(names)!=len(set(names)) or not all(k in names for k in LABEL):raise ValueError('Angle labels unavailable')
    return [names.index(k) for k in LABEL]
def pilot():
    p=CACHE/'raw/angles1/01.zip';n=files_by_exercise(p)[2]
    d=loadmat_at(p,n);x=d['glove'][:,GAUGE].astype(float);y=d['angles'][:,columns(d)]
    slopes=[]
    for j in range(12):
        keep=np.isfinite(x[:,j])&np.isfinite(y[:,j]);a=x[keep,j];b=y[keep,j]
        slope=((a-a.mean())@(b-b.mean()))/np.square(a-a.mean()).sum()
        if np.std(b-slope*a)>1.e-6 or slope<=0:raise ValueError('Pilot is not an affine flexion calibration')
        slopes.append(float(slope))
    save(H/'source/GAINS.json',{'gauge_zero_based':GAUGE.tolist(),'joint_names':JOINTS,'published_angle_labels':LABEL,
       'degrees_per_gauge_count':slopes,'source':'NinaPro DB9 release, DOI 10.5281/zenodo.3480074. The author-provided mirror includes paired raw glove and calibrated angles. Gains below recover the released calculation; Table 3 in the article reports rounded coefficients and differs for the ring distal joint.',
       'pilot':'Fitting person 1, exercise B','pilot_zip':sha(p),'member':n,'scope':'Predict angle increments. A constant flat-hand reference cancels in differences; it is used only to show relative or separately calibrated geometry.'})
if __name__=='__main__':pilot()
