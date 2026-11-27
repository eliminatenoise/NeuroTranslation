"""G1 generator (PROTOCOL.md section 7.5): the Song-Geyer reflex controller of MyoSuite driving one body of the body
table, environment B (MuJoCo 3.17.0, MyoSuite 3.1.0, myo_sim 0.2.5). Simulated values only; no measured data are read.

The controller core is MyoSuite's own file tutorials/files/2.4/reflex_ctr.py (Apache-2.0, Seungmoon Song after Song and
Geyer, J Physiol 2015), imported unchanged from a pinned download and checked by sha256. Its 46 control parameters are
what CMA-ES searches. This file replaces the tutorial's environment interface (reflex_ctr_interface.py) so that the
controller can drive any compiled body of the scaling engine instead of the registered environment, with the same
physics step (muscle excitations clipped to the control range, 10 physics steps of 1 ms, then mj_forward, exactly as
myoLegWalk-v0's step does).

Sensor mapping. The tutorial defines the hip, knee and ankle angles of the controller as phi_hip = pi - hip_flexion,
phi_knee = pi - knee_angle, phi_ankle = pi/2 - ankle_angle (all three MyoLeg joints are positive in flexion /
dorsiflexion), but passes +qvel of the hip and knee joints as their rates, so dphi_knee and dalpha have the opposite
sign of the time derivatives of phi_knee and alpha. MAPPINGS lists the published mapping and the derivative-consistent
one (dphi_knee = -qvel_knee, dalpha = -qvel_hip + qvel_knee / 2); the frontal leg angle alpha_f keeps the tutorial's
sign (pi/2 - hip_adduction) in both, and a third mapping flips it as well. Which one G1 uses is decided once, on the
nominal body, by the rule in g1_search.py (simulation only, the objective below).

Objective (fixed before any search; no measured-data term): one rollout of at most 12 s,
    J = t_s - integral over [0, t_s] of ( C_V * min(|v_1s - v*| / v*, 1) + C_A * min(mean_m a_m^3 / A_REF, 1) ) dt
with t_s the time survived, v_1s the pelvis forward speed over the last 1 s (from the start for t < 1 s), v* the target
speed and a_m the activation of muscle m. Both penalty rates are capped so that each second survived adds at least
1 - C_V - C_A = 0.2 to J: survival comes first, then speed, then effort. A fall ends the rollout: the pelvis below
0.6 x the body's standing pelvis height, or any floor contact by a body other than the feet (the realism gate's no-fall
definition, PROTOCOL.md 7.7).
"""
import hashlib
import importlib.util
import math
from pathlib import Path

import mujoco
import numpy as np
from myo_sim.physics.joint_coupling import JointCouplings, project_joint_couplings

REFLEX_COMMIT = 'd914c4aa1eea568dd45bcc3d760a83dc9362c093'
REFLEX_URL = f'https://raw.githubusercontent.com/MyoHub/myosuite/{REFLEX_COMMIT}/tutorials/files/2.4/'
REFLEX_FILES = {'reflex_ctr.py': 'ac23e5cda1d701ac6c4d9349dd88065c118403897cc926b8019344dd496ec792',
                'baseline_params.txt': 'c360bf3213daef0cb5141058efce8b8cdc132286c129cc85701615553e0c9512',
                'reflex_ctr_interface.py': '41cb40a36931c62d79aedba720f1d0da786f9dea0b408e3593af0b889fbe4894'}

HORIZON_S = 12.0
CTRL_DT = 0.01
FRAME_SKIP = 10
C_V, C_A, A_REF = 0.4, 0.4, 0.05
FALL_PELVIS_FRACTION = 0.6
SPEED_WINDOW_S = 1.0
MAPPINGS = ('published', 'consistent', 'consistent_flip_alpha_f')

# the tutorial's muscle groups (reflex_ctr_interface.py, _set_muscle_groups), per side
GROUPS = {
    'HAB': ('piri', 'sart', 'glmed1', 'glmed2', 'glmin1', 'glmin2', 'glmin3'),
    'HAD': ('addbrev', 'addlong', 'addmagDist', 'addmagIsch', 'addmagMid', 'addmagProx', 'grac'),
    'GLU': ('glmax1', 'glmax2', 'glmax3', 'glmed3'),
    'HAM': ('semimem', 'semiten', 'bflh'),
    'BFSH': ('bfsh',),
    'GAS': ('gaslat', 'gasmed'),
    'SOL': ('soleus', 'perbrev', 'perlong', 'tibpost'),
    'HFL': ('psoas', 'iliacus'),
    'RF': ('recfem',),
    'VAS': ('vasint', 'vaslat', 'vasmed'),
    'TA': ('tibant',),
}
# Initial state. The tutorial resets myoLegWalk-v0 (keyframe 2), then overwrites six joint angles and puts the root at
# 0.92 m. In myo_sim 0.2.5 that pose puts the right toe 57.5 mm below the floor and leaves the left (stance) foot
# unloaded, so the controller's first update switches both legs to swing (measured, nominal body). Here every rollout
# starts from keyframe 2 itself, unchanged (MyoSuite's own 'init' walking state: right leg in mid-swing, left leg in
# stance, the controller's initial phases), with the root forward speed set to the rollout's target speed and the root
# height set so that the lowest point of the left foot touches the floor (zero clearance, no penetration). The left foot
# then carries about 0.16 body weight at the first controller update (nominal body), above the controller's 0.1 contact
# threshold, so the left leg starts in stance as the controller assumes. If a body's left foot carries 0.1 body weight
# or less at that height, the root is lowered in 0.5 mm steps until the load exceeds 0.1 (at most 60 steps, 30 mm).
INIT_KEY = 2
CONTACT_THRESHOLD_BW = 0.1        # LocoCtrl interface: a leg is in contact above 0.1 body weight
INIT_LOWER_STEP_M, INIT_LOWER_MAX_STEPS = 0.0005, 60
FOOT_BODIES = ('calcn_r', 'toes_r', 'talus_r', 'calcn_l', 'toes_l', 'talus_l')
G = 9.8                           # the tutorial's load normalisation
GEOM = mujoco.mjtGeom


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_reflex(src_dir):
    """LocoCtrl class and the shipped baseline parameters, from the pinned MyoSuite tutorial files."""
    src_dir = Path(src_dir)
    for f, h in REFLEX_FILES.items():
        assert sha256(src_dir / f) == h, f
    spec = importlib.util.spec_from_file_location('myosuite_tutorial_reflex_ctr', src_dir / 'reflex_ctr.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    base = np.loadtxt(src_dir / 'baseline_params.txt')
    assert base.shape == (46,) and len(mod.LocoCtrl.cp_keys) == 46
    return mod.LocoCtrl, base


def lowest_foot_z(m, d, foot_geoms):
    """Lowest point of the foot contact geometries (spheres, capsules, boxes, meshes by vertices) at the current state."""
    z = np.inf
    for g in foot_geoms:
        t = int(m.geom_type[g])
        pos, R = d.geom_xpos[g], d.geom_xmat[g].reshape(3, 3)
        size = m.geom_size[g]
        if t == int(GEOM.mjGEOM_SPHERE):
            z = min(z, pos[2] - size[0])
        elif t in (int(GEOM.mjGEOM_CAPSULE), int(GEOM.mjGEOM_CYLINDER)):
            ends = pos + np.outer([-1, 1], R[:, 2] * size[1])
            z = min(z, ends[:, 2].min() - size[0])
        elif t in (int(GEOM.mjGEOM_BOX), int(GEOM.mjGEOM_ELLIPSOID)):
            z = min(z, pos[2] - np.abs(R[2, :] * size[:3]).sum())
        elif t == int(GEOM.mjGEOM_MESH):
            mid = m.geom_dataid[g]
            v = m.mesh_vert[m.mesh_vertadr[mid]:m.mesh_vertadr[mid] + m.mesh_vertnum[mid]]
            z = min(z, (pos + v @ R.T)[:, 2].min())
        else:
            raise ValueError(t)
    return float(z)


class Walker:
    """One compiled body driven by the Song-Geyer controller. Not thread-safe; one per process."""

    def __init__(self, model, LocoCtrl, mapping='consistent'):
        assert mapping in MAPPINGS
        m = self.m = model
        self.d = mujoco.MjData(m)
        assert m.opt.timestep == 0.001 and m.nu == 80 and np.all(m.actuator_ctrlrange == [0.0, 1.0])
        self.mapping = mapping
        self.ctrl = LocoCtrl(CTRL_DT, control_dimension=3, params=np.ones(46))
        self.couplings = JointCouplings.from_model(m)
        self.weight = float(m.body_mass.sum()) * G
        self.root = m.body('root').id
        self.pelvis = m.body('pelvis').id
        self.floor = m.geom('floor').id
        foot_ids = {m.body(b).id for b in FOOT_BODIES}
        self.geom_is_foot = np.array([m.geom_bodyid[g] in foot_ids for g in range(m.ngeom)])
        self.foot_geoms = [g for g in range(m.ngeom) if self.geom_is_foot[g] and (m.geom_contype[g] or m.geom_conaffinity[g])]
        self.sens = {k: m.sensor_adr[m.sensor(k).id] for k in ('r_foot', 'r_toes', 'l_foot', 'l_toes')}
        self.q = {}
        self.v = {}
        for s in 'rl':
            for j in ('hip_flexion', 'knee_angle', 'ankle_angle', 'hip_adduction'):
                jid = m.joint(f'{j}_{s}').id
                self.q[f'{j}_{s}'] = m.jnt_qposadr[jid]
                self.v[f'{j}_{s}'] = m.jnt_dofadr[jid]
        self.act_index = {}
        self.fmax = {}
        for leg, s in (('r_leg', 'r'), ('l_leg', 'l')):
            for grp, names in GROUPS.items():
                ids = np.array([m.actuator(f'{n}_{s}').id for n in names])
                self.act_index[(leg, grp)] = ids
                self.fmax[(leg, grp)] = m.actuator_biasprm[ids, 2].copy()
        grouped = np.concatenate(list(self.act_index.values()))
        assert len(set(grouped.tolist())) == len(grouped) == 70
        # as in the tutorial, the 10 muscles outside its groups (edl, ehl, fdl, fhl, tfl per side) get zero excitation
        self.ungrouped = sorted(set(range(80)) - set(grouped.tolist()))
        self.standing_pelvis_z = self._standing_pelvis_height()
        self._w6 = np.empty(6)

    # ----- states -----
    def _standing_pelvis_height(self):
        """Pelvis height with every joint at zero (couplings projected), the keyframe heading, lowest foot point on z=0."""
        m, d = self.m, mujoco.MjData(self.m)
        d.qpos[:] = m.qpos0
        d.qpos[3:7] = m.key_qpos[INIT_KEY][3:7]
        project_joint_couplings(self.couplings, d.qpos, d.qvel)
        mujoco.mj_forward(m, d)
        return float(d.xpos[self.pelvis][2] - lowest_foot_z(m, d, self.foot_geoms))

    def _stance_load(self, z):
        m, d = self.m, self.d
        d.qpos[2] = z
        mujoco.mj_forward(m, d)
        sd = d.sensordata
        return (sd[self.sens['l_foot']] + sd[self.sens['l_toes']]) / self.weight

    def _settle_stance(self, z_index):
        """Start the left foot in stance: lower the root from the touch height until its load exceeds the threshold."""
        z0 = self.init_root_z
        k = 0
        while True:
            self.init_root_z = z0 - k * INIT_LOWER_STEP_M
            self.init_load_bw = float(self._stance_load(self.init_root_z))
            if self.init_load_bw > CONTACT_THRESHOLD_BW:
                break
            k += 1
            assert k <= INIT_LOWER_MAX_STEPS, 'left foot cannot start in stance'
        self.init_penetration_m = k * INIT_LOWER_STEP_M
        assert self.d.qpos[z_index] == self.init_root_z

    def reset(self, params, v0):
        """Keyframe 2 at forward speed v0 (along the keyframe heading), root height with the left foot touching the floor;
        controller state reset and parameters set."""
        m, d = self.m, self.d
        mujoco.mj_resetData(m, d)
        d.qpos[:] = m.key_qpos[INIT_KEY]
        d.qvel[:] = m.key_qvel[INIT_KEY]
        project_joint_couplings(self.couplings, d.qpos, d.qvel)
        R = np.empty(9)
        mujoco.mju_quat2Mat(R, d.qpos[3:7])
        R = R.reshape(3, 3)
        d.qvel[0:3] = R @ np.array([v0, 0.0, 0.0])
        d.qpos[0] = d.qpos[1] = 0.0
        self.forward_dir = R[:2, 0] / np.linalg.norm(R[:2, 0])
        mujoco.mj_forward(m, d)
        left = [g for g in self.foot_geoms if m.body(m.geom_bodyid[g]).name.endswith('_l')]
        self.init_root_z = float(d.qpos[2] - lowest_foot_z(m, d, left))
        self._settle_stance(2)
        self.ctrl.reset()
        self.ctrl.set_control_params(np.asarray(params, float))

    # ----- sensors (Song-Geyer conventions, x forward, y left, z up) -----
    def sensors(self):
        m, d = self.m, self.d
        xm = d.xmat[self.root].reshape(3, 3)
        fwd, left, up = xm[:, 0], xm[:, 1], xm[:, 2]
        pitch = math.atan2(-fwd[2], math.hypot(fwd[0], fwd[1]))
        roll = math.atan2(left[2], up[2])
        vel = self._w6
        mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, self.root, vel, 0)
        lin = xm.T @ vel[3:6]
        ang = xm.T @ vel[0:3]
        sd = d.sensordata
        load = {'r_leg': (sd[self.sens['r_foot']] + sd[self.sens['r_toes']]) / self.weight,
                'l_leg': (sd[self.sens['l_foot']] + sd[self.sens['l_toes']]) / self.weight}
        out = {'body': {'theta': [roll, pitch], 'd_pos': [float(lin[0]), float(lin[1])],
                        'dtheta': [float(ang[0]), float(ang[1])]}}
        force = d.actuator_force
        q, v = d.qpos, d.qvel
        for leg, legc, s in (('r_leg', 'l_leg', 'r'), ('l_leg', 'r_leg', 'l')):
            hip, knee, ankle = q[self.q[f'hip_flexion_{s}']], q[self.q[f'knee_angle_{s}']], q[self.q[f'ankle_angle_{s}']]
            dhip, dknee = v[self.v[f'hip_flexion_{s}']], v[self.v[f'knee_angle_{s}']]
            add = q[self.q[f'hip_adduction_{s}']]
            o = {'load_ipsi': load[leg], 'load_contra': load[legc],
                 'contact_ipsi': 1 if load[leg] > 0.1 else 0, 'contact_contra': 1 if load[legc] > 0.1 else 0,
                 'phi_hip': math.pi - hip, 'phi_knee': math.pi - knee, 'phi_ankle': 0.5 * math.pi - ankle}
            if self.mapping == 'published':
                o['dphi_knee'] = dknee
                o['dalpha'] = dhip - 0.5 * dknee
                o['alpha_f'] = -add + 0.5 * math.pi
            else:
                o['dphi_knee'] = -dknee
                o['dalpha'] = -dhip + 0.5 * dknee
                o['alpha_f'] = (-add if self.mapping == 'consistent' else add) + 0.5 * math.pi
            o['alpha'] = o['phi_hip'] - 0.5 * o['phi_knee']
            for grp in ('RF', 'VAS', 'GAS', 'SOL'):
                o[f'F_{grp}'] = -float(np.mean(force[self.act_index[(leg, grp)]] / self.fmax[(leg, grp)]))
            out[leg] = o
        return out

    def excitations(self):
        u = np.zeros(80)
        for (leg, grp), ids in self.act_index.items():
            u[ids] = self.ctrl.stim[leg][grp]
        return u

    def nonfoot_floor_contact(self):
        d = self.d
        for i in range(d.ncon):
            g1, g2 = d.contact.geom1[i], d.contact.geom2[i]
            if g1 == self.floor and not self.geom_is_foot[g2]:
                return True
            if g2 == self.floor and not self.geom_is_foot[g1]:
                return True
        return False

    def control_step(self, recorder_step=None):
        """One 10 ms control step: controller update on the current state, then the environment's physics step."""
        m, d = self.m, self.d
        self.ctrl.update(self.sensors())
        d.ctrl[:] = np.clip(self.excitations(), 0.0, 1.0)
        if recorder_step is None:
            mujoco.mj_step(m, d, FRAME_SKIP)
        else:
            for _ in range(FRAME_SKIP):
                recorder_step()
        mujoco.mj_forward(m, d)

    def fallen(self):
        return bool(self.d.xpos[self.pelvis][2] < FALL_PELVIS_FRACTION * self.standing_pelvis_z or self.nonfoot_floor_contact())

    def pelvis_forward(self):
        return float(self.d.xpos[self.pelvis][:2] @ self.forward_dir)

    def rollout(self, params, v_target, horizon_s=HORIZON_S):
        """Objective J and its parts for one rollout (see the module text)."""
        self.reset(params, v_target)
        n = int(round(horizon_s / CTRL_DT))
        w = int(round(SPEED_WINDOW_S / CTRL_DT))
        pos = np.empty(n + 1)
        pos[0] = self.pelvis_forward()
        pen_v = pen_a = 0.0
        effort = 0.0
        k_done = n
        fell = False
        for k in range(n):
            self.control_step()
            if not np.all(np.isfinite(self.d.qpos)):
                k_done, fell = k, True
                break
            pos[k + 1] = self.pelvis_forward()
            j0 = max(0, k + 1 - w)
            v = (pos[k + 1] - pos[j0]) / ((k + 1 - j0) * CTRL_DT)
            a3 = float(np.mean(self.d.act ** 3))
            effort += a3 * CTRL_DT
            pen_v += min(abs(v - v_target) / v_target, 1.0) * CTRL_DT
            pen_a += min(a3 / A_REF, 1.0) * CTRL_DT
            if self.fallen():
                k_done, fell = k + 1, True
                break
        t_s = k_done * CTRL_DT
        J = t_s - C_V * pen_v - C_A * pen_a
        dist = float(pos[k_done] - pos[0]) if k_done > 0 else 0.0
        return {'J': J, 't_s': t_s, 'fell': fell, 'pen_speed': pen_v, 'pen_effort': pen_a,
                'effort_int_a3': effort, 'distance_m': dist, 'mean_speed_m_s': dist / t_s if t_s > 0 else 0.0}


# ----- planar fallback (named in the S0 task; not a generator of the admitted protocol) -----
PLANAR_JOINTS = ('planar_forward', 'planar_up', 'planar_pitch')


def planarise(spec, key_index=INIT_KEY):
    """Replace the root free joint by a forward slide, a vertical slide and a pitch hinge, so that pelvis roll, yaw and
    lateral translation are held by the world. The root body takes the keyframe heading as its fixed orientation, so
    the joint axes are the walker's forward (x), up (z) and left (y, pitch) axes. Keyframes are converted (root
    position and velocity projected on these axes; the keyframes' roll, yaw and lateral values are zero). Returns the
    compiled model with the walking environment's terrain edit."""
    root = spec.body('root')
    free = [j for j in spec.joints if j.parent.name == 'root']
    assert len(free) == 1 and free[0].type == mujoco.mjtJoint.mjJNT_FREE
    keys = [(k.name, np.array(k.qpos, float), np.array(k.qvel, float), np.array(k.act, float), np.array(k.ctrl, float))
            for k in spec.keys]
    quat = keys[key_index][1][3:7] / np.linalg.norm(keys[key_index][1][3:7])
    for _, q, *_ in keys:
        assert np.allclose(q[3:7] / np.linalg.norm(q[3:7]), quat), 'keyframes must share one heading'
    R = np.empty(9)
    mujoco.mju_quat2Mat(R, quat)
    R = R.reshape(3, 3)
    for k in list(spec.keys):
        spec.delete(k)
    spec.delete(free[0])
    root.quat = quat
    root.pos = [0.0, 0.0, 0.0]
    for name, jtype, axis in zip(PLANAR_JOINTS, (mujoco.mjtJoint.mjJNT_SLIDE, mujoco.mjtJoint.mjJNT_SLIDE,
                                                 mujoco.mjtJoint.mjJNT_HINGE), ((1, 0, 0), (0, 0, 1), (0, 1, 0))):
        root.add_joint(name=name, type=jtype, axis=axis, pos=[0, 0, 0])
    for name, q, v, a, c in keys:
        if len(v) == 0:                             # keyframe without velocities: zero
            v = np.zeros(6 + len(q) - 7)
        pos_local = R.T @ q[0:3]
        vel_local = R.T @ v[0:3]
        angv_local = v[3:6]          # free-joint angular velocity is in the body frame
        kw = {'act': a} if len(a) else {}
        if len(c):
            kw['ctrl'] = c
        spec.add_key(name=name, qpos=np.concatenate(([pos_local[0], pos_local[2], 0.0], q[7:])),
                     qvel=np.concatenate(([vel_local[0], vel_local[2], angv_local[1]], v[6:])), **kw)
    model = spec.compile()
    tid = model.geom('terrain').id
    model.geom_rgba[tid, 3] = 0.0
    model.geom_pos[tid] = np.array([0.0, 0.0, -10.0])
    return model


class PlanarWalker(Walker):
    """Walker on a planarised body: same controller, sensors, objective and fall rule; root coordinates are
    (forward, up, pitch)."""

    def __init__(self, model, LocoCtrl, mapping='consistent'):
        assert [model.joint(i).name for i in range(3)] == list(PLANAR_JOINTS)
        super().__init__(model, LocoCtrl, mapping)

    def _standing_pelvis_height(self):
        m, d = self.m, mujoco.MjData(self.m)
        d.qpos[:] = m.qpos0
        project_joint_couplings(self.couplings, d.qpos, d.qvel)
        mujoco.mj_forward(m, d)
        return float(d.xpos[self.pelvis][2] - lowest_foot_z(m, d, self.foot_geoms))

    def _stance_load(self, z):
        m, d = self.m, self.d
        d.qpos[1] = z
        mujoco.mj_forward(m, d)
        sd = d.sensordata
        return (sd[self.sens['l_foot']] + sd[self.sens['l_toes']]) / self.weight

    def reset(self, params, v0):
        m, d = self.m, self.d
        mujoco.mj_resetData(m, d)
        d.qpos[:] = m.key_qpos[INIT_KEY]
        d.qvel[:] = m.key_qvel[INIT_KEY]
        project_joint_couplings(self.couplings, d.qpos, d.qvel)
        d.qvel[0] = v0
        d.qpos[0] = 0.0
        mujoco.mj_forward(m, d)
        xm = d.xmat[self.root].reshape(3, 3)
        self.forward_dir = xm[:2, 0] / np.linalg.norm(xm[:2, 0])
        left = [g for g in self.foot_geoms if m.body(m.geom_bodyid[g]).name.endswith('_l')]
        self.init_root_z = float(d.qpos[1] - lowest_foot_z(m, d, left))
        self._settle_stance(1)
        self.ctrl.reset()
        self.ctrl.set_control_params(np.asarray(params, float))
