"""Body-scaling engine (PROTOCOL.md section 7.3), environment B (MuJoCo 3.17.0, MyoSuite 3.1.0, myo_sim 0.2.5).

Builds one simulated body of the ALLOCATION.json body table from the MyoLeg-with-rigid-torso model that
myoLegWalk-v0 compiles, by editing the model description (MjSpec) before it is compiled. Simulated bodies only;
no measured data are read here.

What a body row changes (OpenSim body frames of the MyoLeg chain: x anterior, y superior, z to the body's right):
- Segment lengths. Every body gets a scale vector S_b in its own frame: segment_scale s on all three axes, times
  the pelvis-width factor on the pelvis z axis, the thigh factor a on the femur y axis, the shank factor b on the
  tibia y axis and the foot-length factor on the x axis of talus, calcaneus and toes. a and b keep the thigh/shank
  length ratio change exactly equal to the table factor f and the hip-to-ankle length exactly equal to s times
  the nominal one: a = (Lt + Ls) / (Lt + Ls / f), b = a / f, with Lt and Ls the nominal femur-to-tibia and
  tibia-to-talus offsets along the segment axis (PROTOCOL.md 7.4 "at constant leg length").
  S_b scales, in that body's frame: child body positions (by the parent's S), joint positions, geometry positions
  and sizes (fromto end points; radii by the mean scale across the geometry's own radial axes; half-lengths and box
  or ellipsoid half-sizes by the scale along the geometry's own axes), mesh scales, muscle attachment, via and
  wrapping side sites, touch-sensor sites, foot contact geometry, and inertial frame positions. Hinge axes and all
  orientations are kept (as in OpenSim scaling). Slide joints (knee and patella translations, which live in the
  parent frame) get axis S u, and their ranges, reference values, coupling polynomials and keyframe values are
  multiplied by |S u| / |u|.
- Masses and inertias. Every body mass is multiplied by k_m = table mass / nominal model mass. Explicit inertias are
  transformed as a scaled mass distribution: second-moment matrix M2 = tr(I)/2 - I, M2' = k_m S M2 S,
  I' = tr(M2') - M2' (re-diagonalised when S is not isotropic). Bodies whose inertia comes from their meshes get
  density x k_m / det(S_b), so their mass is k_m times the nominal one and their inertia follows the scaled mesh.
- Muscle force and speed. Every muscle peak isometric force (gain and bias parameter 2) is multiplied by
  strength_factor; maximum shortening velocity (parameter 6, in MuJoCo L0 per second, nominal 10) is set to vmax.
- Muscle length ranges are recomputed from the scaled geometry: every muscle-tendon length is computed on a fixed
  full-factorial joint grid (4 levels per independent joint of each leg, 16,384 configurations, coupled joints from
  their equality polynomials) in the scaled and in the nominal body; both ends of the shipped length range, and the
  tendon spring length, are multiplied by the median over the grid of the scaled-to-nominal length ratio. This is the
  OpenSim scaling convention (one length factor per muscle for optimal fibre and tendon slack length), with the median
  over the joint range in place of the single default pose. Two simpler routes fail on this model (part 0b record):
  MuJoCo's simulated length-range computation does not converge with its default options, and the grid extremes are
  set by wrapping artefacts at joint-range corners for some muscles (gluteus maximus 3 and lateral gastrocnemius).
- Contact. Foot-floor contacts get the table's contact time constant (solref[0]) and sliding friction: both the floor
  geometry and every foot contact geometry carry the same values, so MuJoCo's mixing rules (friction maximum, solref
  solmix-weighted mean) give exactly those values.
- Keyframes: slide-joint values as above; the root height of each keyframe is shifted so that the lowest foot contact
  point keeps its nominal clearance.

With every factor at its unit value (segment scale, mass ratio, f, foot and pelvis factors and strength 1; vmax,
contact time constant and friction at the model's own values) every operation is an exact identity in floating point,
so the build reproduces the unmodified compiled model byte for byte (part0b_check.py checks the MJB sha256 and the
install-path-independent fingerprint).
"""
import math
import time

import mujoco
import numpy as np

HOST_XML = 'myolegs_with_torso.xml'          # myoLegWalk-v0 model, resolved exactly as MyoSuite 3.1.0 registers it
NOMINAL_STATURE_M = 1.70
SIDES = ('r', 'l')
PELVIS = 'pelvis'
THIGHS = ('femur_r', 'femur_l')
SHANKS = ('tibia_r', 'tibia_l')
FOOT_BODIES = ('talus_r', 'calcn_r', 'toes_r', 'talus_l', 'calcn_l', 'toes_l')
FLOOR = 'floor'
SEGMENT_AXIS = {'pelvis_width': 2, 'thigh': 1, 'shank': 1, 'foot_length': 0}    # axis index in the body frame
INDEPENDENT_LEG_JOINTS = ('hip_flexion', 'hip_adduction', 'hip_rotation', 'knee_angle', 'ankle_angle',
                          'subtalar_angle', 'mtp_angle')
SCAN_LEVELS = 4
ROW_FIELDS = ('segment_scale', 'mass_kg', 'thigh_shank_ratio_factor', 'foot_length_factor', 'pelvis_width_factor',
              'strength_factor', 'vmax_l0_per_s', 'contact_time_constant_s', 'friction')
GEOM = mujoco.mjtGeom


def quat2mat(q):
    r = np.empty(9)
    mujoco.mju_quat2Mat(r, np.asarray(q, float))
    return r.reshape(3, 3)


def mat2quat(R):
    q = np.empty(4)
    mujoco.mju_mat2Quat(q, np.ascontiguousarray(R, float).reshape(9))
    return q


def axis_ratios(S, R):
    """Length ratio of each local axis (columns of R, in the body frame) under the body-frame scale S.
    Computed as a ratio so that it is exactly 1.0 when S is all ones."""
    out = np.empty(3)
    for i in range(3):
        c = R[:, i]
        out[i] = np.linalg.norm(S * c) / np.linalg.norm(c)
    return out


def base_spec():
    """The uncompiled MjSpec of myoLegWalk-v0 (MyoSuite 3.1.0 resolution chain, before the env's post-compile edits)."""
    from myosuite.envs.myo.assets._resolve import resolve_leg_xml
    from myosuite.core.model_builder import ModelBuilder
    return ModelBuilder.from_xml_file(resolve_leg_xml(HOST_XML)).build_spec()


def apply_walking_env_edits(model):
    """The edits LegWalkEnvV0.__init__ makes to the compiled model (hide the unused terrain height field)."""
    tid = model.geom('terrain').id
    model.geom_rgba[tid, 3] = 0.0
    model.geom_pos[tid] = np.array([0.0, 0.0, -10.0])
    return model


class Nominal:
    """Everything about the unmodified model that a build needs; computed once per process."""

    def __init__(self, spec=None):
        self.spec = base_spec() if spec is None else spec
        self.model = self.spec.compile()
        m, sp = self.model, self.spec
        self.mass_kg = float(m.body_mass.sum())
        self.body_mass = m.body_mass.copy()
        self.body_names = [m.body(i).name for i in range(m.nbody)]
        # segment offsets along the segment axis (femur -> tibia, tibia -> talus), identical on both sides
        lt = [-float(sp.body(f'tibia_{s}').pos[1]) for s in SIDES]
        ls = [-float(sp.body(f'talus_{s}').pos[1]) for s in SIDES]
        assert lt[0] == lt[1] and ls[0] == ls[1] and min(lt + ls) > 0
        self.Lt, self.Ls = lt[0], ls[0]
        # foot-floor contact parameters must be identical on the floor and every foot contact geometry
        floor = sp.geom(FLOOR)
        self.foot_geoms = [g.name for g in sp.geoms if g.parent.name in FOOT_BODIES and (g.contype or g.conaffinity)]
        assert self.foot_geoms
        for gname in self.foot_geoms:
            g = sp.geom(gname)
            assert np.array_equal(g.solref, floor.solref) and np.array_equal(g.friction, floor.friction)
            assert np.array_equal(g.solimp, floor.solimp) and g.solmix == floor.solmix and g.priority == floor.priority
        self.contact_time_constant_s = float(floor.solref[0])
        self.friction = float(floor.friction[0])
        muscles = [a for a in sp.actuators if a.gaintype == mujoco.mjtGain.mjGAIN_MUSCLE]
        assert len(muscles) == m.nu == 80
        vmax = {float(a.gainprm[6]) for a in muscles} | {float(a.biasprm[6]) for a in muscles}
        assert len(vmax) == 1 and all(a.gainprm[2] > 0 and a.gainprm[2] == a.biasprm[2] for a in muscles)
        self.vmax = vmax.pop()
        self.geom_quat = m.geom_quat.copy()
        self.site_quat = m.site_quat.copy()
        self.scan_grid = joint_grid(m)
        self.scan_L = muscle_length_scan(m, self.scan_grid)
        assert self.scan_L.min() > 0
        self.foot_geom_ids = [m.geom(g).id for g in self.foot_geoms]
        self.key_clearance = [lowest_foot_point(m, k, self.foot_geom_ids) for k in range(m.nkey)]

    def unit_row(self):
        return {'body_id': 'NOMINAL', 'segment_scale': 1.0, 'mass_kg': self.mass_kg, 'thigh_shank_ratio_factor': 1.0,
                'foot_length_factor': 1.0, 'pelvis_width_factor': 1.0, 'strength_factor': 1.0,
                'vmax_l0_per_s': self.vmax, 'contact_time_constant_s': self.contact_time_constant_s,
                'friction': self.friction}


def segment_factors(row, nom):
    f = float(row['thigh_shank_ratio_factor'])
    a = (nom.Lt + nom.Ls) / (nom.Lt + nom.Ls / f)
    return a, a / f


def body_scale_vectors(row, nom):
    s = float(row['segment_scale'])
    a, b = segment_factors(row, nom)
    S = {}
    for name in nom.body_names:
        v = np.array([s, s, s])
        if name == PELVIS:
            v[SEGMENT_AXIS['pelvis_width']] *= float(row['pelvis_width_factor'])
        elif name in THIGHS:
            v[SEGMENT_AXIS['thigh']] *= a
        elif name in SHANKS:
            v[SEGMENT_AXIS['shank']] *= b
        elif name in FOOT_BODIES:
            v[SEGMENT_AXIS['foot_length']] *= float(row['foot_length_factor'])
        S[name] = v
    S['world'] = np.ones(3)
    return S


def scaled_inertia(iquat, diag, S, km):
    """Inertia of a mass distribution scaled by S (body frame) and by km in mass. Returns (iquat, diag)."""
    if S[0] == S[1] == S[2]:
        return np.array(iquat, float), np.asarray(diag, float) * (km * S[0] * S[0])
    R = quat2mat(iquat)
    I = R @ np.diag(diag) @ R.T
    M2 = 0.5 * np.trace(I) * np.eye(3) - I
    M2s = km * (S[:, None] * M2 * S[None, :])
    Is = np.trace(M2s) * np.eye(3) - M2s
    w, V = np.linalg.eigh(0.5 * (Is + Is.T))
    if np.linalg.det(V) < 0:
        V[:, 0] = -V[:, 0]
    assert w.min() > 0 and w[0] + w[1] >= w[2] * (1 - 1e-12)
    return mat2quat(V), w


def joint_grid(model):
    """Full-factorial grid over the independent leg joints (same unit values on both legs)."""
    n = len(INDEPENDENT_LEG_JOINTS)
    levels = np.linspace(0.0, 1.0, SCAN_LEVELS)
    grid = np.stack(np.meshgrid(*([levels] * n), indexing='ij'), axis=-1).reshape(-1, n)
    return grid


def set_leg_configuration(model, qpos, unit_values):
    for side in SIDES:
        for u, base in zip(unit_values, INDEPENDENT_LEG_JOINTS):
            j = model.joint(f'{base}_{side}')
            lo, hi = model.jnt_range[j.id]
            qpos[model.jnt_qposadr[j.id]] = lo + u * (hi - lo)
    for e in range(model.neq):          # coupled joints: y - y0 = sum_k c_k (x - x0)^k
        if model.eq_type[e] != mujoco.mjtEq.mjEQ_JOINT:
            continue
        j1, j2 = int(model.eq_obj1id[e]), int(model.eq_obj2id[e])
        c = model.eq_data[e, :5]
        a1 = model.jnt_qposadr[j1]
        y0 = model.qpos0[a1]
        if j2 >= 0:
            a2 = model.jnt_qposadr[j2]
            x = qpos[a2] - model.qpos0[a2]
            qpos[a1] = y0 + c[0] + c[1] * x + c[2] * x ** 2 + c[3] * x ** 3 + c[4] * x ** 4
        else:
            qpos[a1] = y0 + c[0]


def muscle_length_scan(model, grid):
    """Actuator (muscle-tendon) lengths at every grid configuration, shape (len(grid), nu)."""
    d = mujoco.MjData(model)
    tend = model.actuator_trnid[:, 0]
    assert np.all(model.actuator_trntype == mujoco.mjtTrn.mjTRN_TENDON)
    gear = model.actuator_gear[:, 0]
    out = np.empty((len(grid), model.nu))
    qpos = model.qpos0.copy()
    for n, u in enumerate(grid):
        set_leg_configuration(model, qpos, u)
        d.qpos[:] = qpos
        mujoco.mj_kinematics(model, d)
        mujoco.mj_comPos(model, d)
        mujoco.mj_tendon(model, d)
        out[n] = d.ten_length[tend] * gear
    return out


def lowest_foot_point(model, key, geom_ids):
    """Height of the lowest point of the foot contact geometries in keyframe `key` (support function along -z)."""
    d = mujoco.MjData(model)
    mujoco.mj_resetDataKeyframe(model, d, key)
    mujoco.mj_kinematics(model, d)
    low = np.inf
    for g in geom_ids:
        z = d.geom_xpos[g, 2]
        R = d.geom_xmat[g].reshape(3, 3)
        sz = model.geom_size[g]
        t = model.geom_type[g]
        if t == GEOM.mjGEOM_SPHERE:
            z -= sz[0]
        elif t == GEOM.mjGEOM_CAPSULE:
            z -= abs(R[2, 2]) * sz[1] + sz[0]
        elif t == GEOM.mjGEOM_CYLINDER:
            z -= abs(R[2, 2]) * sz[1] + sz[0] * math.sqrt(max(0.0, 1 - R[2, 2] ** 2))
        elif t == GEOM.mjGEOM_BOX:
            z -= np.abs(R[2, :]) @ sz
        elif t == GEOM.mjGEOM_ELLIPSOID:
            z -= math.sqrt(float(((R[2, :] * sz) ** 2).sum()))
        else:
            raise ValueError(f'foot contact geometry type {t} not handled')
        low = min(low, z)
    return float(low)


def check_row(row):
    missing = [k for k in ROW_FIELDS if k not in row]
    assert not missing, missing
    for k in ROW_FIELDS:
        assert math.isfinite(float(row[k])) and float(row[k]) > 0, (k, row[k])


def build(row, nom, walking_env=True):
    """Build one body. Returns (model, spec, info). `row` holds the ROW_FIELDS of an ALLOCATION.json body."""
    check_row(row)
    t0 = time.perf_counter()
    spec = nom.spec.copy()
    S = body_scale_vectors(row, nom)
    km = float(row['mass_kg']) / nom.mass_kg
    strength = float(row['strength_factor'])

    # bodies: positions (parent frame), explicit inertials
    for b in spec.bodies:
        if b.name == 'world':
            continue
        Sp = S[b.parent.name]
        if b.frame is not None:
            assert Sp[0] == Sp[1] == Sp[2], 'frames under non-isotropic parents are not handled'
            b.frame.pos = np.asarray(b.frame.pos) * Sp
        b.pos = np.asarray(b.pos) * Sp
        Sb = S[b.name]
        if b.explicitinertial:
            b.ipos = np.asarray(b.ipos) * Sb
            b.mass = b.mass * km
            q, w = scaled_inertia(b.iquat, b.inertia, Sb, km)
            b.iquat, b.inertia = q, w
    explicit = {b.name for b in spec.bodies if b.explicitinertial}

    # meshes: one geometry per mesh, scaled in the owning body's frame
    mesh_owner = {}
    for g in spec.geoms:
        if g.type == GEOM.mjGEOM_MESH:
            assert g.meshname not in mesh_owner, f'mesh {g.meshname} used twice'
            mesh_owner[g.meshname] = g

    for g, gid in zip(spec.geoms, range(len(spec.geoms))):
        body = g.parent.name
        Sb = S[body]
        if body == 'world':
            continue
        assert g.frame is None
        iso = Sb[0] == Sb[1] == Sb[2]
        if g.type == GEOM.mjGEOM_MESH:
            mesh = spec.mesh(g.meshname)
            if not iso:
                assert np.all(np.asarray(g.pos) == 0) and np.array_equal(g.quat, [1, 0, 0, 0]) \
                    and g.alt.type == mujoco.mjtOrientation.mjORIENTATION_QUAT, g.name
                assert np.all(np.asarray(mesh.refpos) == 0) and np.array_equal(mesh.refquat, [1, 0, 0, 0])
            mesh.scale = np.asarray(mesh.scale) * Sb
            g.pos = np.asarray(g.pos) * Sb
        else:
            r = axis_ratios(Sb, quat2mat(nom.geom_quat[gid]))
            size = np.array(g.size, float)
            if not math.isnan(g.fromto[0]):
                ft = np.asarray(g.fromto, float).copy()
                ft[:3] *= Sb
                ft[3:] *= Sb
                g.fromto = ft
                size[0] *= 0.5 * (r[0] + r[1])
            else:
                g.pos = np.asarray(g.pos) * Sb
                if g.type == GEOM.mjGEOM_SPHERE:
                    size[0] *= (r[0] + r[1] + r[2]) / 3.0
                elif g.type in (GEOM.mjGEOM_CAPSULE, GEOM.mjGEOM_CYLINDER):
                    size[0] *= 0.5 * (r[0] + r[1])
                    size[1] *= r[2]
                elif g.type in (GEOM.mjGEOM_BOX, GEOM.mjGEOM_ELLIPSOID):
                    size *= r
                else:
                    raise ValueError(f'geometry type {g.type} of {g.name} not handled')
            g.size = size
        if body not in explicit:          # this geometry sets the body's mass and inertia
            if math.isnan(g.mass):
                assert iso or g.type == GEOM.mjGEOM_MESH, f'{g.name}: density geometry would not scale exactly'
                g.density = g.density * (km / (Sb[0] * Sb[1] * Sb[2]))
            else:
                g.mass = g.mass * km

    for s_, sid in zip(spec.sites, range(len(spec.sites))):
        body = s_.parent.name
        if body == 'world':
            continue
        assert s_.frame is None and math.isnan(s_.fromto[0])
        Sb = S[body]
        r = axis_ratios(Sb, quat2mat(nom.site_quat[sid]))
        s_.pos = np.asarray(s_.pos) * Sb
        size = np.array(s_.size, float)
        if s_.type == GEOM.mjGEOM_SPHERE:
            size[0] *= (r[0] + r[1] + r[2]) / 3.0
        elif s_.type in (GEOM.mjGEOM_CAPSULE, GEOM.mjGEOM_CYLINDER):
            size[0] *= 0.5 * (r[0] + r[1])
            size[1] *= r[2]
        else:
            size *= r
        s_.size = size

    # joints: positions in the body frame; slide joints live in the parent frame
    alpha = {}
    for j in spec.joints:
        body = j.parent
        Sb = S[body.name]
        j.pos = np.asarray(j.pos) * Sb
        if j.type == mujoco.mjtJoint.mjJNT_SLIDE:
            assert np.array_equal(body.quat, [1, 0, 0, 0]) and body.alt.type == mujoco.mjtOrientation.mjORIENTATION_QUAT
            u = np.asarray(j.axis, float)
            Sp = S[body.parent.name]
            k = np.linalg.norm(Sp * u) / np.linalg.norm(u)
            j.axis = Sp * u
            j.range = np.asarray(j.range) * k
            j.ref = j.ref * k
            j.springref = j.springref * k
            alpha[j.name] = k
        elif j.type in (mujoco.mjtJoint.mjJNT_HINGE, mujoco.mjtJoint.mjJNT_BALL):
            alpha[j.name] = 1.0
    for e in spec.equalities:
        if e.type != mujoco.mjtEq.mjEQ_JOINT:
            raise ValueError(f'equality {e.name} of type {e.type} not handled')
        a1 = alpha[e.name1]
        a2 = alpha[e.name2] if e.name2 else 1.0
        data = np.array(e.data, float)
        for k in range(5):
            data[k] = data[k] * a1 / (a2 ** k)
        e.data = data

    # keyframe slide-joint values (root height is set after compiling)
    jnames = [j.name for j in spec.joints]
    qadr, adr = {}, 0
    for j in spec.joints:
        qadr[j.name] = adr
        adr += {mujoco.mjtJoint.mjJNT_FREE: 7, mujoco.mjtJoint.mjJNT_BALL: 4}.get(j.type, 1)
    for key in spec.keys:
        q = np.array(key.qpos, float)
        for name in jnames:
            if name in alpha and alpha[name] != 1.0:
                q[qadr[name]] *= alpha[name]
        key.qpos = q

    # muscles
    for a in spec.actuators:
        assert a.gaintype == mujoco.mjtGain.mjGAIN_MUSCLE and a.biastype == mujoco.mjtBias.mjBIAS_MUSCLE
        gp, bp = np.array(a.gainprm, float), np.array(a.biasprm, float)
        gp[2] *= strength
        bp[2] *= strength
        gp[6] = bp[6] = float(row['vmax_l0_per_s'])
        a.gainprm, a.biasprm = gp, bp

    # foot-floor contact
    tc, mu = float(row['contact_time_constant_s']), float(row['friction'])
    for gname in [FLOOR] + nom.foot_geoms:
        g = spec.geom(gname)
        sr, fr = np.array(g.solref, float), np.array(g.friction, float)
        sr[0], fr[0] = tc, mu
        g.solref, g.friction = sr, fr

    # pass 1: geometry; then muscle length ranges from the scan, and the exact mass of mesh-inertia bodies
    m1 = spec.compile()
    ratio_grid = muscle_length_scan(m1, nom.scan_grid) / nom.scan_L
    ratio = np.median(ratio_grid, axis=0)
    for i, a in enumerate(spec.actuators):
        a.lengthrange = np.asarray(a.lengthrange, float) * ratio[i]
        t = spec.tendon(a.target)
        t.springlength = np.asarray(t.springlength) * ratio[i]
    # mesh volumes are computed from float32 vertices, so det(S) is exact only to about 1e-7; correct the density
    for b in spec.bodies:
        if b.name == 'world' or b.name in explicit:
            continue
        bid = m1.body(b.name).id
        if m1.body_mass[bid] == 0:
            continue
        corr = (nom.body_mass[bid] * km) / m1.body_mass[bid]
        for g in spec.geoms:
            if g.parent.name == b.name and math.isnan(g.mass):
                g.density = g.density * corr
            elif g.parent.name == b.name:
                assert g.mass == 0, f'{g.name}: fixed-mass geometry in a mesh-inertia body'
    model = spec.compile()

    # keyframe root heights: keep each keyframe's nominal foot clearance
    root_z = qadr['root'] + 2
    for k, key in enumerate(spec.keys):
        dz = nom.key_clearance[k] - lowest_foot_point(model, k, nom.foot_geom_ids)
        q = np.array(key.qpos, float)
        q[root_z] = q[root_z] + dz
        key.qpos = q
        model.key_qpos[k, root_z] = q[root_z]
    if walking_env:
        apply_walking_env_edits(model)
    a_, b_ = segment_factors(row, nom)
    info = {'body_id': row.get('body_id'), 'k_mass': km, 'thigh_factor': a_, 'shank_factor': b_,
            'slide_joint_factors': {k: v for k, v in alpha.items() if k in {j.name for j in spec.joints
                                                                          if j.type == mujoco.mjtJoint.mjJNT_SLIDE}},
            'lengthrange_ratio': ratio.tolist(),
            'lengthrange_ratio_grid_p05': np.percentile(ratio_grid, 5, axis=0).tolist(),
            'lengthrange_ratio_grid_p95': np.percentile(ratio_grid, 95, axis=0).tolist(),
            'walking_env_edits': walking_env, 'build_s': time.perf_counter() - t0}
    return model, spec, info
