"""Diagnostic (S0 part 0b): try MuJoCo compile-time muscle length-range computation on the unmodified myoLegWalk-v0 spec
with the option overrides given as a JSON argument, and compare with the shipped length ranges. Environment B.
Usage: python -I probe_lengthrange_options.py '{"inttotal": 20, "interval": 4}'"""
import sys, time, json, numpy as np, mujoco
from myosuite.envs.myo.assets._resolve import resolve_leg_xml
from myosuite.core.model_builder import ModelBuilder
spec = ModelBuilder.from_xml_file(resolve_leg_xml('myolegs_with_torso.xml')).build_spec()
m = spec.compile()
cfg = json.loads(sys.argv[1])
s2 = spec.copy(); o = s2.compiler.LRopt; o.useexisting = False
for k,v in cfg.items(): setattr(o, k, v)
t=time.perf_counter()
try:
    m2 = s2.compile(); ok=True
except Exception as e:
    print(cfg, 'FAIL', str(e).replace('\n',' ')[:200], round(time.perf_counter()-t,1)); sys.exit()
dt=time.perf_counter()-t
lr0=m.actuator_lengthrange; lr1=m2.actuator_lengthrange
rel=(lr1-lr0)/lr0
print(cfg, 'OK s', round(dt,1), 'rel min', np.round(rel.min(0),4), 'max', np.round(rel.max(0),4), 'med|.|', np.round(np.median(np.abs(rel),0),4), 'n>2%', int((np.abs(rel)>0.02).any(1).sum()))
