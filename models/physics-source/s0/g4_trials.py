"""G4 controller trials (environment B, simulation only): every tracking design built in S0 part 0e, run on the
nominal body with three training-people references for up to 12 s, plus a 2 s quiet-standing hold and an ideal
joint-torque diagnostic. Records survival, tracking errors, residual use and wall time. Writes one JSON file.

Usage: python -I g4_trials.py <refs dir> <GATE-THRESHOLDS.json> <out json> [walk keys ...]
"""
import json
import sys
import time
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body_scaling as bs  # noqa: E402
import gate_apply as ga  # noqa: E402
import g4_reference as gr  # noqa: E402
import g4_track as gt  # noqa: E402
from g1_reflex import lowest_foot_z  # noqa: E402

DESIGNS = {
    'forward_linearised_unweighted': dict(TR='Tracker', REACHABLE_BOUNDS=False, INERTIA_WEIGHTS=False, LAMBDA_ACT=0.05,
                                          LAMBDA_RES=0.25, W_ROOT_T=1.0, W_ROOT_R=1.0, KZ_ROOT=None, OMEGA_ROOT_T=None, OM=4.0),
    'forward_linearised_root_weighted': dict(TR='Tracker', REACHABLE_BOUNDS=True, INERTIA_WEIGHTS=False, LAMBDA_ACT=0.05,
                                             LAMBDA_RES=0.25, W_ROOT_T=10.0, W_ROOT_R=3.0, KZ_ROOT=0.0, OMEGA_ROOT_T=np.pi, OM=4.0),
    'forward_linearised_inertia_weighted': dict(TR='Tracker', REACHABLE_BOUNDS=True, INERTIA_WEIGHTS=True, LAMBDA_ACT=1.0,
                                                LAMBDA_RES=10.0, W_ROOT_T=1.0, W_ROOT_R=1.0, KZ_ROOT=0.0, OMEGA_ROOT_T=np.pi, OM=4.0),
    'inverse_dynamics_current_contacts': dict(TR='TrackerID', OM=4.0),
    'joint_pd_static_optimisation': dict(TR='TrackerPD', KJ=800.0, KR_T=100.0, KR_R=100.0, KR_Z=0.0, OM=4.0),
}


def apply(cfg):
    cfg = dict(cfg)
    tr = cfg.pop('TR')
    om = cfg.pop('OM')
    gt.OMEGA = 2 * np.pi * om
    gt.KP, gt.KD = gt.OMEGA ** 2, 2 * gt.OMEGA
    if cfg.get('KZ_ROOT', 0) is None:
        cfg['KZ_ROOT'] = gt.KP
    if cfg.get('OMEGA_ROOT_T', 0) is None:
        cfg['OMEGA_ROOT_T'] = gt.OMEGA
    for k, v in cfg.items():
        setattr(gt, k, v)
    return {'Tracker': ORIG_TRACKER, 'TrackerID': gt.TrackerID, 'TrackerPD': gt.TrackerPD}[tr]


ORIG_TRACKER = gt.Tracker


def standing(m, kin, cls, n=200):
    class Ref:
        pass
    q = kin.qpos_of(np.zeros(3), gt.RN, np.zeros(14))
    d = mujoco.MjData(m)
    d.qpos[:] = q
    mujoco.mj_kinematics(m, d)
    q[2] -= lowest_foot_z(m, d, gt.BodyReference.foot_geoms(m)) + gt.PENETRATION_M
    br = Ref()
    br.qpos, br.qvel, br.qacc = np.tile(q, (n + 1, 1)), np.zeros((n + 1, m.nv)), np.zeros((n + 1, m.nv))
    d = mujoco.MjData(m)
    d.qpos[:] = q
    mujoco.mj_forward(m, d)
    tr = cls(m, kin, br)
    fell = None
    for k in range(n):
        tr.control(d, k)
        mujoco.mj_step(m, d, 10)
        if d.xpos[kin.pelvis][2] < 0.6 * q[2]:
            fell = (k + 1) * gt.CTRL_DT
            break
    lg = tr.log
    bw = float(m.body_mass.sum()) * gt.G
    tail = slice(len(lg['res_applied']) // 2, None)
    return {'held_s': fell if fell else n * gt.CTRL_DT, 'fell': fell is not None,
            'joint_error_rms_deg_last_second_median': float(np.median(lg['track_err_q_rms_deg'][tail])),
            'root_error_mm_last_second_median': float(np.median(lg['track_err_root_mm'][tail])),
            'residual_force_mean_bw_last_second': float(np.mean(np.linalg.norm(np.asarray(lg['res_applied'][tail])[:, :3], axis=1)) / bw),
            'activation_mean_last_second': float(np.mean(lg['act_mean'][tail]))}


def ideal_torque(m, kin, br, n, capped):
    d = mujoco.MjData(m)
    d.qpos[:] = br.qpos[0]
    d.qvel[:] = br.qvel[0]
    mujoco.mj_forward(m, d)
    mass = float(m.body_mass.sum())
    cap = np.array([gt.RES_FXY_CAP_BW, gt.RES_FXY_CAP_BW, gt.RES_FZ_CAP_BW] + [gt.RES_M_CAP_BW_M] * 3) * mass * gt.G
    fell = None
    e = np.zeros(m.nv)
    for k in range(n):
        mujoco.mj_differentiatePos(m, e, 1.0, d.qpos, br.qpos[k])
        ev = br.qvel[k] - d.qvel
        tau = np.zeros(m.nv)
        tau[kin.da] = 800 * e[kin.da] + 2 * np.sqrt(800) * ev[kin.da]
        F = 100 * mass * e[:3] + 20 * mass * ev[:3]
        F[2] = 20 * mass * ev[2]
        M = 1000 * e[3:6] + 200 * ev[3:6]
        r = np.concatenate([F, M])
        tau[:6] = np.clip(r, -cap, cap) if capped else r
        d.ctrl[:] = 0.0
        d.qfrc_applied[:] = tau
        mujoco.mj_step(m, d, 10)
        if d.xpos[kin.pelvis][2] < 0.6 * 0.956:
            fell = (k + 1) * gt.CTRL_DT
            break
    return {'survived_s': fell if fell else n * gt.CTRL_DT, 'joint_error_rms_deg_at_end': float(np.degrees(np.sqrt(np.mean(e[kin.da] ** 2))))}


def main(refs_dir, gate_p, out_p, keys):
    G = json.loads(Path(gate_p).read_text())
    nom = bs.Nominal()
    gt.set_nominal(nom)
    row = nom.unit_row()
    row.update({'stature_m': 1.70, 'speed_factor': 1.0})
    m, _, _ = bs.build(row, nom)
    kin = gr.Kin(m)
    out = {'schema': 'physics-source-s0-g4-controller-trials', 'body': 'nominal (unit factors), speed factor 1.0',
           'references': keys, 'designs': {}, 'horizon_s': 12.0}
    for name, cfg in DESIGNS.items():
        cls = apply(cfg)
        gt.Tracker = cls
        rec = {'config': {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in cfg.items()}, 'walks': {}}
        rec['standing_2s'] = standing(m, kin, cls)
        for key in keys:
            ref = gt.load_ref(Path(refs_dir) / f'REF-{key}.npz')
            t0 = time.perf_counter()
            raw, info = gt.walk(m, kin, ref, row)
            pw = ga.per_walk(raw, G)
            steps = len(raw['foot_fz_pre'])
            rec['walks'][key] = {'fell_at_s': info['fell_at_s'], 'wall_s': time.perf_counter() - t0,
                                 'wall_per_simulated_s': (time.perf_counter() - t0) / max(steps * gt.H, 1e-9),
                                 'pass': pw['pass'], 'failed': pw.get('failed'),
                                 'retarget': {k: info[k] for k in ('target_speed_m_s', 'leg_ratio', 'stride_time_s', 'cadence_target_steps_min',
                                                                   'lowest_foot_after_correction_mm', 'swing_clearance_min_mm',
                                                                   'ankle_dorsiflexion_added_deg_max')},
                                 'foot_peak_bw_first_second': (raw['foot_fz_pre'][:1000].max(axis=0) / (float(raw['mass_kg']) * gt.G)).tolist()}
            print(name, key, rec['walks'][key]['fell_at_s'], round(rec['walks'][key]['wall_s'], 2), flush=True)
        out['designs'][name] = rec
    gt.Tracker = ORIG_TRACKER
    apply(DESIGNS['forward_linearised_unweighted'])
    ideal = {}
    for key in keys:
        ref = gt.load_ref(Path(refs_dir) / f'REF-{key}.npz')
        v_t, _ = gt.target_speed(row, ref)
        k_leg = row['segment_scale'] * gt.NOMINAL_LEG / ref['leg']
        br = gt.BodyReference(kin, ref, v_t, k_leg, 600)
        ideal[key] = {'capped_root': ideal_torque(m, kin, br, 600, True), 'free_root': ideal_torque(m, kin, br, 600, False)}
    out['ideal_joint_torque_diagnostic'] = {
        'what': 'joint torques applied directly (no muscles): PD 800 N m/rad on every independent leg angle, root PD wrench; 10 ms hold',
        'results': ideal}
    Path(out_p).write_text(json.dumps(out, indent=1, default=float) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:] or ['SUBJ011_1', 'SUBJ062_1', 'SUBJ112_1'])
