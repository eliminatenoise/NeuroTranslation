"""G4 tracking controllers of the engineering part (environment B). Simulated values only.

TrackerWB, the computed-muscle-control tracker of protocol 7.5 with balance feedback, every 10 ms:
1. Anchoring (relative tracking). Each foot whose floor load exceeds LOAD_N is planted; when it becomes planted its
   offset (actual minus reference position of its calcaneus, horizontal) is captured and held for the stance. The
   pelvis target is the reference pelvis pose shifted by the load-weighted mean of the planted feet's offsets, so the
   controller follows the reference relative to where the feet actually landed instead of pulling the body back to
   the reference's absolute path.
2. Foot targets. A planted foot's target is its reference pose (contact-consistent retargeting, g4c_reference) shifted
   by its own offset; a swing foot's target is its reference pose shifted by the pelvis offset plus a foot-placement
   feedback (SIMBICON-style): CP x (centre-of-mass position error) + CV x (centre-of-mass velocity error), horizontal,
   growing with swing progress.
3. Joint targets. Leg inverse kinematics (damped Gauss-Newton on hip, knee, ankle and subtalar angles, toe angle from
   the reference) places each foot target relative to the pelvis target (planted feet) or the actual pelvis (swing
   foot). Desired accelerations = reference joint acceleration + Kp (target - angle) + Kd (reference velocity -
   velocity) on the 14 independent leg angles; root rows track the pelvis target with their own gains.
4. Static optimisation on the forward dynamics: the constrained forward dynamics (current contacts, couplings, muscle
   force-length-velocity) is linearised by finite differences in each muscle activation and each root-residual
   component; one bounded least-squares problem chooses the activations and the residual: weighted acceleration
   mismatch + LAMBDA_ACT x summed squared activation + residual penalty. Activations are bounded by what the activation
   dynamics can reach as a mean over the 10 ms (excitation in [0, 1] held for 10 ms), and the excitation that gives the
   chosen mean activation is applied.
5. Root residual: capped (forward and lateral force 6% of body weight each, vertical 5%, moments 5.77% of body weight x
   1 m each, so the wrench stays within the protocol's 10% cap) and logged at every 1 ms step by the recorder.
Optional settings added during the engineering attempts (off unless set; every attempt records the ones it used):
- cap_scale_f, cap_scale_m: scale the residual force and moment caps of item 5 below those values (0.5 on the forces
  keeps the residual force within 5% of body weight at every step, the gate's limit on its root mean square);
- az_up_g: upper limit, in g, of the upward acceleration the pelvis height row may ask for;
- toeoff_lift_m, toeoff_lift_prog: raise the swing-foot target in early swing, fading out by twice toeoff_lift_prog;
- plant_after_swing, fb_ramp: the swing progress after which a loaded swing foot counts as planted, and the swing
  progress over which the foot-placement feedback grows to its full size;
- plant_blend_s: touchdown blend. When a foot becomes planted its leg's joint targets move from the last swing targets
  (leg inverse kinematics with the placement feedback) to the reference angles over this time, not in one step;
- com_az_max_g, com_az_weight: soft upper limit on the predicted upward acceleration of the centre of mass (one more
  row in a second solve). It made every walk worse in attempts B38 to B42 and stays off.
Optional settings of the second engineering attempt (decision 11; off unless set):
- w_swing_names: per-joint multipliers of the joint-row weights of a leg while it is not planted, so the swing foot's
  angles (ankle, subtalar, toes) can be tracked more tightly than a planted foot's;
- land_soft_w, land_soft_names, land_soft_pre_s, land_soft_post_s: lower tracking stiffness of the landing leg around
  touchdown. From land_soft_pre_s before the leg's reference touchdown until land_soft_post_s after the later of the
  reference touchdown and the actual planting, the joint-row weights of the named joints of that leg are multiplied
  by land_soft_w. The window is scheduled from the reference's own contact events and the planting flag only;
- unload_lift_bw, unload_lift_frac: decisive lift-off. A planted foot in the last unload_lift_frac of its reference
  stance whose load has fallen below unload_lift_bw x body weight stops counting as planted for the rest of that
  stance (it then follows the swing target, raised by toeoff_lift_m). The load fraction is a setting of the
  controller, not a gate quantity;
- swing_z_ki: integral action on the height of the swing-foot target in the second half of the swing (per second);
  the integral is cleared at each planting;
- tick_ms: the control interval in ms (10 by default; the reference stays sampled every 10 ms and is held between its
  samples). The reachable-activation bounds and the filters use the interval in force;
- w_foot_force, foot_force_ramp: per-foot force rows inside the solve. The vertical floor force of each foot is
  linearised in the activations and the residual together with the accelerations (same finite differences), and one
  row per foot in floor contact asks for that foot's share of the total vertical force the reference's own kinematics
  ask for: body mass x (g + the reference's vertical acceleration of the centre of mass, 30 ms moving average). The
  share comes from the reference's own contact events: 1 in the foot's reference single support, 0 in its reference
  swing, and in each reference double support a ramp (cosine, or linear) from 0 to 1 for the landing foot and from 1
  to 0 for the leaving foot. A foot that is alone on the floor is asked for the whole. The row weight w_foot_force
  multiplies the force mismatch divided by body mass, so it is on the scale of the acceleration rows. No force level
  other than body mass x (g + reference acceleration) enters;
- w_foot_unload: weight of the force row of a foot that touches the floor while the reference has it in swing (before
  plant_after_swing of the swing) and the other foot is on the floor: it is asked for zero force, with this weight
  instead of w_foot_force;
- foot_force_share: 'ref' (the share follows the reference clock, above) or 'event': the landing ramp of a foot starts
  when it actually touches the floor inside its landing window (reference stance, or the swing from plant_after_swing
  on) and lasts as long as the reference's own double support after that foot's touchdown; while both feet are on the
  floor inside their windows the later lander gets the ramp and the other foot the rest; a foot alone gets the whole;
- foot_force_az_up_g: upper limit, in g, of the reference's vertical acceleration of the centre of mass inside the
  force target (the force rows then ask for at most body mass x g x (1 + this) in total); a setting of the controller
  like az_up_g, found by the search objective, not a gate quantity;
- az_fb_g: limit, in g, of the feedback part (position and velocity terms) of the pelvis height row, in both
  directions; the reference's own vertical acceleration is added unlimited.
No measured-data term other than the reference kinematics, no gate quantity, enters the objective.
"""
import mujoco
import numpy as np
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation

import g4_reference as gr

CTRL_DT = 0.01
G = 9.81
LEG_JOINTS = {s: [gr.INDEP.index(f'{j}_{s}') for j in gr.LEG] for s in 'rl'}

DEFAULTS = dict(
    f_joint=5.0, zeta=1.0, f_root_xy=1.0, f_root_z=2.0, f_root_rot=3.0, zeta_root=1.0,
    w_joint=1.0, w_root_t=3.0, w_root_r=3.0, inertia_weights=True,
    lambda_act=0.02, lambda_res=1.0, res_scale_bw=0.02,
    res_fxy_cap_bw=0.06, res_fz_cap_bw=0.05, res_m_cap_bw_m=0.10 / np.sqrt(3.0),
    load_n=30.0, cp=0.0, cv=0.15, feedback_lateral=1.0, feedback_forward=1.0,
    ik=True, ik_iters=4, ik_rot_w=0.15, ik_reg=0.02, anchor=True, anchor_tau=0.05,
    d_act=0.1, d_res=10.0, mean_activation=True, plant_after_swing=0.85, fb_ramp=0.5,
    mode='anchored', stance_ik=True, cap_scale=1.0, w_joint_names=None, lambda_dres=0.0, lambda_dact=0.0,
    cap_scale_f=None, cap_scale_m=None, az_up_g=None, toeoff_lift_m=0.0, toeoff_lift_prog=0.3, com_az_max_g=None, com_az_weight=30.0, plant_blend_s=0.0,
    w_swing_names=None, land_soft_w=None, land_soft_names=None, land_soft_pre_s=0.0, land_soft_post_s=0.0,
    unload_lift_bw=None, unload_lift_frac=0.25, swing_z_ki=0.0,
    tick_ms=10, w_foot_force=None, foot_force_ramp='cos', az_fb_g=None,
    w_foot_unload=None, foot_force_share='ref', foot_force_az_up_g=None,
)


def rot_err(Rt, R):
    """Rotation vector of Rt R^T (world frame)."""
    return Rotation.from_matrix(Rt @ R.T).as_rotvec()


class RefKin:
    """Reference foot (calcaneus) poses, centre of mass and its velocity at the control instants."""

    def __init__(self, m, br):
        d = mujoco.MjData(m)
        n = len(br.qpos)
        self.calcn = {s: m.body(f'calcn_{s}').id for s in 'rl'}
        self.fpos = {s: np.empty((n, 3)) for s in 'rl'}
        self.fmat = {s: np.empty((n, 3, 3)) for s in 'rl'}
        self.com = np.empty((n, 3))
        self.pel_mat = np.empty((n, 3, 3))
        pel = m.body('pelvis').id
        for i in range(n):
            d.qpos[:] = br.qpos[i]
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            for s in 'rl':
                self.fpos[s][i] = d.xpos[self.calcn[s]]
                self.fmat[s][i] = d.xmat[self.calcn[s]].reshape(3, 3)
            self.com[i] = d.subtree_com[0]
            self.pel_mat[i] = d.xmat[pel].reshape(3, 3)
        self.comvel = np.gradient(self.com, CTRL_DT, axis=0)
        self.fvel = {s: np.gradient(self.fpos[s], CTRL_DT, axis=0) for s in 'rl'}
        # reference stance flags and swing progress (0 at toe-off, 1 at heel strike) at the control instants
        import g4c_reference as cr
        rt = br.rt
        ph = np.mod(cr.PHASE0 + br.t / rt.T, 1.0)
        self.stance, self.swing_prog = {}, {}
        for s in 'rl':
            a, b = rt.events[s]
            self.stance[s] = cr.in_stance(ph, (a, b))
            sw_len = (a - b) % 1.0
            self.swing_prog[s] = np.where(self.stance[s], 0.0, np.mod(ph - b, 1.0) / max(sw_len, 1e-9))
        # time to the next and since the last reference touchdown, and the fraction of the reference stance done
        self.to_td, self.since_td, self.stance_frac = {}, {}, {}
        for s in 'rl':
            a, b = rt.events[s]
            self.to_td[s] = np.mod(a - ph, 1.0) * rt.T
            self.since_td[s] = np.mod(ph - a, 1.0) * rt.T
            self.stance_frac[s] = np.where(self.stance[s], np.mod(ph - a, 1.0) / max((b - a) % 1.0, 1e-9), 0.0)
        # share of the total vertical force each foot carries by the reference's contact events (0 in swing, 1 in single
        # support, a 0-to-1 position in each double support), and the total vertical force the reference kinematics ask
        # for, in body weights: 1 + (vertical acceleration of the centre of mass, 30 ms moving average) / g
        self.ds_pos, self.ds_in_s = {}, {}
        for s, o in (('r', 'l'), ('l', 'r')):
            a, b = rt.events[s]
            ao, bo = rt.events[o]
            self.ds_in_s[s] = max(((bo - a) % 1.0) * rt.T, 1e-3)
            x_in = np.mod(ph - a, 1.0) / max((bo - a) % 1.0, 1e-9)    # double support at the start of this foot's stance
            x_out = np.mod(ph - ao, 1.0) / max((b - ao) % 1.0, 1e-9)  # double support at its end
            pos = np.where(x_in < 1.0, x_in, np.where(x_out < 1.0, 1.0 - x_out, 1.0))
            self.ds_pos[s] = np.where(self.stance[s], np.clip(pos, 0.0, 1.0), 0.0)
        az = np.gradient(np.gradient(self.com[:, 2], CTRL_DT), CTRL_DT)
        self.fref_g = 1.0 + np.convolve(np.pad(az, 1, mode='edge'), np.ones(3) / 3.0, mode='valid') / G


class TrackerWB:
    def __init__(self, m, kin, br, **kw):
        self.p = dict(DEFAULTS)
        self.p.update(kw)
        p = self.p
        self.m, self.kin, self.br = m, kin, br
        self.ds = mujoco.MjData(m)
        self.dik = mujoco.MjData(m)
        self.mass = float(m.body_mass.sum())
        self.bw = self.mass * G
        self.nu = m.nu
        self.tau_act, self.tau_deact = m.actuator_dynprm[:, 0].copy(), m.actuator_dynprm[:, 1].copy()
        self.rows = np.concatenate([np.arange(6), kin.da])
        bw = self.bw
        csf = p['cap_scale'] if p.get('cap_scale_f') is None else p['cap_scale_f']
        csm = p['cap_scale'] if p.get('cap_scale_m') is None else p['cap_scale_m']
        self.cap = np.array([csf * p['res_fxy_cap_bw'] * bw, csf * p['res_fxy_cap_bw'] * bw, csf * p['res_fz_cap_bw'] * bw] + [csm * p['res_m_cap_bw_m'] * bw] * 3)
        rs = p['res_scale_bw'] * bw
        self.reg = np.diag(np.concatenate([np.full(self.nu, np.sqrt(p['lambda_act'])), np.full(6, np.sqrt(p['lambda_res']) / rs)]))
        self.B = np.empty((m.nv, self.nu + 6))
        om = 2 * np.pi * p['f_joint']
        self.kp, self.kd = om * om, 2 * p['zeta'] * om
        self.rk = RefKin(m, br)
        self.calcn = self.rk.calcn
        self.pelvis = m.body('pelvis').id
        foot_ids = {s: {m.body(f'{b}_{s}').id for b in ('talus', 'calcn', 'toes')} for s in 'rl'}
        self.foot_geom_side = {}
        for g in range(m.ngeom):
            for s in 'rl':
                if m.geom_bodyid[g] in foot_ids[s]:
                    self.foot_geom_side[g] = s
        self.planted = {'r': False, 'l': False}
        self.foff = {'r': np.zeros(2), 'l': np.zeros(2)}
        self.plant_k = {'r': None, 'l': None}
        self.sw_off = {s_: np.zeros(len(LEG_JOINTS[s_])) for s_ in 'rl'}
        self.plant_off = {s_: np.zeros(len(LEG_JOINTS[s_])) for s_ in 'rl'}
        self.poff = np.zeros(2)
        self.poff_f = np.zeros(2)
        self.w6 = np.zeros(6)
        self.floor_geom = m.geom('floor').id
        self.leg_dofs = {s: kin.da[LEG_JOINTS[s]] for s in 'rl'}
        self.leg_qadr = {s: kin.qa[LEG_JOINTS[s]] for s in 'rl'}
        self.coup = kin.coup
        self.log = {k: [] for k in ('res_applied', 'res_at_cap', 'acc_mismatch_rms', 'act_mean', 'track_err_q_rms_deg',
                                    'track_err_root_mm', 'planted_r', 'planted_l', 'ik_err_mm', 'poff_x', 'poff_y')}
        self.r_prev = np.zeros(6)
        wjn = p['w_joint_names'] or {}
        self.wj = np.array([wjn.get(nm[:-2], 1.0) for nm in gr.INDEP])
        self.jac_p = np.zeros((3, m.nv))
        self.jac_r = np.zeros((3, m.nv))
        wsn = p['w_swing_names'] or {}
        self.w_swing = np.array([wsn.get(j, 1.0) for j in gr.LEG])
        lsn = p['land_soft_names'] or list(gr.LEG)
        self.w_land = np.array([(p['land_soft_w'] if j in lsn else 1.0) for j in gr.LEG]) if p['land_soft_w'] is not None else None
        self.released = {'r': False, 'l': False}
        self.z_int = {'r': 0.0, 'l': 0.0}
        self.q_target_last = None
        self.tick = int(p['tick_ms'])
        assert self.tick in (1, 2, 5, 10)
        self.dt = self.tick * 0.001
        self.pyramidal = m.opt.cone == mujoco.mjtCone.mjCONE_PYRAMIDAL
        self.log.update({'ff_des_r': [], 'ff_des_l': []})
        self.touch_k = {'r': None, 'l': None}
        self.first_tick = True

    # ------------------------------------------------------------------ helpers
    def foot_loads(self, d):
        f = {'r': 0.0, 'l': 0.0}
        for i in range(d.ncon):
            c = d.contact[i]
            for g in (int(c.geom[0]), int(c.geom[1])):
                s = self.foot_geom_side.get(g)
                if s is not None:
                    mujoco.mj_contactForce(self.m, d, i, self.w6)
                    f[s] += abs(self.w6[0])
                    break
        return f

    def foot_efc(self, d):
        """Rows of d.efc_force that hold each foot's floor contacts (their sum is the foot's normal floor force)."""
        idx = {'r': [], 'l': []}
        for i in range(d.ncon):
            c = d.contact[i]
            g0, g1 = int(c.geom[0]), int(c.geom[1])
            if c.efc_address < 0 or (g0 != self.floor_geom and g1 != self.floor_geom):
                continue
            s = self.foot_geom_side.get(g1 if g0 == self.floor_geom else g0)
            if s is None:
                continue
            nrow = 2 * (c.dim - 1) if (self.pyramidal and c.dim > 1) else 1
            idx[s].extend(range(c.efc_address, c.efc_address + nrow))
        return {s: np.asarray(v, int) for s, v in idx.items()}

    def floor_fz(self, d):
        """Total upward force of the floor on the body at the state of d (after mj_forward), in newtons."""
        f = 0.0
        for i in range(d.ncon):
            c = d.contact[i]
            g0, g1 = int(c.geom[0]), int(c.geom[1])
            if g0 != self.floor_geom and g1 != self.floor_geom:
                continue
            mujoco.mj_contactForce(self.m, d, i, self.w6)
            fw = c.frame.reshape(3, 3).T @ self.w6[:3]  # contact force in the world frame
            f += abs(fw[2])
        return f

    def leg_ik(self, s, root_qpos, q_leg0, q_ref_leg, fpos_t, fmat_t):
        """Joint angles of leg s (7, toe angle kept) placing its calcaneus at (fpos_t, fmat_t) with the root at root_qpos."""
        m, d, kin, p = self.m, self.dik, self.kin, self.p
        q = q_leg0.copy()
        idx6 = np.arange(6)
        lo, hi = kin.lo[LEG_JOINTS[s]], kin.hi[LEG_JOINTS[s]]
        err = None
        for _ in range(p['ik_iters']):
            d.qpos[:7] = root_qpos
            d.qpos[self.leg_qadr[s]] = q
            for qa1, _, qa2, _, y0, x0, cc in self.coup:
                x = d.qpos[qa2] - x0
                d.qpos[qa1] = y0 + cc[0] + cc[1] * x + cc[2] * x ** 2 + cc[3] * x ** 3 + cc[4] * x ** 4
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            b = self.calcn[s]
            ep = fpos_t - d.xpos[b]
            er = rot_err(fmat_t, d.xmat[b].reshape(3, 3))
            err = float(np.linalg.norm(ep))
            mujoco.mj_jacBody(m, d, self.jac_p, self.jac_r, b)
            J = np.vstack([self.jac_p, p['ik_rot_w'] * self.jac_r])
            Jl = J[:, self.leg_dofs[s]].copy()
            for _, da1, qa2, da2, _, x0, cc in self.coup:
                if da2 in self.leg_dofs[s]:
                    x = d.qpos[qa2] - x0
                    dy = cc[1] + 2 * cc[2] * x + 3 * cc[3] * x ** 2 + 4 * cc[4] * x ** 3
                    Jl[:, list(self.leg_dofs[s]).index(da2)] += dy * J[:, da1]
            e = np.concatenate([ep, p['ik_rot_w'] * er])
            A = Jl[:, idx6]
            reg = p['ik_reg']
            dq = np.linalg.solve(A.T @ A + reg * reg * np.eye(6), A.T @ e - reg * reg * (q[idx6] - q_ref_leg[idx6]))
            q[idx6] = np.clip(q[idx6] + dq, lo[idx6], hi[idx6])
        return q, err

    # ------------------------------------------------------------------ control
    def control(self, d, k):
        m, kin, br, ds, p, rk = self.m, self.kin, self.br, self.ds, self.p, self.rk
        k = min(k * self.tick // 10, len(br.qpos) - 1)  # k arrives as the count of control intervals; the reference index
        CTRL_DT = self.dt
        # 1. planted feet and offsets
        loads = self.foot_loads(d)
        tot = 0.0
        acc_off = np.zeros(2)
        for s in 'rl':
            pl = loads[s] > p['load_n'] and (rk.stance[s][k] or rk.swing_prog[s][k] >= p['plant_after_swing'])
            if p['unload_lift_bw'] is not None:
                # decisive lift-off: late in its reference stance a foot whose load has fallen below the set fraction of
                # body weight is released for the rest of that stance
                late = rk.stance[s][k] and rk.stance_frac[s][k] >= 1.0 - p['unload_lift_frac']
                if not late:
                    self.released[s] = False
                elif self.planted[s] and loads[s] < p['unload_lift_bw'] * self.bw:
                    self.released[s] = True
                if self.released[s]:
                    pl = False
            if pl and not self.planted[s]:
                self.z_int[s] = 0.0
                self.foff[s] = d.xpos[self.calcn[s]][:2] - rk.fpos[s][k][:2]
                self.plant_k[s] = k
                self.plant_off[s] = self.sw_off[s].copy()
            self.planted[s] = pl
            if pl:
                acc_off += loads[s] * self.foff[s]
                tot += loads[s]
        if p['anchor'] and tot > 0:
            self.poff = acc_off / tot
        a = CTRL_DT / max(p['anchor_tau'], 1e-6)
        self.poff_f = self.poff_f + min(1.0, a) * (self.poff - self.poff_f)
        off = self.poff_f if (p['anchor'] and p['mode'] == 'anchored') else np.zeros(2)
        # 2. targets
        qt = br.qpos[k].copy()
        qt[:2] += off
        q_target = qt[kin.qa].copy()
        ik_err = 0.0
        if p['ik']:
            ds.qpos[:] = d.qpos
            ds.qvel[:] = d.qvel
            mujoco.mj_kinematics(m, ds)
            mujoco.mj_comPos(m, ds)
            mujoco.mj_comVel(m, ds)
            mujoco.mj_subtreeVel(m, ds)
            com = ds.subtree_com[0].copy()
            comv = ds.subtree_linvel[0].copy()
            ev = comv[:2] - rk.comvel[k][:2]
            if p['mode'] == 'anchored':
                ec = com[:2] - (rk.com[k][:2] + off)
                base = {s_: off for s_ in 'rl'}
            else:
                # stance-relative: the planted foot (or feet, load-weighted) is the frame of the swing-foot target
                if tot > 0:
                    w = {s_: (loads[s_] / tot if self.planted[s_] else 0.0) for s_ in 'rl'}
                else:
                    w = {s_: (1.0 if rk.stance[s_][k] else 0.0) for s_ in 'rl'}
                    sw = sum(w.values()) or 1.0
                    w = {s_: v_ / sw for s_, v_ in w.items()}
                act_st = sum(w[s_] * d.xpos[self.calcn[s_]][:2] for s_ in 'rl')
                ref_st = sum(w[s_] * rk.fpos[s_][k][:2] for s_ in 'rl')
                if sum(w.values()) == 0:
                    act_st, ref_st = np.zeros(2), np.zeros(2)
                ec = (com[:2] - act_st) - (rk.com[k][:2] - ref_st)
                base = {s_: act_st - ref_st for s_ in 'rl'}
            fb = p['cp'] * ec + p['cv'] * ev
            fb = np.array([fb[0] * p['feedback_forward'], fb[1] * p['feedback_lateral']])
            for s in 'rl':
                qref_leg = br.qpos[k][self.leg_qadr[s]]
                fpos_t = rk.fpos[s][k].copy()
                if self.planted[s]:
                    if not p['stance_ik']:
                        if p['plant_blend_s'] and self.plant_k[s] is not None:
                            # touchdown blend: the leg's joint targets move from its last swing targets to the
                            # reference angles over plant_blend_s instead of jumping at the instant of planting
                            wb = 1.0 - (k - self.plant_k[s]) * 0.01 / p['plant_blend_s']
                            if wb > 0.0:
                                q_target[LEG_JOINTS[s]] = q_target[LEG_JOINTS[s]] + wb * self.plant_off[s]
                        continue
                    fpos_t[:2] += self.foff[s]
                    root = qt[:7]
                else:
                    prog = min(1.0, rk.swing_prog[s][k] / max(p['fb_ramp'], 1e-9))
                    fpos_t[:2] += base[s] + prog * fb
                    if p['toeoff_lift_m']:
                        # early-swing lift of the foot target: full until toeoff_lift_prog of the swing, then fading
                        # linearly to zero at twice that
                        g_ = rk.swing_prog[s][k] / max(p['toeoff_lift_prog'], 1e-9)
                        fpos_t[2] += p['toeoff_lift_m'] * float(np.clip(2.0 - g_, 0.0, 1.0))
                    if p['swing_z_ki'] and rk.swing_prog[s][k] >= 0.5:
                        self.z_int[s] += p['swing_z_ki'] * CTRL_DT * (fpos_t[2] - d.xpos[self.calcn[s]][2])
                        fpos_t[2] += self.z_int[s]
                    root = d.qpos[:7].copy()
                qi, e = self.leg_ik(s, root, qref_leg.copy(), qref_leg, fpos_t, rk.fmat[s][k])
                ik_err = max(ik_err, e or 0.0)
                if not self.planted[s]:
                    self.sw_off[s] = qi - q_target[LEG_JOINTS[s]]
                q_target[LEG_JOINTS[s]] = qi
        # 3. desired accelerations
        e = np.empty(m.nv)
        qtt = qt.copy()
        qtt[kin.qa] = q_target
        for qa1, _, qa2, _, y0, x0, cc in self.coup:
            x = qtt[qa2] - x0
            qtt[qa1] = y0 + cc[0] + cc[1] * x + cc[2] * x ** 2 + cc[3] * x ** 3 + cc[4] * x ** 4
        mujoco.mj_differentiatePos(m, e, 1.0, d.qpos, qtt)
        acc = br.qacc[k] + self.kp * e + self.kd * (br.qvel[k] - d.qvel)
        for i, (f, nm) in enumerate(((p['f_root_xy'], 'x'), (p['f_root_xy'], 'y'), (p['f_root_z'], 'z'))):
            om = 2 * np.pi * f
            kpos = 0.0 if (i < 2 and p['mode'] != 'anchored') else om * om
            acc[i] = br.qacc[k][i] + kpos * e[i] + 2 * p['zeta_root'] * om * (br.qvel[k][i] - d.qvel[i])
            if i == 2 and p['az_fb_g'] is not None:
                fbk = kpos * e[i] + 2 * p['zeta_root'] * om * (br.qvel[k][i] - d.qvel[i])
                acc[i] = br.qacc[k][i] + float(np.clip(fbk, -p['az_fb_g'] * G, p['az_fb_g'] * G))
        if p.get('az_up_g') is not None:  # upper limit of the desired upward pelvis acceleration
            acc[2] = min(acc[2], p['az_up_g'] * G)
        om = 2 * np.pi * p['f_root_rot']
        acc[3:6] = br.qacc[k][3:6] + om * om * e[3:6] + 2 * p['zeta_root'] * om * (br.qvel[k][3:6] - d.qvel[3:6])
        # 4. linearised forward dynamics in activations and residual
        ds.qpos[:] = d.qpos
        ds.qvel[:] = d.qvel
        ds.act[:] = d.act
        ds.ctrl[:] = d.ctrl
        ds.qfrc_applied[:] = 0.0
        ds.qacc_warmstart[:] = d.qacc_warmstart
        mujoco.mj_forward(m, ds)
        qacc0 = ds.qacc.copy()
        fz0 = self.floor_fz(ds) if p.get('com_az_max_g') is not None else 0.0
        ffw = p['w_foot_force']
        if ffw:
            fidx = self.foot_efc(ds)
            ff0 = {s: float(ds.efc_force[fidx[s]].sum()) for s in 'rl'}
            Bf = np.zeros((2, self.nu + 6))
        ws = ds.qacc_warmstart.copy()
        act0 = d.act.copy()
        B = self.B
        da = p['d_act']
        for i in range(self.nu):
            ds.act[i] = act0[i] + da
            ds.qacc_warmstart[:] = ws
            mujoco.mj_forwardSkip(m, ds, mujoco.mjtStage.mjSTAGE_VEL, 1)
            B[:, i] = (ds.qacc - qacc0) / da
            if ffw:
                for j_, s in enumerate('rl'):
                    if len(fidx[s]):
                        Bf[j_, i] = (ds.efc_force[fidx[s]].sum() - ff0[s]) / da
            ds.act[i] = act0[i]
        for j in range(6):
            ds.qfrc_applied[j] = p['d_res']
            ds.qacc_warmstart[:] = ws
            mujoco.mj_forwardSkip(m, ds, mujoco.mjtStage.mjSTAGE_VEL, 1)
            B[:, self.nu + j] = (ds.qacc - qacc0) / p['d_res']
            if ffw:
                for j_, s in enumerate('rl'):
                    if len(fidx[s]):
                        Bf[j_, self.nu + j] = (ds.efc_force[fidx[s]].sum() - ff0[s]) / p['d_res']
            ds.qfrc_applied[j] = 0.0
        wj = self.wj
        if p['w_swing_names'] or self.w_land is not None:
            wj = self.wj.copy()
            for s in 'rl':
                if p['w_swing_names'] and not self.planted[s]:
                    wj[LEG_JOINTS[s]] *= self.w_swing
                if self.w_land is not None:
                    since = rk.since_td[s][k]
                    if self.planted[s] and self.plant_k[s] is not None:
                        since = min(since, (k - self.plant_k[s]) * 0.01)
                    if rk.to_td[s][k] <= p['land_soft_pre_s'] or since <= p['land_soft_post_s']:
                        wj[LEG_JOINTS[s]] *= self.w_land
        self.q_target_last = q_target
        roww = np.concatenate([np.full(3, p['w_root_t']), np.full(3, p['w_root_r']), p['w_joint'] * wj])
        if p['inertia_weights']:
            Mf = np.zeros((m.nv, m.nv))
            mujoco.mj_fullM(m, ds, Mf)
            roww = roww * np.sqrt(np.diag(Mf)[self.rows])
        Br = B[self.rows] * roww[:, None]
        rhs = (acc[self.rows] - qacc0[self.rows]) * roww + Br[:, :self.nu] @ act0
        # mean activation over the 10 ms reachable with an excitation in [0, 1]
        ta = self.tau_act * (0.5 + 1.5 * act0)
        td = self.tau_deact / (0.5 + 1.5 * act0)
        if p['mean_activation']:
            phi_a = ta / CTRL_DT * (1.0 - np.exp(-CTRL_DT / ta))
            phi_d = td / CTRL_DT * (1.0 - np.exp(-CTRL_DT / td))
            lo_a = act0 * phi_d
            hi_a = act0 * phi_a + (1.0 - phi_a)
        else:
            lo_a = act0 * np.exp(-CTRL_DT / td)
            hi_a = 1.0 - (1.0 - act0) * np.exp(-CTRL_DT / ta)
        lo = np.concatenate([lo_a, -self.cap])
        hi = np.concatenate([np.maximum(hi_a, lo_a + 1e-9), self.cap])
        Aext = [Br, self.reg]
        bext = [rhs, np.zeros(self.nu + 6)]
        ff_des = {'r': np.nan, 'l': np.nan}
        if ffw:
            # per-foot force rows: each foot in floor contact is asked for its share of the reference's total
            x0f = np.concatenate([act0, np.zeros(6)])
            fg = rk.fref_g[k]
            if p['foot_force_az_up_g'] is not None:
                fg = min(fg, 1.0 + p['foot_force_az_up_g'])
            f_tot = self.bw * fg
            touching = {s: len(fidx[s]) > 0 for s in 'rl'}
            # landing window of each foot by the reference's own events: its stance, or the end of its swing
            elig = {s: bool(rk.stance[s][k] or rk.swing_prog[s][k] >= p['plant_after_swing']) for s in 'rl'}
            share = {}
            if p['foot_force_share'] == 'event':
                for s in 'rl':
                    if not elig[s]:
                        self.touch_k[s] = None
                    elif touching[s] and self.touch_k[s] is None:
                        # a foot already down at the first control instant landed at its reference touchdown
                        self.touch_k[s] = k - int(round(rk.since_td[s][k] / 0.01)) if (self.first_tick and rk.stance[s][k]) else k
                on = {s: touching[s] and elig[s] for s in 'rl'}
                if on['r'] and on['l']:
                    late = 'r' if self.touch_k['r'] >= self.touch_k['l'] else 'l'
                    lv = float(np.clip((k - self.touch_k[late]) * 0.01 / rk.ds_in_s[late], 0.0, 1.0))
                    if p['foot_force_ramp'] == 'cos':
                        lv = 0.5 - 0.5 * np.cos(np.pi * lv)
                    share[late] = lv
                    share['l' if late == 'r' else 'r'] = 1.0 - lv
                else:
                    share = {s: (1.0 if elig[s] else 0.0) for s in 'rl'}
            else:
                for s in 'rl':
                    sh = rk.ds_pos[s][k]
                    if p['foot_force_ramp'] == 'cos':
                        sh = 0.5 - 0.5 * np.cos(np.pi * sh)
                    share[s] = sh
            self.first_tick = False
            for j_, (s, o) in enumerate((('r', 'l'), ('l', 'r'))):
                if not touching[s]:
                    continue
                sh = share[s]
                wrow = ffw
                if not touching[o]:
                    sh = 1.0
                elif p['w_foot_unload'] is not None and not elig[s]:
                    sh, wrow = 0.0, p['w_foot_unload']
                ff_des[s] = sh * f_tot
                row = wrow * Bf[j_] / self.mass
                Aext.append(row[None, :])
                bext.append(np.array([wrow * (ff_des[s] - ff0[s]) / self.mass + row @ x0f]))
        if p['lambda_dres'] > 0:
            rs = p['res_scale_bw'] * self.bw
            Ar = np.zeros((6, self.nu + 6))
            Ar[:, self.nu:] = np.eye(6) * np.sqrt(p['lambda_dres']) / rs
            Aext.append(Ar)
            bext.append(self.r_prev * np.sqrt(p['lambda_dres']) / rs)
        if p['lambda_dact'] > 0:
            Aa = np.zeros((self.nu, self.nu + 6))
            Aa[:, :self.nu] = np.eye(self.nu) * np.sqrt(p['lambda_dact'])
            Aext.append(Aa)
            bext.append(act0 * np.sqrt(p['lambda_dact']))
        sol = lsq_linear(np.vstack(Aext), np.concatenate(bext), bounds=(lo, hi), method='bvls')
        x = np.clip(sol.x, lo, hi)
        if p.get('com_az_max_g') is not None:
            # upper limit of the upward acceleration of the centre of mass (that is, of the total vertical floor force)
            # in the linearised dynamics: when the first solution exceeds it, one heavy row holds it at the limit
            jc = np.zeros((3, m.nv))
            mujoco.mj_jacSubtreeCom(m, ds, jc, 0)
            c = jc[2] @ B
            x0 = np.concatenate([act0, np.zeros(6)])
            a0 = fz0 / self.mass - G
            lim = p['com_az_max_g'] * G
            if a0 + c @ (x - x0) > lim:
                wc = p['com_az_weight']
                sol = lsq_linear(np.vstack(Aext + [wc * c[None, :]]), np.concatenate(bext + [np.array([wc * (lim - a0 + c @ x0)])]),
                                 bounds=(lo, hi), method='bvls')
                x = np.clip(sol.x, lo, hi)
        abar, r = x[:self.nu], x[self.nu:]
        up = abar > act0
        if p['mean_activation']:
            phi = np.where(up, phi_a, phi_d)
            u = np.clip((abar - act0 * phi) / np.maximum(1.0 - phi, 1e-9), 0.0, 1.0)
        else:
            tau_c = np.where(up, ta, td)
            ex = np.exp(-CTRL_DT / tau_c)
            u = np.clip((abar - act0 * ex) / (1.0 - ex), 0.0, 1.0)
        d.ctrl[:] = u
        d.qfrc_applied[:] = 0.0
        d.qfrc_applied[:6] = r
        self.r_prev = r.copy()
        lg = self.log
        lg['res_applied'].append(r.copy())
        lg['res_at_cap'].append(bool(np.any(np.abs(np.abs(r) - self.cap) < 1e-6 * self.cap)))
        pred = qacc0[self.rows] + B[self.rows] @ (x - np.concatenate([act0, np.zeros(6)]))
        lg['acc_mismatch_rms'].append(float(np.sqrt(np.mean((pred - acc[self.rows]) ** 2))))
        lg['act_mean'].append(float(abar.mean()))
        eref = np.empty(m.nv)
        mujoco.mj_differentiatePos(m, eref, 1.0, d.qpos, br.qpos[k])
        lg['track_err_q_rms_deg'].append(float(np.degrees(np.sqrt(np.mean(eref[kin.da] ** 2)))))
        lg['track_err_root_mm'].append(float(np.linalg.norm(e[:3]) * 1000))
        lg['ff_des_r'].append(ff_des['r'])
        lg['ff_des_l'].append(ff_des['l'])
        lg['planted_r'].append(float(self.planted['r']))
        lg['planted_l'].append(float(self.planted['l']))
        lg['ik_err_mm'].append(ik_err * 1000)
        lg['poff_x'].append(float(off[0]))
        lg['poff_y'].append(float(off[1]))


WJ1 = {'hip_flexion': 1.0, 'hip_adduction': 1.0, 'hip_rotation': 0.5, 'knee_angle': 1.0, 'ankle_angle': 0.7,
       'subtalar_angle': 0.2, 'mtp_angle': 0.1}
DESIGNS = {
    'wj_hog': ('TrackerWB', {'inertia_weights': False, 'w_root_t': 3.0, 'w_root_r': 1.0, 'anchor': False, 'ik': False,
                             'cap_scale': 20.0, 'lambda_res': 0.01, 'f_root_xy': 3.0, 'f_root_z': 3.0, 'f_root_rot': 4.0,
                             'w_joint_names': WJ1}, {}),
    'wj_sb': ('TrackerWB', {'inertia_weights': False, 'w_root_t': 3.0, 'w_root_r': 1.0, 'mode': 'simbicon', 'stance_ik': False,
                            'cp': 0.5, 'cv': 0.2, 'w_joint_names': WJ1}, {}),
    'base_sb': ('TrackerWB', {'inertia_weights': False, 'mode': 'simbicon', 'stance_ik': False, 'w_joint_names': WJ1}, {}),
    'base_an': ('TrackerWB', {'inertia_weights': False, 'mode': 'anchored', 'w_joint_names': WJ1}, {}),
    'wj_an': ('TrackerWB', {'inertia_weights': False, 'w_root_t': 3.0, 'w_root_r': 1.0, 'w_joint_names': WJ1}, {}),
    'hog': ('TrackerWB', {'inertia_weights': False, 'w_root_t': 10.0, 'w_root_r': 3.0, 'anchor': False, 'ik': False,
                          'cap_scale': 20.0, 'lambda_res': 0.01, 'f_root_xy': 3.0, 'f_root_z': 3.0, 'f_root_rot': 4.0}, {}),
    'sb1': ('TrackerWB', {'inertia_weights': False, 'w_root_t': 10.0, 'w_root_r': 3.0, 'mode': 'simbicon', 'stance_ik': False,
                          'cp': 0.5, 'cv': 0.2}, {}),
    'wb1': ('TrackerWB', {'inertia_weights': False, 'w_root_t': 10.0, 'w_root_r': 3.0}, {}),
    'wb0': ('TrackerWB', {}, {}),
    'wb0_noik': ('TrackerWB', {'ik': False}, {}),
    'wb0_noanchor': ('TrackerWB', {'anchor': False}, {}),
}
