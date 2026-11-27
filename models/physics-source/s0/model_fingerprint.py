"""Print the MJB sha256 and the install-path-independent fingerprint of myoLegWalk-v0 after reset.
Usage: python -I model_fingerprint.py"""
import hashlib, os, sys, tempfile
from importlib.metadata import version
import mujoco, myosuite
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlab_record
env = myosuite.make_env('myoLegWalk-v0', render_mode=None)
m = env.unwrapped.model
env.reset(seed=0)
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, 'a.mjb'); mujoco.mj_saveModel(m, p, None)
    mjb = hashlib.sha256(open(p, 'rb').read()).hexdigest()
print(version('myosuite'), version('myo-sim'), mujoco.__version__, 'mjb', mjb, 'fingerprint', vlab_record.model_fingerprint(m))
