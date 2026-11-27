"""Record versions, licence metadata of every installed distribution, and pinned model-file hashes for one environment.
Usage: python -I check_env.py <env letter> <output json>"""
import hashlib, json, sys, platform
from importlib import metadata
from pathlib import Path

env, out = sys.argv[1], Path(sys.argv[2])

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def licence_of(dist):
    md = dist.metadata
    expr = md.get('License-Expression')
    lic = md.get('License')
    if lic and len(lic) > 200:
        lic = lic.splitlines()[0][:200] + ' ...'
    classifiers = [c for c in (md.get_all('Classifier') or []) if c.startswith('License')]
    files = [str(f) for f in (dist.files or []) if any(k in str(f).upper() for k in ('LICENSE', 'LICENCE', 'COPYING', 'NOTICE')) and '.dist-info' in str(f)]
    return {'license_expression': expr, 'license_field': lic, 'classifiers': classifiers, 'licence_files': files}

dists = sorted(metadata.distributions(), key=lambda d: d.metadata['Name'].lower())
record = {'env': env, 'python': platform.python_version(), 'executable_prefix': Path(sys.prefix).name,
          'distributions': {d.metadata['Name']: {'version': d.version, **licence_of(d)} for d in dists}}
files = {}
try:
    import mujoco
    record['mujoco_runtime'] = mujoco.mj_versionString()
except Exception as e:
    record['mujoco_runtime'] = None
if env in ('A', 'B'):
    import myo_sim  # noqa
    base = Path(myo_sim.__file__).resolve().parent
    for rel in ('leg/assets/myolegs_muscle.xml', 'leg/assets/myolegs_chain.xml'):
        p = base / 'models' / rel
        files['models/' + rel] = sha(p) if p.exists() else None
    lic = [p for p in base.rglob('*') if p.is_file() and p.name.upper().startswith(('LICENSE', 'LICENCE', 'NOTICE', 'COPYING'))]
    record['myo_sim_licence_files'] = {str(p.relative_to(base)): sha(p) for p in sorted(lic)}
if env == 'C':
    import musclemimic_models
    base = Path(musclemimic_models.__file__).resolve().parent
    hits = sorted(base.rglob('myofullbody.xml'))
    files.update({str(p.relative_to(base)): sha(p) for p in hits})
    lic = [p for p in base.rglob('*') if p.is_file() and p.name.upper().startswith(('LICENSE', 'LICENCE', 'NOTICE', 'COPYING'))]
    record['musclemimic_licence_files'] = {str(p.relative_to(base)): sha(p) for p in sorted(lic)}
if env == 'D':
    import myogen, neuron  # noqa
    record['myogen_import'] = True
if env == 'T':
    import torch, sklearn, ezc3d  # noqa
    record['torch'] = torch.__version__
    record['torch_threads_default'] = torch.get_num_threads()
record['pinned_files_sha256'] = files
out.write_text(json.dumps(record, indent=1, sort_keys=False) + '\n')
print(env, record['python'], record.get('mujoco_runtime'), json.dumps(files))
