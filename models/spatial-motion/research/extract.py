"""Read the original C3D formats with their marker definitions, sample rates and units."""
import struct
from tempfile import NamedTemporaryFile
import numpy as np
CMU=[("LSHO",),("RSHO",),("LELB",),("RELB",),("LWRA","LWRB"),("RWRA","RWRB"),
     ("LFWT","LBWT"),("RFWT","RBWT"),("LKNE",),("RKNE",),("LANK",),("RANK",)]
GA=[("LSHO",),("RSHO",),("LELB",),("RELB",),("LWRA","LWRB"),("RWRA","RWRB"),
    ("LGTR",),("RGTR",),("LKNE","LMKNE"),("RKNE","RMKNE"),("LANK","LMANK"),("RANK","RMANK")]

def indices(groups,names):
    return [[names.index(n) for n in (g if all(names.count(x)==1 for x in g) else ())] for g in groups]

def cmu(path):
    import ezc3d
    v=ezc3d.c3d(str(path))
    h=v["header"]["points"];p=v["parameters"]["POINT"];rate=float(h["frame_rate"])
    if rate not in (60.,120.) or [x.strip().lower() for x in p["UNITS"]["value"]]!=["mm"]:
        raise ValueError("Unsupported CMU clock or units")
    axis=[str(x).strip() for x in p.get("Y_SCREEN",{}).get("value",[])]
    if axis and axis!=["+Z"]:raise ValueError("Unsupported CMU vertical direction")
    names=[]
    for i in range(1,100):
        key="LABELS" if i==1 else "LABELS"+str(i)
        if key not in p:break
        names.extend(str(n).strip().split(":")[-1] for n in p[key]["value"])
    xyz=v["data"]["points"][:3].transpose(2,1,0)
    flags=v["data"]["meta_points"]["residuals"][0].T
    if len(names)!=xyz.shape[1] or xyz.shape[:2]!=flags.shape:raise ValueError("Ambiguous marker layout")
    ids=indices(CMU,names)
    out=np.full((len(xyz),12,3),np.nan,dtype=np.float32)
    for i,cols in enumerate(ids):
        if not cols:continue
        y=xyz[:,cols,:];valid=np.isfinite(y).all((1,2))&(np.isfinite(flags[:,cols])&(flags[:,cols]>=0)).all(1)
        out[valid,i]=y[valid].mean(1)
    return out,rate,ids

def ga(path):
    import c3d
    with path.open("rb") as f:
        _,tag,n,analog,first,last,_,scale,block,sub,hz=struct.unpack_from("<BBHHHHHfHHf",f.read(512))
        if (tag,first,sub,hz)!=(80,1,10,200.) or scale>=0:raise ValueError("Unexpected Georgia C3D layout")
        f.seek(0);r=c3d.Reader(f)
        names=[str(s).strip().split(":")[-1] for s in r.point_labels];assert len(names)==n
        assert r.get("POINT:UNITS").string_value.strip()=="mm" and r.last_frame==last and r.point_rate==hz
    start=(block-1)*512;width=4*n+analog
    assert start+last*width*4==path.stat().st_size
    words=np.memmap(path,dtype="<f4",mode="r",offset=start,shape=(last,width))
    ids=indices(GA,names);out=np.full((last,12,3),np.nan,dtype="float32")
    for i,cols in enumerate(ids):
        if not cols:continue
        points=np.stack([words[:,4*c:4*c+4] for c in cols],axis=1)
        good=np.isfinite(points).all((1,2))&(points[:,:,3]>=0).all(1)&np.any(points[:,:,:3]!=0,axis=2).all(1)
        out[good,i]=points[good,:,:3].mean(1)
    return out,hz,ids


MARKERS=[tuple(side+'_'+name for name in group) for group in
         (('SAA',),('HLE','HME'),('RSP','UHE'),('IAS','IPS'),('FLE','FME'),('FAL','TAM')) for side in ('L','R')]
MUSCLES=['R_'+k for k in ('tibialis_anterior','soleus','gastrocnemius_medialis','vastus_medialis',
                             'rectus_femoris','semitendinosus','gluteus_maximus','gluteus_medius')]

def convert(contents):
    import ezc3d
    with NamedTemporaryFile(suffix='.c3d') as f:
        f.write(contents);f.flush();record=ezc3d.c3d(f.name)
    p=record['parameters'];names=p['POINT']['LABELS']['value'];analog=p['ANALOG']['LABELS']['value']
    assert p['POINT']['UNITS']['value'][0].strip().lower()=='mm'
    hz=record['header']['points']['frame_rate'];ahz=record['header']['analogs']['frame_rate']
    assert hz==100 and ahz==1500
    points=record['data']['points'][:3].transpose(2,1,0)
    flags=record['data']['meta_points']['residuals'][0].T
    xyz=np.full((len(points),12,3),np.nan,dtype=np.float32)
    for idx,site in enumerate(MARKERS):
        if not all(n in names for n in site):continue
        ix=[names.index(n) for n in site];valid=(flags[:,ix]>=0).all(1)&np.isfinite(points[:,ix]).all((1,2))
        xyz[valid,idx]=points[valid][:,ix].mean(1)
    signal=record['data']['analogs'][0].T
    assert len(signal)==15*len(xyz)
    emg=np.full((len(xyz),8),np.nan,dtype=np.float32)
    units=p['ANALOG']['UNITS']['value']
    for j,name in enumerate(MUSCLES):
        if name not in analog:continue
        i=analog.index(name);assert units[i].strip().lower() in ('v','volt','volts'),units[i]
        a=signal[:,i];valid=np.isfinite(a)
        squares=np.r_[0.,np.cumsum(np.where(valid,a*a,0.))]
        count=np.r_[0,np.cumsum(valid)]
        end=np.arange(len(xyz))*15;lo=np.maximum(0,end-45)
        ok=(end>=45)&((count[end]-count[lo])==45)
        emg[ok,j]=np.sqrt(np.maximum(0.,squares[end[ok]]-squares[lo[ok]])/45.)
    return xyz,emg
