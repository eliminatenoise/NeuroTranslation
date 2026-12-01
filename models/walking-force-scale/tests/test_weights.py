"""Published N = 47 weights (weights/): the manifest against the sealed fit records, the check program on
the stored example rows, and the check program's input code against compact.py, linear.py and trees.py.
Only published files are read: no recording and no private file.

  python -B tests/test_weights.py --config CFG     (runtime B)
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'weights'))
import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression, Ridge  # noqa: E402

import compact  # noqa: E402
import linear  # noqa: E402
import trees  # noqa: E402
import weights_check  # noqa: E402
from common import HERE, load_config, read_json, sha_file, write_json  # noqa: E402

FOLDER = HERE / 'weights'
FIT_IDS = {'M1': 'M1|N047|dx|r00', 'M2': 'M2|N047|dx', 'M3': 'M3|N047|dx'}
SEALED = ('PROTOCOL.json', 'ALLOCATION.json', 'FIT-COMPLETE.json', 'FORECASTS-SEAL.json')


def extractor_layout(emg, own, other, other_ok):
    """The example rows in the layout of the extractor's input arrays (extract.py)."""
    rows = len(emg)
    return {'emg_rms_v': emg, 'past_force_n': own, 'other_force_n': np.where(other_ok[:, None], other, np.nan),
            'emg_ok': np.ones(rows, dtype=bool), 'past_force_ok': np.ones(rows, dtype=bool), 'other_force_ok': other_ok}


def rebuilt_m2(arrays):
    """Two scikit-learn models that carry the published coefficients and intercepts."""
    load, reg = LogisticRegression(C=1.0, max_iter=1000), Ridge(alpha=1.0)
    load.coef_ = arrays['load_coefficients'].reshape(1, -1)
    load.intercept_ = arrays['load_intercept'].reshape(1)
    load.classes_ = np.array([0., 1.])
    load.n_features_in_ = 61
    reg.coef_ = arrays['impulse_residual_coefficients']
    reg.intercept_ = float(arrays['impulse_residual_intercept'])
    reg.n_features_in_ = 61
    return {'kind': 'M2', 'models': {'event': load, 'impulse': reg}, 'penalty': {'event': 1.0, 'impulse': 1.0}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', required=True)
    cfg = load_config(ap.parse_args().config)
    r = {}
    manifest, example = read_json(FOLDER / 'WEIGHTS.json'), read_json(FOLDER / 'EXAMPLE.json')
    sidecar = {m: read_json(FOLDER / manifest['models'][m]['sidecar']) for m in FIT_IDS}
    records = {c['id']: c for c in read_json(HERE / 'FIT-COMPLETE.json')['checkpoints']}

    # The manifest, the sidecars and the sealed records name the same fits and the same files.
    r['sealed_records_same'] = all(manifest['sealed_records_sha256'][n] == sha_file(HERE / n) for n in SEALED)
    r['fit_ids'] = all(manifest['models'][m]['fit_id'] == FIT_IDS[m] == sidecar[m]['fit']['id'] for m in FIT_IDS)
    r['fits_done_in_fit_complete'] = all(records[i]['status'] == 'done' for i in FIT_IDS.values())
    r['sealed_sha256_from_fit_complete'] = all(
        manifest['models'][m]['sealed_file_sha256'] == records[FIT_IDS[m]]['file_sha256'] == sidecar[m]['fit']['sealed_file_sha256']
        for m in FIT_IDS)
    listed = {e['file']: e for e in manifest['files']}
    on_disk = {p.name for p in FOLDER.iterdir() if p.is_file()}
    r['every_file_listed'] = set(listed) == on_disk - {'WEIGHTS.json', 'weights_check.py'}
    r['model_files_point_to_their_fit'] = all(
        e['sealed_sha256_checked_against'] == records[e['fit_id']]['file_sha256'] for e in manifest['files'] if e['checks'])
    m1_file = FOLDER / sidecar['M1']['file']
    tensors, has_metadata = weights_check.read_safetensors(m1_file)
    r['m1_file_is_the_sealed_file'] = sha_file(m1_file) == records[FIT_IDS['M1']]['file_sha256'] == sidecar['M1']['sha256']
    r['m1_tensor_sha256'] = weights_check.tensor_digest(tensors) == records[FIT_IDS['M1']]['tensor_sha256']
    r['m1_no_metadata_7634_parameters'] = not has_metadata and sum(t.size for t in tensors.values()) == 7634

    # The check program on the stored example rows.
    report = weights_check.run()
    r['check_program_passes'] = report['passed'] and report['files_same'] and set(report['models']) == set(FIT_IDS)
    r['m3_within_export_tolerance'] = (example['tolerance']['M3']['impulse_ns'] == 0.000017
                                       and example['tolerance']['M3']['new_load_probability'] == 0.00000026
                                       and report['models']['M3']['onnx']['within_tolerance'])

    # The check program's own input code against the code that fitted and issued.
    emg, own, other, other_ok = weights_check.example_input(example)
    inputs, rows = extractor_layout(emg, own, other, other_ok), np.arange(len(emg))
    x, persistence = weights_check.compact_input(emg, own)
    x0, persistence0 = compact.compact_inputs(inputs, rows)
    r['compact_input_equals_compact_py'] = (x.dtype == x0.dtype and np.array_equal(x, x0)
                                            and np.array_equal(persistence, persistence0))
    r['m2_columns_equal_compact_py'] = np.array_equal(weights_check.compact_columns(x), compact.compact_columns(x0))
    history, available = trees.tree_history(inputs, rows)
    center, scale = np.asarray(sidecar['M3']['center']), np.asarray(sidecar['M3']['scale'])
    fallback = sidecar['M3']['missing_force_fallback_ns']
    columns, base = weights_check.tree_columns(emg, own, other, other_ok, center, scale, fallback)
    r['m3_columns_equal_trees_py'] = (columns.shape == (len(emg), 185)
                                      and np.array_equal(columns, trees.tree_features(history, available, center, scale, fallback))
                                      and np.array_equal(base, trees.impulse_reference(history, available, fallback)))
    r['example_has_rows_without_other_plate'] = 0 < int(np.sum(~other_ok)) < len(other_ok)

    # M2: scikit-learn models rebuilt from the published arrays give the stored values exactly, and the
    # NumPy route of the check program agrees with them.
    with np.load(FOLDER / sidecar['M2']['file'], allow_pickle=False) as stored:
        arrays = {name: stored[name] for name in stored.files}
    r['m2_arrays'] = (sorted(arrays) == ['impulse_residual_coefficients', 'impulse_residual_intercept',
                                         'load_coefficients', 'load_intercept']
                      and all(a.dtype == np.float64 for a in arrays.values()) and arrays['load_coefficients'].shape == (61,))
    through_sklearn = linear.predict_m2(rebuilt_m2(arrays), x0, persistence0)
    stored_m2 = example['expected']['M2']
    r['m2_scikit_learn_route_gives_stored_values'] = (
        np.array_equal(through_sklearn[0], np.asarray(stored_m2['new_load_probability']))
        and np.array_equal(through_sklearn[1], np.asarray(stored_m2['impulse_ns'])))
    through_numpy = weights_check.m2_forecast(FOLDER, sidecar['M2'], emg, own)
    r['m2_numpy_route_agrees'] = (float(np.max(np.abs(through_numpy[0] - through_sklearn[0]))) <= 1e-12
                                  and float(np.max(np.abs(through_numpy[1] - through_sklearn[1]))) <= 1e-12)

    # A changed file and a forecast outside the tolerance must both be reported.
    scratch = Path(cfg['scratch_dir'])
    scratch.mkdir(parents=True, exist_ok=True)
    copy = Path(tempfile.mkdtemp(prefix='test-weights-', dir=scratch)) / 'weights'
    shutil.copytree(FOLDER, copy)
    target = copy / sidecar['M2']['file']
    body = bytearray(target.read_bytes())
    body[-1] ^= 1
    target.write_bytes(bytes(body))
    changed = weights_check.check_files(copy, manifest)
    r['changed_byte_is_reported'] = (not changed[sidecar['M2']['file']]['same']
                                     and sum(not entry['same'] for entry in changed.values()) == 1)
    (copy / sidecar['M3']['files']['load']).unlink()
    r['missing_file_is_reported'] = not weights_check.check_files(copy, manifest)[sidecar['M3']['files']['load']]['present']
    shutil.rmtree(copy.parent)
    tolerance = example['tolerance']['M2']
    moved = (through_numpy[0] + 2 * tolerance['new_load_probability'], through_numpy[1])
    r['forecast_outside_tolerance_is_reported'] = (weights_check.compare(through_numpy, stored_m2, tolerance)['within_tolerance']
                                                   and not weights_check.compare(moved, stored_m2, tolerance)['within_tolerance'])

    r['passed'] = all(v for v in r.values())
    write_json(Path(cfg['out_dir']) / 'tests' / 'test_weights.json', {k: bool(v) for k, v in r.items()})
    print(json.dumps({k: bool(v) for k, v in r.items()}, indent=1))
    sys.exit(0 if r['passed'] else 1)


if __name__ == '__main__':
    main()
