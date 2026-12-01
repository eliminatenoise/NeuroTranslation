from hashlib import file_digest
from pathlib import Path
import json,os
H=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('HAND_DATA',str(H/'data'))).expanduser().resolve()
SEED=301232
def read(p):return json.loads(Path(p).read_text())
def sha(p):
    with Path(p).open('rb') as f:return file_digest(f,'sha256').hexdigest()
def save(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.partial')
    tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n');tmp.replace(p)
def roles():return read(H/'roles.json')
