"""Export the one shared motor model as a single graph accepting a mixture of recording systems."""
from argparse import ArgumentParser
from pathlib import Path
import torch
from torch import nn
from safetensors.torch import load_file
from joint_arch import MotorTransformer


class MixedRecordingBatch(nn.Module):
    def __init__(self,network):
        super().__init__();self.core=network

    def forward(self,electrical,body,population,anchor,source,mode):
        m=self.core;bird=(source>=3)[:,None,None]
        n=torch.bmm(electrical,m.neural[source])+m.vocal_population(population)*bird
        b=torch.bmm(body,m.body[source])+m.vocal_sound(body[:,:,:8])*bird
        x=n*(mode!=1)[:,None,None]+b*(mode!=0)[:,None,None]
        x=x+m.domain(source)[:,None]+m.mode(mode)[:,None]+m.times
        for index,block in enumerate(m.blocks):
            x=block(x)
            down=torch.bmm(x,m.down[index,source])
            x=x+torch.bmm(torch.nn.functional.gelu(down),m.up[index,source])
        z=m.norm(x[:,-1])
        change=torch.bmm(z[:,None],m.readout[source]).squeeze(1)+m.bias[source]
        sound=m.vocal_readout(z)*(source>=3)[:,None]
        return anchor+torch.cat((change[:,:8]+sound,change[:,8:]),dim=1)


def export(folder):
    net=MotorTransformer().eval();net.load_state_dict(load_file(str(folder/'weights/shared.safetensors')))
    batch=MixedRecordingBatch(net).eval()
    args=(torch.zeros(2,8,128),torch.zeros(2,8,44),torch.zeros(2,8,12),torch.zeros(2,93),
          torch.tensor([0,4]),torch.tensor([2,1]))
    keys=['electrical','body','population','anchor','source','mode']
    path=folder/'joint-movement.onnx'
    torch.onnx.export(batch,args,str(path),input_names=keys,output_names=['forecast'],
              dynamic_axes={k:{0:'batch'} for k in [*keys,'forecast']},opset_version=18,
              dynamo=False,export_params=True,do_constant_folding=True)
    import onnx
    model=onnx.load(str(path));onnx.checker.check_model(model,full_check=True)
    return path

if __name__=='__main__':
    p=ArgumentParser(description=__doc__);p.add_argument('--folder',type=Path,default=Path(__file__).resolve().parent)
    print(export(p.parse_args().folder))
