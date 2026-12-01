from pathlib import Path
from hashlib import file_digest
import json
import os
H=Path(__file__).resolve().parent
ROOT=H
CACHE=Path(os.environ.get("GLOVE_DATA",str(H/"data"))).expanduser().resolve()
SEED=301199
def read(p):return json.loads(Path(p).read_text())
def save(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    temp=p.with_suffix(p.suffix+".partial");temp.write_text(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+"\n");temp.replace(p)
def sha(p):
    with Path(p).open("rb") as f:return file_digest(f,"sha256").hexdigest()
def roles():return read(H/"roles.json")
