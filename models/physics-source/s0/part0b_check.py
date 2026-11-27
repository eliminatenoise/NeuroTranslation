"""S0 part 0b: checks of the body-scaling engine (PROTOCOL.md section 7.3) and the summary of the full body-table build.
Environment B, single thread. Simulated bodies only; no measured data are read.

1. Pinned inputs: package versions, the MyoLeg muscle and chain files, PROTOCOL.json and ALLOCATION.json by sha256.
2. Unit-factor build: the MJB sha256 (this install) and the install-path-independent fingerprint of the unmodified
   model are reproduced, without and with the walking environment's own post-compile edits (the latter must equal
   the myoLegWalk-v0 model of part 0a, fingerprint a24d3808...). Repeat builds are deterministic.
3. Uniform-scale tests (s = 0.90 and 1.15, mass x s^3): muscle length ranges, every site position and every inertia
   scale exactly as a similar body should.
4. Inertia transform: analytic box (axis-aligned), Monte Carlo box (rotated), and MuJoCo's own inertia of the scaled
   meshes of the mesh-inertia bodies against the engine's transform of their nominal inertia.
5. Why the engine scans lengths instead of calling MuJoCo's length-range computation: one attempt with MuJoCo's
   default options, recorded as is.
6. Thigh/shank rule: the exact constant-leg-length split against the sqrt(f) split written in PROTOCOL.json.
7. The part 0a virtual-laboratory recorder on four extreme bodies of the G1 prefix (impulse closure, non-foot contacts).
8. Merge of the per-body records of build_bodies.py (all 1,024 bodies) into the body build register.

Usage: python -I part0b_check.py <ALLOCATION.json> <PROTOCOL.json> <lanes dir> <out report json> <out register json>"""
import hashlib
import json
import os
import sys
import tempfile
import time
from importlib.metadata import version
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body_scaling as bs
import vlab_record
from build_bodies import ALLOCATION_SHA256, mjb_sha256

PROTOCOL_SHA256 = '6dc2af9f1b77c7e86ba86a607a57bccfb6de3da408571fb289a9f654cae4e13b'
PINNED = {'leg/assets/myolegs_muscle.xml': 'b998653f78e5ec8e932a7ff6a769a9d4a727cf68918da547c7e7ec4b155e1ef4',
          'leg/assets/myolegs_chain.xml': 'da7c4a13eec2abfedc683210972ea423d630461a56909bee2884e181e1bf1d97'}
PART0A_FINGERPRINT = 'a24d3808fc4fdf51e89de113c9feba3b2c44a0e7c4b5cf56f34c6a6e19a028e3'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def body_inertia_tensor(m, b):
    R = bs.quat2mat(m.body_iquat[b])
    return R @ np.diag(m.body_inertia[b]) @ R.T


def site_positions_rel_root(m):
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    root = d.xpos[m.body('root').id]
    keep = [i for i in range(m.nsite) if m.site_bodyid[i] != 0]
    return d.site_xpos[keep] - root


def uniform_test(nom, s):
    row = nom.unit_row()
    row.update(segment_scale=s, mass_kg=nom.mass_kg * s ** 3, body_id=f'UNIFORM-{s}')
    m, spec, info = bs.build(row, nom, walking_env=False)
    ratio = np.array(info['lengthrange_ratio'])
    p0, p1 = site_positions_rel_root(nom.model), site_positions_rel_root(m)
    pos_dev = float(np.max(np.abs(p1 - s * p0)))
    ten_dev = float(np.max(np.abs(m.actuator_lengthrange / nom.model.actuator_lengthrange - s)))
    inert = []
    for b in range(1, m.nbody):
        if nom.model.body_mass[b] == 0:
            continue
        I0, I1 = body_inertia_tensor(nom.model, b), body_inertia_tensor(m, b)
        inert.append(float(np.linalg.norm(I1 - s ** 5 * I0) / np.linalg.norm(s ** 5 * I0)))
    return {'segment_scale': s, 'mass_factor': s ** 3, 'lengthrange_ratio_min': float(ratio.min()),
            'lengthrange_ratio_max': float(ratio.max()), 'actuator_lengthrange_max_abs_dev_from_s': ten_dev,
            'site_position_max_abs_dev_m': pos_dev, 'inertia_max_rel_dev_from_s5': max(inert),
            'mass_rel_err': float(abs(m.body_mass.sum() / row['mass_kg'] - 1)),
            'pass': bool(abs(ratio.min() - s) < 1e-12 and abs(ratio.max() - s) < 1e-12 and pos_dev < 1e-12
                         and ten_dev < 1e-12 and max(inert) < 1e-6)}


def box_inertia(M, half):
    a, b, c = 2 * np.asarray(half)
    return M / 12.0 * np.array([b * b + c * c, a * a + c * c, a * a + b * b])


def inertia_tests(nom):
    out = {}
    # (i) axis-aligned box: scaled half-sizes give the analytic answer
    half, M, S, k = np.array([0.05, 0.12, 0.03]), 2.0, np.array([1.07, 0.93, 1.02]), 0.8
    q, w = bs.scaled_inertia([1, 0, 0, 0], box_inertia(M, half), S, k)
    I_eng = bs.quat2mat(q) @ np.diag(w) @ bs.quat2mat(q).T
    I_ref = np.diag(box_inertia(M * k, half * S))
    out['axis_aligned_box_rel_err'] = float(np.linalg.norm(I_eng - I_ref) / np.linalg.norm(I_ref))
    # (ii) rotated box, Monte Carlo over 2,000,000 points with a fixed seed
    rng = np.random.default_rng(20261127)
    qr = rng.normal(size=4)
    qr /= np.linalg.norm(qr)
    R = bs.quat2mat(qr)
    pts = (rng.uniform(-1, 1, size=(2_000_000, 3)) * half) @ R.T
    pts = pts * S
    c = pts - pts.mean(0)
    M2 = (M * k) * (c.T @ c) / len(c)
    I_mc = np.trace(M2) * np.eye(3) - M2
    q2, w2 = bs.scaled_inertia(qr, box_inertia(M, half), S, k)
    I_eng2 = bs.quat2mat(q2) @ np.diag(w2) @ bs.quat2mat(q2).T
    out['rotated_box_monte_carlo_rel_err'] = float(np.linalg.norm(I_eng2 - I_mc) / np.linalg.norm(I_mc))
    # (iii) mesh-inertia bodies: MuJoCo's inertia of the scaled mesh against the transform of the nominal inertia,
    # with the meshes' shipped inertia rule (legacy) and, as a cross-check, with MuJoCo's exact rule on the foot meshes
    def mesh_case(nominal, names):
        row = nominal.unit_row()
        row.update(body_id='ANISO-TEST', segment_scale=0.95, mass_kg=nominal.mass_kg * 0.9, foot_length_factor=1.08,
                   pelvis_width_factor=0.92, thigh_shank_ratio_factor=1.06)
        m, spec, info = bs.build(row, nominal, walking_env=False)
        S_b = bs.body_scale_vectors(row, nominal)
        res = {}
        for name in names:
            b = m.body(name).id
            w0, V0 = np.linalg.eigh(body_inertia_tensor(nominal.model, b))
            if np.linalg.det(V0) < 0:
                V0[:, 0] = -V0[:, 0]
            qe, we = bs.scaled_inertia(bs.mat2quat(V0), w0, S_b[name], info['k_mass'])
            I_eng = bs.quat2mat(qe) @ np.diag(we) @ bs.quat2mat(qe).T
            I_mj = body_inertia_tensor(m, b)
            res[name] = {'scale': S_b[name].tolist(), 'inertia_rel_err': float(np.linalg.norm(I_mj - I_eng) / np.linalg.norm(I_mj)),
                         'com_max_abs_dev_m': float(np.max(np.abs(m.body_ipos[b] - nominal.model.body_ipos[b] * S_b[name])))}
        return res
    names = ('talus_r', 'toes_r', 'patella_r', 'talus_l', 'toes_l', 'patella_l')
    legacy = mesh_case(nom, names)
    sp = bs.base_spec()
    foot_meshes = ('r_talus', 'r_bofoot', 'l_talus', 'l_bofoot')
    for me in sp.meshes:
        if me.name in foot_meshes:
            me.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_EXACT
    exact = mesh_case(bs.Nominal(sp), ('talus_r', 'toes_r', 'talus_l', 'toes_l'))
    out['mesh_bodies_mujoco_vs_engine_shipped_legacy_rule'] = legacy
    out['mesh_bodies_mujoco_vs_engine_exact_rule_cross_check'] = exact
    out['mesh_rule_note'] = ('The shipped meshes use MuJoCo legacy mesh inertia (absolute tetrahedron volumes about a surface '
                             'centroid), which is not invariant under anisotropic scaling; the toes bodies (0.042 kg) differ '
                             'from the engine transform by about 3e-5 under it, and by about 1e-8 under MuJoCo exact mesh '
                             'inertia. The engine keeps the shipped rule (MuJoCo computes these inertias from the scaled meshes). '
                             'The first run of this check used a 1e-5 bound for the legacy case and failed on the toes; the bound '
                             'is 1e-4 for the legacy case, with the exact-rule cross-check bound at 1e-6.')
    out['pass'] = bool(out['axis_aligned_box_rel_err'] < 1e-12 and out['rotated_box_monte_carlo_rel_err'] < 5e-3
                       and all(v['inertia_rel_err'] < 1e-4 and v['com_max_abs_dev_m'] < 5e-5 for v in legacy.values())
                       and all(v['inertia_rel_err'] < 1e-6 and v['com_max_abs_dev_m'] < 1e-6 for v in exact.values()))
    return out


def mujoco_lengthrange_attempt(nom):
    s2 = nom.spec.copy()
    s2.compiler.LRopt.useexisting = False
    t0 = time.perf_counter()
    try:
        s2.compile()
        return {'converged': True, 'seconds': round(time.perf_counter() - t0, 2)}
    except ValueError as e:
        return {'converged': False, 'error': ' '.join(str(e).split()), 'seconds': round(time.perf_counter() - t0, 2),
                'options': {'mode': int(s2.compiler.LRopt.mode), 'accel': s2.compiler.LRopt.accel,
                            'timeconst': s2.compiler.LRopt.timeconst, 'timestep': s2.compiler.LRopt.timestep,
                            'inttotal': s2.compiler.LRopt.inttotal, 'interval': s2.compiler.LRopt.interval,
                            'tolrange': s2.compiler.LRopt.tolrange}}


def length_scan_diagnostics(nom):
    m, L = nom.model, nom.scan_L
    lr = m.actuator_lengthrange
    below = (L < lr[:, 0] * 0.98).mean(0)
    above = (L > lr[:, 1] * 1.02).mean(0)
    flagged = {m.actuator(i).name: {'share_below_shipped_start': round(float(below[i]), 4),
                                    'share_above_shipped_end': round(float(above[i]), 4),
                                    'grid_min_m': round(float(L[:, i].min()), 5), 'grid_max_m': round(float(L[:, i].max()), 5),
                                    'shipped_range_m': [float(lr[i, 0]), float(lr[i, 1])]}
               for i in range(m.nu) if below[i] + above[i] > 0.01}
    hf = list(bs.INDEPENDENT_LEG_JOINTS).index('hip_flexion')
    i = m.actuator('glmax3_r').id
    short = L[:, i] < lr[i, 0] * 0.98
    lv = np.unique(nom.scan_grid[:, hf])
    by_hip = {f'{m.jnt_range[m.joint("hip_flexion_r").id, 0] + v * np.ptp(m.jnt_range[m.joint("hip_flexion_r").id]):.3f} rad':
              round(float(short[nom.scan_grid[:, hf] == v].mean()), 4) for v in lv}
    return {'grid_configurations': int(len(L)), 'grid_sha256': hashlib.sha256(nom.scan_grid.tobytes()).hexdigest(),
            'muscles_with_more_than_1pct_of_grid_outside_shipped_range_by_2pct': flagged,
            'glmax3_r_share_below_shipped_start_by_hip_flexion': by_hip,
            'note': 'Property of the shipped model (MuJoCo wrapping of these paths), present before any scaling.'}


def recorder_smoke(nom, rows):
    """The part 0a virtual-laboratory recorder on engine-built bodies: 3 s with zero excitation from keyframe 0, past the
    fall, for the shortest, tallest, lightest and heaviest bodies of the G1 prefix B0000-B0127. Impulse closure and
    detection of non-foot floor contacts, as recorder_smoke.py does for the unscaled model."""
    pref = rows[:128]
    picks = {'shortest': min(pref, key=lambda r: r['stature_m']), 'tallest': max(pref, key=lambda r: r['stature_m']),
             'lightest': min(pref, key=lambda r: r['mass_kg']), 'heaviest': max(pref, key=lambda r: r['mass_kg'])}
    out = {}
    for label, row in picks.items():
        m, spec, info = bs.build(row, nom)
        d = mujoco.MjData(m)
        mujoco.mj_resetDataKeyframe(m, d, 0)
        rec = vlab_record.FloorRecorder(m, d)
        with vlab_record.recording(m, d, rec):
            mujoco.mj_step(m, d, 3000)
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
        np.add.at(total, c[:, 0].astype(int), c[:, 6])
        pz = np.append(z['pz_pre'], rec.mass * s.subtree_linvel[0, 2])
        gap = np.diff(pz) - (total - mg) * 0.001
        nonfoot = c[c[:, 2] < 0]
        closure = float(abs(gap.sum()) / (mg * len(total) * 0.001))
        out[label] = {'body_id': row['body_id'], 'stature_m': row['stature_m'], 'mass_kg': row['mass_kg'],
                      'recorder_mass_kg': rec.mass, 'impulse_closure_whole': closure,
                      'non_foot_floor_contacts': int(len(nonfoot)),
                      'first_non_foot_contact_s': float(nonfoot[0, 0] * 0.001) if len(nonfoot) else None,
                      'pre_vs_post_bit_equal': bool(np.array_equal(z['contacts_pre'], z['contacts_post'])),
                      'other_world_contacts': int(np.sum(z['other_world_contacts'])),
                      'pass': bool(closure < 5e-3 and len(nonfoot) > 0 and np.array_equal(z['contacts_pre'], z['contacts_post'])
                                   and abs(rec.mass / row['mass_kg'] - 1) < 1e-12)}
    return out


def thigh_shank_rule(rows, nom):
    dev_a, dev_b, leg_sqrt = [], [], []
    for r in rows:
        f = r['thigh_shank_ratio_factor']
        a, b = bs.segment_factors(r, nom)
        dev_a.append(abs(a / np.sqrt(f) - 1))
        dev_b.append(abs(b * np.sqrt(f) - 1))
        leg_sqrt.append((nom.Lt * np.sqrt(f) + nom.Ls / np.sqrt(f)) / (nom.Lt + nom.Ls) - 1)
    return {'engine': 'a = (Lt + Ls) / (Lt + Ls / f), b = a / f: ratio change exactly f, hip-to-ankle length exactly constant',
            'protocol_json_text': 'thigh length times sqrt(f), shank length divided by sqrt(f)',
            'protocol_md_text': 'Thigh/shank length ratio +-6% at constant leg length',
            'Lt_m': nom.Lt, 'Ls_m': nom.Ls,
            'max_abs_rel_diff_thigh_factor': float(max(dev_a)), 'max_abs_rel_diff_shank_factor': float(max(dev_b)),
            'leg_length_change_under_sqrt_rule_range': [float(min(leg_sqrt)), float(max(leg_sqrt))]}


def merge(lanes_dir, rows):
    recs = []
    for p in sorted(Path(lanes_dir).glob('lane-*.jsonl')):
        recs += [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
    ids = [r['body_id'] for r in recs]
    expect = [r['body_id'] for r in rows]
    errors = [r for r in recs if 'error' in r]
    good = [r for r in recs if 'error' not in r]
    fps = [r['fingerprint'] for r in good]

    def mx(key):
        return float(max(r[key] for r in good))
    summary = {
        'records': len(recs), 'expected': len(expect), 'all_present_once': sorted(ids) == sorted(expect),
        'errors': [{'body_id': r['body_id'], 'error': r['error']} for r in errors],
        'checks_pass': sum(r['checks_pass'] for r in recs), 'checks_fail': [r['body_id'] for r in recs if not r['checks_pass']],
        'distinct_fingerprints': len(set(fps)),
        'max_rel_err': {k: mx(k) for k in ('mass_rel_err', 'per_body_mass_max_rel_err', 'leg_length_rel_err', 'thigh_rel_err',
                                            'shank_rel_err', 'thigh_shank_ratio_rel_err', 'segment_sum_rel_err',
                                            'hip_separation_rel_err', 'calcaneus_toes_offset_rel_err', 'strength_max_rel_err')},
        'key_clearance_max_abs_err_m': mx('key_clearance_max_abs_err_m'),
        'contact_ok_all': all(r['contact_ok'] for r in good), 'vmax_ok_all': all(r['vmax_all_equal_table'] for r in good),
        'passive_drop_finite_all': all(r['passive_drop']['finite'] for r in good),
        'passive_drop_bodies_with_warnings': [r['body_id'] for r in good if r['passive_drop']['warnings']],
        'lengthrange_ratio_over_segment_scale': {'min': float(min(r['lengthrange_ratio']['min_over_s'] for r in good)),
                                                 'max': float(max(r['lengthrange_ratio']['max_over_s'] for r in good))},
        'widest_grid_spread_muscles': sorted({r['lengthrange_ratio']['widest_grid_spread_muscle'] for r in good}),
        'footprint_ratio_over_s_kf': [float(min(min(r['footprint_ratio_over_s_kf']) for r in good)),
                                      float(max(max(r['footprint_ratio_over_s_kf']) for r in good))],
        'head_height_ratio_over_s': [float(min(r['head_height_ratio_over_s'] for r in good)),
                                     float(max(r['head_height_ratio_over_s'] for r in good))],
        'normalised_length_out_of_range_key0_max': int(max(r['normalised_length_out_of_range_key0'] for r in good)),
        'leg_length_m_range': [float(min(min(r['leg_length_m'].values()) for r in good)),
                               float(max(max(r['leg_length_m'].values()) for r in good))],
        'build_s': {'median': float(np.median([r['build_s'] for r in good])), 'max': float(max(r['build_s'] for r in good))},
        'cpu_seconds_bodies': float(sum(r['build_s'] + r['check_s'] for r in good)),
    }
    register = [{'body_id': r['body_id'], 'fingerprint': r.get('fingerprint'), 'mjb_sha256_this_install': r.get('mjb_sha256_this_install'),
                 'mass_kg': r.get('mass_total_kg'), 'leg_length_hip_to_ankle_m': r.get('leg_length_m', {}).get('r'),
                 'k_mass': r.get('k_mass'), 'thigh_factor': r.get('thigh_factor'), 'shank_factor': r.get('shank_factor'),
                 'lengthrange_ratio_min_median_max': [r['lengthrange_ratio'][k] for k in ('min', 'median', 'max')] if 'lengthrange_ratio' in r else None,
                 'checks_pass': r['checks_pass'], 'error': r.get('error')}
                for r in sorted(recs, key=lambda x: x['body_id'])]
    return summary, register


def main():
    alloc_path, proto_path, lanes_dir, out_report, out_register = sys.argv[1:6]
    assert os.environ.get('OMP_NUM_THREADS') == '1' and os.environ.get('MUJOCO_GL') == 'disable'
    assert len(os.sched_getaffinity(0)) == 1 and min(os.sched_getaffinity(0)) >= 16
    assert mujoco.__version__ == '3.17.0' and version('myosuite') == '3.1.0' and version('myo-sim') == '0.2.5'
    assert sha(alloc_path) == ALLOCATION_SHA256 and sha(proto_path) == PROTOCOL_SHA256
    import myo_sim
    pinned = {k: sha(myo_sim.MODELS_DIR / k) == v for k, v in PINNED.items()}
    assert all(pinned.values())
    rows = json.loads(Path(alloc_path).read_text())['bodies']['table']
    t0 = time.perf_counter()
    rep = {'schema': 'physics-source-s0-part0b-check', 'scope': 'body-scaling engine, environment B, simulated bodies only',
           'versions': {'mujoco': mujoco.__version__, 'myosuite': version('myosuite'), 'myo_sim': version('myo-sim'),
                        'numpy': np.__version__},
           'inputs': {'ALLOCATION.json': ALLOCATION_SHA256, 'PROTOCOL.json': PROTOCOL_SHA256, 'pinned_model_files_match': pinned},
           'code_sha256': {p.name: sha(p) for p in (HERE / 'body_scaling.py', HERE / 'build_bodies.py', Path(__file__).resolve(),
                                                   HERE / 'vlab_record.py', HERE / 'run_build_lanes.sh')}}
    nom = bs.Nominal()
    base = nom.model
    import myosuite
    env = myosuite.make_env('myoLegWalk-v0', render_mode=None)
    me = env.unwrapped.model
    unit, _, _ = bs.build(nom.unit_row(), nom, walking_env=False)
    unit_w, _, _ = bs.build(nom.unit_row(), nom, walking_env=True)
    fresh = bs.Nominal()
    unit_fresh, _, _ = bs.build(fresh.unit_row(), fresh, walking_env=True)
    b0a, _, _ = bs.build(rows[0], nom)
    b0b, _, _ = bs.build(rows[0], fresh)
    h = {'base_mjb': mjb_sha256(base), 'unit_mjb': mjb_sha256(unit), 'base_fp': vlab_record.model_fingerprint(base),
         'unit_fp': vlab_record.model_fingerprint(unit), 'env_mjb': mjb_sha256(me), 'unit_walk_mjb': mjb_sha256(unit_w),
         'env_fp': vlab_record.model_fingerprint(me), 'unit_walk_fp': vlab_record.model_fingerprint(unit_w),
         'unit_walk_fresh_fp': vlab_record.model_fingerprint(unit_fresh),
         'B0000_fp_twice': [vlab_record.model_fingerprint(b0a), vlab_record.model_fingerprint(b0b)]}
    rep['unit_factor_build'] = {
        'unmodified_model': 'MjSpec of myoLegWalk-v0 as MyoSuite 3.1.0 resolves and compiles it (ModelBuilder.build), before the environment edits',
        'unmodified_mjb_sha256_this_install': h['base_mjb'], 'unit_build_mjb_sha256_this_install': h['unit_mjb'],
        'unmodified_fingerprint': h['base_fp'], 'unit_build_fingerprint': h['unit_fp'],
        'walking_env_model_mjb_sha256_this_install': h['env_mjb'], 'unit_build_with_env_edits_mjb_sha256': h['unit_walk_mjb'],
        'walking_env_model_fingerprint': h['env_fp'], 'unit_build_with_env_edits_fingerprint': h['unit_walk_fp'],
        'part0a_policy_walk_model_fingerprint': PART0A_FINGERPRINT,
        'repeat_builds_fingerprints': {'unit_with_env_edits_fresh_parse': h['unit_walk_fresh_fp'], 'B0000_twice': h['B0000_fp_twice']},
        'reproduces_mjb': h['base_mjb'] == h['unit_mjb'] and h['env_mjb'] == h['unit_walk_mjb'],
        'reproduces_fingerprint': h['base_fp'] == h['unit_fp'] and h['env_fp'] == h['unit_walk_fp'] == PART0A_FINGERPRINT,
        'deterministic': h['unit_walk_fresh_fp'] == h['unit_walk_fp'] and h['B0000_fp_twice'][0] == h['B0000_fp_twice'][1],
        'note': 'MJB bytes embed absolute asset paths, so MJB sha256 values hold for this install only; the fingerprint is path-independent.'}
    rep['nominal_model'] = {'mass_kg': nom.mass_kg, 'thigh_offset_Lt_m': nom.Lt, 'shank_offset_Ls_m': nom.Ls,
                            'stature_assumed_m': bs.NOMINAL_STATURE_M, 'contact_time_constant_s': nom.contact_time_constant_s,
                            'friction': nom.friction, 'vmax_l0_per_s': nom.vmax, 'foot_contact_geoms': nom.foot_geoms,
                            'keyframe_foot_clearance_m': nom.key_clearance}
    rep['uniform_scale_tests'] = [uniform_test(nom, s) for s in (0.90, 1.15)]
    rep['inertia_tests'] = inertia_tests(nom)
    rep['mujoco_lengthrange_default_attempt'] = mujoco_lengthrange_attempt(nom)
    rep['length_scan_diagnostics'] = length_scan_diagnostics(nom)
    rep['thigh_shank_rule'] = thigh_shank_rule(rows, nom)
    rep['recorder_smoke_scaled_bodies'] = recorder_smoke(nom, rows)
    summary, register = merge(lanes_dir, rows)
    rep['body_table_build'] = summary
    rep['check_seconds'] = round(time.perf_counter() - t0, 1)
    rep['all_pass'] = bool(rep['unit_factor_build']['reproduces_mjb'] and rep['unit_factor_build']['reproduces_fingerprint']
                           and rep['unit_factor_build']['deterministic'] and all(t['pass'] for t in rep['uniform_scale_tests'])
                           and rep['inertia_tests']['pass'] and all(v['pass'] for v in rep['recorder_smoke_scaled_bodies'].values())
                           and summary['all_present_once'] and not summary['errors']
                           and summary['checks_pass'] == summary['expected'] and summary['distinct_fingerprints'] == summary['expected']
                           and not summary['passive_drop_bodies_with_warnings'])
    Path(out_report).write_text(json.dumps(rep, indent=1) + '\n')
    text = '[\n' + ',\n'.join(json.dumps(r, separators=(',', ':')) for r in register) + '\n]\n'
    Path(out_register).write_text(text)
    print(json.dumps({k: rep[k] for k in ('unit_factor_build', 'all_pass')}, indent=1))
    print(json.dumps(summary, indent=1)[:4000])


if __name__ == '__main__':
    main()
