"""Measured unit costs for the S2-S5 estimates of FEASIBILITY.json (environment T, one thread, CPU-pinned).
Simulated and synthetic inputs only; no measured walk is read.

1. Forecaster updates: the compact three-pass recurrent forecaster class of the committed walking-scale code
   (threepass.RecordedForecast, imported read-only from its worktree by path and sha256), widths 24, 64 and 128,
   input 10 steps x (5 + 8 source-tag + 3 body) features as physics-source adds them, AdamW (lr 0.002, weight decay
   0.001), batch 256, FP32, deterministic algorithms, one thread: seconds per update over 300 timed updates after 20
   warm-up updates; and forecasting seconds per 10,000 rows.
2. Trees: scikit-learn HistGradientBoosting regressor and classifier, 400 iterations, 31 leaves, 40,000 rows x 26
   features, one thread.
3. Virtual laboratory and section-6 task code: traversal_rows (gate_apply.py) on the recorded 20 s published-policy
   walk (part 0a): seconds per simulated walk and per traversal.
Usage: python -I feasibility_timing.py <walking-scale code dir> <threepass.py sha256> <policy RAW.npz> <LAB-FACTS.json> <out json>
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(ws_dir, tp_sha, raw_p, facts_p, out_p):
    out = {'schema': 'physics-source-s0-feasibility-unit-costs', 'cpu_affinity': sorted(os.sched_getaffinity(0)),
           'threads': os.environ.get('OMP_NUM_THREADS')}
    assert sha(Path(ws_dir) / 'threepass.py') == tp_sha
    sys.path.insert(0, str(ws_dir))
    import torch
    import threepass
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(431)
    upd = {}
    for width in (24, 64, 128):
        model = threepass.RecordedForecast(width)
        model.conv = torch.nn.Conv1d(16, width, 3)          # 5 walking-scale features + 8 source tag + 3 body
        opt = torch.optim.AdamW(model.parameters(), lr=0.002, weight_decay=0.001)
        x = torch.randn(256, 10, 16)
        y = torch.randn(256, 2)
        for i in range(320):
            if i == 20:
                t0 = time.perf_counter()
            opt.zero_grad()
            loss = torch.nn.functional.mse_loss(model(x), y)
            loss.backward()
            opt.step()
        per = (time.perf_counter() - t0) / 300
        with torch.no_grad():
            xi = torch.randn(10000, 10, 16)
            t1 = time.perf_counter()
            for _ in range(3):
                model(xi)
            inf = (time.perf_counter() - t1) / 3
        upd[str(width)] = {'s_per_update_batch256': per, 'fit_4000_updates_s': per * 4000, 's_per_10000_rows_forecast': inf}
    out['forecaster'] = {'class': 'walking-scale threepass.RecordedForecast', 'threepass_sha256': tp_sha, 'torch': torch.__version__, 'by_width': upd}

    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    rng = np.random.default_rng(20261127)
    X = rng.normal(size=(40000, 26))
    yr = X[:, 0] + 0.5 * X[:, 1] ** 2 + rng.normal(size=40000)
    yc = (yr > 0.5).astype(int)
    t0 = time.perf_counter()
    HistGradientBoostingRegressor(max_iter=400, max_leaf_nodes=31, learning_rate=0.05, early_stopping=False, random_state=0).fit(X, yr)
    tr = time.perf_counter() - t0
    t0 = time.perf_counter()
    HistGradientBoostingClassifier(max_iter=400, max_leaf_nodes=31, learning_rate=0.05, early_stopping=False, random_state=0).fit(X, yc)
    tc = time.perf_counter() - t0
    out['trees'] = {'rows': 40000, 'features': 26, 'iterations': 400, 'leaves': 31, 'regressor_fit_s': tr, 'classifier_fit_s': tc}

    import gate_apply as ga
    raw = dict(np.load(raw_p))
    facts = json.loads(Path(facts_p).read_text())
    t0 = time.perf_counter()
    X_, O_, travs = ga.traversal_rows(raw, facts, 'timing')
    tv = time.perf_counter() - t0
    out['virtual_lab_and_task_code'] = {'walk_s': len(raw['foot_fz_pre']) / 1000.0, 'traversals': len(travs), 'wall_s': tv,
                                        's_per_traversal': tv / max(1, len(travs)), 'box_rows': int(len(X_))}
    Path(out_p).write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:6])
