"""Preserve FP32 updates and AdamW moments for native BF16 forward weights."""

import torch


class MasterAdamW:
    """Keep a high-resolution copy of the released-precision training weights."""

    def __init__(self, named_parameters, *, lr):
        self.parameters = dict(named_parameters)
        if not self.parameters or any(p.dtype not in (torch.bfloat16, torch.float32)
                                      for p in self.parameters.values()):
            raise ValueError('Supply FP32 or BF16 parameters from the unquantized reference.')
        self.copies = {name:torch.nn.Parameter(p.detach().float().clone()) for name,p in self.parameters.items()
                       if p.dtype == torch.bfloat16}
        self.optimizer = torch.optim.AdamW([self.copies.get(name,weight) for name,weight in self.parameters.items()],
                                           lr=lr,weight_decay=0.,foreach=False)

    @torch.no_grad()
    def step(self):
        for name, master in self.copies.items():
            gradient = self.parameters[name].grad
            master.grad = None if gradient is None else gradient.detach().float()
        self.optimizer.step()
        for name, master in self.copies.items():
            weight = self.parameters[name]
            if master.grad is not None:
                weight.copy_(master)

    def zero_grad(self):
        self.optimizer.zero_grad(set_to_none=True)
        for name in self.copies:
            self.parameters[name].grad = None

    @torch.no_grad()
    def readback(self):
        live = {}
        for name, weight in self.parameters.items():
            master = self.copies.get(name, weight)
            state = self.optimizer.state.get(master)
            if state:
                assert state['exp_avg'].dtype == state['exp_avg_sq'].dtype == torch.float32
                live[name] = state
            if name in self.copies:
                assert torch.equal(master.to(weight.dtype),weight)
        return {'all_initialized_moments_float32':True,
                'parameters_with_initialized_moments':len(live),
                'higher_precision_weight_elements':sum(v.numel() for v in self.copies.values()),
                'projection_to_native_weights_verified':True}
