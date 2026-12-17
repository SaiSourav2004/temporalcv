"""X6 (Codex ENG-11): do tied probabilities make compute_pr_auc depend on row order?

Question: Codex 02-code-and-release-quality.md:75 says that with all probabilities 0.5,
compute_pr_auc reports 0.875 for labels [1,1,0,0] and 0.291667 for [0,0,1,1], and precision at
50% recall changes from 1 to 1/3 (metrics/event.py:535 sorts and integrates without grouping ties).

Part A: Codex's case, plus sklearn.metrics.average_precision_score as a tie-aware reference.
Part B (independent): n=40, labels ~ Bernoulli(0.3), probabilities rounded to one decimal so that
ties are common (seed 20261208). The (prob, label) pairs are jointly permuted 500 times; the
summary must not change because the data are the same multiset.

Verdict depends on: whether PR-AUC differs across row orders of identical (prob, label) pairs.
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score

from temporalcv.metrics.event import compute_pr_auc


def part_a() -> None:
    print("Part A: Codex's case (all probabilities 0.5)")
    probs = np.full(4, 0.5)
    for labels in ([1, 1, 0, 0], [0, 0, 1, 1]):
        r = compute_pr_auc(probs, np.array(labels))
        ap = average_precision_score(labels, probs)
        print(
            f"  labels={labels}: pr_auc={r.pr_auc:.6f} precision@50%recall={r.precision_at_50_recall:.6f}"
            f" | sklearn AP={ap:.6f}"
        )


def part_b() -> None:
    print("Part B: independent (n=40, probs rounded to 0.1, 500 joint permutations)")
    rng = np.random.default_rng(20261208)
    labels = (rng.random(40) < 0.3).astype(int)
    probs = np.clip(np.round(0.3 + 0.3 * labels + rng.normal(scale=0.2, size=40), 1), 0, 1)
    print(f"  distinct probability values={np.unique(probs).size}, positives={labels.sum()}")
    values = []
    for _ in range(500):
        perm = rng.permutation(40)
        values.append(compute_pr_auc(probs[perm], labels[perm]).pr_auc)
    values_arr = np.array(values)
    print(
        f"  pr_auc across permutations: min={values_arr.min():.4f} max={values_arr.max():.4f} "
        f"distinct={np.unique(np.round(values_arr, 12)).size}"
    )
    print(f"  sklearn AP (order-invariant reference)={average_precision_score(labels, probs):.4f}")


if __name__ == "__main__":
    part_a()
    part_b()
