"""G4 contact-consistent retargeting (PROTOCOL.md 7.5), environment B. Simulated values only; the input is one
reference gait cycle of a training person (g4_reference.py) and one compiled body of the scaling engine.

The protocol retargeting is kept: the cycle's joint angles and pelvis orientation, time warped so that the walk
reaches the target speed (stride time T = T_ref x k x v_ref / v_target), and the pelvis path (stride, lateral and
vertical excursions) scaled by the hip-to-ankle leg-length ratio k. On a body with other proportions those angles do
not keep the feet consistent with the floor: the stance foot sinks into it or floats and slides, and the swing foot
passes through it. This file adds a short kinematic trajectory optimisation per body and reference walk that changes
the 14 independent leg angles and the pelvis height by the least amount needed for:
- stance foot (reference stance phases, see below): its lowest contact-geometry point at PENETRATION_M below the
  floor, the material point of the foot at that contact not sliding (horizontal and vertical displacement between
  samples), and no yaw rotation of the foot;
- swing foot: its lowest point at least the clearance profile above the floor (CLEARANCE_MAX_M in mid swing, ramping
  from 0 at toe-off at clearance_ramp_off, by default the same rate, and to 0 at heel strike at CLEARANCE_RAMP_M_S);
- joint ranges kept (one-sided penalty), and smooth (second differences in phase); the pelvis vertical acceleration
  is penalised with W_ZACC (argument w_zacc).
Stance phases are the reference's Zeni events refined on the retargeted foot motion. The default rule ('span') takes
the window from the start of the first to the end of the last run of at least EVENT_MIN_RUN samples in which the
foot's contact point moves slower than STANCE_SPEED_M_S, searched inside the Zeni window widened by EVENT_SEARCH, and
never trims more than EVENT_TRIM_STRIKE after the Zeni heel strike or EVENT_TRIM_OFF before the Zeni toe-off
(arguments trim_strike and trim_off). The first rule ('longest': the longest slow run only) is kept for the record of
the early attempts; on the nominal body it cut the stance of 50 of the 54 references to a part of the real one.
Pelvis horizontal path and orientation stay exactly the protocol's. The cycle is sampled at N_PHASE phases and the
optimised offsets are refitted with H_OUT harmonics, then evaluated at the 10 ms control instants. Solved with
scipy least_squares (trust region, sparse finite-difference Jacobian). No measured force, no gate quantity and no
measured-data term other than the reference kinematics enter the objective.

Optional terms of the second engineering attempt (off unless set; every attempt records the ones it used). They shape
the foot path from the reference's own contact events and the body's foot geometry only:
- flat_w, flat_on, flat_off, heel_deg, heel_pre: heel-to-toe roll. Between the fractions flat_on and flat_off of the
  stance window the sole (the calcaneus body's long and lateral axes) is held level, weight flat_w per metre of sole
  edge height over the lever SOLE_LEVER_M. The solve then starts from constant ankle and subtalar offsets that level
  the sole in the middle of that window (the reference's own foot angles are often at a joint limit there, where
  the solve does not leave them by itself). From heel_pre (phase) before the strike to flat_on the
  sole pitch may not be lower than a toes-up angle that is heel_deg before and at the strike and falls linearly to
  zero at flat_on (one-sided, so a reference with a larger heel-strike angle keeps it), and the sole stays level in
  roll. After flat_off the heel is free to rise as in the reference;
- td_v_w, td_v, td_window_s: touchdown preview. In the last td_window_s before the strike the lowest point of the foot
  may not descend faster than td_v (one-sided, weight td_v_w per m/s);
- off_v_w, off_v, off_window_s: decisive lift-off. In the first off_window_s after toe-off the lowest point of the foot
  may not rise more slowly than off_v (one-sided, weight off_v_w per m/s).
"""
import time

import mujoco
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from scipy.spatial.transform import Rotation

import g4_reference as gr

N_PHASE = 100
H_OUT = 20
PHASE0 = 0.3
PENETRATION_M = 0.001
CLEARANCE_MAX_M = 0.012
CLEARANCE_RAMP_M_S = 0.15
W_Q = {'hip_flexion': 1.0, 'hip_adduction': 1.0, 'hip_rotation': 0.3, 'knee_angle': 1.0, 'ankle_angle': 0.6,
       'subtalar_angle': 0.3, 'mtp_angle': 0.2}
W_Q_SCALE = 0.02          # m per rad: 1 rad of joint change costs like 5 cm of contact error
W_Z = 0.1                 # pelvis height offset (m per m)
W_SMOOTH = 0.5            # second difference (per rad or m)
W_CONTACT = 1.0           # stance height error (per m)
W_SLIP = 0.1             # per (m/s) of material slip velocity at the contact point
W_YAW = 0.01              # per (rad/s) of stance-foot yaw rate
W_SWING = 1.0             # per m below the clearance
W_LIMIT = 1.0             # per rad outside the joint range
EVENT_SEARCH = 0.04
EVENT_TRIM_STRIKE = 0.04  # the refined heel strike is at most this much (phase) after the Zeni heel strike
EVENT_TRIM_OFF = 0.05     # the refined toe-off is at most this much (phase) before the Zeni toe-off
EVENT_MIN_RUN = 3         # samples of a slow run that may start or end the refined stance window
W_ZACC = 0.001            # per m/s^2 of pelvis vertical acceleration (1 m/s^2 costs like 1 mm of contact error)
STANCE_SPEED_M_S = 0.25
SOLE_LEVER_M = 0.17       # lever of the sole pitch and roll terms (heel to toe joint of the nominal foot)
RN = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
FOOT_BODIES = {'r': ('talus_r', 'calcn_r', 'toes_r'), 'l': ('talus_l', 'calcn_l', 'toes_l')}


def in_stance(ph, iv):
    a, b = float(iv[0]) % 1.0, float(iv[1]) % 1.0
    ph = np.mod(ph, 1.0)
    return (ph >= a) & (ph < b) if a <= b else (ph >= a) | (ph < b)


def circular_runs(mask):
    """(start index, length) of the runs of True in a circular boolean array."""
    n = len(mask)
    if mask.all():
        return [(0, n)]
    if not mask.any():
        return []
    k = int(np.flatnonzero(~mask)[0])
    rolled = np.roll(mask, -k)
    runs, i = [], 0
    while i < n:
        if rolled[i]:
            j = i
            while j < n and rolled[j]:
                j += 1
            runs.append(((i + k) % n, j - i))
            i = j
        else:
            i += 1
    return runs


def phase_to_event(ph, iv):
    """Time-free distances in phase from ph to the previous toe-off and to the next strike of one foot (swing)."""
    a, b = float(iv[0]) % 1.0, float(iv[1]) % 1.0
    since_off = np.mod(ph - b, 1.0)
    to_strike = np.mod(a - ph, 1.0)
    return since_off, to_strike


class FootGeoms:
    """Contact geometries of each foot; vectorised lowest points from stacked geom poses."""

    def __init__(self, m):
        self.m = m
        self.side = {}
        for s, names in FOOT_BODIES.items():
            ids = {m.body(n).id for n in names}
            self.side[s] = [g for g in range(m.ngeom) if m.geom_bodyid[g] in ids and (m.geom_contype[g] or m.geom_conaffinity[g])]
        for s, gs in self.side.items():
            for g in gs:
                assert int(m.geom_type[g]) in (int(mujoco.mjtGeom.mjGEOM_CAPSULE), int(mujoco.mjtGeom.mjGEOM_ELLIPSOID),
                                               int(mujoco.mjtGeom.mjGEOM_SPHERE), int(mujoco.mjtGeom.mjGEOM_BOX)), m.geom_type[g]

    def lowest(self, side, gpos, gmat):
        """gpos (n, G, 3), gmat (n, G, 3, 3) for this side's geoms. Returns z (n,), point (n, 3), geom index (n,)."""
        m = self.m
        cands_z, cands_p = [], []
        for j, g in enumerate(self.side[side]):
            t = int(m.geom_type[g])
            size = m.geom_size[g]
            p, R = gpos[:, j], gmat[:, j]
            if t == int(mujoco.mjtGeom.mjGEOM_CAPSULE):
                ax = R[:, :, 2] * size[1]
                e1, e2 = p + ax, p - ax
                lo = np.where((e1[:, 2] < e2[:, 2])[:, None], e1, e2)
                pt = lo - np.array([0.0, 0.0, size[0]])
            elif t == int(mujoco.mjtGeom.mjGEOM_SPHERE):
                pt = p - np.array([0.0, 0.0, size[0]])
            elif t == int(mujoco.mjtGeom.mjGEOM_ELLIPSOID):
                # support point in -z: p - R S^2 R^T ez / sqrt(ez^T R S^2 R^T ez)
                s2 = size[:3] ** 2
                rz = R[:, 2, :]                       # ez^T R  -> (n, 3)
                w = rz * s2                           # S^2 R^T ez in the geom frame
                nrm = np.sqrt(np.sum(rz * w, axis=1))
                pt = p - np.einsum('nij,nj->ni', R, w) / nrm[:, None]
            else:  # box
                sg = -np.sign(R[:, 2, :])
                sg[sg == 0] = 1.0
                pt = p + np.einsum('nij,nj->ni', R, sg * size[:3])
            cands_z.append(pt[:, 2])
            cands_p.append(pt)
        Z = np.stack(cands_z, axis=1)
        P = np.stack(cands_p, axis=1)
        k = np.argmin(Z, axis=1)
        return Z[np.arange(len(k)), k], P[np.arange(len(k)), k], k


class Retarget:
    """Contact-consistent retargeted reference of one reference cycle on one compiled body."""

    def __init__(self, m, kin, ref, v_target, k_leg, n_phase=N_PHASE, clearance_max=CLEARANCE_MAX_M,
                 penetration=PENETRATION_M, clearance_ramp=CLEARANCE_RAMP_M_S, events='span', clearance_ramp_off=None,
                 w_zacc=W_ZACC, trim_strike=EVENT_TRIM_STRIKE, trim_off=EVENT_TRIM_OFF,
                 flat_w=0.0, flat_on=0.15, flat_off=0.5, heel_deg=8.0, heel_pre=0.06,
                 td_v_w=0.0, td_v=0.08, td_window_s=0.08, off_v_w=0.0, off_v=0.3, off_window_s=0.04):
        self.m, self.kin, self.ref, self.v, self.k = m, kin, ref, v_target, k_leg
        self.T = ref['T'] * k_leg * ref['v'] / v_target
        self.N = n_phase
        self.pen = penetration
        self.cmax = clearance_max
        self.w_zacc = w_zacc
        self.flat_w, self.td_v_w, self.td_v, self.off_v_w, self.off_v = flat_w, td_v_w, td_v, off_v_w, off_v
        self.d = mujoco.MjData(m)
        self.fg = FootGeoms(m)
        self.ph = np.arange(n_phase) / n_phase
        c = ref['coef']
        self.q_ref = np.column_stack([gr.fourier_eval(c[n], self.ph) for n in gr.INDEP])
        self.wq = np.array([W_Q[n[:-2]] for n in gr.INDEP]) * W_Q_SCALE
        self.foot_body = {s: [m.body(n).id for n in FOOT_BODIES[s]] for s in 'rl'}
        self.calcn = {s: m.body(f'calcn_{s}').id for s in 'rl'}
        self.X = np.zeros((n_phase, 15))
        self.dq_coef = None
        t = (self.ph - PHASE0) * self.T
        # stance windows: the Zeni events of the reference walk, refined on the retargeted kinematics to the longest run,
        # inside the Zeni window widened by EVENT_SEARCH, in which the material point of the foot at its lowest contact
        # point moves slower than STANCE_SPEED_M_S (at the Zeni heel strike the heel still moves forward)
        self.zeni = {'r': tuple(ref['stance_r']), 'l': tuple(ref['stance_l'])}
        self.stance = {s: in_stance(self.ph, self.zeni[s]) for s in 'rl'}
        Q0 = self.qpos_phase(self.ph, np.zeros((n_phase, 14)), np.zeros(n_phase), t)
        self.dz0 = self._height_init(Q0)
        Q0 = self.qpos_phase(self.ph, np.zeros((n_phase, 14)), self.dz0, t)
        _, speed = self._contact_kinematics(Q0)
        self.events = {}
        for s in 'rl':
            a, b = self.zeni[s]
            wide = in_stance(self.ph, (a - EVENT_SEARCH, b + EVENT_SEARCH))
            ok = wide & (speed[s] < STANCE_SPEED_M_S)
            if events == 'longest':
                # rule of the first engineering attempts: the longest slow run. It breaks the stance window when the
                # raw kinematics slide in mid-stance (50 of the 54 references on the nominal body); kept for the record
                runs = circular_runs(ok)
                if runs:
                    i0, ln = max(runs, key=lambda r: r[1])
                    self.events[s] = (self.ph[i0], (self.ph[i0] + ln / n_phase) % 1.0)
                else:
                    self.events[s] = (a, b)
            else:
                # from the start of the first slow run to the end of the last slow run inside the widened Zeni window,
                # never trimmed by more than EVENT_TRIM_STRIKE after the Zeni heel strike or EVENT_TRIM_OFF before the
                # Zeni toe-off
                w0 = (float(a) - EVENT_SEARCH) % 1.0
                n_w = int(round((((float(b) - float(a)) % 1.0) + 2 * EVENT_SEARCH) * n_phase))
                j0 = int(round(w0 * n_phase))
                okw = np.array([ok[(j0 + j) % n_phase] for j in range(n_w)])
                runs, j = [], 0
                while j < n_w:
                    if okw[j]:
                        e = j
                        while e < n_w and okw[e]:
                            e += 1
                        if e - j >= EVENT_MIN_RUN:
                            runs.append((j, e))
                        j = e
                    else:
                        j += 1
                len_a, len_b = EVENT_SEARCH + trim_strike, ((float(b) - float(a)) % 1.0) + EVENT_SEARCH - trim_off
                if runs:
                    ja, jb = min(runs[0][0] / n_phase, len_a), max(runs[-1][1] / n_phase, len_b)
                else:
                    ja, jb = EVENT_SEARCH, ((float(b) - float(a)) % 1.0) + EVENT_SEARCH
                self.events[s] = ((w0 + ja) % 1.0, (w0 + jb) % 1.0)
            self.stance[s] = in_stance(self.ph, self.events[s])
        Q0 = self.qpos_phase(self.ph, np.zeros((n_phase, 14)), np.zeros(n_phase), t)
        self.dz0 = self._height_init(Q0)
        self.clear = {}
        for s in 'rl':
            so, ts = phase_to_event(self.ph, self.events[s])
            # the rise after toe-off may be faster than the approach to heel strike
            r_off = clearance_ramp if clearance_ramp_off is None else clearance_ramp_off
            ramp = self.T * np.minimum(r_off * so, clearance_ramp * ts)
            self.clear[s] = np.where(self.stance[s], 0.0, np.minimum(clearance_max, ramp))
        # optional foot-path terms: masks and the least sole pitch, from the stance events only
        self.flat_mask, self.level_mask, self.heel_mask, self.pitch_min, self.td_mask, self.off_mask = {}, {}, {}, {}, {}, {}
        for s in 'rl':
            a, b = self.events[s]
            st_len = (float(b) - float(a)) % 1.0
            u = np.mod(self.ph - float(a), 1.0) / max(st_len, 1e-9)          # stance fraction of stance samples
            so, ts = phase_to_event(self.ph, self.events[s])
            st = self.stance[s]
            self.flat_mask[s] = st & (u >= flat_on) & (u <= flat_off)
            pre = (~st) & (ts <= heel_pre)
            early = st & (u < flat_on)
            self.heel_mask[s] = pre | early
            self.level_mask[s] = pre | early | self.flat_mask[s]
            ang = np.where(pre, heel_deg, np.where(early, heel_deg * (1.0 - u / max(flat_on, 1e-9)), 0.0))
            self.pitch_min[s] = np.sin(np.radians(ang))
            self.td_mask[s] = (~st) & (ts * self.T <= td_window_s)
            self.off_mask[s] = (~st) & (so * self.T <= off_window_s)
        if flat_w > 0:
            self._level_init()

    def _level_init(self):
        """Start of the solve: constant ankle and subtalar offsets levelling the sole in the middle of the flat window."""
        m, d = self.m, self.d
        t = (self.ph - PHASE0) * self.T
        for s in 'rl':
            idx = np.flatnonzero(self.flat_mask[s])
            if not len(idx):
                continue
            # the flat window may wrap around the end of the cycle: take the sample nearest its circular middle
            ang = np.angle(np.mean(np.exp(2j * np.pi * self.ph[idx]))) / (2 * np.pi) % 1.0
            i = int(idx[np.argmin(np.abs(np.mod(self.ph[idx] - ang + 0.5, 1.0) - 0.5))])
            ja, js = gr.INDEP.index(f'ankle_angle_{s}'), gr.INDEP.index(f'subtalar_angle_{s}')
            off = np.zeros(2)

            def sole(o):
                dq = np.zeros((1, 14))
                dq[0, ja], dq[0, js] = o
                d.qpos[:] = self.qpos_phase(self.ph[i:i + 1], dq, self.dz0[i:i + 1], t[i:i + 1])[0]
                mujoco.mj_kinematics(m, d)
                R = d.xmat[self.calcn[s]].reshape(3, 3)
                return np.array([R[2, 0], R[2, 2]])
            for _ in range(6):
                f0 = sole(off)
                J = np.column_stack([(sole(off + e) - f0) / 1e-5 for e in (np.array([1e-5, 0.0]), np.array([0.0, 1e-5]))])
                off = off - np.linalg.solve(J + 1e-9 * np.eye(2), f0)
                # stay inside the joint ranges at this phase
                for n_, j_ in ((0, ja), (1, js)):
                    off[n_] = np.clip(off[n_], self.kin.lo[j_] - self.q_ref[i, j_], self.kin.hi[j_] - self.q_ref[i, j_])
            self.X[:, 1 + ja], self.X[:, 1 + js] = off
        # pelvis height for the levelled feet
        Q0 = self.qpos_phase(self.ph, self.X[:, 1:], np.zeros(self.N), t)
        self.dz0 = self._height_init(Q0)

    def _height_init(self, Q0):
        """Pelvis height offset putting the lowest point of the stance foot (or feet) PENETRATION_M into the floor."""
        P0 = self._poses(Q0)
        z0 = {s: self.fg.lowest(s, P0[s]['gpos'], P0[s]['gmat'])[0] for s in 'rl'}
        sr, sl = self.stance['r'], self.stance['l']
        low = np.where(sr & sl, np.minimum(z0['r'], z0['l']), np.where(sr, z0['r'], np.where(sl, z0['l'], np.minimum(z0['r'], z0['l']))))
        return gr.fourier_eval(gr.fourier_fit(-(low + self.pen), 10), self.ph)

    def _contact_kinematics(self, Q):
        """Lowest point z and material-point speed (horizontal) of each foot at the N phases of Q (one cycle)."""
        n = len(Q)
        Qn = Q[:1].copy()
        Qn[0, 0] += self.v * self.T
        P = self._poses(np.vstack([Q, Qn]))
        dt = self.T / n
        zs, sp = {}, {}
        for s in 'rl':
            o = P[s]
            z, pt, gk = self.fg.lowest(s, o['gpos'], o['gmat'])
            bsel = np.array([self.foot_body[s].index(o['gbody'][k]) for k in gk[:n]])
            Rb = o['bmat'][np.arange(n), bsel]
            pb = o['bpos'][np.arange(n), bsel]
            loc = np.einsum('nji,nj->ni', Rb, pt[:n] - pb)
            p1 = o['bpos'][np.arange(1, n + 1), bsel] + np.einsum('nij,nj->ni', o['bmat'][np.arange(1, n + 1), bsel], loc)
            vel = (p1 - pt[:n]) / dt
            zs[s], sp[s] = z[:n], np.linalg.norm(vel[:, :2], axis=1)
        return zs, sp

    # ---------------------------------------------------------------- qpos at phases (with offsets)
    def qpos_phase(self, ph, dq, dz, t):
        """World qpos at phases ph (array) and times t (array), with joint offsets dq (n, 14) and height offsets dz."""
        kin, ref, c = self.kin, self.ref, self.ref['coef']
        q = np.column_stack([gr.fourier_eval(c[n], ph) for n in gr.INDEP]) + dq
        fwd = self.v * t + self.k * gr.fourier_eval(c['pelvis_forward_m'], ph)
        lat = self.k * gr.fourier_eval(c['pelvis_lateral_m'], ph)
        zz = self.k * (gr.fourier_eval(c['pelvis_height_m'], ph) - c['pelvis_height_m'][0]) + dz
        rv = np.column_stack([gr.fourier_eval(c[f'pelvis_rotvec_{k}'], ph) for k in range(3)])
        Rp = RN[None] @ Rotation.from_rotvec(rv).as_matrix()
        Rroot = Rp @ kin.R_root_pelvis.T[None]
        quat = Rotation.from_matrix(Rroot).as_quat(scalar_first=True)
        out = np.tile(kin.m.qpos0, (len(ph), 1))
        out[:, 0], out[:, 1], out[:, 2] = fwd, lat, zz
        out[:, 3:7] = quat
        out[:, kin.qa] = q
        for qa1, _, qa2, _, y0, x0, cc in kin.coup:
            x = out[:, qa2] - x0
            out[:, qa1] = y0 + cc[0] + cc[1] * x + cc[2] * x ** 2 + cc[3] * x ** 3 + cc[4] * x ** 4
        return out

    def _poses(self, Q):
        """Foot geom and body poses for every row of Q."""
        m, d = self.m, self.d
        n = len(Q)
        out = {}
        for s in 'rl':
            G = self.fg.side[s]
            out[s] = {'gpos': np.empty((n, len(G), 3)), 'gmat': np.empty((n, len(G), 3, 3)),
                      'bpos': np.empty((n, 3, 3)), 'bmat': np.empty((n, 3, 3, 3)), 'gbody': [m.geom_bodyid[g] for g in G]}
        for i in range(n):
            d.qpos[:] = Q[i]
            mujoco.mj_kinematics(m, d)
            for s in 'rl':
                G = self.fg.side[s]
                o = out[s]
                o['gpos'][i] = d.geom_xpos[G]
                o['gmat'][i] = d.geom_xmat[G].reshape(-1, 3, 3)
                o['bpos'][i] = d.xpos[self.foot_body[s]]
                o['bmat'][i] = d.xmat[self.foot_body[s]].reshape(-1, 3, 3)
        return out

    # ---------------------------------------------------------------- residuals
    def residuals(self, x):
        N = self.N
        X = x.reshape(N, 15)
        dz, dq = self.dz0 + X[:, 0], X[:, 1:]
        t = (self.ph - PHASE0) * self.T
        Q = self.qpos_phase(self.ph, dq, dz, t)
        # the sample after the last one: phase 0 of the next cycle, one stride later
        Qn = self.qpos_phase(np.array([1.0]), dq[:1], dz[:1], np.array([(1.0 - PHASE0) * self.T]))
        P = self._poses(np.vstack([Q, Qn]))
        dt = self.T / N
        res = [(dq * self.wq).ravel(), W_Z * X[:, 0]]
        Xp = np.roll(X, -1, axis=0)
        Xm = np.roll(X, 1, axis=0)
        res.append((W_SMOOTH * (Xm - 2 * X + Xp)).ravel())
        lo, hi = self.kin.lo, self.kin.hi
        qq = self.q_ref + dq
        res.append((W_LIMIT * (np.maximum(0.0, qq - hi) + np.maximum(0.0, lo - qq))).ravel())
        for s in 'rl':
            o = P[s]
            z, pt, gk = self.fg.lowest(s, o['gpos'], o['gmat'])
            st = self.stance[s]
            stn = np.roll(st, -1)
            # stance height
            res.append(W_CONTACT * np.where(st, z[:N] + self.pen, 0.0))
            # swing clearance
            res.append(W_SWING * np.where(st, 0.0, np.maximum(0.0, self.clear[s] - z[:N])))
            # material slip of the contact point between consecutive stance samples
            bidx = np.array([o['gbody'].index(o['gbody'][k]) for k in range(len(o['gbody']))])
            bsel = np.array([self.foot_body[s].index(o['gbody'][k]) for k in gk[:N]])
            Rb = o['bmat'][np.arange(N), bsel]
            pb = o['bpos'][np.arange(N), bsel]
            loc = np.einsum('nji,nj->ni', Rb, pt[:N] - pb)
            Rb1 = o['bmat'][np.arange(1, N + 1), bsel]
            pb1 = o['bpos'][np.arange(1, N + 1), bsel]
            p1 = pb1 + np.einsum('nij,nj->ni', Rb1, loc)
            vel = (p1 - pt[:N]) / dt
            both = (st & stn)[:, None]
            res.append((W_SLIP * np.where(both, vel, 0.0)).ravel())
            # yaw rate of the calcaneus in stance
            Rc = o['bmat'][:, 1]
            yaw = np.arctan2(Rc[:, 1, 0], Rc[:, 0, 0])
            dyaw = np.angle(np.exp(1j * (yaw[1:] - yaw[:-1]))) / dt
            res.append(W_YAW * np.where(st & stn, dyaw, 0.0))
            del bidx
            if self.flat_w > 0:
                # heel-to-toe roll: sole level in the flat window, not below the heel-strike pitch before it
                sp, sr = Rc[:N, 2, 0], Rc[:N, 2, 2]
                res.append(self.flat_w * SOLE_LEVER_M * np.where(self.flat_mask[s], sp, 0.0))
                res.append(self.flat_w * SOLE_LEVER_M * np.where(self.level_mask[s], sr, 0.0))
                res.append(self.flat_w * SOLE_LEVER_M * np.where(self.heel_mask[s], np.maximum(0.0, self.pitch_min[s] - sp), 0.0))
            if self.td_v_w > 0 or self.off_v_w > 0:
                vz_low = (z[1:N + 1] - z[:N]) / dt
                if self.td_v_w > 0:
                    res.append(self.td_v_w * np.where(self.td_mask[s], np.maximum(0.0, -vz_low - self.td_v), 0.0))
                if self.off_v_w > 0:
                    res.append(self.off_v_w * np.where(self.off_mask[s], np.maximum(0.0, self.off_v - vz_low), 0.0))
        if self.w_zacc > 0:
            c = self.ref['coef']
            zz = self.k * gr.fourier_eval(c['pelvis_height_m'], self.ph) + dz
            res.append(self.w_zacc * (np.roll(zz, 1) - 2 * zz + np.roll(zz, -1)) / dt ** 2)
        return np.concatenate(res)

    def sparsity(self):
        N = self.N
        rows = []
        r0 = self.residuals(np.zeros(N * 15))
        nres = len(r0)
        S = lil_matrix((nres, N * 15), dtype=np.int8)
        r = 0

        def block(i):
            i %= N
            return range(i * 15, i * 15 + 15)
        # dq reg (14 per sample), dz reg (1 per sample)
        for i in range(N):
            for j in range(14):
                S[r + i * 14 + j, i * 15 + 1 + j] = 1
        r += N * 14
        for i in range(N):
            S[r + i, i * 15] = 1
        r += N
        for i in range(N):
            for j in range(15):
                for ii in (i - 1, i, i + 1):
                    S[r + i * 15 + j, (ii % N) * 15 + j] = 1
        r += N * 15
        for i in range(N):
            for j in range(14):
                S[r + i * 14 + j, i * 15 + 1 + j] = 1
        r += N * 14
        for _ in 'rl':
            kinds = [('h', 1), ('c', 1), ('v', 3), ('y', 1)]
            if self.flat_w > 0:
                kinds += [('p', 1), ('o', 1), ('q', 1)]
            if self.td_v_w > 0:
                kinds += [('t', 1)]
            if self.off_v_w > 0:
                kinds += [('u', 1)]
            for kind, per in kinds:
                for i in range(N):
                    for c in block(i):
                        for p in range(per):
                            S[r + i * per + p, c] = 1
                    if kind in ('v', 'y', 't', 'u'):
                        for c in block(i + 1):
                            for p in range(per):
                                S[r + i * per + p, c] = 1
                r += N * per
        if self.w_zacc > 0:
            for i in range(N):
                for ii in (i - 1, i, i + 1):
                    S[r + i, (ii % N) * 15] = 1
            r += N
        assert r == nres, (r, nres)
        del rows
        return S.tocsr()

    def solve(self, max_iter=40):
        """Levenberg-Marquardt with a sparse finite-difference Jacobian and an exact dense normal-equation step."""
        from scipy.optimize._numdiff import approx_derivative
        t0 = time.perf_counter()
        S = self.sparsity()
        x = self.X.ravel().copy()
        r = self.residuals(x)
        cost0 = cost = 0.5 * float(r @ r)
        mu = 1e-3
        it = 0
        for it in range(max_iter):
            J = approx_derivative(self.residuals, x, method='2-point', rel_step=None, abs_step=1e-6, f0=r, sparsity=S)
            J = J.tocsr()
            A = (J.T @ J).toarray()
            g = J.T @ r
            dA = np.diag(A).copy() + 1e-9
            improved = False
            for _ in range(8):
                dx = np.linalg.solve(A + mu * np.diag(dA), -g)
                rn = self.residuals(x + dx)
                cn = 0.5 * float(rn @ rn)
                if cn < cost:
                    x, r = x + dx, rn
                    rel = (cost - cn) / max(cost, 1e-12)
                    cost = cn
                    mu = max(mu / 3.0, 1e-7)
                    improved = True
                    break
                mu *= 10.0
            if not improved or rel < 1e-5:
                break
        self.X = x.reshape(self.N, 15)
        self.solve_info = {'cost_before': cost0, 'cost_after': cost, 'iterations': it + 1, 'wall_s': time.perf_counter() - t0}
        self.dz_coef = gr.fourier_fit(self.dz0 + self.X[:, 0], H_OUT)
        self.dq_coef = [gr.fourier_fit(self.X[:, 1 + j], H_OUT) for j in range(14)]
        return self.solve_info

    # ---------------------------------------------------------------- evaluation
    def offsets(self, ph, deriv=0):
        dz = gr.fourier_eval(self.dz_coef, ph, deriv)
        dq = np.column_stack([gr.fourier_eval(c, ph, deriv) for c in self.dq_coef])
        return dz, dq

    def qpos_t(self, t):
        t = np.asarray(t, float)
        ph = PHASE0 + t / self.T
        dz, dq = self.offsets(ph)
        return self.qpos_phase(ph, dq, dz, t)

    def contact_report(self, n=400):
        """Contact consistency of the refitted reference on n phases of one cycle (and of the raw retarget)."""
        out = {}
        for label, use in (('retarget_height_corrected_only', False), ('contact_consistent', True)):
            ph = np.arange(n) / n
            t = (ph - PHASE0) * self.T
            if use:
                dz, dq = self.offsets(ph)
            else:
                dz, dq = np.interp(ph, np.append(self.ph, 1.0), np.append(self.dz0, self.dz0[0])), np.zeros((n, 14))
            Q = self.qpos_phase(ph, dq, dz, t)
            Qn = self.qpos_phase(np.array([1.0]), dq[:1], dz[:1], np.array([(1.0 - PHASE0) * self.T]))
            P = self._poses(np.vstack([Q, Qn]))
            dt = self.T / n
            rep = {}
            for s in 'rl':
                st = in_stance(ph, self.events[s])
                o = P[s]
                z, pt, gk = self.fg.lowest(s, o['gpos'], o['gmat'])
                bsel = np.array([self.foot_body[s].index(o['gbody'][k]) for k in gk[:n]])
                Rb = o['bmat'][np.arange(n), bsel]
                pb = o['bpos'][np.arange(n), bsel]
                loc = np.einsum('nji,nj->ni', Rb, pt[:n] - pb)
                p1 = o['bpos'][np.arange(1, n + 1), bsel] + np.einsum('nij,nj->ni', o['bmat'][np.arange(1, n + 1), bsel], loc)
                vel = (p1 - pt[:n]) / dt
                both = st & np.roll(st, -1)
                rep[s] = {'stance_lowest_mm': [float(z[:n][st].min() * 1000), float(np.median(z[:n][st]) * 1000), float(z[:n][st].max() * 1000)],
                          'swing_lowest_min_mm': float(z[:n][~st].min() * 1000),
                          'stance_slip_speed_m_s_p50_p95_max': [float(np.percentile(np.linalg.norm(vel[both, :2], axis=1), q)) for q in (50, 95, 100)],
                          'stance_vertical_speed_m_s_p95': float(np.percentile(np.abs(vel[both, 2]), 95))}
            out[label] = rep
        out['stance_events_phase'] = {s: {'zeni': [float(v) for v in self.zeni[s]], 'refined': [float(v) for v in self.events[s]]} for s in 'rl'}
        if True:
            dz, dq = self.offsets(np.arange(n) / n)
            out['offsets'] = {'pelvis_height_mm_min_max': [float(dz.min() * 1000), float(dz.max() * 1000)],
                              'joint_offset_deg_max_abs': {nm: float(np.degrees(np.abs(dq[:, j]).max())) for j, nm in enumerate(gr.INDEP)}}
        return out


class Reference:
    """Precomputed contact-consistent reference at the control instants (qpos, qvel, qacc), as g4_track.BodyReference."""

    def __init__(self, rt, n_ctrl, ctrl_dt=0.01):
        self.rt = rt
        self.T = rt.T
        m = rt.m
        t = np.arange(n_ctrl + 1) * ctrl_dt
        h = 5e-4
        Q = {s: rt.qpos_t(t + s * h) for s in (-2, -1, 0, 1, 2)}
        self.qpos = Q[0]
        self.qvel = self._diff(m, Q[-1], Q[1], 2 * h)
        vm = self._diff(m, Q[-2], Q[0], 2 * h)
        vp = self._diff(m, Q[0], Q[2], 2 * h)
        self.qacc = (vp - vm) / (2 * h)
        self.t = t

    @staticmethod
    def _diff(m, qa, qb, dt):
        out = np.empty((len(qa), m.nv))
        v = np.empty(m.nv)
        for i in range(len(qa)):
            mujoco.mj_differentiatePos(m, v, dt, qa[i], qb[i])
            out[i] = v
        return out
