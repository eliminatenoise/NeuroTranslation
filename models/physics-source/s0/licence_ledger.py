"""Licence ledger of the physics-source track environments and model/data sources (PROTOCOL.md sections 7.1, 7.8, 14).

Reads the per-environment records written by env/check_env.py and the saved licence evidence, classifies every
installed distribution by its declared licence metadata, and lists the licence class of each simulation and data
component. Standard library only. Usage: python -I licence_ledger.py <env dir> <evidence dir> <out json>"""
import hashlib, json, re, sys
from pathlib import Path

env_dir, ev_dir, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
PERMISSIVE = re.compile(r'(apache|mit|bsd|isc|psf|python software|mpl|mozilla|zlib|0bsd|cc0|unlicense|bsl-1\.0|hpnd|mit-cmu|matplotlib|enthought|kiwi|nucleic)', re.I)
COPYLEFT = re.compile(r'(agpl|gpl|lgpl|affero)', re.I)
# distributions whose metadata carries no licence string; licence read from the shipped licence file
MANUAL = {'ezc3d': 'MIT (dist-info LICENSE)', 'quantities': 'BSD-3-Clause (dist-info license.rst)',
          'NEURON': 'BSD-3-Clause (NEURON project; metadata states "BSD compatible")',
          'scikit-fmm': 'BSD-3-Clause (dist-info LICENSE.txt)', 'kiwisolver': 'BSD-3-Clause (licence text in metadata)'}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def declared(v):
    return v['license_expression'] or (v['license_field'] or '') or '; '.join(c.split('::')[-1].strip() for c in v['classifiers'])


envs = {}
for e in 'ABCDT':
    rec = json.loads((env_dir / f'ENV-{e}.json').read_text())
    rows, flagged = {}, []
    for name, v in rec['distributions'].items():
        text = MANUAL.get(name) or declared(v)
        cls = 'copyleft' if COPYLEFT.search(text) else ('permissive' if PERMISSIVE.search(text) else 'unclassified')
        rows[name] = {'version': v['version'], 'declared': text[:160], 'class': cls}
        if cls != 'permissive':
            flagged.append(name)
    envs[e] = {'python': rec['python'], 'mujoco_runtime': rec.get('mujoco_runtime'), 'distributions': len(rows),
               'requirements_sha256': sha(env_dir / f'requirements-{e}.txt'), 'freeze_sha256': sha(env_dir / f'freeze-{e}.txt'),
               'non_permissive_or_unclassified': {n: rows[n] for n in flagged}, 'pinned_files_sha256': rec.get('pinned_files_sha256', {}),
               'all': rows}

evidence = {p.name: sha(p) for p in sorted(ev_dir.iterdir()) if p.is_file()}
hf = json.loads((ev_dir / 'hf-api-model.json').read_text())
tree = json.loads((ev_dir / 'hf-tree-myoLegWalk-d6ed512.json').read_text())
fig = json.loads((ev_dir / 'figshare-article-24192480-v1.json').read_text())
ckpt = [t for t in tree if t['path'].endswith('model_3000.pt')][0]
readme = (ev_dir / 'hf-README-d6ed512.md').read_text()
components = [
    {'component': 'MuJoCo 3.17.0 / 4.0.1', 'licence': 'Apache-2.0', 'class': 'clean', 'evidence': 'package metadata (environments A-C)'},
    {'component': 'MyoSuite 3.0.0 / 3.1.0', 'licence': 'Apache-2.0', 'class': 'clean', 'evidence': 'package metadata and dist-info LICENSE'},
    {'component': 'myo_sim 0.2.3 / 0.2.5, MyoLeg 80-muscle legs (myolegs_with_torso.xml)', 'licence': 'Apache-2.0; upstream Rajagopal et al. 2016 full-body model, MIT',
     'class': 'clean', 'evidence': 'file headers of myolegs_muscle.xml, myolegs_chain.xml, myolegs_assets.xml; leg README "Reference model"',
     'note': 'The CC BY 3.0 credit in the leg README belongs to the separate MyoLeg26 (26-muscle) variant, which this track does not use.'},
    {'component': 'musclemimic-models 1.0.6, legs and torso (G3c)', 'licence': 'Apache-2.0 with NOTICE; Rajagopal legs MIT; Bruno et al. lumbar spine MIT',
     'class': 'clean', 'evidence': 'dist-info LICENSE and NOTICE'},
    {'component': 'musclemimic-models 1.0.6, MoBL-ARMS arm and hand (G3f)', 'licence': 'BSD-3-Clause with a non-commercial restriction; OpenSim bone meshes CC BY 3.0',
     'class': 'non-commercial', 'evidence': 'dist-info NOTICE'},
    {'component': 'MyoGen 0.11.0', 'licence': 'AGPL-3.0-or-later', 'class': 'agpl', 'evidence': 'package metadata and dist-info LICENSE.md'},
    {'component': 'NEURON 8.2.7', 'licence': 'BSD-3-Clause', 'class': 'clean (used only inside environment D, whose outputs are AGPL-bound through MyoGen)'},
    {'component': 'published MyoLeg walking policy, myoLegWalk-v0 baseline model_3000.pt',
     'licence': hf.get('cardData', {}).get('license'), 'class': 'clean',
     'repository': 'huggingface.co/myohub/myosuite-3-baselines', 'revision': hf.get('sha'),
     'checkpoint_sha256_from_repository': (ckpt.get('lfs') or {}).get('oid'), 'checkpoint_bytes': ckpt.get('size'),
     'readme_declares': 'license: apache-2.0' if 'license: apache-2.0' in readme else None,
     'readme_licence_section': 'Apache 2.0, matching MyoHub/myosuite' if 'Apache 2.0, matching' in readme else None,
     'note': 'Corrects PROTOCOL.md v1 (sections 7.5 G2, 14 and owner decision 2 say "no stated licence"). The policy was trained by '
             'reinforcement learning in MyoSuite with no motion data; only the repository\'s MuscleMimic policies use AMASS-derived '
             '(non-commercial) clips, and this track uses none of them.'},
    {'component': 'Van Criekinge healthy cohort, figshare 10.6084/m9.figshare.24192480.v1', 'licence': (fig.get('license') or {}).get('name'),
     'class': 'clean', 'evidence': 'figshare API article record', 'article_licence': 'CC BY 4.0 (Scientific Data 10, 852)'},
    {'component': 'PyTorch 2.14.1 CPU, NumPy, SciPy, scikit-learn, ezc3d (environment T)', 'licence': 'BSD-style / MIT', 'class': 'clean'},
    {'component': 'project code (this folder)', 'licence': 'CC0-1.0 (repository licence)', 'class': 'clean'},
]
ledger = {'schema': 'physics-source-s0-licence-ledger', 'environments': {e: {k: v for k, v in envs[e].items() if k != 'all'} for e in envs},
          'components': components, 'evidence_files_sha256': evidence,
          'distributions_by_environment': {e: envs[e]['all'] for e in envs}}
out.write_text(json.dumps(ledger, indent=1) + '\n')
for e in envs:
    print(e, envs[e]['distributions'], 'non-permissive/unclassified:', {n: v['declared'][:50] for n, v in envs[e]['non_permissive_or_unclassified'].items()})
print('policy licence', components[7]['licence'], components[7]['checkpoint_sha256_from_repository'])
