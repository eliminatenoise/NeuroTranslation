"""G4 engineering part: tracking walks of the nominal (or any) body on the contact-consistent references of
g4c_reference.py, with the controllers of g4_track.py and the new ones of this part. Environment B. Simulated values
only. The recorder, fall rule and returned arrays are those of g4_track.walk (part 0e), so gate_apply.per_walk judges
the walks unchanged.
"""
import time

import mujoco
import numpy as np

import g4_track as gt
import g4c_reference as cr

CTRL_DT = 0.01


def make_reference(m, kin, ref, row, horizon_s=12.0, cache=None, report=True, **kw):
    v_t, v_raw = gt.target_speed(row, ref)
    leg_body = float(row['segment_scale']) * gt.NOMINAL_LEG
    k = leg_body / ref['leg']
    rt = cr.Retarget(m, kin, ref, v_t, k, **{k_: v for k_, v in kw.items() if k_ in ('n_phase', 'clearance_max', 'penetration', 'clearance_ramp', 'events', 'clearance_ramp_off', 'w_zacc', 'trim_strike', 'trim_off', 'flat_w', 'flat_on', 'flat_off', 'heel_deg', 'heel_pre', 'td_v_w', 'td_v', 'td_window_s', 'off_v_w', 'off_v', 'off_window_s')})
    import os
    import pickle
    if cache and os.path.exists(cache):
        with open(cache, 'rb') as f:
            st = pickle.load(f)
        rt.X, rt.dz_coef, rt.dq_coef, info = st['X'], st['dz_coef'], st['dq_coef'], st['info']
    else:
        info = rt.solve()
        if cache:
            with open(cache, 'wb') as f:
                pickle.dump({'X': rt.X, 'dz_coef': rt.dz_coef, 'dq_coef': rt.dq_coef, 'info': info}, f)
    n = int(round(horizon_s / CTRL_DT))
    br = cr.Reference(rt, n + 1)
    meta = {'target_speed_m_s': v_t, 'target_speed_unclipped_m_s': v_raw, 'leg_ratio': k, 'stride_time_s': rt.T,
            'cadence_target_steps_min': 120.0 / rt.T, 'retarget_solve': info, 'contact_report': rt.contact_report() if report else None}
    return br, meta


def walk(m, kin, br, tracker_cls, horizon_s=12.0, tracker_kw=None, log_every=0):
    """One walk of a compiled body on a precomputed reference br (qpos/qvel/qacc at the control instants)."""
    t0 = time.perf_counter()
    d = mujoco.MjData(m)
    d.qpos[:] = br.qpos[0]
    d.qvel[:] = br.qvel[0]
    mujoco.mj_forward(m, d)
    tr = tracker_cls(m, kin, br, **(tracker_kw or {}))
    tick = int(getattr(tr, 'tick', 10))  # control interval in ms (10 unless the setting gives tick_ms)
    n = int(round(horizon_s * 1000 / tick))
    rec = gt.G4Recorder(m, d)
    stand = gt.standing_pelvis_height(m, kin)
    floor = m.geom('floor').id
    foot_ids = {m.body(b).id for b in gt.FOOT_BODIES}
    is_foot = np.array([m.geom_bodyid[g] in foot_ids for g in range(m.ngeom)])
    fell_at = None
    import vlab_record
    with vlab_record.recording(m, d, rec):
        for kk in range(n):
            tr.control(d, kk)
            mujoco.mj_step(m, d, tick)
            if not np.isfinite(d.qpos).all() or d.xpos[kin.pelvis][2] < gt.FALL_PELVIS_FRACTION * stand or \
                    gt.nonfoot_floor_contact(m, d, floor, is_foot):
                fell_at = round((kk + 1) * tick * 0.001, 3)
                break
    s = mujoco.MjData(m)
    st = np.empty(mujoco.mj_stateSize(m, mujoco.mjtState.mjSTATE_INTEGRATION))
    mujoco.mj_getState(m, d, st, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_setState(m, s, st, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(m, s)
    mujoco.mj_subtreeVel(m, s)
    raw = rec.arrays()
    raw['pz_end'] = np.float64(rec.mass * s.subtree_linvel[0, 2])
    raw['P_end'] = rec.mass * s.subtree_linvel[0].copy()
    raw['L_end'] = s.subtree_angmom[0].copy()
    raw['forward_dir'] = np.array([1.0, 0.0])
    raw['standing_pelvis_z'] = np.float64(stand)
    raw['fell_at_s'] = np.float64(np.nan if fell_at is None else fell_at)
    lg = {k_: np.asarray(v_) for k_, v_ in tr.log.items()}
    for k_, v_ in lg.items():
        if v_.dtype != object and v_.size:
            raw['ctrl_' + k_] = v_.astype(np.float32)
    info = {'fell_at_s': fell_at, 'standing_pelvis_z_m': stand, 'wall_s': time.perf_counter() - t0,
            'sim_s': len(raw['foot_fz_pre']) * 0.001}
    i0 = int(2000 / tick)
    if 'track_err_q_rms_deg' in lg and len(lg['track_err_q_rms_deg']) > i0:
        sl = slice(i0, None)
        info.update({'track_err_q_rms_deg_median': float(np.median(lg['track_err_q_rms_deg'][sl])),
                     'track_err_root_mm_median': float(np.median(lg['track_err_root_mm'][sl])),
                     'activation_mean': float(np.mean(lg['act_mean'][sl]))})
    return raw, info
