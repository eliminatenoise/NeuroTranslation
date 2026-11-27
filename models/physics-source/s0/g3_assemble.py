"""G3c and G3f assembly (PROTOCOL.md section 7.5), environment C (MuJoCo 4.0.1, musclemimic-models 1.0.6).
Simulation only; no measured data are read.

G3f is the MuscleMimic full-body model myofullbody.xml as shipped (416 muscles, its non-commercial MoBL-ARMS arm and
hand part included); licence class non-commercial, private, scores only.

G3c removes the MoBL-ARMS part and keeps the clean legs (Rajagopal, MIT, via MyoSuite/myo_sim, Apache-2.0) and torso
(Bruno lumbar spine, MIT; MyoTorso and the MuscleMimic model files Apache-2.0):
- the whole bimanual arm chain (the subtree of body 'bimanual_attachment': thorax and cervical-spine dummies,
  clavicles, scapulae, humeri, forearms, hands) is deleted, with every tendon that wraps over a deleted site, geometry
  or joint, every actuator on such a tendon, every equality constraint, contact pair, contact exclusion and sensor that
  names a deleted element, and every mesh no remaining geometry uses;
- a rigid arm is welded to the torso at each glenohumeral joint centre (the humerus body origin of the shipped model
  at its reference pose, expressed in the torso frame), hanging straight down, with de Leva (1996, male) segment
  parameters: mass fractions of total body mass 2.71% (upper arm), 1.62% (forearm), 0.61% (hand); segment lengths
  281.7, 268.9 and 86.2 mm per 1,741 mm of stature (hand: wrist to the third metacarpal head); centre of mass at
  57.72%, 45.74% and 79.00% of the segment from its proximal end; radii of gyration (sagittal, transverse,
  longitudinal) 28.5/26.9/15.8%, 27.6/26.5/12.1% and 62.8/51.3/40.1% of segment length. The arm mass fractions are of
  the assembled model's total mass, so after assembly each arm is exactly 4.94% of it. The arm geometry is a
  massless capsule that collides with nothing (shown only).
Stature for the arm lengths is the shipped model's standing height (top of the head geometry to the lowest foot point
at the reference pose).

Usage: python -I g3_assemble.py <out json>
"""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import mujoco
import numpy as np

import musclemimic_models

XML = Path(musclemimic_models.__file__).parent / 'model' / 'body' / 'myofullbody.xml'
XML_SHA256 = '2701f343ff8407b03ada728426f0e4b8135bc63aa8857a31bad97aeebb68b914'
ARM_ROOT = 'bimanual_attachment'
ATTACH_TO = 'torso'
DE_LEVA = {  # segment: (mass fraction, length mm per 1741 mm stature, COM fraction from proximal, rgyr sag, trans, long)
    'upper_arm': (0.0271, 281.7, 0.5772, 0.285, 0.269, 0.158),
    'forearm': (0.0162, 268.9, 0.4574, 0.276, 0.265, 0.121),
    'hand': (0.0061, 86.2, 0.7900, 0.628, 0.513, 0.401)}
DE_LEVA_STATURE_MM = 1741.0
ARM_FRACTION = sum(v[0] for v in DE_LEVA.values())
FOOT_BODIES = ('calcn_r', 'toes_r', 'talus_r', 'calcn_l', 'toes_l', 'talus_l')


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def subtree_ids(m, root):
    out = []
    for b in range(m.nbody):
        x = b
        while x and x != root:
            x = m.body_parentid[x]
        if x == root:
            out.append(b)
    return out


def geom_extreme_z(m, d, geoms, top):
    """Highest (top=True) or lowest point of the given geometries at the current state."""
    zs = []
    for g in geoms:
        t = int(m.geom_type[g])
        pos, R, size = d.geom_xpos[g], d.geom_xmat[g].reshape(3, 3), m.geom_size[g]
        if t == int(mujoco.mjtGeom.mjGEOM_MESH):
            mid = m.geom_dataid[g]
            v = m.mesh_vert[m.mesh_vertadr[mid]:m.mesh_vertadr[mid] + m.mesh_vertnum[mid]]
            z = (pos + v @ R.T)[:, 2]
            zs.append(z.max() if top else z.min())
        elif t == int(mujoco.mjtGeom.mjGEOM_SPHERE):
            zs.append(pos[2] + size[0] if top else pos[2] - size[0])
        elif t in (int(mujoco.mjtGeom.mjGEOM_CAPSULE), int(mujoco.mjtGeom.mjGEOM_CYLINDER)):
            e = abs(R[2, 2] * size[1])
            zs.append(pos[2] + e + size[0] if top else pos[2] - e - size[0])
        elif t in (int(mujoco.mjtGeom.mjGEOM_BOX), int(mujoco.mjtGeom.mjGEOM_ELLIPSOID)):
            e = np.abs(R[2, :] * size[:3]).sum()
            zs.append(pos[2] + e if top else pos[2] - e)
    return max(zs) if top else min(zs)


def rigid_arm(stature_m, total_mass_kg):
    """Mass, COM distance below the shoulder and principal inertia (about the COM: sagittal-plane axis, frontal-plane
    axis, longitudinal axis) of a straight arm made of the three de Leva segments."""
    s = stature_m * 1000.0 / DE_LEVA_STATURE_MM
    top = 0.0
    segs = []
    for name, (mf, L_mm, cf, rs, rt, rl) in DE_LEVA.items():
        L = L_mm * s / 1000.0
        m_ = mf * total_mass_kg
        segs.append((m_, top + cf * L, (m_ * (rs * L) ** 2, m_ * (rt * L) ** 2, m_ * (rl * L) ** 2)))
        top += L
    M = sum(x[0] for x in segs)
    c = sum(x[0] * x[1] for x in segs) / M
    I_sag = sum(x[2][0] + x[0] * (x[1] - c) ** 2 for x in segs)
    I_tr = sum(x[2][1] + x[0] * (x[1] - c) ** 2 for x in segs)
    I_long = sum(x[2][2] for x in segs)
    return {'mass_kg': M, 'com_below_shoulder_m': c, 'length_m': top, 'inertia_sag_tr_long': (I_sag, I_tr, I_long)}


def compiled_info(m):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'm.mjb'
        mujoco.mj_saveModel(m, str(p), None)
        mjb = sha256_bytes(p.read_bytes())
    h = hashlib.sha256()
    for name in sorted(dir(m)):
        if name.startswith('_') or name in ('paths', 'npaths') or name.endswith('pathadr'):
            continue
        try:
            v = getattr(m, name)
        except Exception:
            continue
        if isinstance(v, np.ndarray):
            h.update(name.encode() + str(v.dtype).encode() + str(v.shape).encode())
            h.update(np.ascontiguousarray(v).tobytes())
    return {'mjb_sha256_install_dependent': mjb, 'fingerprint': h.hexdigest()}


def assemble_g3c(total_mass_kg=None):
    """Returns (spec, model, report). total_mass_kg: target total mass (None keeps the shipped model's mass)."""
    assert sha256_bytes(XML.read_bytes()) == XML_SHA256
    m0 = mujoco.MjModel.from_xml_path(str(XML))
    d0 = mujoco.MjData(m0)
    mujoco.mj_forward(m0, d0)
    arm_ids = set(subtree_ids(m0, m0.body(ARM_ROOT).id))
    arm_bodies = {m0.body(b).name for b in arm_ids}
    arm_joints = {m0.joint(j).name for j in range(m0.njnt) if m0.jnt_bodyid[j] in arm_ids}
    arm_geoms = {m0.geom(g).name for g in range(m0.ngeom) if m0.geom_bodyid[g] in arm_ids}
    arm_sites = {m0.site(s).name for s in range(m0.nsite) if m0.site_bodyid[s] in arm_ids}
    tendons = set()
    for t in range(m0.ntendon):
        for w in range(m0.tendon_adr[t], m0.tendon_adr[t] + m0.tendon_num[t]):
            typ, obj = int(m0.wrap_type[w]), m0.wrap_objid[w]
            if typ == int(mujoco.mjtWrap.mjWRAP_SITE) and m0.site_bodyid[obj] in arm_ids:
                tendons.add(m0.tendon(t).name)
            elif typ in (int(mujoco.mjtWrap.mjWRAP_SPHERE), int(mujoco.mjtWrap.mjWRAP_CYLINDER)) and m0.geom_bodyid[obj] in arm_ids:
                tendons.add(m0.tendon(t).name)
            elif typ == int(mujoco.mjtWrap.mjWRAP_JOINT) and m0.jnt_bodyid[obj] in arm_ids:
                tendons.add(m0.tendon(t).name)
    actuators = set()
    for a in range(m0.nu):
        tt, obj = int(m0.actuator_trntype[a]), m0.actuator_trnid[a, 0]
        if (tt == int(mujoco.mjtTrn.mjTRN_TENDON) and m0.tendon(obj).name in tendons) or \
           (tt == int(mujoco.mjtTrn.mjTRN_JOINT) and m0.joint(obj).name in arm_joints):
            actuators.add(m0.actuator(a).name)
    # shoulder centres and stature at the reference pose (qpos0)
    torso = m0.body(ATTACH_TO).id
    Rt = d0.xmat[torso].reshape(3, 3)
    shoulders = {s: Rt.T @ (d0.xpos[m0.body(f'humerus_{s}').id] - d0.xpos[torso]) for s in 'rl'}
    head_geoms = [g for g in range(m0.ngeom) if m0.geom_bodyid[g] == m0.body('head').id]
    foot_geoms = [g for g in range(m0.ngeom) if m0.body(m0.geom_bodyid[g]).name in FOOT_BODIES
                  and (m0.geom_contype[g] or m0.geom_conaffinity[g])]
    stature = geom_extreme_z(m0, d0, head_geoms, True) - geom_extreme_z(m0, d0, foot_geoms, False)

    spec = mujoco.MjSpec.from_file(str(XML))
    removed = {'actuators': sorted(actuators), 'tendons': sorted(tendons), 'equalities': [], 'pairs': [], 'excludes': [],
               'sensors': [], 'meshes': [], 'bodies': sorted(arm_bodies), 'joints': sorted(arm_joints)}
    for a in list(spec.actuators):
        if a.name in actuators:
            spec.delete(a)
    for t in list(spec.tendons):
        if t.name in tendons:
            spec.delete(t)
    for e in list(spec.equalities):
        if e.name1 in arm_joints or e.name2 in arm_joints or e.name1 in arm_bodies or e.name2 in arm_bodies:
            removed['equalities'].append(e.name or f'{e.name1}|{e.name2}')
            spec.delete(e)
    for p in list(spec.pairs):
        if p.geomname1 in arm_geoms or p.geomname2 in arm_geoms:
            removed['pairs'].append(f'{p.geomname1}|{p.geomname2}')
            spec.delete(p)
    for x in list(spec.excludes):
        if x.bodyname1 in arm_bodies or x.bodyname2 in arm_bodies:
            removed['excludes'].append(f'{x.bodyname1}|{x.bodyname2}')
            spec.delete(x)
    for s_ in list(spec.sensors):
        if s_.objname in arm_bodies or s_.objname in arm_sites or s_.objname in arm_joints or s_.objname in arm_geoms:
            removed['sensors'].append(s_.name)
            spec.delete(s_)
    spec.delete(spec.body(ARM_ROOT))
    used = {g.meshname for g in spec.geoms if g.type == mujoco.mjtGeom.mjGEOM_MESH}
    for me in list(spec.meshes):
        if me.name not in used:
            removed['meshes'].append(me.name)
            spec.delete(me)
    m_rest = spec.compile()
    rest_mass = float(m_rest.body_mass.sum())
    total = rest_mass / (1 - 2 * ARM_FRACTION) if total_mass_kg is None else float(total_mass_kg)
    arm = rigid_arm(stature, total)
    tb = spec.body(ATTACH_TO)
    q_world_in_torso = np.empty(4)
    mujoco.mju_mat2Quat(q_world_in_torso, np.ascontiguousarray(Rt.T).reshape(9))
    I = arm['inertia_sag_tr_long']
    for s in 'rl':
        b = tb.add_body(name=f'rigid_arm_{s}', pos=shoulders[s], quat=q_world_in_torso)
        b.explicitinertial = True
        b.mass = arm['mass_kg']
        b.ipos = [0.0, 0.0, -arm['com_below_shoulder_m']]
        # the walker faces -y: rotation in the sagittal plane is about the world x axis
        b.inertia = [I[0], I[1], I[2]]
        b.add_geom(name=f'rigid_arm_{s}_geom', type=mujoco.mjtGeom.mjGEOM_CAPSULE, size=[0.035, 0, 0],
                   fromto=[0, 0, 0, 0, 0, -arm['length_m']], contype=0, conaffinity=0, density=0, group=1,
                   rgba=[0.7, 0.7, 0.7, 0.4])
    model = spec.compile()
    report = {'shipped_model_sha256': XML_SHA256, 'shipped': {'nu': m0.nu, 'nbody': m0.nbody, 'nq': m0.nq,
                                                              'mass_kg': float(m0.body_mass.sum()), 'stature_m': stature,
                                                              'arm_chain_mass_kg': float(m0.body_mass[list(arm_ids)].sum())},
              'removed_counts': {k: len(v) for k, v in removed.items()}, 'removed': removed,
              'shoulder_centres_in_torso_frame_m': {s: v.tolist() for s, v in shoulders.items()},
              'rigid_arm': arm, 'rest_mass_kg': rest_mass,
              'assembled': {'nu': model.nu, 'nbody': model.nbody, 'nq': model.nq, 'ntendon': model.ntendon,
                            'neq': model.neq, 'npair': model.npair, 'nsensor': model.nsensor, 'nmesh': model.nmesh,
                            'mass_kg': float(model.body_mass.sum())}}
    return spec, model, report


def passive_drop(m, seconds=0.5):
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    mujoco.mj_step(m, d, int(round(seconds / m.opt.timestep)))
    return {'finite': bool(np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all()),
            'warnings': {str(i): int(d.warning[i].number) for i in range(len(d.warning)) if d.warning[i].number},
            'pelvis_z_end_m': float(d.body('pelvis').xpos[2])}


def main(out):
    import vlab_record
    rep = {'schema': 'physics-source-s0-g3-assembly', 'mujoco': mujoco.__version__}
    m_f = mujoco.MjModel.from_xml_path(str(XML))
    rep['G3f'] = {'licence_class': 'non-commercial (MoBL-ARMS arm and hand, BSD-3 with a non-commercial restriction; '
                                   'CC BY 3.0 meshes)', 'private': True, 'nu': m_f.nu, 'nq': m_f.nq,
                  'mass_kg': float(m_f.body_mass.sum()), 'compiled': compiled_info(m_f), 'passive_drop_0_5s': passive_drop(m_f)}
    spec, m_c, r = assemble_g3c()
    r['licence_class'] = 'clean (Apache-2.0 model files and MyoSuite/myo_sim assets with their NOTICE; Rajagopal legs MIT; Bruno lumbar spine MIT)'
    r['compiled'] = compiled_info(m_c)
    r['passive_drop_0_5s'] = passive_drop(m_c)
    names = {mujoco.mj_id2name(m_c, mujoco.mjtObj.mjOBJ_BODY, i) for i in range(m_c.nbody)}
    r['no_removed_body_left'] = not (names & set(r['removed']['bodies']))
    r['arm_mass_fraction_each'] = r['rigid_arm']['mass_kg'] / r['assembled']['mass_kg']
    # recorder check in MuJoCo 4.0.1: force fixture and a 1.5 s passive drop on the floor
    fx = vlab_record.checked_force_fixture()
    d = mujoco.MjData(m_c)
    rec = vlab_record.FloorRecorder(m_c, d)
    with vlab_record.recording(m_c, d, rec):
        mujoco.mj_step(m_c, d, 1500)
    a = rec.arrays()
    r['recorder_check'] = {'force_fixture': fx, 'steps': int(rec.step),
                           'pre_post_contacts_bit_equal': bool(np.array_equal(a['contacts_pre'], a['contacts_post'])),
                           'non_foot_contact_rows': int((a['contacts_pre'][:, 2] < 0).sum()) if len(a['contacts_pre']) else 0,
                           'first_non_foot_contact_s': (float(a['contacts_pre'][a['contacts_pre'][:, 2] < 0][0, 0] / 1000)
                                                        if len(a['contacts_pre']) and (a['contacts_pre'][:, 2] < 0).any() else None)}
    rep['G3c'] = r
    rep['code_sha256'] = {'g3_assemble.py': sha256_bytes(Path(__file__).read_bytes()),
                          'vlab_record.py': sha256_bytes(Path(vlab_record.__file__).read_bytes())}
    Path(out).write_text(json.dumps(rep, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else o.tolist()) + '\n')
    print(json.dumps({k: (v if k != 'G3c' else {kk: vv for kk, vv in v.items() if kk != 'removed'}) for k, v in rep.items()},
                     indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else o.tolist()))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main(sys.argv[1])
