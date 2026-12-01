"""Recurrent attention over measurements available by the time of a movement forecast."""
from pathlib import Path
import sys
import torch
from torch import nn
from safetensors.torch import load_file

PREVIOUS = Path(__file__).resolve().parents[1]
from cue_network import TemporalBlock


class TrajectoryNet(nn.Module):
    def __init__(self, initial=None):
        super().__init__()
        self.input = nn.Linear(12 * 3 + 19 + 3, 48)
        self.position = nn.Parameter(torch.zeros(8, 48))
        self.cue = nn.Embedding(41, 48)
        self.phase = nn.Embedding(7, 48)
        self.blocks = nn.ModuleList([TemporalBlock(48), TemporalBlock(48)])
        self.norm = nn.LayerNorm(48)
        self.output = nn.Linear(48, 36)
        if initial:
            state = load_file(str(initial))
            with torch.no_grad():
                self.position.copy_(state['position'][:8])
            for i, block in enumerate(self.blocks):
                prefix = f'blocks.{i}.'
                block.load_state_dict({k[len(prefix):]: v for k, v in state.items() if k.startswith(prefix)})
            self.norm.load_state_dict({k[5:]: v for k, v in state.items() if k.startswith('norm.')})
        nn.init.zeros_(self.output.weight)
        nn.init.zeros_(self.output.bias)

    def tokens(self, measurements, cue, phase, available):
        pose, energy = available[:, 1:2, None], available[:, 2:3, None]
        cue = torch.where(available[:, 0].bool(), cue, 40)
        frames = torch.cat((measurements[:, :, :36] * pose, measurements[:, :, 36:] * energy,
                            available[:, None, :].expand(-1, measurements.shape[1], -1)), dim=-1)
        context = self.cue(cue) + self.phase(phase)
        return self.input(frames) + self.position + context[:, None, :]

    def forward(self, measurements, cue, phase, available, loops):
        z = self.tokens(measurements, cue, phase, available)
        for _ in range(loops):
            for block in self.blocks:
                z = block(z)
        summary = self.norm(z[:, -1] + .25 * z.mean(dim=1))
        return 12 * self.output(summary).reshape(-1, 3, 12)
