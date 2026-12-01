from pathlib import Path
import os,sys
import torch
from candidates import candidate_loss
from records import read,save,sha,load_streams
from train import VARIANTS,H
name=sys.argv[1];torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS',3)));torch.set_num_interop_threads(1)
dbs,kind,*_=VARIANTS[name]
streams=load_streams('development',dbs,('motion','force') if kind=='joint' else ('force',) if kind=='force' else ('motion',))
grid=[]
for depth,passes in [(1,1),(2,2),(4,4),(4,6),(4,8)]:grid.append((depth,passes,candidate_loss(name,streams,depth,passes)['score']))
while grid[-1][2]<min(a[2] for a in grid[:-1])-.005:
    k=grid[-1][1]+4;grid.append((4,k,candidate_loss(name,streams,4,k)['score']))
minimum=min(v[2] for v in grid);chosen=min((v for v in grid if v[2]<=minimum+.001),key=lambda v:(v[1],v[2]))
folder=H/'model/fits'/name;file=folder/f'pass-{chosen[0]}.safetensors'
save(folder/'SELECTED.json',{'file':file.name,'sha256':sha(file),'passes':chosen[1],'autoregressive':name=='autoregressive','development_grid':grid})
