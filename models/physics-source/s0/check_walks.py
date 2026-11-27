"""Verify the 54 local walk files of the 18 training people against PROTOCOL.json and record their plate geometry,
force sign and marker coverage. Usage: python -I check_walks.py <PROTOCOL.json> <out json>"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import vc_read

proto = json.loads(Path(sys.argv[1]).read_bytes())
members = proto['data_sources'][0]['local_consumed_walks_verified_2026_11_27']['members']
assert len(members) == 54
rows = []
for m in members:
    p = vc_read.walk_path(m['archive_member'])
    ok = vc_read.sha256(p) == m['decoded_sha256']
    w = vc_read.read(p)
    f, chk = w['force_up_n'], w['platform_fz_check_n']
    fin = np.isfinite(f) & np.isfinite(chk)
    rows.append({'subject_code': m['subject_code'], 'trial': m['author_trial_index'], 'sha256_matched': ok,
                 'samples': int(len(f)), 'normal_z': w['normal_z'].tolist(),
                 'max_abs_diff_vs_ezc3d_platform_n': float(np.max(np.abs(f[fin] - chk[fin]))),
                 'plate_rect_mm': [[round(v, 1) for v in r] for r in w['plate_rect_mm']],
                 'max_up_force_n': np.nanmax(f, axis=0).round(1).tolist(), 'min_up_force_n': np.nanmin(f, axis=0).round(1).tolist(),
                 'markers_present': sorted(w['markers_mm']), 'has_bodymass': 'Bodymass' in w['processing']})
out = {'walks': len(rows), 'all_sha256_matched': all(r['sha256_matched'] for r in rows),
       'distinct_plate_layouts': sorted({json.dumps(r['plate_rect_mm']) for r in rows}),
       'normal_z_patterns': sorted({json.dumps(r['normal_z']) for r in rows}),
       'max_abs_diff_vs_ezc3d_platform_n': max(r['max_abs_diff_vs_ezc3d_platform_n'] for r in rows), 'rows': rows}
Path(sys.argv[2]).write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))
