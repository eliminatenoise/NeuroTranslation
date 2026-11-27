"""Compares two folders of G4 references (REF-*.npz of g4_reference.py) array by array and writes a record: which
arrays differ, and the reference stature of every walk in both. Used for the rebuild under lead decision 7
(LEAD-DECISIONS.json), where only the stature of SUBJ047 may change. Derived kinematics of training people only; no
test-group file is read.

Usage: python -I g4_refs_compare.py <old refs dir> <new refs dir> <g4_reference.py> <BODY-DESCRIPTORS-18.json> <out json>
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(old_dir, new_dir, code_p, desc_p, out_p):
    old_dir, new_dir = Path(old_dir), Path(new_dir)
    names_old = sorted(p.name for p in old_dir.glob('REF-*.npz'))
    names_new = sorted(p.name for p in new_dir.glob('REF-*.npz'))
    walks, changed = {}, []
    for nm in names_new:
        b = np.load(new_dir / nm, allow_pickle=False)
        row = {'stature_m_new': float(b['stature_m'])}
        if nm in names_old:
            a = np.load(old_dir / nm, allow_pickle=False)
            diff = sorted(k for k in set(a.files) | set(b.files)
                          if k not in a.files or k not in b.files or a[k].shape != b[k].shape or not np.array_equal(a[k], b[k], equal_nan=True))
            row.update({'stature_m_old': float(a['stature_m']), 'arrays': len(b.files), 'arrays_differing': diff})
            if diff:
                changed.append(nm)
        walks[nm[4:-4]] = row
    desc = json.loads(Path(desc_p).read_text())
    rows = desc['rows'] if isinstance(desc, dict) and 'rows' in desc else desc
    people = {}
    for r in rows:
        sid = r['subject_code']
        keys = [k for k in walks if k.startswith(str(sid) + '_')]
        people[str(sid)] = {'recorded_height': r.get('height_mm'), 'marker_estimate_mm': r.get('descriptive_marker_height_mm'),
                            'stature_mm_used': sorted({round(1000 * walks[k]['stature_m_new'], 1) for k in keys}), 'walks': len(keys)}
    out = {'schema': 'physics-source-s0-g4-references-decision7', 'created_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           'what': 'G4 references rebuilt with the reference stature of lead decision 7; compared array by array with the earlier references',
           'code_sha256': {'g4_reference.py': sha(code_p)}, 'body_descriptors_sha256': sha(desc_p),
           'walks_old': len(names_old), 'walks_new': len(names_new), 'same_walk_names': names_old == names_new,
           'walks_with_any_array_differing': [n[4:-4] for n in changed],
           'only_stature_differs': all(walks[n[4:-4]]['arrays_differing'] == ['stature_m'] for n in changed),
           'people': people, 'walks': walks}
    Path(out_p).write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: out[k] for k in ('walks_old', 'walks_new', 'same_walk_names', 'walks_with_any_array_differing', 'only_stature_differs')}))


if __name__ == '__main__':
    main(*sys.argv[1:6])
