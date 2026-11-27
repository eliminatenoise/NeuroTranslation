"""G4 input extraction (environment T, ezc3d): the published Plug-in Gait outputs of the 54 walks and 18 static trials
of the 18 known training people, for inverse kinematics on a scaled MyoLeg model (PROTOCOL.md 7.5, G4).

Per walk, at the 100 Hz point clock, in laboratory millimetres: hip joint centres (LFEP, RFEP: the femur proximal
points, which lie at the per-frame thigh length from the knee centre and at +-half the inter-hip distance from the
pelvis origin PELO), knee centres (LFEO, RFEO), ankle centres (LTIO, RTIO), heel and toe markers (L/RHEE, L/RTOE),
the sacrum marker, the pelvis segment axes (PELO, PELA, PELL, PELP) and the published pelvis angles. Per static
trial: the published pelvis angles (median over frames), used to put the standing pelvis at the model's neutral tilt.
Every walk file is checked against its PROTOCOL.json sha256 first; static files against BODY-DESCRIPTORS-18.json.

Usage: python -I g4_extract_pig.py <PROTOCOL.json> <BODY-DESCRIPTORS-18.json> <static folder> <out .npz> <out .json>
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vc_read  # noqa: E402

POINTS = ('LFEP', 'RFEP', 'LFEO', 'RFEO', 'LTIO', 'RTIO', 'LHEE', 'RHEE', 'LTOE', 'RTOE', 'SACR', 'PELO', 'PELA', 'PELL',
          'PELP', 'LPelvisAngles')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def points(path):
    import ezc3d
    c = ezc3d.c3d(str(path))
    p = c['parameters']
    assert float(np.asarray(p['POINT']['RATE']['value']).item()) == 100.0
    lab = [str(s).strip().split(':')[-1] for s in p['POINT']['LABELS']['value']]
    pts = c['data']['points'][:3].transpose(2, 1, 0).astype(np.float64)
    out = {}
    for n in POINTS:
        assert lab.count(n) == 1, (path, n)
        a = pts[:, lab.index(n)].copy()
        a[np.all(a == 0, axis=1)] = np.nan
        out[n] = a
    return out


def main(proto_p, body_p, static_dir, out_npz, out_json):
    proto = json.loads(Path(proto_p).read_bytes())
    body = json.loads(Path(body_p).read_text())
    members = proto['data_sources'][0]['local_consumed_walks_verified_2026_11_27']['members']
    arrays, index = {}, {'schema': 'physics-source-s0-g4-pig-extract', 'walks': [], 'statics': []}
    for mm in members:
        p = vc_read.walk_path(mm['archive_member'])
        assert vc_read.sha256(p) == mm['decoded_sha256']
        pts = points(p)
        key = f"{mm['subject_code']}_{mm['author_trial_index']}"
        for n, a in pts.items():
            arrays[f'{key}|{n}'] = a.astype(np.float32)
        nan = {n: int(np.isnan(a).any(axis=1).sum()) for n, a in pts.items()}
        index['walks'].append({'key': key, 'subject_code': mm['subject_code'], 'trial': mm['author_trial_index'],
                               'frames': int(len(pts['PELO'])), 'decoded_sha256': mm['decoded_sha256'], 'nan_frames': nan})
    for r in body['rows']:
        sp = Path(static_dir) / f"{r['subject_code']}-static-0.c3d"
        assert sha(sp) == r['static_sha256'], sp
        pts = points(sp)
        ang = np.nanmedian(pts['LPelvisAngles'], axis=0)
        arrays[f"static_{r['subject_code']}|LPelvisAngles_median"] = ang
        index['statics'].append({'subject_code': r['subject_code'], 'static_sha256': r['static_sha256'],
                                 'pelvis_angles_median_deg': ang.tolist(), 'frames': int(len(pts['PELO']))})
    np.savez_compressed(out_npz, **arrays)
    index['npz_sha256'] = sha(out_npz)
    index['code_sha256'] = sha(__file__)
    Path(out_json).write_text(json.dumps(index, indent=1) + '\n')
    print(json.dumps({'walks': len(index['walks']), 'statics': len(index['statics']),
                      'walks_with_nan': [w['key'] for w in index['walks'] if any(w['nan_frames'].values())],
                      'static_tilt_deg': {s['subject_code']: round(s['pelvis_angles_median_deg'][0], 1) for s in index['statics']}}, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:6])
