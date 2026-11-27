"""Recorder smoke test for any MuJoCo/MyoSuite environment: the force fixture, then 3 s of the MyoLeg walking model with
zero muscle excitation, stepped past its fall so that the body lands on the floor. The recorder must keep the impulse
balance and must report the non-foot floor contacts of the fall. Simulated only.
Usage: python -I recorder_smoke.py <out json>"""
import json, os, sys
from importlib.metadata import version
from pathlib import Path
import numpy as np
import mujoco
import myosuite

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vlab_record

assert os.environ.get('OMP_NUM_THREADS') == '1' and os.environ.get('MUJOCO_GL') == 'disable'
fixture = vlab_record.checked_force_fixture()
env = myosuite.make_env('myoLegWalk-v0', render_mode=None)
e = env.unwrapped
m, d = e.model, e.data
env.reset(seed=0)
rec = vlab_record.FloorRecorder(m, d)
with vlab_record.recording(m, d, rec):
    for _ in range(300):
        e.step(np.zeros(m.nu))                        # unwrapped: no time limit or fall termination
z = rec.arrays()
s = mujoco.MjData(m)
st = np.empty(mujoco.mj_stateSize(m, mujoco.mjtState.mjSTATE_INTEGRATION))
mujoco.mj_getState(m, d, st, mujoco.mjtState.mjSTATE_INTEGRATION)
mujoco.mj_setState(m, s, st, mujoco.mjtState.mjSTATE_INTEGRATION)
mujoco.mj_forward(m, s)
mujoco.mj_subtreeVel(m, s)
mg = rec.mass * 9.81
c = z['contacts_pre']
total = np.zeros(len(z['time_s']))
np.add.at(total, c[:, 0].astype(int), c[:, 6])           # every floor contact, feet and other bodies
pz = np.append(z['pz_pre'], rec.mass * s.subtree_linvel[0, 2])
gap = np.diff(pz) - (total - mg) * 0.001
nonfoot = c[c[:, 2] < 0]
out = {'versions': {'mujoco': mujoco.__version__, 'myosuite': version('myosuite'), 'myo_sim': version('myo-sim')},
       'force_fixture': fixture, 'steps': int(len(total)), 'pelvis_height_end_m': float(s.body('pelvis').xpos[2]),
       'impulse_closure_whole': float(abs(gap.sum()) / (mg * len(total) * 0.001)),
       'non_foot_floor_contacts': int(len(nonfoot)),
       'non_foot_bodies': sorted({m.body(int(b)).name for b in nonfoot[:, 1]}),
       'first_non_foot_contact_s': float(nonfoot[0, 0] * 0.001) if len(nonfoot) else None,
       'pre_vs_post_bit_equal': bool(np.array_equal(z['contacts_pre'], z['contacts_post'])),
       'model_fingerprint': vlab_record.model_fingerprint(m)}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out, indent=1))
