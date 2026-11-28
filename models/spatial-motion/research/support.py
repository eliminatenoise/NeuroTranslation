from hashlib import file_digest
import json,os,sys,tempfile
from contextlib import contextmanager
from pathlib import Path
MODEL=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(MODEL))
S=Path(os.environ.get("SPATIAL_WORK","spatial-work")).resolve()
def sha(p):
    with Path(p).open("rb") as f:return file_digest(f,"sha256").hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,d):
    p=Path(p)
    if p.is_file():
        if read(p)!=d:raise ValueError("Existing output differs: "+p.name)
        return
    with tempfile.NamedTemporaryFile(mode='w',dir=p.parent,delete=False) as f:
        temp=Path(f.name);json.dump(d,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
    try:
        try:os.link(temp,p)
        except FileExistsError:
            if read(p)!=d:raise ValueError('Concurrent output differs: '+p.name)
    finally:temp.unlink(missing_ok=True)
@contextmanager
def lock(name):
    folder=S/'.locks';folder.mkdir(exist_ok=True,parents=True)
    with (folder/name).open('a+b') as f:
        if os.name=='nt':
            import msvcrt
            if f.tell()==0:f.write(b'0');f.flush()
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
