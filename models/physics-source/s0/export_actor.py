"""Export the deterministic mean-action actor of the published MyoLeg walking policy (myoLegWalk-v0 baseline,
MyoSuite 3.0.0, model_3000.pt, Apache-2.0 as declared by its source repository) to plain FP32 arrays, and check the
export against PyTorch on fixed fixtures and against an earlier independent export, if given.
Environment T. Usage: python -I export_actor.py <model_3000.pt> <out.npz> <out receipt json> [earlier export npz]"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F

CHECKPOINT_SHA = '4e7697f296278f9c8c0b4028353eb83db2dcebc6688e1d6c35f4edb68be79d05'
LAYERS = (0, 2, 4, 6, 8)
EPS = np.float32(0.01)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def mean_action(a, obs):
    v = (np.asarray(obs, np.float32) - a['obs_normalizer._mean']) / (a['obs_normalizer._std'] + EPS)
    for i in LAYERS:
        v = v @ a[f'mlp.{i}.weight'].T + a[f'mlp.{i}.bias']
        if i != LAYERS[-1]:
            v = np.maximum(v, 0) + np.expm1(np.minimum(v, 0))
    return v


ckpt, out, receipt_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
earlier = Path(sys.argv[4]) if len(sys.argv) > 4 else None
assert sha(ckpt) == CHECKPOINT_SHA
torch.set_num_threads(1)
state = torch.load(ckpt, map_location='cpu', weights_only=True)
assert state['iter'] == 3000
actor = state['actor_state_dict']
names = ['obs_normalizer._mean', 'obs_normalizer._std', *(f'mlp.{i}.{k}' for i in LAYERS for k in ('weight', 'bias'))]
arrays = {n: actor[n].numpy().copy() for n in names}
assert [arrays[f'mlp.{i}.weight'].shape for i in LAYERS] == [(128, 403), (128, 128), (128, 128), (128, 128), (80, 128)]
assert all(v.dtype == np.float32 and np.isfinite(v).all() for v in arrays.values())
rng = np.random.default_rng(20261127)
test = (arrays['obs_normalizer._mean'] + rng.uniform(-2, 2, (64, 403)).astype(np.float32) * (arrays['obs_normalizer._std'] + EPS)).astype(np.float32)
v = (torch.from_numpy(test) - actor['obs_normalizer._mean']) / (actor['obs_normalizer._std'] + 0.01)
for i in LAYERS:
    v = F.linear(v, actor[f'mlp.{i}.weight'], actor[f'mlp.{i}.bias'])
    if i != LAYERS[-1]:
        v = F.elu(v)
ref = v.numpy()
mine = mean_action(arrays, test)
diff = float(np.max(np.abs(mine - ref)))
assert diff < 1e-5
np.savez(out, **arrays, fixture_observations=test, fixture_reference_actions=ref)
rec = {'checkpoint_sha256': CHECKPOINT_SHA, 'export_sha256': sha(out), 'exporter_sha256': sha(__file__),
       'observations': 403, 'actions': 80, 'fixtures': 64, 'max_abs_numpy_vs_torch': diff, 'torch': torch.__version__,
       'licence': 'Apache-2.0 (declared by huggingface.co/myohub/myosuite-3-baselines at revision d6ed512bd329c018ecc373a351d00916cd552d34)'}
if earlier is not None:
    with np.load(earlier, allow_pickle=False) as e:
        rec['earlier_export_sha256'] = sha(earlier)
        rec['weights_bit_equal_to_earlier_export'] = all(np.array_equal(e[n], arrays[n]) for n in names)
receipt_path.write_text(json.dumps(rec, indent=1) + '\n')
print(json.dumps(rec, indent=1))
