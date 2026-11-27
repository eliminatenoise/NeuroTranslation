"""Body descriptors (PROTOCOL.md section 5.4) of the 18 training people from their static trials (archive trial code 0).
Order: PROCESSING Bodymass, Height, L/RLegLength; else markers (leg length ASIS-knee-ankle, both sides averaged;
height = highest head marker + 50 mm; mass missing); else missing. Body weight for the envelope: Bodymass x 9.81,
else the mean total vertical plate force over >= 2 s of quiet standing. The quiet-standing force is also reported
as a cross-check where available. Usage: python -I body_descriptors.py <static dir> <DOWNLOADS-STATIC.json> <out json>"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import vc_read

G = 9.81
static_dir, dl, out_path = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])


def quiet_standing(f, min_s=2.0):
    """Longest window (>= 2 s) where the total vertical force stays within +-5% of its own median."""
    tot = np.nansum(f, axis=1)
    n = len(tot)
    best = None
    win = int(min_s * 1000)
    for start in range(0, n - win + 1, 100):
        seg = tot[start:start + win]
        med = np.median(seg)
        if med > 200 and np.all(np.abs(seg - med) <= 0.05 * med):
            m = float(seg.mean())
            if best is None or abs(np.std(seg)) < best[1]:
                best = (m, float(np.std(seg)), start)
    return best


rows = []
for rec in dl['records']:
    p = static_dir / rec['local_file']
    assert vc_read.sha256(p) == rec['decoded_sha256']
    w = vc_read.read_static(p)
    pr = w['processing']
    out = {'subject_code': rec['subject_code'], 'static_sha256': rec['decoded_sha256'], 'static_analog_samples': int(len(w['force_up_n'])) if w['force_up_n'] is not None else 0}
    mass = pr.get('Bodymass'); height = pr.get('Height')
    ll, rl = pr.get('LLegLength'), pr.get('RLegLength')
    leg = (ll + rl) / 2 if ll and rl else (ll or rl)
    src = {'mass': 'PROCESSING' if mass else None, 'height': 'PROCESSING' if height else None, 'leg': 'PROCESSING' if leg else None}
    mk = w['markers_mm']
    if not leg:
        sides = []
        for s in 'LR':
            if all(k in mk for k in (s + 'ASI', s + 'KNE', s + 'ANK')):
                a, k, n = (np.nanmedian(mk[s + x], axis=0) for x in ('ASI', 'KNE', 'ANK'))
                sides.append(np.linalg.norm(a - k) + np.linalg.norm(k - n))
        if sides:
            leg, src['leg'] = float(np.mean(sides)), 'markers'
    if not height:
        heads = [np.nanmedian(mk[k][:, 2]) for k in ('LFHD', 'RFHD', 'LBHD', 'RBHD') if k in mk]
        if heads:
            height, src['height'] = float(np.max(heads) + 50.0), 'markers'
    qs = quiet_standing(w['force_up_n']) if w['force_up_n'] is not None else None
    # descriptive cross-check: marker-derived values computed for everyone (not used when PROCESSING is present)
    sides = []
    for sd in 'LR':
        if all(k in mk for k in (sd + 'ASI', sd + 'KNE', sd + 'ANK')):
            a_, k_, n_ = (np.nanmedian(mk[sd + x], axis=0) for x in ('ASI', 'KNE', 'ANK'))
            sides.append(np.linalg.norm(a_ - k_) + np.linalg.norm(k_ - n_))
    heads = [np.nanmedian(mk[k][:, 2]) for k in ('LFHD', 'RFHD', 'LBHD', 'RBHD') if k in mk]
    mk_leg = float(np.mean(sides)) if sides else None
    mk_height = float(np.max(heads) + 50.0) if heads else None
    flags = []
    if height and mk_height and abs(height - mk_height) > 0.10 * mk_height:
        flags.append('PROCESSING Height differs from the marker estimate by more than 10%')
    if leg and mk_leg and abs(leg - mk_leg) > 0.10 * mk_leg:
        flags.append('PROCESSING leg length differs from the marker estimate by more than 10%')
    out.update({'mass_kg': mass, 'height_mm': height, 'leg_length_mm': leg,
                'missing': {'mass': mass is None, 'height': height is None, 'leg': leg is None}, 'source': src,
                'descriptive_marker_height_mm': round(mk_height, 1) if mk_height else None,
                'descriptive_marker_leg_length_mm': round(mk_leg, 1) if mk_leg else None, 'plausibility_flags': flags,
                'static_has_plate_forces': w['force_up_n'] is not None,
                'descriptive_median_total_plate_force_over_g_kg': round(float(np.median(np.nansum(w['force_up_n'], axis=1))) / G, 2) if w['force_up_n'] is not None else None,
                'quiet_standing_total_force_n': round(qs[0], 2) if qs else None,
                'quiet_standing_force_over_g_kg': round(qs[0] / G, 2) if qs else None})
    if mass:
        out['body_weight_n'], out['body_weight_source'] = round(mass * G, 3), 'Bodymass x 9.81'
    elif qs:
        out['body_weight_n'], out['body_weight_source'] = round(qs[0], 3), 'quiet standing plate force'
    else:
        out['body_weight_n'], out['body_weight_source'] = None, 'none (left out of BW-normalised envelope features)'
    rows.append(out)
    print(out['subject_code'], mass, height, leg, src, out['quiet_standing_force_over_g_kg'])
res = {'schema': 'physics-source-s0-body-descriptors', 'scope': '18 training people, static trials only',
       'people': len(rows), 'with_mass': sum(r['mass_kg'] is not None for r in rows),
       'with_height': sum(r['height_mm'] is not None for r in rows), 'with_leg_length': sum(r['leg_length_mm'] is not None for r in rows),
       'with_body_weight': sum(r['body_weight_n'] is not None for r in rows), 'rows': rows}
out_path.write_text(json.dumps(res, indent=1) + '\n')
print({k: v for k, v in res.items() if k != 'rows'})
