from hashlib import file_digest
from pathlib import Path
import json,os
H=Path(os.environ.get('NEUROTRANSLATE_GRASP_DATA',str(Path(__file__).resolve().parent/'data'))).expanduser().resolve()
CACHE=H
SEED=301303
def read(p):return json.loads(Path(p).read_text())
def sha(p):
    with Path(p).open('rb') as f:return file_digest(f,'sha256').hexdigest()
def save(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.partial')
    tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n');tmp.replace(p)
