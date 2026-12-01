from hashlib import sha256
from pathlib import Path
import json
import os
SEED=301146
def read(p):return json.loads(Path(p).read_text())
def save(p,value):
    dest=Path(p);stage=dest.with_suffix(dest.suffix+'.partial')
    stage.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');stage.replace(dest)
def sha(p):return sha256(Path(p).read_bytes()).hexdigest()

def split():
    people=sorted(range(1,110),key=lambda n:sha256(f'eeg-motor-cue-301146/{n}'.encode()).digest())
    return {'fit':sorted(people[:70]),'development':sorted(people[70:88]),'test':sorted(people[88:])}
