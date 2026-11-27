"""G4 reference walks (PROTOCOL.md 7.5): inverse kinematics of a training person's walk on that person's scaled
MyoLeg model, and one periodic gait cycle per walk for retargeting. Environment B. Training people only.

Person model: the body-scaling engine (body_scaling.build) with segment scale and thigh/shank factor from the person's
median Plug-in Gait thigh and shank lengths (hip to knee centre, knee to ankle centre, both sides), pelvis width from
the inter-hip distance, foot length from the median heel-to-toe marker distance against the model's heel and toe sites
(clipped to 0.85-1.15), mass from the static trial; other factors nominal. Only its kinematics are used here.

Inverse kinematics, per 100 Hz frame, weighted least squares (Gauss-Newton, numerical Jacobian, joint ranges kept):
- model hip centres (femur origins), knee centres (tibia origins), ankle centres (talus origins), heel and toe sites
  against the published Plug-in Gait hip, knee and ankle centres (FEP, FEO, TIO) and the HEE and TOE markers, weight
  1 per metre. The heel and toe sites keep the fore-aft and lateral offsets of vlab_sensors.MARKER_SITES; their
  heights are calibrated per person so that, with the model foot flat on the floor (neutral pose, lowest heel and
  forefoot contact points at floor level), each site sits at that person's flat-foot marker height (median over the
  person's walks of the 5th-percentile heel and toe marker heights, LAB-FACTS.json). Without this the model foot sole
  and the markers disagree by 1-3 cm and the swing foot of the reference passes below the stance foot;
- pelvis orientation against the published pelvis axes (PELA, PELL, PELP), rotated nose-up by the person's static
  pelvis tilt so that standing maps to the model's neutral pelvis (the model torso is fixed to the pelvis); weight
  0.3 m per radian;
- floor: the laboratory floor is z = 0; any foot contact geometry point below it is penalised (weight 10 per metre of
  penetration, one-sided), so no reference pose puts a foot into the floor (without it the model's longer and thicker
  forefoot passes up to 2 cm below the floor in early swing);
- toes: the toe marker sits on the metatarsophalangeal joint, so the toe angle is not observed. While the toe marker
  is within 70 mm of the floor the toes segment is kept level (weight 0.1 m per unit of the sine of its pitch), so the
  toes lie on the floor at heel-off instead of pointing into it; otherwise the toe angle is pulled to zero (0.5 m/rad);
- small pulls to zero: hip rotation and subtalar 0.01 m/rad.

Gait cycle: right heel strikes by the Zeni rule (largest forward heel-to-sacrum distance), the complete right stride
closest to the middle of the walk; every channel is made periodic by removing its end-to-end drift and fitted with 10
harmonics (joint angles, pelvis height, lateral position, orientation as a rotation vector in the walking frame, and
forward position minus the stride's mean speed). Reference speed = stride length / stride time.

Reference stature (used by the G4 target-speed rule only, not by the inverse kinematics): lead decision 7, see
stature_decision7.

Usage: python -I g4_reference.py <PIG-54.npz> <PIG-EXTRACT.json> <BODY-DESCRIPTORS-18.json> <LAB-FACTS.json> <out dir>
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body_scaling as bs  # noqa: E402
from vlab_sensors import MARKER_SITES  # noqa: E402

LEG = ('hip_flexion', 'hip_adduction', 'hip_rotation', 'knee_angle', 'ankle_angle', 'subtalar_angle', 'mtp_angle')
INDEP = tuple(f'{j}_{s}' for s in ('r', 'l') for j in LEG)
HARMONICS = 10
W_ORIENT = 0.3
W_REG = {'hip_rotation': 0.01, 'subtalar_angle': 0.01, 'mtp_angle': 0.5}
W_TOE_LEVEL = 0.1
W_ANKLE = 1.0          # weight of the Plug-in Gait ankle-centre targets
W_FLOOR = 10.0
TOE_LOW_MM = 70.0
FOOT_FACTOR_CLIP = (0.85, 1.15)
HZ_POINT = 100.0


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Kin:
    """Kinematics of one compiled MyoLeg model in terms of root pose and the 14 independent leg angles."""

    def __init__(self, m, sites=None):
        self.m, self.d = m, mujoco.MjData(m)
        self.qa = np.array([m.jnt_qposadr[m.joint(n).id] for n in INDEP])
        self.da = np.array([m.jnt_dofadr[m.joint(n).id] for n in INDEP])
        self.lo = np.array([m.jnt_range[m.joint(n).id][0] for n in INDEP])
        self.hi = np.array([m.jnt_range[m.joint(n).id][1] for n in INDEP])
        self.coup = []
        for e in range(m.neq):
            assert m.eq_type[e] == mujoco.mjtEq.mjEQ_JOINT
            j1, j2 = int(m.eq_obj1id[e]), int(m.eq_obj2id[e])
            self.coup.append((m.jnt_qposadr[j1], m.jnt_dofadr[j1], m.jnt_qposadr[j2], m.jnt_dofadr[j2],
                              m.qpos0[m.jnt_qposadr[j1]], m.qpos0[m.jnt_qposadr[j2]], m.eq_data[e][:5].copy()))
        b = lambda n: m.body(n).id
        self.pts = [('hip_r', b('femur_r'), None), ('hip_l', b('femur_l'), None), ('knee_r', b('tibia_r'), None),
                    ('knee_l', b('tibia_l'), None), ('ankle_r', b('talus_r'), None), ('ankle_l', b('talus_l'), None)]
        for k, (body, off) in (MARKER_SITES if sites is None else sites).items():
            side = 'r' if k[0] == 'R' else 'l'
            self.pts.append((('heel_' if k.endswith('HEE') else 'toe_') + side, b(body), np.asarray(off, float)))
        self.pelvis, self.root = b('pelvis'), b('root')
        mujoco.mj_forward(m, self.d)
        Rr = self.d.xmat[self.root].reshape(3, 3)
        Rp = self.d.xmat[self.pelvis].reshape(3, 3)
        self.R_root_pelvis = Rr.T @ Rp           # pelvis orientation in the root frame (constant)
        self.reg_idx = [i for i, n in enumerate(INDEP) if n[:-2] in W_REG]
        self.reg_w = np.array([W_REG[INDEP[i][:-2]] for i in self.reg_idx])
        self.toes = {'r': b('toes_r'), 'l': b('toes_l')}
        feet = {s_: {b(f'{x}_{s_}') for x in ('talus', 'calcn', 'toes')} for s_ in 'rl'}
        self.foot_geoms = {s_: [g for g in range(m.ngeom) if m.geom_bodyid[g] in feet[s_] and (m.geom_contype[g] or m.geom_conaffinity[g])]
                           for s_ in 'rl'}
        self.mtp_reg_pos = {s_: self.reg_idx.index(INDEP.index(f'mtp_angle_{s_}')) for s_ in 'rl'}

    def dependent(self, qpos):
        for qa1, _, qa2, _, y0, x0, c in self.coup:
            x = qpos[qa2] - x0
            qpos[qa1] = y0 + c[0] + c[1] * x + c[2] * x ** 2 + c[3] * x ** 3 + c[4] * x ** 4

    def coupling_derivs(self, qpos):
        """(dofadr dependent, dofadr independent, dy/dx, d2y/dx2) for every coupling."""
        out = []
        for _, da1, qa2, da2, _, x0, c in self.coup:
            x = qpos[qa2] - x0
            out.append((da1, da2, c[1] + 2 * c[2] * x + 3 * c[3] * x ** 2 + 4 * c[4] * x ** 3,
                        2 * c[2] + 6 * c[3] * x + 12 * c[4] * x ** 2))
        return out

    def qpos_of(self, p, R_pelvis, q):
        qpos = self.m.qpos0.copy()
        qpos[:3] = p
        qpos[3:7] = Rotation.from_matrix(R_pelvis @ self.R_root_pelvis.T).as_quat(scalar_first=True)
        qpos[self.qa] = q
        self.dependent(qpos)
        return qpos

    def points(self, qpos):
        d = self.d
        d.qpos[:] = qpos
        mujoco.mj_kinematics(self.m, d)
        out = []
        for _, bid, off in self.pts:
            out.append(d.xpos[bid] if off is None else d.xpos[bid] + d.xmat[bid].reshape(3, 3) @ off)
        return np.array(out), d.xmat[self.pelvis].reshape(3, 3).copy()

    def lowest(self):
        """Lowest contact-geometry point of each foot after points(): {'r': z, 'l': z}."""
        import g1_reflex
        return {s_: g1_reflex.lowest_foot_z(self.m, self.d, gs) for s_, gs in self.foot_geoms.items()}

    def toe_pitch(self):
        """Sine of the pitch of each toes segment's long (x) axis after points(): {'r': .., 'l': ..}."""
        return {s_: float(self.d.xmat[b].reshape(3, 3)[2, 0]) for s_, b in self.toes.items()}

    def site_distance_heel_toe(self):
        """Heel-to-toe site distance at the neutral pose (right side)."""
        q = self.qpos_of(np.zeros(3), np.eye(3), np.zeros(14))
        pts, _ = self.points(q)
        names = [n for n, _, _ in self.pts]
        return float(np.linalg.norm(pts[names.index('heel_r')] - pts[names.index('toe_r')]))


def calibrated_sites(m, heel_h, toe_h):
    """IK heel/toe sites: MARKER_SITES fore-aft and lateral offsets; heights so that, with every joint at zero and the
    lowest heel (calcaneus) and forefoot (toes) contact points on the floor, the sites sit heel_h and toe_h (m) above
    it. Returns ({name: (body, offset)}, details)."""
    import g1_reflex
    kin = Kin(m)
    q = kin.qpos_of(np.zeros(3), np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), np.zeros(14))
    d = kin.d
    d.qpos[:] = q
    mujoco.mj_kinematics(m, d)
    out, det = {}, {}
    for k, (body, off) in MARKER_SITES.items():
        side = body[-1]
        part = 'calcn' if k.endswith('HEE') else 'toes'
        geoms = [g for g in range(m.ngeom) if m.geom_bodyid[g] == m.body(f'{part}_{side}').id and (m.geom_contype[g] or m.geom_conaffinity[g])]
        sole = g1_reflex.lowest_foot_z(m, d, geoms)
        bid = m.body(body).id
        R = d.xmat[bid].reshape(3, 3)
        target_z = sole + (heel_h if k.endswith('HEE') else toe_h)
        o = np.asarray(off, float).copy()
        # move the site along the body axis closest to vertical until its height is target_z
        ax = int(np.argmax(np.abs(R[2, :])))
        o[ax] += (target_z - (d.xpos[bid] + R @ o)[2]) / R[2, ax]
        out[k] = (body, tuple(o))
        det[k] = {'offset_m': o.tolist(), 'sole_z_m': float(sole), 'body_axis': ax, 'site_height_above_sole_m': float(target_z - sole)}
    return out, det


def stature_decision7(height, marker_mm):
    """Reference stature in mm under lead decision 7 (LEAD-DECISIONS.json): the static-trial PROCESSING Height when it
    is within 10% of the marker-estimated stature; a value under 300 is first read as centimetres (SUBJ047: 164.5 is
    1645 mm); a height still more than 10% away, or missing, is replaced by the marker estimate (SUBJ075)."""
    if height:
        h = float(height) * (10.0 if float(height) < 300.0 else 1.0)
        if abs(h - marker_mm) <= 0.10 * marker_mm:
            return h, 'PROCESSING Height' + (' read as centimetres (lead decision 7)' if h != float(height) else '')
    return float(marker_mm), 'static-trial marker estimate (PROCESSING Height more than 10% away; lead decision 7)'


def person_row(nom, thigh, shank, hip_sep, mass, heel_toe=None, model_heel_toe=None):
    s = (thigh + shank) / (nom.Lt + nom.Ls)
    f = (thigh / shank) / (nom.Lt / nom.Ls)
    model_sep = 2 * abs(float(nom.spec.body('femur_r').pos[2]))
    row = nom.unit_row()
    row.update({'segment_scale': s, 'thigh_shank_ratio_factor': f, 'pelvis_width_factor': hip_sep / (model_sep * s),
                'mass_kg': mass, 'strength_factor': (mass / 75.0) ** (2.0 / 3.0)})
    if heel_toe is not None:
        row['foot_length_factor'] = float(np.clip(heel_toe / (model_heel_toe * s), *FOOT_FACTOR_CLIP))
    return row


def target_pelvis(pig, i, tilt_rad):
    o, a, l, p = (pig[k][i] / 1000.0 for k in ('PELO', 'PELA', 'PELL', 'PELP'))
    M = np.column_stack([a - o, p - o, -(l - o)])
    U, _, Vt = np.linalg.svd(M)
    R = U @ Vt
    return R @ Rotation.from_rotvec([0.0, 0.0, tilt_rad]).as_matrix()


def ik_walk(kin, pig, tilt_rad, iters=8):
    names = ['hip_r', 'hip_l', 'knee_r', 'knee_l', 'ankle_r', 'ankle_l', 'heel_r', 'heel_l', 'toe_r', 'toe_l']
    order = [n for n, _, _ in kin.pts]
    src = {'hip_r': 'RFEP', 'hip_l': 'LFEP', 'knee_r': 'RFEO', 'knee_l': 'LFEO', 'ankle_r': 'RTIO', 'ankle_l': 'LTIO',
           'heel_r': 'RHEE', 'heel_l': 'LHEE', 'toe_r': 'RTOE', 'toe_l': 'LTOE'}
    perm = [order.index(n) for n in names]
    wvec = np.array([W_ANKLE if n.startswith('ankle') else 1.0 for n in names])
    n = len(pig['PELO'])
    P = np.full((n, 3), np.nan)
    RP = np.full((n, 3, 3), np.nan)
    Q = np.full((n, 14), np.nan)
    err = np.full((n, len(names)), np.nan)
    q = np.zeros(14)
    p_prev = None
    for i in range(n):
        tgt = np.array([pig[src[k]][i] for k in names]) / 1000.0
        if not np.isfinite(tgt).all() or not np.isfinite(pig['PELO'][i]).all():
            continue
        Rt = target_pelvis(pig, i, tilt_rad)
        if p_prev is None:
            p = tgt[:2].mean(axis=0) - Rt @ (kin.R_root_pelvis.T @ np.zeros(3))
            R = Rt.copy()
            q = np.zeros(14)
            q[[3, 10]] = 0.1
            # put the hip centres on target first
            pts, _ = kin.points(kin.qpos_of(p, R, q))
            p = p + (tgt[:2].mean(axis=0) - pts[perm][:2].mean(axis=0))
        else:
            p, R = p_prev
        for _ in range(iters):
            def resid(x):
                pp = p + x[:3]
                RR = Rotation.from_rotvec(x[3:6]).as_matrix() @ R
                qq = np.clip(q + x[6:], kin.lo, kin.hi)
                pts, Rpel = kin.points(kin.qpos_of(pp, RR, qq))
                r1 = ((pts[perm] - tgt) * wvec[:, None]).ravel()
                r2 = W_ORIENT * Rotation.from_matrix(Rt.T @ Rpel).as_rotvec()
                r3 = kin.reg_w * qq[kin.reg_idx]
                tp = kin.toe_pitch()
                r4 = []
                for s_, nm in (('r', 'RTOE'), ('l', 'LTOE')):
                    if pig[nm][i, 2] < TOE_LOW_MM:
                        r3[kin.mtp_reg_pos[s_]] = 0.0
                        r4.append(W_TOE_LEVEL * tp[s_])
                    else:
                        r4.append(0.0)
                lo_ = kin.lowest()
                r5 = [W_FLOOR * min(0.0, lo_['r']), W_FLOOR * min(0.0, lo_['l'])]
                return np.concatenate([r1, r2, r3, r4, r5])
            x0 = np.zeros(20)
            r0 = resid(x0)
            J = np.empty((len(r0), 20))
            eps = 1e-6
            for k in range(20):
                xe = x0.copy()
                xe[k] = eps
                J[:, k] = (resid(xe) - r0) / eps
            dx = np.linalg.lstsq(J.T @ J + 1e-6 * np.eye(20), -J.T @ r0, rcond=None)[0]
            p = p + dx[:3]
            R = Rotation.from_rotvec(dx[3:6]).as_matrix() @ R
            q = np.clip(q + dx[6:], kin.lo, kin.hi)
            if np.max(np.abs(dx)) < 1e-6:
                break
        pts, Rpel = kin.points(kin.qpos_of(p, R, q))
        P[i], RP[i], Q[i] = p, Rpel, q
        err[i] = np.linalg.norm(pts[perm] - tgt, axis=1)
        p_prev = (p, R)
    return P, RP, Q, err, names


def zeni_toe_offs(toe, sacr, direction, min_gap=60):
    """Zeni toe-offs: local minima of the forward toe-to-sacrum distance."""
    return zeni_strikes(-toe, -sacr, direction, min_gap)


def zeni_strikes(heel, sacr, direction, min_gap=60):
    s = direction * (heel[:, 0] - sacr[:, 0])
    ok = np.isfinite(s)
    peaks = []
    for i in range(1, len(s) - 1):
        if ok[i - 1] and ok[i] and ok[i + 1] and s[i] >= s[i - 1] and s[i] > s[i + 1]:
            if not peaks or i - peaks[-1] >= min_gap:
                peaks.append(i)
            elif s[i] > s[peaks[-1]]:
                peaks[-1] = i
    return peaks


def fourier_fit(y, H=HARMONICS):
    """y sampled at phases k/N, k=0..N-1 (one period). Returns coefficients [a0, a1..aH, b1..bH]."""
    N = len(y)
    ph = np.arange(N) / N
    A = [np.ones(N)] + [np.cos(2 * np.pi * h * ph) for h in range(1, H + 1)] + [np.sin(2 * np.pi * h * ph) for h in range(1, H + 1)]
    A = np.column_stack(A)
    return np.linalg.lstsq(A, y, rcond=None)[0]


def fourier_eval(c, phase, deriv=0):
    """Value (deriv 0) or derivative with respect to phase (1, 2) of the series at phases (array)."""
    H = (len(c) - 1) // 2
    phase = np.asarray(phase, float)
    out = np.full(phase.shape, c[0] if deriv == 0 else 0.0)
    for h in range(1, H + 1):
        w = 2 * np.pi * h
        a, b = c[h], c[H + h]
        if deriv == 0:
            out = out + a * np.cos(w * phase) + b * np.sin(w * phase)
        elif deriv == 1:
            out = out + w * (-a * np.sin(w * phase) + b * np.cos(w * phase))
        else:
            out = out - w * w * (a * np.cos(w * phase) + b * np.sin(w * phase))
    return out


def periodic(y, t0, t1):
    """Drift-free samples of one cycle y[t0..t1] (t1 is the next strike), length t1 - t0."""
    seg = y[t0:t1 + 1]
    T = t1 - t0
    drift = seg[-1] - seg[0]
    return seg[:-1] - drift * np.arange(T) / T, drift


def build_reference(kin, pig, tilt_rad, stature_m, leg_m, key):
    P, RP, Q, err, names = ik_walk(kin, pig, tilt_rad)
    sacr = pig['SACR']
    ok = np.isfinite(sacr).all(axis=1)
    idx = np.flatnonzero(ok)
    direction = 1.0 if sacr[idx[-1], 0] > sacr[idx[0], 0] else -1.0
    hs = zeni_strikes(pig['RHEE'], sacr, direction)
    good = [(a, b) for a, b in zip(hs[:-1], hs[1:]) if np.isfinite(Q[a:b + 1]).all() and 70 <= b - a <= 200]
    if not good:
        return None, {'key': key, 'ok': False, 'reason': 'no complete right stride with IK on every frame', 'right_strikes': hs}
    mid = len(P) / 2
    a, b = min(good, key=lambda ab: abs((ab[0] + ab[1]) / 2 - mid))
    T = (b - a) / HZ_POINT
    u = np.array([direction, 0.0, 0.0])
    lat = np.array([0.0, direction, 0.0])           # left of the walker
    fwd = P[:, :] @ u
    stride = fwd[b] - fwd[a]
    v = stride / T
    chans = {}
    fwd_p, _ = periodic(fwd - v * np.arange(len(fwd)) / HZ_POINT, a, b)
    chans['pelvis_forward_m'] = fwd_p - fwd_p.mean()
    lat_p, lat_drift = periodic(P @ lat, a, b)
    chans['pelvis_lateral_m'] = lat_p - lat_p.mean()
    z_p, _ = periodic(P[:, 2], a, b)
    chans['pelvis_height_m'] = z_p
    # orientation in the walking frame: neutral = pelvis anterior along the walking direction, superior up
    Rn = np.column_stack([u, [0.0, 0.0, 1.0], np.cross(u, [0.0, 0.0, 1.0])])
    rv = np.array([Rotation.from_matrix(Rn.T @ RP[i]).as_rotvec() if np.isfinite(RP[i]).all() else [np.nan] * 3 for i in range(len(RP))])
    for k in range(3):
        y, _ = periodic(rv[:, k], a, b)
        chans[f'pelvis_rotvec_{k}'] = y
    for j, nm in enumerate(INDEP):
        y, _ = periodic(Q[:, j], a, b)
        chans[nm] = y
    coef = {k: fourier_fit(y) for k, y in chans.items()}
    fit_rms = {k: float(np.sqrt(np.mean((fourier_eval(coef[k], np.arange(len(y)) / len(y)) - y) ** 2))) for k, y in chans.items()}
    lhs = [s for s in zeni_strikes(pig['LHEE'], sacr, direction) if a < s < b]
    ph_of = lambda fr: float((fr - a) / (b - a))
    rto = [ph_of(s) for s in zeni_toe_offs(pig['RTOE'], sacr, direction) if a < s < b]
    lto = [ph_of(s) for s in zeni_toe_offs(pig['LTOE'], sacr, direction) if a < s < b]
    # stance phases on the [0, 1) cycle: right from its strike (0) to its toe-off; left from its strike to its toe-off
    stance_r = [0.0, rto[0]] if len(rto) == 1 else None
    stance_l = [ph_of(lhs[0]), lto[0]] if (len(lhs) == 1 and len(lto) == 1) else None
    summary = {'key': key, 'ok': True, 'direction_x': direction, 'stride_frames': [int(a), int(b)], 'stride_time_s': T,
               'stride_length_m': float(stride), 'speed_m_s': float(v), 'cadence_steps_min': 120.0 / T,
               'left_strike_phase': [float((s - a) / (b - a)) for s in lhs], 'right_strikes': hs,
               'right_toe_off_phase': rto, 'left_toe_off_phase': lto, 'stance_r': stance_r, 'stance_l': stance_l,
               'lateral_drift_over_stride_m': float(lat_drift),
               'ik_error_mm': {nm: {'median': float(np.nanmedian(err[a:b, i]) * 1000), 'p95': float(np.nanpercentile(err[a:b, i], 95) * 1000)} for i, nm in enumerate(names)},
               'ik_frames_solved': int(np.isfinite(Q).all(axis=1).sum()), 'frames': int(len(Q)),
               'fourier_fit_rms': fit_rms, 'stature_m': stature_m, 'leg_length_hip_ankle_m': leg_m}
    arrays = {'coef_' + k: v_ for k, v_ in coef.items()}
    if stance_r is None or stance_l is None:
        summary['ok'] = False
        summary['reason'] = 'gait events of the stride not unique (Zeni toe-off or left strike)'
        return None, summary
    arrays.update({'stance_r': np.asarray(stance_r), 'stance_l': np.asarray(stance_l),
                   'stride_time_s': np.float64(T), 'speed_m_s': np.float64(v), 'stature_m': np.float64(stature_m),
                   'leg_length_m': np.float64(leg_m), 'ik_root_pos': P, 'ik_q': Q, 'ik_err_m': err})
    return arrays, summary


def main(npz_p, idx_p, body_p, facts_p, out_dir):
    t0 = time.perf_counter()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    z = np.load(npz_p)
    idx = json.loads(Path(idx_p).read_text())
    body = {r['subject_code']: r for r in json.loads(Path(body_p).read_text())['rows']}
    facts = json.loads(Path(facts_p).read_text())
    flat_h = {}
    for wk in facts['walks']:
        mz = wk['marker_z_p05_mm']
        flat_h.setdefault(wk['subject_code'], []).append(((mz['LHEE'] + mz['RHEE']) / 2.0, (mz['LTOE'] + mz['RTOE']) / 2.0))
    static_tilt = {s['subject_code']: np.radians(s['pelvis_angles_median_deg'][0]) for s in idx['statics']}
    nom = bs.Nominal()
    walks = {}
    for w in idx['walks']:
        walks.setdefault(w['subject_code'], []).append(w)
    summaries, people = [], {}
    model_heel_toe = None
    for subj, ws in sorted(walks.items()):
        pigs = {w['key']: {k.split('|')[1]: z[k].astype(np.float64) for k in z.files if k.startswith(w['key'] + '|')} for w in ws}
        th, sh, sep, ht = [], [], [], []
        for pig in pigs.values():
            for s in 'LR':
                th.append(np.linalg.norm(pig[s + 'FEP'] - pig[s + 'FEO'], axis=1))
                sh.append(np.linalg.norm(pig[s + 'FEO'] - pig[s + 'TIO'], axis=1))
                low = (pig[s + 'HEE'][:, 2] < 60.0) & (pig[s + 'TOE'][:, 2] < 60.0)
                ht.append(np.linalg.norm(pig[s + 'HEE'] - pig[s + 'TOE'], axis=1)[low])
            sep.append(np.linalg.norm(pig['LFEP'] - pig['RFEP'], axis=1))
        thigh, shank, hsep, heel_toe = (float(np.nanmedian(np.concatenate(v))) / 1000.0 for v in (th, sh, sep, ht))
        r = body[subj]
        h, stature_src = stature_decision7(r['height_mm'], r['descriptive_marker_height_mm'])
        if model_heel_toe is None:
            m0, _, _ = bs.build(nom.unit_row(), nom)
            model_heel_toe = Kin(m0).site_distance_heel_toe()
        row = person_row(nom, thigh, shank, hsep, r['mass_kg'], heel_toe, model_heel_toe)
        m, _, _ = bs.build(row, nom)
        hh, th_ = (float(np.median([v[i] for v in flat_h[subj]])) / 1000.0 for i in (0, 1))
        sites, site_det = calibrated_sites(m, hh, th_)
        kin = Kin(m, sites)
        leg = row['segment_scale'] * (nom.Lt + nom.Ls)
        people[subj] = {'thigh_m': thigh, 'shank_m': shank, 'hip_separation_m': hsep, 'heel_toe_m': heel_toe,
                        'model_heel_toe_site_distance_m': model_heel_toe, 'flat_foot_marker_heights_m': [hh, th_],
                        'ik_sites': site_det, 'row': row, 'stature_m': h / 1000.0,
                        'stature_source': stature_src, 'leg_length_hip_ankle_m': leg, 'static_tilt_deg': float(np.degrees(static_tilt[subj])),
                        'model_fingerprint': None}
        for key, pig in pigs.items():
            arrays, summ = build_reference(kin, pig, static_tilt[subj], h / 1000.0, leg, key)
            summ['subject_code'] = subj
            summaries.append(summ)
            if arrays is not None:
                np.savez_compressed(out_dir / f'REF-{key}.npz', **arrays)
                summ['npz_sha256'] = sha(out_dir / f'REF-{key}.npz')
            print(key, summ.get('ok'), round(summ.get('speed_m_s', 0), 3), round(summ.get('cadence_steps_min', 0), 1),
                  {k: round(v['median'], 1) for k, v in summ.get('ik_error_mm', {}).items()}, flush=True)
    rep = {'schema': 'physics-source-s0-g4-references', 'scope': 'training people only (18 people, 54 walks); simulation of their scaled models',
           'inputs_sha256': {'PIG-54.npz': sha(npz_p), 'PIG-EXTRACT.json': sha(idx_p), 'BODY-DESCRIPTORS-18.json': sha(body_p),
                             'LAB-FACTS.json': sha(facts_p)},
           'code_sha256': {f: sha(HERE / f) for f in ('g4_reference.py', 'body_scaling.py', 'vlab_sensors.py')},
           'people': people, 'walks': summaries, 'wall_s': time.perf_counter() - t0}
    (out_dir / 'REFERENCES.json').write_text(json.dumps(rep, indent=1, default=float) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:6])
