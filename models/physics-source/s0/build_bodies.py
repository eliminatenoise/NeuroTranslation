"""S0 part 0b: build simulated bodies of the ALLOCATION.json body table with the body-scaling engine and check each one.
Environment B, single thread per lane. Simulated bodies only; no measured data are read.

Per body it records the install-path-independent fingerprint and the MJB sha256 of the compiled walking model, and
checks: total and per-body mass against the table; hip-to-ankle leg length against segment_scale x nominal; thigh and
shank lengths and their ratio against the factor f; hip-centre separation against segment_scale x pelvis factor;
calcaneus-to-toes offset against segment_scale x foot factor; every muscle peak force against strength_factor; vmax;
the friction and solref MuJoCo actually uses in live foot-floor contacts; muscle length-range ratios; keyframe foot
clearance; positive inertias; and a 0.5 s passive drop from keyframe 0 with zero excitation (finite state, no MuJoCo
warning). The foot footprint, a stature proxy and normalised muscle lengths at keyframe 0 are recorded as diagnostics.

Usage: python -I build_bodies.py <ALLOCATION.json> <lane> <n lanes> <first index> <last index> <out jsonl>
       (lane -1: the unit-factor nominal row only)"""
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import body_scaling as bs
import vlab_record

ALLOCATION_SHA256 = '295b01b51bf3dcad7eafe0dbf52dc11814e5bcc90499597994aa14d2c7594d21'
DROP_STEPS = 500


def mjb_sha256(m):
    with tempfile.TemporaryDirectory(prefix='mjb-') as t:
        p = os.path.join(t, 'm.mjb')
        mujoco.mj_saveModel(m, p, None)
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def qpos0_points(m):
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    return d


def rel(a, b):
    return float(abs(a / b - 1.0))


def foot_footprint_x(m, d, side):
    """Extent of the foot contact geometries along the calcaneus x axis at qpos0 (support functions)."""
    cb = m.body(f'calcn_{side}').id
    ax = d.xmat[cb].reshape(3, 3)[:, 0]
    lo, hi = np.inf, -np.inf
    for g in range(m.ngeom):
        if m.geom_bodyid[g] not in (m.body(f'calcn_{side}').id, m.body(f'toes_{side}').id) or not m.geom_contype[g]:
            continue
        R = d.geom_xmat[g].reshape(3, 3)
        c = float(d.geom_xpos[g] @ ax)
        sz = m.geom_size[g]
        loc = R.T @ ax                              # the axis in the geometry frame
        t = m.geom_type[g]
        if t == mujoco.mjtGeom.mjGEOM_CAPSULE:
            h = abs(loc[2]) * sz[1] + sz[0]
        elif t == mujoco.mjtGeom.mjGEOM_BOX:
            h = float(np.abs(loc) @ sz)
        elif t == mujoco.mjtGeom.mjGEOM_ELLIPSOID:
            h = float(np.sqrt(((loc * sz) ** 2).sum()))
        else:
            raise ValueError(t)
        lo, hi = min(lo, c - h), max(hi, c + h)
    return hi - lo


def normalised_lengths_out_of_range(m, key):
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, key)
    mujoco.mj_forward(m, d)
    lr = m.actuator_lengthrange
    g = m.actuator_gainprm
    L0 = (lr[:, 1] - lr[:, 0]) / (g[:, 1] - g[:, 0])
    norm = g[:, 0] + (d.actuator_length - lr[:, 0]) / L0
    return int(((norm < g[:, 4]) | (norm > g[:, 5])).sum()), norm


def live_contacts(m, foot_ids, floor_id):
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, 0)
    low = bs.lowest_foot_point(m, 0, foot_ids)
    d.qpos[2] -= low + 0.001                         # feet 1 mm into the floor
    mujoco.mj_forward(m, d)
    fr, sr, n = set(), set(), 0
    for i in range(d.ncon):
        c = d.contact[i]
        g = {int(c.geom[0]), int(c.geom[1])}
        if floor_id in g and g & set(foot_ids):
            fr.add(float(c.friction[0]))
            sr.add((float(c.solref[0]), float(c.solref[1])))
            n += 1
    return n, sorted(fr), sorted(sr)


def passive_drop(m):
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, 0)
    d.ctrl[:] = 0.0
    mujoco.mj_step(m, d, DROP_STEPS)
    warnings = {mujoco.mjtWarning(i).name: int(d.warning[i].number) for i in range(len(d.warning)) if d.warning[i].number}
    return bool(np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all()), warnings, float(d.qpos[2])


class Reference:
    def __init__(self, nom):
        self.nom = nom
        m = nom.model
        d = qpos0_points(m)
        self.leg = {s: float(np.linalg.norm(d.xpos[m.body(f'talus_{s}').id] - d.xpos[m.body(f'femur_{s}').id])) for s in bs.SIDES}
        self.hip_sep = float(np.linalg.norm(d.xpos[m.body('femur_r').id] - d.xpos[m.body('femur_l').id]))
        self.foot_off = float(nom.spec.body('toes_r').pos[0])
        self.footprint = {s: foot_footprint_x(m, d, s) for s in bs.SIDES}
        self.head = self.head_height(m)
        self.force = m.actuator_gainprm[:, 2].copy()
        self.nout, _ = normalised_lengths_out_of_range(m, 0)

    @staticmethod
    def head_height(m):
        """Height of the 'head' site of the root body in keyframe 0 (world z)."""
        d = mujoco.MjData(m)
        mujoco.mj_resetDataKeyframe(m, d, 0)
        mujoco.mj_kinematics(m, d)
        return float(d.site_xpos[m.site('head').id, 2])


def check_body(row, nom, ref):
    m, spec, info = bs.build(row, nom, walking_env=True)
    t0 = time.perf_counter()
    s = float(row['segment_scale'])
    kpw, kf, f = float(row['pelvis_width_factor']), float(row['foot_length_factor']), float(row['thigh_shank_ratio_factor'])
    a, b = info['thigh_factor'], info['shank_factor']
    d = qpos0_points(m)
    leg = {x: float(np.linalg.norm(d.xpos[m.body(f'talus_{x}').id] - d.xpos[m.body(f'femur_{x}').id])) for x in bs.SIDES}
    thigh = -float(spec.body('tibia_r').pos[1])
    shank = -float(spec.body('talus_r').pos[1])
    hip_sep = float(np.linalg.norm(d.xpos[m.body('femur_r').id] - d.xpos[m.body('femur_l').id]))
    foot_off = float(spec.body('toes_r').pos[0])
    footprint = {x: foot_footprint_x(m, d, x) for x in bs.SIDES}
    masses_ok = float(np.max(np.abs(m.body_mass[1:] - nom.body_mass[1:] * info['k_mass']) / np.maximum(nom.body_mass[1:], 1e-300)
                             * (nom.body_mass[1:] > 0)))
    floor_id = m.geom(bs.FLOOR).id
    ncon, fr, sr = live_contacts(m, nom.foot_geom_ids, floor_id)
    clearance = [bs.lowest_foot_point(m, k, nom.foot_geom_ids) for k in range(m.nkey)]
    nout, _ = normalised_lengths_out_of_range(m, 0)
    finite, warnings, z_end = passive_drop(m)
    head = Reference.head_height(m) - clearance[0]
    ratio = np.array(info['lengthrange_ratio'])
    p05, p95 = np.array(info['lengthrange_ratio_grid_p05']), np.array(info['lengthrange_ratio_grid_p95'])
    wide = int(np.argmax(p95 / p05))
    rec = {
        'body_id': row['body_id'], 'fingerprint': vlab_record.model_fingerprint(m), 'mjb_sha256_this_install': mjb_sha256(m),
        'factors': {k: row[k] for k in bs.ROW_FIELDS},
        'k_mass': info['k_mass'], 'thigh_factor': a, 'shank_factor': b,
        'mass_total_kg': float(m.body_mass.sum()), 'mass_rel_err': rel(float(m.body_mass.sum()), float(row['mass_kg'])),
        'per_body_mass_max_rel_err': masses_ok,
        'leg_length_m': leg, 'leg_length_rel_err': max(rel(leg[x], s * ref.leg[x]) for x in bs.SIDES),
        'thigh_rel_err': rel(thigh, s * a * nom.Lt), 'shank_rel_err': rel(shank, s * b * nom.Ls),
        'thigh_shank_ratio_rel_err': rel((thigh / shank) / (nom.Lt / nom.Ls), f),
        'segment_sum_rel_err': rel(thigh + shank, s * (nom.Lt + nom.Ls)),
        'hip_separation_rel_err': rel(hip_sep, s * kpw * ref.hip_sep),
        'calcaneus_toes_offset_rel_err': rel(foot_off, s * kf * ref.foot_off),
        'footprint_ratio_over_s_kf': [footprint[x] / ref.footprint[x] / (s * kf) for x in bs.SIDES],
        'head_height_ratio_over_s': head / (ref.head - nom.key_clearance[0]) / s,
        'strength_max_rel_err': float(np.max(np.abs(m.actuator_gainprm[:, 2] / ref.force / float(row['strength_factor']) - 1))),
        'bias_equals_gain_force': bool(np.array_equal(m.actuator_gainprm[:, 2], m.actuator_biasprm[:, 2])),
        'vmax_all_equal_table': bool(np.all(m.actuator_gainprm[:, 6] == float(row['vmax_l0_per_s']))
                                     and np.all(m.actuator_biasprm[:, 6] == float(row['vmax_l0_per_s']))),
        'contacts': {'n_floor_foot': ncon, 'friction_used': fr, 'solref_used': sr},
        'contact_ok': bool(ncon > 0 and fr == [float(row['friction'])]
                           and sr == [(float(row['contact_time_constant_s']), float(nom.spec.geom(bs.FLOOR).solref[1]))]),
        'lengthrange_ratio': {'min': float(ratio.min()), 'median': float(np.median(ratio)), 'max': float(ratio.max()),
                              'min_over_s': float(ratio.min() / s), 'max_over_s': float(ratio.max() / s),
                              'widest_grid_spread_muscle': m.actuator(wide).name,
                              'widest_grid_p05_p95': [float(p05[wide]), float(p95[wide])]},
        'key_clearance_max_abs_err_m': float(np.max(np.abs(np.array(clearance) - np.array(nom.key_clearance)))),
        'inertia_positive': bool(np.all(m.body_inertia[1:][m.body_mass[1:] > 0] > 0)),
        'normalised_length_out_of_range_key0': nout, 'normalised_length_out_of_range_key0_nominal': ref.nout,
        'passive_drop': {'finite': finite, 'warnings': warnings, 'root_z_end_m': z_end},
        'slide_joint_factors': info['slide_joint_factors'],
        'build_s': round(info['build_s'], 3), 'check_s': round(time.perf_counter() - t0, 3),
    }
    tol = 1e-12
    rec['checks_pass'] = bool(
        rec['mass_rel_err'] < 1e-12 and rec['per_body_mass_max_rel_err'] < 1e-12 and rec['leg_length_rel_err'] < tol
        and rec['thigh_rel_err'] < tol and rec['shank_rel_err'] < tol and rec['thigh_shank_ratio_rel_err'] < tol
        and rec['segment_sum_rel_err'] < tol and rec['hip_separation_rel_err'] < tol
        and rec['calcaneus_toes_offset_rel_err'] < tol and rec['strength_max_rel_err'] < tol
        and rec['bias_equals_gain_force'] and rec['vmax_all_equal_table'] and rec['contact_ok']
        and rec['key_clearance_max_abs_err_m'] < 1e-12 and rec['inertia_positive'] and finite and not warnings)
    return rec


def main():
    alloc_path, lane, nlanes, first, last, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), Path(sys.argv[6])
    assert os.environ.get('OMP_NUM_THREADS') == '1' and os.environ.get('MUJOCO_GL') == 'disable'
    assert len(os.sched_getaffinity(0)) == 1 and min(os.sched_getaffinity(0)) >= 16
    raw = Path(alloc_path).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == ALLOCATION_SHA256
    rows = json.loads(raw)['bodies']['table']
    nom = bs.Nominal()
    ref = Reference(nom)
    with out.open('w') as fh:
        if lane < 0:
            todo = [nom.unit_row()]
        else:
            todo = [r for r in rows if first <= r['sobol_index'] <= last and r['sobol_index'] % nlanes == lane]
        for r in todo:
            try:
                rec = check_body(r, nom, ref)
            except Exception as e:                    # recorded, never hidden
                rec = {'body_id': r['body_id'], 'error': f'{type(e).__name__}: {e}', 'checks_pass': False}
            fh.write(json.dumps(rec) + '\n')
            fh.flush()
    print('LANE-DONE', lane, len(todo))


if __name__ == '__main__':
    main()
