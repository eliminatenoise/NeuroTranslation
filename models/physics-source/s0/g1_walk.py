"""G1 walks recorded at every 1 ms physics step by the virtual laboratory recorder (vlab_record.py), and their
per-walk realism-gate numbers (PROTOCOL.md 7.2 and 7.7). Environment B. Simulated values only.

A walk lasts 12 s (PROTOCOL.md 7.2); the first 2 s are discarded and the steady part is 2 s to the end of the walk or
to a fall. On top of the part 0a recorder this records, at every step, the whole-model linear and angular momentum and
the full floor contact force and its moment about the centre of mass, so that the external wrench the floor does not
explain can be computed: (P[k+1] - P[k]) / dt - F_floor[k] - m g, and the same for the angular momentum about the
centre of mass. For a free-floating body it is a numerical-error check (it must be near zero); for the planar fallback
it is the force and moment by which the planar joints hold the pelvis (lateral force, roll and yaw moments), which the
protocol's check "no external force other than the logged tracking residual" has to count.

Per-walk numbers use the definitions of part0a_check.gait_metrics (per-foot vertical floor force, a foot is loaded at
20 N or more, a stance is a complete loaded run inside the steady part): stance peaks / body weight, stance times,
cadence, double support per stride, flight, mean forward speed; and the impulse closure of part0a_check.
"""
import json

import mujoco
import numpy as np

import g1_reflex as g1
import vlab_record

G_VLAB = 9.81
H = 0.001
WARMUP_S = 2.0
LOADED_N = 20.0


class G1Recorder(vlab_record.FloorRecorder):
    def __init__(self, model, data):
        super().__init__(model, data)
        self.extra = {k: [] for k in ('P', 'L', 'F_floor', 'M_floor_com', 'com')}

    def before_step(self):
        super().before_step()
        m, s = self.m, self.snapshot          # forwarded copy of the integration state (time t)
        F = np.zeros(3)
        M = np.zeros(3)
        com = s.subtree_com[0].copy()
        for i in range(s.ncon):
            c = s.contact[i]
            if c.efc_address < 0:
                continue
            g1_, g2_ = int(c.geom[0]), int(c.geom[1])
            if self.floor not in (g1_, g2_):
                continue
            sign = 1.0 if g1_ == self.floor else -1.0
            mujoco.mj_contactForce(m, s, i, self.w6)
            f = sign * (c.frame.reshape(3, 3).T @ self.w6[:3])
            F += f
            M += np.cross(c.pos - com, f)
        e = self.extra
        e['P'].append(self.mass * s.subtree_linvel[0].copy())
        e['L'].append(s.subtree_angmom[0].copy())
        e['F_floor'].append(F)
        e['M_floor_com'].append(M)
        e['com'].append(com)

    def arrays(self):
        out = super().arrays()
        for k, v in self.extra.items():
            out[f'extra_{k}'] = np.asarray(v)
        return out


def record_walk(walker, params, v_target, horizon_s=g1.HORIZON_S):
    """Run one walk with the recorder around every physics step; stop at a fall (the gate's rule, checked at every
    control step) or at the horizon."""
    m, d = walker.m, walker.d
    walker.reset(params, v_target)
    rec = G1Recorder(m, d)
    n = int(round(horizon_s / g1.CTRL_DT))
    fell_at = None
    pelvis_z, stim = [], []
    with vlab_record.recording(m, d, rec):
        for k in range(n):
            walker.control_step()
            pelvis_z.append(float(d.xpos[walker.pelvis][2]))
            stim.append(d.ctrl.copy())
            if walker.fallen():
                fell_at = round((k + 1) * g1.CTRL_DT, 3)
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
    raw['pelvis_z_ctrl'] = np.asarray(pelvis_z)
    raw['excitation_ctrl'] = np.asarray(stim, dtype=np.float32)
    raw['forward_dir'] = walker.forward_dir.copy()
    raw['standing_pelvis_z'] = np.float64(walker.standing_pelvis_z)
    raw['fell_at_s'] = np.float64(np.nan if fell_at is None else fell_at)
    raw['init_root_z'] = np.float64(walker.init_root_z)
    return raw


def segments(mask):
    mm = np.concatenate(([False], mask, [False]))
    dd = np.diff(mm.astype(np.int8))
    return list(zip(np.flatnonzero(dd == 1), np.flatnonzero(dd == -1)))


def walk_numbers(raw, stance_bounds_s=None):
    """Per-walk realism-gate numbers. stance_bounds_s: (low, high) seconds from the training people (GATE-THRESHOLDS),
    or None if not frozen yet."""
    mass = float(raw['mass_kg'])
    bw = mass * G_VLAB
    foot = raw['foot_fz_pre']
    n = len(foot)
    i0 = int(WARMUP_S / H)
    out = {'steps': int(n), 'fell_at_s': None if np.isnan(raw['fell_at_s']) else float(raw['fell_at_s'])}
    steady_s = max(0.0, (n - i0) * H)
    out['steady_s'] = steady_s
    nonfoot_steady = int((raw['contacts_pre'][:, 2] < 0)[raw['contacts_pre'][:, 0] >= i0].sum()) if len(raw['contacts_pre']) else 0
    pel_z = raw['pelvis_xyz'][:, 2]
    low = bool((pel_z[i0:] < g1.FALL_PELVIS_FRACTION * float(raw['standing_pelvis_z'])).any()) if n > i0 else True
    out['no_fall'] = bool(steady_s >= 8.0 and nonfoot_steady == 0 and not low)
    if n <= i0 + 1000:
        out['pass'] = False
        return out
    f = foot[i0:]
    loaded = f >= LOADED_N
    out['flight_fraction'] = float(np.mean(~loaded.any(axis=1)))
    peaks, durs, strikes = [], [], []
    for side in range(2):
        for a, b in segments(loaded[:, side]):
            if a == 0 or b == len(f):
                continue
            peaks.append(f[a:b, side].max() / bw)
            durs.append((b - a) * H)
            strikes.append((a, side))
    strikes.sort()
    out['full_stances'] = len(peaks)
    dur = len(f) * H
    out['cadence_steps_min'] = float(len(strikes) / dur * 60.0)
    pr = raw['pelvis_xyz'][i0:, :2]
    out['speed_m_s'] = float((pr[-1] - pr[0]) @ raw['forward_dir'] / dur)
    ds = []
    for side in range(2):
        st = [a for a, s_ in strikes if s_ == side]
        for a, b in zip(st[:-1], st[1:]):
            ds.append(float(np.mean(loaded[a:b].all(axis=1))))
    out['double_support_median'] = float(np.median(ds)) if ds else None
    if peaks:
        out['stance_peak_bw'] = {'median': float(np.median(peaks)), 'p99': float(np.percentile(peaks, 99)), 'max': float(np.max(peaks))}
        out['stance_time_s'] = {'median': float(np.median(durs)), 'p01': float(np.percentile(durs, 1)),
                                'p99': float(np.percentile(durs, 99))}
    # vertical impulse closure (part0a_check definition), whole walk and steady part
    total_fz = foot.sum(axis=1) + raw['nonfoot_fz_pre']
    pz = np.append(raw['pz_pre'], raw['pz_end'])
    gap = np.diff(pz) - (total_fz - bw) * H
    out['closure_whole'] = float(abs(gap.sum()) / (bw * n * H))
    out['closure_steady'] = float(abs(gap[i0:].sum()) / (bw * (n - i0) * H))
    # external wrench not explained by the floor (numerical check for free bodies; planar joint wrench otherwise)
    P = np.vstack([raw['extra_P'], raw['P_end'][None]])
    L = np.vstack([raw['extra_L'], raw['L_end'][None]])
    Fx = np.diff(P, axis=0) / H - raw['extra_F_floor'] - np.array([0.0, 0.0, -bw])
    Mx = np.diff(L, axis=0) / H - raw['extra_M_floor_com']
    fwd = np.array([raw['forward_dir'][0], raw['forward_dir'][1], 0.0])
    lat = np.cross([0.0, 0.0, 1.0], fwd)
    out['unexplained_force_rms_bw'] = {'forward': float(np.sqrt(np.mean((Fx[i0:] @ fwd) ** 2)) / bw),
                                       'lateral': float(np.sqrt(np.mean((Fx[i0:] @ lat) ** 2)) / bw),
                                       'vertical': float(np.sqrt(np.mean(Fx[i0:, 2] ** 2)) / bw)}
    out['unexplained_moment_rms_n_m'] = {'roll': float(np.sqrt(np.mean((Mx[i0:] @ fwd) ** 2))),
                                         'pitch': float(np.sqrt(np.mean((Mx[i0:] @ lat) ** 2))),
                                         'yaw': float(np.sqrt(np.mean(Mx[i0:, 2] ** 2)))}
    # criteria
    c = {}
    c['no_fall'] = out['no_fall']
    c['speed'] = 0.90 <= out['speed_m_s'] <= 1.75
    c['cadence'] = 90.0 <= out['cadence_steps_min'] <= 140.0
    c['peak_force'] = bool(peaks) and 1.00 <= out['stance_peak_bw']['median'] <= 1.30 and out['stance_peak_bw']['p99'] <= 1.50
    c['double_support'] = out['double_support_median'] is not None and 0.15 <= out['double_support_median'] <= 0.30
    c['flight'] = out['flight_fraction'] < 0.005
    c['closure'] = out['closure_steady'] < 0.005 and out['closure_whole'] < 0.005
    if stance_bounds_s is None:
        c['stance_time'] = None
    else:
        lo, hi = stance_bounds_s
        inside = [lo <= t <= hi for t in durs]
        c['stance_time'] = bool(durs) and lo <= float(np.median(durs)) <= hi and np.mean(inside) >= 0.9
    out['criteria'] = c
    fixed = [k for k in c if k != 'stance_time']
    out['pass_fixed_criteria'] = bool(all(c[k] for k in fixed))
    # a walk passes only if every criterion holds: a failed fixed criterion decides it even before the stance-time
    # bounds (GATE-THRESHOLDS.json) are frozen
    if not out['pass_fixed_criteria']:
        out['pass'] = False
    else:
        out['pass'] = None if c['stance_time'] is None else bool(c['stance_time'])
    return out


def jsonable(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def dumps(o):
    return json.dumps(o, default=jsonable)
