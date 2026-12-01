from pathlib import Path
import hashlib,json,os,tempfile
ROOT=Path(__file__).resolve().parents[1]
H=Path(os.environ['NEUROTRANSLATE_PAD_WORK']).resolve()
SEED=304118
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):
    with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode='w')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n');tmp=Path(f.name)
    tmp.replace(path)
