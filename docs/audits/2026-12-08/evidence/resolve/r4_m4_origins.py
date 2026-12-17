"""Codex BENCH-01: does temporalcv's M4 loader score most series before the official forecast origin?
Mirrors benchmarks/monash.py:217-236 (sample up to 1,000 ids with default_rng(42), truncate every series to the
shortest sampled length, hold out the last h of that prefix). Reads the official M4 CSVs only (passed as argv[1])."""
import sys, numpy as np, pandas as pd
d = sys.argv[1]
H = {"Yearly": 6, "Quarterly": 8, "Monthly": 18, "Weekly": 13, "Daily": 14, "Hourly": 48}
tot_n = tot_off = 0
print(f"{'freq':10s} {'sampled':>8s} {'official origin':>16s} {'min/max train len':>18s} {'prefix MAE':>11s} {'official MAE':>13s}  id order")
for f, h in H.items():
    tr = pd.read_csv(f"{d}/{f}-train.csv"); te = pd.read_csv(f"{d}/{f}-test.csv")
    ids_file = tr.iloc[:, 0].astype(str).to_numpy()
    train = {i: r[~np.isnan(r)] for i, r in zip(ids_file, tr.iloc[:, 1:].to_numpy(dtype=float))}
    test = {str(i): r for i, r in zip(te.iloc[:, 0], te.iloc[:, 1:].to_numpy(dtype=float))}
    res = {}
    for label, ids in (("lexicographic", np.array(sorted(ids_file))), ("file order", ids_file)):
        pick = ids
        if len(ids) > 1000:
            pick = np.random.default_rng(42).choice(ids, size=1000, replace=False)
        lens = np.array([len(train[i]) for i in pick]); m = lens.min()
        pre = np.mean([np.abs(np.concatenate([train[i], test[i]])[m:m + h] - np.concatenate([train[i], test[i]])[m - 1]) for i in pick])
        off = np.mean([np.abs(test[i] - train[i][-1]) for i in pick])
        res[label] = (len(pick), int((lens == m).sum()), m, lens.max(), pre, off)
    n, k, m, mx, pre, off = res["lexicographic"]
    tot_n += n; tot_off += k
    same = "same result either order" if res["lexicographic"][4] == res["file order"][4] else f"file-order prefix MAE {res['file order'][4]:.2f}, official-origin ids {res['file order'][1]}"
    print(f"{f:10s} {n:8d} {k:16d} {str(m)+' / '+str(mx):>18s} {pre:11.2f} {off:13.2f}  {same}")
print(f"total sampled {tot_n}; scored at the official origin {tot_off}; scored earlier {tot_n - tot_off} ({100*(tot_n - tot_off)/tot_n:.1f}%)")
