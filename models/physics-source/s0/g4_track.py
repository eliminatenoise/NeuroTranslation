"""G4: muscle-driven tracking of training-people reference walks on simulated bodies (PROTOCOL.md 7.5). Environment B.
Simulated values only; the references come from the 18 known training people (g4_reference.py).

Retargeting (protocol): the reference cycle's joint angles and pelvis orientation are kept; time is warped so that
the walk reaches the target speed = speed factor x reference speed x sqrt(body stature / reference stature), clipped
to 0.95-1.70 m/s; the pelvis path (stride length, vertical and lateral excursions) is scaled by the hip-to-ankle leg
length ratio k = body / reference person model. The stride time becomes T_ref x k x v_ref / v_target. Pelvis height:
the retargeted joint angles on a body with other proportions do not keep the stance foot on the floor at every
instant, so a periodic height correction (10 harmonics, fitted on 400 phases of the cycle) puts the lowest point of
the foot or feet in stance (stance phases from the reference walk's Zeni heel-strike and toe-off events) 1 mm into
the floor through the cycle. Where a foot is still below its clearance (stance: 1 mm into the floor; swing: 5 mm
above it), the smallest added ankle dorsiflexion (bisection, at most 0.5 rad) that clears it is found per phase and
refitted (20 harmonics); height correction and ankle fix are applied twice. The model's toe joint is limited to
+-30 deg, so in pre-swing (foot pitched about 45 deg) its toes cannot lie flat as the measured foot's do; without the
fix they reach 2 cm into the floor. The swing foot's lowest clearance after the corrections is reported. The walk starts at phase 0.3 of
the right stride (right mid-stance) with the reference velocity, and lasts 12 s.

Tracking, every 10 ms (protocol: proportional-derivative joint targets, muscle excitations chosen with the least
summed squared activation, a capped and logged root residual):
1. desired accelerations = reference acceleration + Kp (reference - state) + Kd (reference velocity - velocity) on the
   6 root and 14 independent leg coordinates, Kp = w^2 and Kd = 2w with w = 2 pi 4 rad/s;
2. the constrained forward dynamics (contacts, knee couplings, muscle forces at the current lengths and speeds) is
   linearised by finite differences in each muscle activation (0.1) and each root residual component (10 N or N m),
   with positions and velocities fixed (mj_forwardSkip at the velocity stage);
3. one bounded least-squares problem chooses activations in [0, 1] and the residual within its caps: squared
   acceleration mismatch of the 20 coordinates + 0.05 x summed squared activation + 0.25 x (residual / 1% of body
   weight)^2; excitations are the inverse of MuJoCo's activation dynamics over the 10 ms. Linearising the forward
   dynamics, not inverse dynamics, is needed with soft contacts: inverse dynamics at the reference penetration
   assigns most of the body weight to the residual (tried first; the record keeps the result);
4. the residual caps: forward and lateral force 6% of body weight each, vertical 5% (so the force stays within the
   protocol's 10%), each moment component 5.77% of body weight x 1 m (norm within 10% x 1 m); applied as a
   generalised force on the free joint (world force, local moment) and logged at every 1 ms step.
No other external force acts. The recorder is the part 0a/0c one (vlab_record, g1_walk.G1Recorder) plus the residual.
"""
import hashlib
import json
import time
from pathlib import Path

import mujoco
import numpy as np
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation

import body_scaling as bs
import g1_walk as gw
import g4_reference as gr
import vlab_record
from g1_reflex import lowest_foot_z

CTRL_DT = 0.01
H = 0.001
HORIZON_S = 12.0
OMEGA = 2 * np.pi * 4.0
KP, KD = OMEGA ** 2, 2 * OMEGA
OMEGA_ROOT_T = 2 * np.pi * 4.0
KZ_ROOT = OMEGA ** 2
RES_FXY_CAP_BW = 0.06
RES_FZ_CAP_BW = 0.05
RES_M_CAP_BW_M = 0.10 / np.sqrt(3.0)
LAMBDA_ACT = 0.05
W_SO = 1000.0
KJ = 800.0
KR_T = 100.0
KR_Z = 0.0
KR_R = 100.0
W_ROOT_T = 1.0
INERTIA_WEIGHTS = False
REACHABLE_BOUNDS = False
W_ROOT_R = 1.0
LAMBDA_RES = 0.25
RES_SCALE_BW = 0.01
D_ACT = 0.1
D_RES = 10.0
PHASE0 = 0.3
PENETRATION_M = 0.001
SWING_CLEARANCE_M = 0.005
ANKLE_FIX_MAX_RAD = 0.5
H_CORR = 20
SPEED_CLIP = (0.95, 1.70)
FALL_PELVIS_FRACTION = 0.6
G = 9.81
FOOT_BODIES = ('talus_r', 'calcn_r', 'toes_r', 'talus_l', 'calcn_l', 'toes_l')
RN = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])   # pelvis neutral: anterior +x, superior +z, right -y


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_ref(path):
    z = np.load(path)
    return {'coef': {k[5:]: z[k] for k in z.files if k.startswith('coef_')}, 'T': float(z['stride_time_s']),
            'v': float(z['speed_m_s']), 'stature': float(z['stature_m']), 'leg': float(z['leg_length_m']),
            'stance_r': z['stance_r'], 'stance_l': z['stance_l']}


def in_stance(ph, iv):
    a, b = float(iv[0]) % 1.0, float(iv[1]) % 1.0
    ph = np.mod(ph, 1.0)
    return (ph >= a) & (ph < b) if a <= b else (ph >= a) | (ph < b)


def target_speed(row, ref):
    v = float(row['speed_factor']) * ref['v'] * np.sqrt(float(row['stature_m']) / ref['stature'])
    return float(np.clip(v, *SPEED_CLIP)), float(v)


class BodyReference:
    """The retargeted reference on one compiled body, precomputed at the control instants."""

    def __init__(self, kin, ref, v_target, k_leg, n_ctrl):
        self.kin, self.ref, self.v, self.k = kin, ref, v_target, k_leg
        self.dank = {}
        self.T = ref['T'] * k_leg * ref['v'] / v_target
        m = kin.m
        # (a) periodic pelvis height correction that keeps the stance foot (or feet) 1 mm into the floor; (b) where a
        # foot is still below its clearance (stance -1 mm, swing +5 mm), the smallest ankle dorsiflexion that clears it,
        # smoothed by a Fourier refit; (a) and (b) twice
        self.zc = None
        self.dank = {'r': None, 'l': None}
        ph = np.arange(400) / 400.0
        tt = (ph - PHASE0) * self.T
        sr, sl = in_stance(ph, ref['stance_r']), in_stance(ph, ref['stance_l'])
        stance = {'r': sr, 'l': sl}
        lr0 = ll0 = None
        for _ in range(2):
            self.zc = None
            qp = self._qpos(tt, z0=0.0)
            lr, ll = self._lowest(qp, 'r'), self._lowest(qp, 'l')
            if lr0 is None:
                lr0, ll0 = lr, ll
            low = np.where(sr & sl, np.minimum(lr, ll), np.where(sr, lr, np.where(sl, ll, np.minimum(lr, ll))))
            self.zc = gr.fourier_fit(-(low + PENETRATION_M), H_CORR)
            qp = self._qpos(tt, z0=0.0)
            for side in 'rl':
                need = np.where(stance[side], -PENETRATION_M, SWING_CLEARANCE_M)
                extra = self._ankle_clearance(qp, side, need)
                prev = gr.fourier_eval(self.dank[side], ph) if self.dank[side] is not None else 0.0
                self.dank[side] = gr.fourier_fit(prev + extra, H_CORR)
        self.z0 = 0.0
        qp2 = self._qpos(tt, z0=0.0)
        lr2, ll2 = self._lowest(qp2, 'r'), self._lowest(qp2, 'l')
        low0 = np.where(sr & sl, np.minimum(lr0, ll0), np.where(sr, lr0, np.where(sl, ll0, np.minimum(lr0, ll0))))
        self.foot_clearance_spread_m = float(np.percentile(low0, 90) - np.percentile(low0, 10))
        st_low = np.where(sr & sl, np.minimum(lr2, ll2), np.where(sr, lr2, ll2))
        self.lowest_foot_after_correction_mm = [float(np.min(st_low) * 1000), float(np.max(st_low) * 1000)]
        sw = np.concatenate([lr2[~sr], ll2[~sl]])
        self.swing_clearance_min_mm = float(sw.min() * 1000) if len(sw) else None
        self.swing_below_floor_share = float(np.mean(sw < 0.0)) if len(sw) else None
        self.ankle_dorsiflexion_added_deg_max = {s_: float(np.degrees(np.max(gr.fourier_eval(self.dank[s_], ph)))) for s_ in 'rl'}
        t = np.arange(n_ctrl + 1) * CTRL_DT
        h = 5e-4
        Q = {s: self._qpos(t + s * h, self.z0) for s in (-2, -1, 0, 1, 2)}
        self.qpos = Q[0]
        self.qvel = self._diff(Q[-1], Q[1], 2 * h)
        vm = self._diff(Q[-2], Q[0], 2 * h)
        vp = self._diff(Q[0], Q[2], 2 * h)
        self.qacc = (vp - vm) / (2 * h)

    def _ankle_clearance(self, qp, side, need):
        """Per sample, the smallest added ankle dorsiflexion (rad, 0-0.5) that lifts the foot's lowest point to need."""
        m = self.kin.m
        d = mujoco.MjData(m)
        fg = [g for g in self.foot_geoms(m) if m.body(m.geom_bodyid[g]).name.endswith('_' + side)]
        ja = self.kin.qa[gr.INDEP.index(f'ankle_angle_{side}')]
        hi_lim = self.kin.hi[gr.INDEP.index(f'ankle_angle_{side}')]
        out = np.zeros(len(qp))
        for i, q in enumerate(qp):
            def low(delta):
                d.qpos[:] = q
                d.qpos[ja] = min(q[ja] + delta, hi_lim)
                mujoco.mj_kinematics(m, d)
                return lowest_foot_z(m, d, fg)
            if low(0.0) >= need[i]:
                continue
            a, b = 0.0, ANKLE_FIX_MAX_RAD
            if low(b) < need[i]:
                out[i] = b
                continue
            for _ in range(12):
                c = 0.5 * (a + b)
                if low(c) >= need[i]:
                    b = c
                else:
                    a = c
            out[i] = b
        return out

    def _lowest(self, qp, side=None):
        m = self.kin.m
        d = mujoco.MjData(m)
        fg = self.foot_geoms(m)
        if side is not None:
            fg = [g for g in fg if m.body(m.geom_bodyid[g]).name.endswith('_' + side)]
        out = np.empty(len(qp))
        for i, q in enumerate(qp):
            d.qpos[:] = q
            mujoco.mj_kinematics(m, d)
            out[i] = lowest_foot_z(m, d, fg)
        return out

    @staticmethod
    def foot_geoms(m):
        ids = {m.body(b).id for b in FOOT_BODIES}
        return [g for g in range(m.ngeom) if m.geom_bodyid[g] in ids and (m.geom_contype[g] or m.geom_conaffinity[g])]

    def _qpos(self, t, z0):
        kin, ref, c = self.kin, self.ref, self.ref['coef']
        ph = PHASE0 + np.asarray(t) / self.T
        q = np.column_stack([gr.fourier_eval(c[n], ph) for n in gr.INDEP])
        for side in 'rl':
            if self.dank.get(side) is not None:
                q[:, gr.INDEP.index(f'ankle_angle_{side}')] += gr.fourier_eval(self.dank[side], ph)
        q = np.clip(q, kin.lo, kin.hi)
        fwd = self.v * np.asarray(t) + self.k * gr.fourier_eval(c['pelvis_forward_m'], ph)
        lat = self.k * gr.fourier_eval(c['pelvis_lateral_m'], ph)
        zz = z0 + self.k * (gr.fourier_eval(c['pelvis_height_m'], ph) - c['pelvis_height_m'][0])
        if self.zc is not None:
            zz = zz + gr.fourier_eval(self.zc, ph)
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

    def _diff(self, qa, qb, dt):
        m = self.kin.m
        out = np.empty((len(qa), m.nv))
        v = np.empty(m.nv)
        for i in range(len(qa)):
            mujoco.mj_differentiatePos(m, v, dt, qa[i], qb[i])
            out[i] = v
        return out


class G4Recorder(gw.G1Recorder):
    def __init__(self, model, data):
        super().__init__(model, data)
        self.res = []

    def before_step(self):
        super().before_step()
        self.res.append(self.d.qfrc_applied[:6].copy())

    def arrays(self):
        out = super().arrays()
        out['residual_qfrc'] = np.asarray(self.res).reshape(-1, 6)
        return out


class Tracker:
    def __init__(self, m, kin, bref):
        self.m, self.kin, self.bref = m, kin, bref
        self.ds = mujoco.MjData(m)
        self.bw = float(m.body_mass.sum()) * G
        self.nu = m.nu
        self.tau_act, self.tau_deact = m.actuator_dynprm[:, 0].copy(), m.actuator_dynprm[:, 1].copy()
        self.rows = np.concatenate([np.arange(6), kin.da])
        self.roww = np.concatenate([np.full(3, W_ROOT_T), np.full(3, W_ROOT_R), np.ones(len(kin.da))])
        bw = self.bw
        cap = np.array([RES_FXY_CAP_BW * bw, RES_FXY_CAP_BW * bw, RES_FZ_CAP_BW * bw] + [RES_M_CAP_BW_M * bw] * 3)
        self.lo = np.concatenate([np.zeros(self.nu), -cap])
        self.hi = np.concatenate([np.ones(self.nu), cap])
        rs = RES_SCALE_BW * bw
        self.reg = np.diag(np.concatenate([np.full(self.nu, np.sqrt(LAMBDA_ACT)), np.full(6, np.sqrt(LAMBDA_RES) / rs)]))
        self.B = np.empty((m.nv, self.nu + 6))
        self.log = {k: [] for k in ('res_applied', 'res_at_cap', 'acc_mismatch_rms', 'act_mean', 'track_err_q_rms_deg', 'track_err_root_mm')}

    def control(self, d, k):
        m, kin, br, ds = self.m, self.kin, self.bref, self.ds
        e = np.empty(m.nv)
        mujoco.mj_differentiatePos(m, e, 1.0, d.qpos, br.qpos[k])
        acc = br.qacc[k] + KP * e + KD * (br.qvel[k] - d.qvel)
        wr = OMEGA_ROOT_T
        acc[:2] = br.qacc[k][:2] + wr * wr * e[:2] + 2 * wr * (br.qvel[k][:2] - d.qvel[:2])
        acc[2] = br.qacc[k][2] + KZ_ROOT * e[2] + 2 * OMEGA * (br.qvel[k][2] - d.qvel[2])
        ds.qpos[:] = d.qpos
        ds.qvel[:] = d.qvel
        ds.act[:] = d.act
        ds.ctrl[:] = d.ctrl
        ds.qfrc_applied[:] = 0.0
        ds.qacc_warmstart[:] = d.qacc_warmstart
        mujoco.mj_forward(m, ds)
        qacc0 = ds.qacc.copy()
        ws = ds.qacc_warmstart.copy()
        act0 = d.act.copy()
        B = self.B
        for i in range(self.nu):
            ds.act[i] = act0[i] + D_ACT
            ds.qacc_warmstart[:] = ws
            mujoco.mj_forwardSkip(m, ds, mujoco.mjtStage.mjSTAGE_VEL, 1)
            B[:, i] = (ds.qacc - qacc0) / D_ACT
            ds.act[i] = act0[i]
        for j in range(6):
            ds.qfrc_applied[j] = D_RES
            ds.qacc_warmstart[:] = ws
            mujoco.mj_forwardSkip(m, ds, mujoco.mjtStage.mjSTAGE_VEL, 1)
            B[:, self.nu + j] = (ds.qacc - qacc0) / D_RES
            ds.qfrc_applied[j] = 0.0
        roww = self.roww
        if INERTIA_WEIGHTS:
            Mf = np.zeros((m.nv, m.nv))
            mujoco.mj_fullM(m, ds, Mf)
            roww = roww * np.sqrt(np.diag(Mf)[self.rows])
        Br = B[self.rows] * roww[:, None]
        rhs = (acc[self.rows] - qacc0[self.rows]) * roww + Br[:, :self.nu] @ act0
        lo, hi = self.lo.copy(), self.hi.copy()
        if REACHABLE_BOUNDS:
            ta = self.tau_act * (0.5 + 1.5 * act0)
            td = self.tau_deact / (0.5 + 1.5 * act0)
            lo[:self.nu] = act0 * np.exp(-CTRL_DT / td)
            hi[:self.nu] = 1.0 - (1.0 - act0) * np.exp(-CTRL_DT / ta)
        sol = lsq_linear(np.vstack([Br, self.reg]), np.concatenate([rhs, np.zeros(self.nu + 6)]),
                         bounds=(lo, hi), method='bvls')
        x = np.clip(sol.x, lo, hi)
        a_t, r = x[:self.nu], x[self.nu:]
        up = a_t > act0
        tau_c = np.where(up, self.tau_act * (0.5 + 1.5 * act0), self.tau_deact / (0.5 + 1.5 * act0))
        ex = np.exp(-CTRL_DT / tau_c)
        u = np.clip((a_t - act0 * ex) / (1.0 - ex), 0.0, 1.0)
        d.ctrl[:] = u
        d.qfrc_applied[:] = 0.0
        d.qfrc_applied[:6] = r
        lg = self.log
        lg['res_applied'].append(r.copy())
        lg['res_at_cap'].append(bool(np.any(np.abs(np.abs(r) - self.hi[self.nu:]) < 1e-6 * self.hi[self.nu:])))
        pred = qacc0[self.rows] + B[self.rows] @ (x - np.concatenate([act0, np.zeros(6)]))
        lg['acc_mismatch_rms'].append(float(np.sqrt(np.mean((pred - acc[self.rows]) ** 2))))
        lg['act_mean'].append(float(a_t.mean()))
        lg['track_err_q_rms_deg'].append(float(np.degrees(np.sqrt(np.mean(e[kin.da] ** 2)))))
        lg['track_err_root_mm'].append(float(np.linalg.norm(e[:3]) * 1000))


class TrackerID:
    """Tracking by inverse dynamics with the constraint forces of the current state (contacts as they are, not as the
    desired accelerations would make them): tau = M acc_des + bias - passive - constraint(current); the root part is
    the residual (capped), the leg part is projected on the 14 independent angles and realised by static optimisation
    (least summed squared activation, torque mismatch weighted 1000 per N m^2)."""

    def __init__(self, m, kin, bref):
        self.m, self.kin, self.bref = m, kin, bref
        self.ds = mujoco.MjData(m)
        self.bw = float(m.body_mass.sum()) * G
        self.nu = m.nu
        self.mom = np.zeros((m.nu, m.nv))
        self.gprm, self.bprm = np.ascontiguousarray(m.actuator_gainprm[:, :9]), np.ascontiguousarray(m.actuator_biasprm[:, :9])
        self.lr, self.acc0 = m.actuator_lengthrange.copy(), m.actuator_acc0.copy()
        self.tau_act, self.tau_deact = m.actuator_dynprm[:, 0].copy(), m.actuator_dynprm[:, 1].copy()
        bw = self.bw
        self.cap = np.array([RES_FXY_CAP_BW * bw, RES_FXY_CAP_BW * bw, RES_FZ_CAP_BW * bw] + [RES_M_CAP_BW_M * bw] * 3)
        self.ind_pos = {int(da): i for i, da in enumerate(kin.da)}
        self.log = {k: [] for k in ('res_applied', 'res_at_cap', 'acc_mismatch_rms', 'act_mean', 'track_err_q_rms_deg', 'track_err_root_mm')}

    def control(self, d, k):
        m, kin, br, ds = self.m, self.kin, self.bref, self.ds
        e = np.empty(m.nv)
        mujoco.mj_differentiatePos(m, e, 1.0, d.qpos, br.qpos[k])
        acc = br.qacc[k] + KP * e + KD * (br.qvel[k] - d.qvel)
        cd = kin.coupling_derivs(d.qpos)
        for da1, da2, dy, d2y in cd:
            acc[da1] = dy * acc[da2] + d2y * d.qvel[da2] ** 2
        ds.qpos[:] = d.qpos
        ds.qvel[:] = d.qvel
        ds.act[:] = d.act
        ds.ctrl[:] = d.ctrl
        ds.qfrc_applied[:] = d.qfrc_applied
        ds.qacc_warmstart[:] = d.qacc_warmstart
        mujoco.mj_forward(m, ds)
        Ma = np.empty(m.nv)
        mujoco.mj_mulM(m, ds, Ma, acc)
        tau = Ma + ds.qfrc_bias - ds.qfrc_passive - ds.qfrc_constraint
        tind = tau[kin.da].copy()
        mujoco.mju_sparse2dense(self.mom, ds.actuator_moment, ds.moment_rownnz, ds.moment_rowadr, ds.moment_colind)
        mred = self.mom[:, kin.da].copy()
        for da1, da2, dy, _ in cd:
            j = self.ind_pos[int(da2)]
            tind[j] += dy * tau[da1]
            mred[:, j] += dy * self.mom[:, da1]
        L, V = ds.actuator_length, ds.actuator_velocity
        gain = np.array([mujoco.mju_muscleGain(L[i], V[i], self.lr[i], self.acc0[i], self.gprm[i]) for i in range(self.nu)])
        bias = np.array([mujoco.mju_muscleBias(L[i], self.lr[i], self.acc0[i], self.bprm[i]) for i in range(self.nu)])
        A = mred.T * gain[None, :]
        b = mred.T @ bias
        sw = np.sqrt(W_SO)
        sol = lsq_linear(np.vstack([sw * A, np.eye(self.nu)]), np.concatenate([sw * (tind - b), np.zeros(self.nu)]),
                         bounds=(0.0, 1.0), method='bvls')
        a_t = np.clip(sol.x, 0.0, 1.0)
        a0 = d.act.copy()
        up = a_t > a0
        tau_c = np.where(up, self.tau_act * (0.5 + 1.5 * a0), self.tau_deact / (0.5 + 1.5 * a0))
        ex = np.exp(-CTRL_DT / tau_c)
        u = np.clip((a_t - a0 * ex) / (1.0 - ex), 0.0, 1.0)
        r = np.clip(tau[:6], -self.cap, self.cap)
        d.ctrl[:] = u
        d.qfrc_applied[:] = 0.0
        d.qfrc_applied[:6] = r
        lg = self.log
        lg['res_applied'].append(r.copy())
        lg['res_at_cap'].append(bool(np.any(np.abs(tau[:6]) > self.cap)))
        lg['acc_mismatch_rms'].append(float(np.sqrt(np.mean((A @ a_t + b - tind) ** 2))))
        lg['act_mean'].append(float(a_t.mean()))
        lg['track_err_q_rms_deg'].append(float(np.degrees(np.sqrt(np.mean(e[kin.da] ** 2)))))
        lg['track_err_root_mm'].append(float(np.linalg.norm(e[:3]) * 1000))


class TrackerPD(TrackerID):
    """Joint-space PD torques on the 14 independent leg angles (stiffness KJ N m/rad scaled by body mass / 75 kg,
    damping 2 sqrt(KJ x 1 kg m^2)), realised by static optimisation over the 80 muscles (least summed squared
    activation, torque mismatch weighted 1000 per N m^2); root: PD wrench (KR_T N/m, KR_R N m/rad, critically damped
    for the body mass and a 10 kg m^2 rotational inertia) capped as the residual."""

    def control(self, d, k):
        m, kin, br, ds = self.m, self.kin, self.bref, self.ds
        e = np.empty(m.nv)
        mujoco.mj_differentiatePos(m, e, 1.0, d.qpos, br.qpos[k])
        ev = br.qvel[k] - d.qvel
        ms = float(m.body_mass.sum()) / 75.0
        kj = KJ * ms
        tind = kj * e[kin.da] + 2.0 * np.sqrt(kj * 1.0) * ev[kin.da]
        mass = float(m.body_mass.sum())
        kt = np.array([KR_T, KR_T, KR_Z])
        F = kt * mass * e[:3] + 2.0 * np.sqrt(KR_T) * mass * ev[:3]
        Mr = KR_R * 10.0 * e[3:6] + 2.0 * np.sqrt(KR_R) * 10.0 * ev[3:6]
        ds.qpos[:] = d.qpos
        ds.qvel[:] = d.qvel
        mujoco.mj_fwdPosition(m, ds)
        mujoco.mj_fwdVelocity(m, ds)
        cd = kin.coupling_derivs(d.qpos)
        mujoco.mju_sparse2dense(self.mom, ds.actuator_moment, ds.moment_rownnz, ds.moment_rowadr, ds.moment_colind)
        mred = self.mom[:, kin.da].copy()
        for da1, da2, dy, _ in cd:
            mred[:, self.ind_pos[int(da2)]] += dy * self.mom[:, da1]
        L, V = ds.actuator_length, ds.actuator_velocity
        gain = np.array([mujoco.mju_muscleGain(L[i], V[i], self.lr[i], self.acc0[i], self.gprm[i]) for i in range(self.nu)])
        bias = np.array([mujoco.mju_muscleBias(L[i], self.lr[i], self.acc0[i], self.bprm[i]) for i in range(self.nu)])
        A = mred.T * gain[None, :]
        b = mred.T @ bias
        sw = np.sqrt(W_SO)
        sol = lsq_linear(np.vstack([sw * A, np.eye(self.nu)]), np.concatenate([sw * (tind - b), np.zeros(self.nu)]),
                         bounds=(0.0, 1.0), method='bvls')
        a_t = np.clip(sol.x, 0.0, 1.0)
        a0 = d.act.copy()
        up = a_t > a0
        tau_c = np.where(up, self.tau_act * (0.5 + 1.5 * a0), self.tau_deact / (0.5 + 1.5 * a0))
        ex = np.exp(-CTRL_DT / tau_c)
        u = np.clip((a_t - a0 * ex) / (1.0 - ex), 0.0, 1.0)
        need = np.concatenate([F, Mr])
        r = np.clip(need, -self.cap, self.cap)
        d.ctrl[:] = u
        d.qfrc_applied[:] = 0.0
        d.qfrc_applied[:6] = r
        lg = self.log
        lg['res_applied'].append(r.copy())
        lg['res_at_cap'].append(bool(np.any(np.abs(need) > self.cap)))
        lg['acc_mismatch_rms'].append(float(np.sqrt(np.mean((A @ a_t + b - tind) ** 2))))
        lg['act_mean'].append(float(a_t.mean()))
        lg['track_err_q_rms_deg'].append(float(np.degrees(np.sqrt(np.mean(e[kin.da] ** 2)))))
        lg['track_err_root_mm'].append(float(np.linalg.norm(e[:3]) * 1000))


def standing_pelvis_height(m, kin):
    d = mujoco.MjData(m)
    q = kin.qpos_of(np.zeros(3), RN, np.zeros(14))
    d.qpos[:] = q
    mujoco.mj_kinematics(m, d)
    return float(d.xpos[kin.pelvis][2] - lowest_foot_z(m, d, BodyReference.foot_geoms(m)))


def nonfoot_floor_contact(m, d, floor, is_foot):
    for i in range(d.ncon):
        c = d.contact[i]
        g1, g2 = int(c.geom[0]), int(c.geom[1])
        if floor in (g1, g2):
            other = g2 if g1 == floor else g1
            if not is_foot[other]:
                return True
    return False


def walk(m, kin, ref, row, horizon_s=HORIZON_S):
    """One G4 walk of a compiled body on one reference. Returns (raw arrays, info)."""
    t0 = time.perf_counter()
    v_t, v_raw = target_speed(row, ref)
    assert NOMINAL_LEG is not None, 'call set_nominal(nom) first'
    leg_body = float(row['segment_scale']) * NOMINAL_LEG     # the engine keeps hip-to-ankle = s x nominal exactly
    k = leg_body / ref['leg']
    n = int(round(horizon_s / CTRL_DT))
    br = BodyReference(kin, ref, v_t, k, n)
    d = mujoco.MjData(m)
    d.qpos[:] = br.qpos[0]
    d.qvel[:] = br.qvel[0]
    mujoco.mj_forward(m, d)
    tr = Tracker(m, kin, br)
    rec = G4Recorder(m, d)
    stand = standing_pelvis_height(m, kin)
    floor = m.geom('floor').id
    foot_ids = {m.body(b).id for b in FOOT_BODIES}
    is_foot = np.array([m.geom_bodyid[g] in foot_ids for g in range(m.ngeom)])
    fell_at = None
    with vlab_record.recording(m, d, rec):
        for kk in range(n):
            tr.control(d, kk)
            mujoco.mj_step(m, d, 10)
            if d.xpos[kin.pelvis][2] < FALL_PELVIS_FRACTION * stand or nonfoot_floor_contact(m, d, floor, is_foot):
                fell_at = round((kk + 1) * CTRL_DT, 3)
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
    lg = {kk_: np.asarray(v_) for kk_, v_ in tr.log.items()}
    raw['ctrl_res_applied'] = lg['res_applied'].astype(np.float32)
    raw['ctrl_acc_mismatch_rms'] = lg['acc_mismatch_rms'].astype(np.float32)
    raw['ctrl_track_err_q_rms_deg'] = lg['track_err_q_rms_deg'].astype(np.float32)
    raw['ctrl_track_err_root_mm'] = lg['track_err_root_mm'].astype(np.float32)
    raw['ctrl_act_mean'] = lg['act_mean'].astype(np.float32)
    i0 = int(2.0 / CTRL_DT)
    sl = slice(i0, None)
    info = {'target_speed_m_s': v_t, 'target_speed_unclipped_m_s': v_raw, 'leg_ratio': k, 'stride_time_s': br.T,
            'cadence_target_steps_min': 120.0 / br.T, 'foot_clearance_spread_before_correction_m': br.foot_clearance_spread_m,
            'lowest_foot_after_correction_mm': br.lowest_foot_after_correction_mm,
            'swing_clearance_min_mm': br.swing_clearance_min_mm, 'swing_below_floor_share': br.swing_below_floor_share,
            'ankle_dorsiflexion_added_deg_max': br.ankle_dorsiflexion_added_deg_max,
            'fell_at_s': fell_at, 'standing_pelvis_z_m': stand, 'wall_s': time.perf_counter() - t0}
    if len(lg['res_applied']) > i0:
        info.update({
            'residual_at_cap_share': float(np.mean(lg['res_at_cap'][sl])),
            'acc_mismatch_rms_median': float(np.median(lg['acc_mismatch_rms'][sl])),
            'track_err_q_rms_deg_median': float(np.median(lg['track_err_q_rms_deg'][sl])),
            'track_err_root_mm_median': float(np.median(lg['track_err_root_mm'][sl])),
            'activation_mean': float(np.mean(lg['act_mean'][sl]))})
    return raw, info


NOMINAL_LEG = None      # nominal hip-to-ankle length (femur->tibia plus tibia->talus offsets), set from the engine


def set_nominal(nom):
    global NOMINAL_LEG
    NOMINAL_LEG = nom.Lt + nom.Ls


def jsonable(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def dumps(o):
    return json.dumps(o, default=jsonable)
