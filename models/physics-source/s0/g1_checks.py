"""Checks behind the G1 implementation choices (environment B, nominal body, simulation only). Writes one JSON file.

1. The tutorial's initial state in myo_sim 0.2.5: foot penetration at its 0.92 m root height, and the left-foot load
   at the first controller update.
2. The tutorial's rate signals against finite differences of its own angle signals (dalpha, dphi_knee), over the
   first 0.4 s of a rollout with the shipped parameters.
3. The shipped parameters under each sensor mapping (one rollout each).
4. The best parameters of the nominal and planar-nominal searches reproduce their objective with the current code.
5. The planarised nominal body equals the free body at the initial state (largest body-position difference).
6. The floor-unexplained external wrench of the recorded best walks (free body: numerical floor; planar: joint wrench).

Usage: python -I g1_checks.py <3D SUMMARY.json> <planar SUMMARY.json> <out json>
"""
import json
import math
import sys
from pathlib import Path

import mujoco
import numpy as np
from myo_sim.physics.joint_coupling import project_joint_couplings

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body_scaling as bs  # noqa: E402
import g1_reflex as g1  # noqa: E402
import g1_search as gs  # noqa: E402
import g1_walk as gw  # noqa: E402

TUTORIAL_JOINTS_DEG = {'hip_flexion_r': -10, 'hip_flexion_l': 25, 'knee_angle_r': 15, 'knee_angle_l': 0,
                       'ankle_angle_r': 0, 'ankle_angle_l': -10}


def main(s3, sp, out):
    LocoCtrl, base = g1.load_reflex(gs.REFLEX_SRC)
    nom = bs.Nominal()
    m, spec, _ = bs.build(nom.unit_row(), nom)
    rep = {'schema': 'physics-source-s0-g1-checks', 'scope': 'simulation only, nominal body'}

    # 1. tutorial initial state
    w = g1.Walker(m, LocoCtrl, 'published')
    d = w.d
    mujoco.mj_resetData(m, d)
    d.qpos[:] = m.key_qpos[g1.INIT_KEY]
    d.qvel[:] = m.key_qvel[g1.INIT_KEY]
    project_joint_couplings(w.couplings, d.qpos, d.qvel)   # what env.reset does
    for name, deg in TUTORIAL_JOINTS_DEG.items():
        d.qpos[w.q[name]] = math.radians(deg)                # the tutorial then overwrites these, no re-projection
    d.qpos[0] = d.qpos[1] = 0.0
    d.qpos[2] = 0.92
    mujoco.mj_forward(m, d)
    pen = {s: -g1.lowest_foot_z(m, d, [g for g in w.foot_geoms if m.body(m.geom_bodyid[g]).name.endswith('_' + s)]) for s in 'rl'}
    sd = d.sensordata
    rep['tutorial_initial_state'] = {
        'root_height_m': 0.92, 'foot_penetration_m': pen,
        'left_foot_load_bw': float((sd[w.sens['l_foot']] + sd[w.sens['l_toes']]) / w.weight),
        'right_foot_load_bw': float((sd[w.sens['r_foot']] + sd[w.sens['r_toes']]) / w.weight)}
    # at the tutorial pose with the lowest foot point 2 mm above the floor, the controller's first update
    w2 = g1.Walker(m, LocoCtrl, 'published')
    d2 = w2.d
    d2.qpos[:] = d.qpos
    d2.qvel[:] = d.qvel
    mujoco.mj_forward(m, d2)
    d2.qpos[2] += 0.002 - g1.lowest_foot_z(m, d2, w2.foot_geoms)
    mujoco.mj_forward(m, d2)
    w2.ctrl.reset()
    w2.ctrl.set_control_params(base)
    w2.ctrl.update(w2.sensors())
    rep['tutorial_pose_2mm_clearance_first_update_phases'] = {
        leg: [k for k, v in w2.ctrl.spinal_control_phase[leg].items() if v] for leg in ('r_leg', 'l_leg')}

    # 2. rate signals against finite differences
    w = g1.Walker(m, LocoCtrl, 'consistent')
    w.reset(base, 1.25)
    prev, pairs = None, {k: [] for k in ('published_dalpha', 'consistent_dalpha', 'published_dphi_knee', 'consistent_dphi_knee')}
    for _ in range(40):
        w.mapping = 'consistent'
        sc = w.sensors()
        w.mapping = 'published'
        sp_ = w.sensors()
        w.mapping = 'consistent'
        if prev is not None:
            for leg in ('r_leg', 'l_leg'):
                fa = (sc[leg]['alpha'] - prev[leg]['alpha']) / g1.CTRL_DT
                fk = (sc[leg]['phi_knee'] - prev[leg]['phi_knee']) / g1.CTRL_DT
                pairs['published_dalpha'].append((fa, sp_[leg]['dalpha']))
                pairs['consistent_dalpha'].append((fa, sc[leg]['dalpha']))
                pairs['published_dphi_knee'].append((fk, sp_[leg]['dphi_knee']))
                pairs['consistent_dphi_knee'].append((fk, sc[leg]['dphi_knee']))
        prev = sc
        w.control_step()
        if w.fallen():
            break
    rep['rate_signal_vs_finite_difference_correlation'] = {
        k: float(np.corrcoef(np.array(v)[:, 0], np.array(v)[:, 1])[0, 1]) for k, v in pairs.items()}
    rep['rate_signal_samples'] = len(pairs['published_dalpha'])

    # 3. shipped parameters under each mapping
    rep['shipped_parameters_rollouts'] = {}
    for mpg in g1.MAPPINGS:
        r = g1.Walker(m, LocoCtrl, mpg).rollout(base, 1.25)
        rep['shipped_parameters_rollouts'][mpg] = {k: r[k] for k in ('J', 't_s', 'distance_m')}

    # 4. reproduction of the searches' best objective, 5. planar equivalence, 6. unexplained wrench
    rep['reproduction'] = {}
    rep['unexplained_wrench_best_walks'] = {}
    for tag, path in (('3d', s3), ('planar', sp)):
        S = json.loads(Path(path).read_text())
        mm, ss, _ = bs.build(nom.unit_row(), nom)
        if tag == 'planar':
            mm = g1.planarise(ss)
            ww = g1.PlanarWalker(mm, LocoCtrl, S['chosen_mapping'])
        else:
            ww = g1.Walker(mm, LocoCtrl, S['chosen_mapping'])
        r = ww.rollout(np.array(S['best_params']), S['target_speed_m_s'])
        rep['reproduction'][tag] = {'summary_best_J': S['best_J'], 'recomputed_J': r['J'], 'equal': bool(r['J'] == S['best_J'])}
        raw = gw.record_walk(ww, np.array(S['best_params']), S['target_speed_m_s'])
        num = gw.walk_numbers(raw)
        rep['unexplained_wrench_best_walks'][tag] = {'unexplained_force_rms_bw': num.get('unexplained_force_rms_bw'),
                                                    'unexplained_moment_rms_n_m': num.get('unexplained_moment_rms_n_m'),
                                                    'steady_s': num['steady_s'], 'fell_at_s': num['fell_at_s']}
        rep.setdefault('best_walk_gate_numbers', {})[tag] = num
    m3, sp3, _ = bs.build(nom.unit_row(), nom)
    mp_, spp, _ = bs.build(nom.unit_row(), nom)
    mp_ = g1.planarise(spp)
    w3, wp = g1.Walker(m3, LocoCtrl, 'consistent'), g1.PlanarWalker(mp_, LocoCtrl, 'consistent')
    w3.reset(base, 1.25)
    wp.reset(base, 1.25)
    diffs = [float(np.abs(w3.d.xpos[m3.body(m3.body(i).name).id] - wp.d.xpos[mp_.body(m3.body(i).name).id]).max())
             for i in range(1, m3.nbody)]
    rep['planar_vs_free_initial_state'] = {'largest_body_position_difference_m': max(diffs),
                                           'left_foot_load_bw': {'free': w3.init_load_bw, 'planar': wp.init_load_bw}}
    rep['code_sha256'] = {f: g1.sha256(HERE / f) for f in ('g1_checks.py', 'g1_reflex.py', 'g1_walk.py', 'body_scaling.py')}
    Path(out).write_text(json.dumps(rep, indent=1, default=gs.jsonable) + '\n')
    print(json.dumps(rep, indent=1, default=gs.jsonable))


if __name__ == '__main__':
    main(*sys.argv[1:4])
