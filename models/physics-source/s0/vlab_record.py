"""Virtual Van Criekinge laboratory, recording side (PROTOCOL.md section 7.2).

Records, at every 1 ms physics step of a MuJoCo walking model, the floor contacts that the step integrates with
(contact point, the body touched, upward force on that body), the whole-model vertical momentum, and every source of
external force (applied body/joint forces, contacts with any other world geom, equality constraints to the world).
It runs inside the simulator process and needs only MuJoCo and NumPy, so the same file serves environments A and B
(both MuJoCo 3.17.0).

Two sampling paths are recorded side by side for each step:
  pre:  a copy of the integration state is forwarded before the step (what the step will integrate with);
  post: the step's own contact solution read back after the step.
They must agree; the post path is the cheaper one for corpus generation.

Plates are not modelled as bodies: the floor is uniform and plate membership of each contact point is decided
afterwards from the recorded contact points (vlab_sensors.py), so plates never change the dynamics.
"""
from contextlib import contextmanager

import mujoco
import numpy as np

FOOT_BODIES = (('calcn_l', 'toes_l', 'talus_l'), ('calcn_r', 'toes_r', 'talus_r'))
from vlab_sensors import MARKER_SITES  # noqa: E402  (plain data, shared with the sensor side)


class FloorRecorder:
    def __init__(self, model, data, floor_name='floor'):
        self.m, self.d = model, data
        self.floor = model.geom(floor_name).id
        assert model.geom_bodyid[self.floor] == 0 and model.geom_type[self.floor] == mujoco.mjtGeom.mjGEOM_PLANE
        self.side_of_body = {}
        for side, names in enumerate(FOOT_BODIES):
            for n in names:
                try:
                    self.side_of_body[model.body(n).id] = side
                except KeyError:
                    pass
        self.world_geoms = {g for g in range(model.ngeom) if model.geom_bodyid[g] == 0}
        self.mass = float(model.body_mass.sum())
        self.marker_body = {k: model.body(b).id for k, (b, _) in MARKER_SITES.items()}
        self.marker_off = {k: np.asarray(o, float) for k, (_, o) in MARKER_SITES.items()}
        self.snapshot = mujoco.MjData(model)
        self.spec = mujoco.mjtState.mjSTATE_INTEGRATION
        self.state = np.empty(mujoco.mj_stateSize(model, self.spec))
        self.w6 = np.empty(6)
        self.step = 0
        self.rows = {'pre': [], 'post': []}         # (step, body, side(-1 non-foot), x, y, z, fz_up_on_body)
        self.per_step = {k: [] for k in ('time_s', 'pz_pre', 'pz_post', 'foot_fz_pre', 'nonfoot_fz_pre', 'other_world_contacts',
                                          'xfrc_any', 'qfrc_any', 'pelvis_xyz', 'com_xyz', 'ncon_floor')}
        self.markers = {k: [] for k in MARKER_SITES}
        self.marker_step = []
        # equality constraints that tie the model to the world would be external support
        self.eq_to_world = []
        for i in range(model.neq):
            t = model.eq_type[i]
            if t in (mujoco.mjtEq.mjEQ_CONNECT, mujoco.mjtEq.mjEQ_WELD):
                objs = (int(model.eq_obj1id[i]), int(model.eq_obj2id[i]))
                if 0 in objs:
                    self.eq_to_world.append(i)

    def _contacts(self, d, tag):
        m = self.m
        foot = np.zeros(2)
        nonfoot = 0.0
        other = 0
        nfloor = 0
        for i in range(d.ncon):
            c = d.contact[i]
            if c.efc_address < 0:
                continue
            g1, g2 = int(c.geom[0]), int(c.geom[1])
            if self.floor in (g1, g2):
                other_g, sign = (g2, 1.0) if g1 == self.floor else (g1, -1.0)
                body = int(m.geom_bodyid[other_g])
                mujoco.mj_contactForce(m, d, i, self.w6)
                f = c.frame.reshape(3, 3).T @ self.w6[:3]     # force on geom2 by geom1, world frame
                fz = sign * f[2]                                # upward force on the non-floor body
                side = self.side_of_body.get(body, -1)
                self.rows[tag].append((self.step, body, side, c.pos[0], c.pos[1], c.pos[2], fz))
                nfloor += 1
                if side >= 0:
                    foot[side] += fz
                else:
                    nonfoot += abs(fz)
            elif (g1 in self.world_geoms) or (g2 in self.world_geoms):
                other += 1
        return foot, nonfoot, other, nfloor

    def before_step(self):
        m, d, s = self.m, self.d, self.snapshot
        mujoco.mj_getState(m, d, self.state, self.spec)
        mujoco.mj_setState(m, s, self.state, self.spec)
        mujoco.mj_forward(m, s)
        mujoco.mj_subtreeVel(m, s)
        foot, nonfoot, other, nfloor = self._contacts(s, 'pre')
        ps = self.per_step
        ps['time_s'].append(float(s.time))
        ps['pz_pre'].append(self.mass * float(s.subtree_linvel[0, 2]))
        ps['foot_fz_pre'].append(foot)
        ps['nonfoot_fz_pre'].append(nonfoot)
        ps['other_world_contacts'].append(other)
        ps['xfrc_any'].append(bool(np.any(d.xfrc_applied)))
        ps['qfrc_any'].append(bool(np.any(d.qfrc_applied)))
        ps['pelvis_xyz'].append(s.body('pelvis').xpos.copy())
        ps['com_xyz'].append(s.subtree_com[0].copy())
        ps['ncon_floor'].append(nfloor)
        if self.step % 10 == 0:                         # markers on the 100 Hz point clock
            for k, b in self.marker_body.items():
                self.markers[k].append(s.xpos[b] + s.xmat[b].reshape(3, 3) @ self.marker_off[k])
            self.marker_step.append(self.step)

    def after_step(self):
        d = self.d
        mujoco.mj_subtreeVel(self.m, d)                   # uses the step's forward quantities (time t)
        self.per_step['pz_post'].append(self.mass * float(d.subtree_linvel[0, 2]))
        self._contacts(d, 'post')
        self.step += 1

    def arrays(self):
        out = {}
        for k, v in self.per_step.items():
            out[k] = np.asarray(v)
        for tag in ('pre', 'post'):
            a = np.asarray(self.rows[tag], dtype=np.float64).reshape(-1, 7)
            out[f'contacts_{tag}'] = a
        out['marker_step'] = np.asarray(self.marker_step, dtype=np.int64)
        for k, v in self.markers.items():
            out[f'marker_{k}_world_m'] = np.asarray(v)
        out['mass_kg'] = np.float64(self.mass)
        out['eq_to_world'] = np.asarray(self.eq_to_world, dtype=np.int64)
        out['nmocap'] = np.int64(self.m.nmocap)
        return out


@contextmanager
def recording(model, data, recorder):
    """Route every mj_step on (model, data) through single steps with the recorder around each one."""
    original = mujoco.mj_step

    def stepped(m, d, nstep=1):
        if m is not model or d is not data:
            return original(m, d, nstep)
        for _ in range(nstep):
            recorder.before_step()
            original(m, d)
            recorder.after_step()

    mujoco.mj_step = stepped
    try:
        yield recorder
    finally:
        mujoco.mj_step = original


def checked_force_fixture():
    """Two resting spheres of 2 kg and 3 kg on a plane: the recorder must read 19.62 N and 29.43 N upward."""
    m = mujoco.MjModel.from_xml_string('''
    <mujoco><option timestep=".001"/><worldbody>
    <geom name="floor" type="plane" size="2 2 .1"/>
    <body name="calcn_l" pos="-.5 0 .25"><freejoint/><geom type="sphere" size=".1" mass="2"/></body>
    <body name="calcn_r" pos=".5 0 .25"><freejoint/><geom type="sphere" size=".1" mass="3"/></body>
    </worldbody></mujoco>''')
    d = mujoco.MjData(m)
    mujoco.mj_step(m, d, 1500)
    rec = FloorRecorder.__new__(FloorRecorder)
    rec.m, rec.floor = m, m.geom('floor').id
    rec.side_of_body = {m.body('calcn_l').id: 0, m.body('calcn_r').id: 1}
    rec.world_geoms = {g for g in range(m.ngeom) if m.geom_bodyid[g] == 0}
    rec.w6, rec.step, rec.rows = np.empty(6), 0, {'pre': [], 'post': []}
    mujoco.mj_forward(m, d)
    foot, nonfoot, other, _ = rec._contacts(d, 'pre')
    assert np.allclose(foot, [19.62, 29.43], atol=0.002) and nonfoot == 0 and other == 0, (foot, nonfoot, other)
    return {'measured_upward_n': foot.tolist(), 'reference_n': [19.62, 29.43]}


def model_fingerprint(model):
    """Install-path-independent sha256 of a compiled model: every numeric array of the MjModel except the asset path
    buffer and its address arrays (mesh_pathadr, tex_pathadr, ...), plus the option struct. The MJB file itself embeds absolute asset paths, so its sha256 changes with the
    install location even when the model is identical."""
    import hashlib
    h = hashlib.sha256()
    for name in sorted(dir(model)):
        if name.startswith('_') or name in ('paths', 'npaths') or name.endswith('pathadr'):
            continue
        try:
            v = getattr(model, name)
        except Exception:
            continue
        if isinstance(v, np.ndarray):
            h.update(name.encode() + str(v.dtype).encode() + str(v.shape).encode())
            h.update(np.ascontiguousarray(v).tobytes())
    for name in sorted(n for n in dir(model.opt) if not n.startswith('_')):
        v = getattr(model.opt, name)
        if isinstance(v, (int, float, np.ndarray)):
            h.update(name.encode() + np.asarray(v).tobytes())
    return h.hexdigest()
