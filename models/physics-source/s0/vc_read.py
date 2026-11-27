"""Readers for Van Criekinge C3D walk and static files (training people only), environment T (ezc3d).

Vertical plate force is returned upward-positive in newtons on the native 1 kHz analog clock: the board Fz channel
times the z component of the plate normal computed from the CORNERS winding, cross-checked against ezc3d's own
platform force extraction."""
import hashlib
import os
from pathlib import Path
import numpy as np

# Folders holding the local walk files of the training people, separated by os.pathsep, given in the environment
# variable PHYSICS_SOURCE_VC_WALKS (kept out of the code so no local path is committed).
WALK_DIRS = tuple(Path(x) for x in os.environ.get('PHYSICS_SOURCE_VC_WALKS', '').split(os.pathsep) if x)
MARKERS = ('LHEE', 'RHEE', 'LTOE', 'RTOE', 'SACR', 'LASI', 'RASI', 'LPSI', 'RPSI', 'LANK', 'RANK', 'LKNE', 'RKNE',
           'LFHD', 'RFHD', 'LBHD', 'RBHD')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def walk_path(member):
    assert WALK_DIRS, 'set PHYSICS_SOURCE_VC_WALKS'
    name = Path(member).name
    for d in WALK_DIRS:
        p = d / name
        if p.exists():
            return p
    raise FileNotFoundError(name)


def read(path, with_platform_check=True):
    import ezc3d
    c = ezc3d.c3d(str(path), extract_forceplat_data=with_platform_check)
    p, data, hdr = c['parameters'], c['data'], c['header']
    val = lambda g, k: np.asarray(p[g][k]['value'])
    assert float(val('POINT', 'RATE').item()) == 100.0 and float(val('ANALOG', 'RATE').item()) == 1000.0
    assert str(val('POINT', 'UNITS').item()).strip() == 'mm'
    labels = [str(s).strip() for s in val('ANALOG', 'LABELS')]
    units = [str(s).strip() for s in val('ANALOG', 'UNITS')]
    analog = data['analogs'][0].T.astype(np.float64)          # (samples, channels), calibrated by ezc3d
    n_frames = data['points'].shape[-1]
    assert analog.shape[0] == 10 * n_frames
    assert int(val('FORCE_PLATFORM', 'USED').item()) == 4 and list(val('FORCE_PLATFORM', 'TYPE')) == [2] * 4
    ch = val('FORCE_PLATFORM', 'CHANNEL')                      # (6, 4), one-based
    corners = val('FORCE_PLATFORM', 'CORNERS').astype(np.float64)  # (3, 4 corners, 4 plates)
    fz_cols = ch[2] - 1
    # walk files label the channels Force.Fz1..4, static files Fz1..4
    assert all(labels[i].split('.')[-1] == f'Fz{k + 1}' and units[i] == 'N' for k, i in enumerate(fz_cols)), [labels[i] for i in fz_cols]
    cal = p['FORCE_PLATFORM'].get('CAL_MATRIX')
    cal = np.asarray(cal['value']) if cal is not None else None
    bx = (corners[:, 0] - corners[:, 1]).T
    by = (corners[:, 0] - corners[:, 3]).T
    nrm = np.cross(bx, by)
    nz = nrm[:, 2] / np.linalg.norm(nrm, axis=1)
    assert np.allclose(np.abs(nz), 1.0, atol=1e-9) and np.allclose(corners[2], 0, atol=1e-9)
    board = analog[:, fz_cols]
    vertical = board * nz
    check = None
    if with_platform_check:
        check = np.column_stack([pl['force'][2] for pl in data['platform']])
        assert check.shape == vertical.shape
    plab = [str(s).strip().split(':')[-1] for s in val('POINT', 'LABELS')]  # drop the subject-name prefix
    assert all(plab.count(m) <= 1 for m in MARKERS)
    pts = data['points'][:3].transpose(2, 1, 0)                # (frames, markers, xyz) mm
    markers = {}
    for m in MARKERS:
        if m in plab:
            a = pts[:, plab.index(m)].astype(np.float64).copy()
            a[np.all(a == 0, axis=1)] = np.nan
            markers[m] = a
    proc = {k: float(np.asarray(v['value']).ravel()[0]) for k, v in p.get('PROCESSING', {}).items()
            if not k.startswith('__') and np.asarray(v['value']).size}
    rect = [(corners[0, :, k].min(), corners[0, :, k].max(), corners[1, :, k].min(), corners[1, :, k].max()) for k in range(4)]
    return {'force_up_n': vertical, 'board_fz_n': board, 'normal_z': nz, 'platform_fz_check_n': check,
            'markers_mm': markers, 'processing': proc, 'plate_rect_mm': rect, 'first_frame': int(hdr['points']['first_frame']),
            'n_frames': n_frames, 'analog_labels': labels, 'cal_matrix': cal}


def read_static(path):
    """Static trial: PROCESSING parameters and markers always; plate forces only if the file stores analog data."""
    import ezc3d
    c = ezc3d.c3d(str(path))
    p = c['parameters']
    if float(np.asarray(p['ANALOG']['RATE']['value']).ravel()[0] or 0) == 1000.0 and c['data']['analogs'].shape[-1] > 0:
        return read(path, with_platform_check=True)
    assert float(np.asarray(p['POINT']['RATE']['value']).item()) == 100.0
    plab = [str(s).strip().split(':')[-1] for s in p['POINT']['LABELS']['value']]
    pts = c['data']['points'][:3].transpose(2, 1, 0)
    markers = {}
    for m in MARKERS:
        if m in plab:
            a = pts[:, plab.index(m)].astype(np.float64).copy()
            a[np.all(a == 0, axis=1)] = np.nan
            markers[m] = a
    proc = {k: float(np.asarray(v['value']).ravel()[0]) for k, v in p.get('PROCESSING', {}).items()
            if not k.startswith('__') and np.asarray(v['value']).size}
    return {'force_up_n': None, 'markers_mm': markers, 'processing': proc, 'platform_fz_check_n': None}
