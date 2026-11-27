"""S0 part 0a: one 20 s walk of the published MyoLeg walking policy (myoLegWalk-v0 baseline for MyoSuite 3.0.0,
deterministic mean action) on the nominal body in environment A, recorded at every 1 ms physics step by the virtual
laboratory recorder. Simulated values only; no measured data are read here.

Usage (single thread, headless): python -I run_policy_walk.py <ACTOR.npz> <ACTOR-EXPORT.json> <out dir>"""
import hashlib, json, os, sys, tempfile, time
from importlib.metadata import version
from pathlib import Path

import numpy as np
import mujoco
import myosuite

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vlab_record

CONTROL_STEPS = 2000          # 20 s at the policy's 10 ms control step
SEED = 0
LAYERS = (0, 2, 4, 6, 8)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def mean_action(a, obs):
    v = (np.asarray(obs, np.float32) - a['obs_normalizer._mean']) / (a['obs_normalizer._std'] + np.float32(0.01))
    for i in LAYERS:
        v = v @ a[f'mlp.{i}.weight'].T + a[f'mlp.{i}.bias']
        if i != LAYERS[-1]:
            v = np.maximum(v, 0) + np.expm1(np.minimum(v, 0))
    return v


def main():
    actor_path, receipt_path, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    assert os.environ.get('OMP_NUM_THREADS') == '1' and os.environ.get('MUJOCO_GL') == 'disable'
    assert len(os.sched_getaffinity(0)) == 1 and min(os.sched_getaffinity(0)) >= 16
    assert mujoco.__version__ == mujoco.mj_versionString() == '3.17.0'
    assert version('myosuite') == '3.0.0' and version('myo-sim') == '0.2.3'
    receipt = json.loads(receipt_path.read_text())
    assert receipt['export_sha256'] == sha(actor_path)
    assert receipt['checkpoint_sha256'] == '4e7697f296278f9c8c0b4028353eb83db2dcebc6688e1d6c35f4edb68be79d05'
    with np.load(actor_path, allow_pickle=False) as z:
        actor = dict(z)
    np.testing.assert_allclose(mean_action(actor, actor['fixture_observations']), actor['fixture_reference_actions'], atol=1e-5)
    out.mkdir(parents=True, exist_ok=False)

    fixture = vlab_record.checked_force_fixture()
    env = myosuite.make_env('myoLegWalk-v0', render_mode=None)
    limit = env.env                                     # gymnasium TimeLimit (1000 control steps by registration)
    assert type(limit).__name__ == 'TimeLimit'
    limit._max_episode_steps = CONTROL_STEPS + 1
    e = env.unwrapped
    m, d = e.model, e.data
    assert m.opt.timestep == 0.001 and e.frame_skip == 10 and m.opt.integrator == mujoco.mjtIntegrator.mjINT_EULER
    assert np.array_equal(m.opt.gravity, [0, 0, -9.81])
    obs, _ = env.reset(seed=SEED)
    with tempfile.TemporaryDirectory(prefix='mjb-') as tmp:
        p = Path(tmp) / 'compiled.mjb'
        mujoco.mj_saveModel(m, str(p), None)
        compiled_sha = sha(p)
    fingerprint = vlab_record.model_fingerprint(m)
    rec = vlab_record.FloorRecorder(m, d)
    actions = []
    term = trunc = False
    t0 = time.perf_counter()
    with vlab_record.recording(m, d, rec):
        for k in range(CONTROL_STEPS):
            a = mean_action(actor, obs).reshape(80)
            assert np.isfinite(a).all()
            obs, r, term, trunc, info = env.step(a)
            actions.append(a)
            if term or trunc:
                break
    wall = time.perf_counter() - t0
    # final state sample (momentum at the end time) for the impulse balance
    s = mujoco.MjData(m)
    st = np.empty(mujoco.mj_stateSize(m, mujoco.mjtState.mjSTATE_INTEGRATION))
    mujoco.mj_getState(m, d, st, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_setState(m, s, st, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(m, s)
    mujoco.mj_subtreeVel(m, s)
    arrays = rec.arrays()
    arrays['pz_end'] = np.float64(rec.mass * s.subtree_linvel[0, 2])
    arrays['time_end_s'] = np.float64(s.time)
    arrays['actions'] = np.asarray(actions, dtype=np.float32)
    raw = out / 'RAW.npz'
    np.savez_compressed(raw, **arrays)
    meta = {'what': 'simulated walk, published MyoLeg walking policy, nominal body', 'source_tag': 'simulated, generated (unscreened policy)',
            'licence_class': 'clean (policy checkpoint Apache-2.0, MyoSuite/myo_sim Apache-2.0, MuJoCo Apache-2.0, Rajagopal legs MIT)',
            'components': ['MuJoCo 3.17.0', 'MyoSuite 3.0.0', 'myo_sim 0.2.3 (MyoLeg with torso)', 'myoLegWalk-v0 baseline model_3000.pt'],
            'env_id': 'myoLegWalk-v0', 'seed': SEED, 'reset_type': 'init (registered default)',
            'control_steps_requested': CONTROL_STEPS, 'control_steps_done': len(actions), 'physics_steps': rec.step,
            'fell_terminated': bool(term), 'truncated': bool(trunc), 'sim_time_s': float(s.time),
            'compiled_model_sha256': compiled_sha, 'compiled_model_sha256_note': 'MJB bytes embed absolute asset paths, so this value depends on the install location',
            'compiled_model_fingerprint': fingerprint, 'policy_checkpoint_sha256': receipt['checkpoint_sha256'],
            'actor_export_sha256': receipt['export_sha256'], 'force_fixture': fixture, 'mass_kg': rec.mass,
            'time_limit_raised_to': CONTROL_STEPS + 1, 'wall_s': round(wall, 3), 'cpu': sorted(os.sched_getaffinity(0)),
            'versions': {'mujoco': mujoco.__version__, 'myosuite': version('myosuite'), 'myo_sim': version('myo-sim'), 'numpy': np.__version__},
            'recorder_sha256': sha(vlab_record.__file__), 'runner_sha256': sha(__file__), 'raw_sha256': sha(raw)}
    (out / 'META.json').write_text(json.dumps(meta, indent=1) + '\n')
    print(json.dumps(meta, indent=1))


if __name__ == '__main__':
    main()
