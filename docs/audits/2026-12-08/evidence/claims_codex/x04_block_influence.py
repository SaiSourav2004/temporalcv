"""X4 (Codex ENG-05): does block influence drop the last n mod h rows?

Question: Codex 02-code-and-release-quality.md:32 says compute_dm_influence builds n // h blocks
(diagnostics/influence.py:197-213), so the final n mod h rows never enter a leave-block-out
deletion. With errors1 = [0]*10 + [100], errors2 = [0]*11, h=3 the observation diagnostic flags
the last row but the blocks are only (0,3),(3,6),(6,9) and none is flagged.

Part A: Codex's case as written.
Part B (independent): n=50, h=4 (n mod h = 2), errors ~ N(0,1) seeded; one spike of +30 added to
errors1 at row 10 (inside a full block) or at row 49 (inside the tail). Reports which rows the
blocks cover and whether the spike's block is flagged.

Verdict depends on: whether the tail rows are absent from block_indices and a tail spike is never
flagged at block level while the same spike earlier is.
"""

from __future__ import annotations

import numpy as np

from temporalcv.diagnostics.influence import compute_dm_influence


def part_a() -> None:
    print("Part A: Codex's case (n=11, h=3)")
    e1 = np.array([0.0] * 10 + [100.0])
    e2 = np.zeros(11)
    res = compute_dm_influence(e1, e2, h=3)
    print(f"  observation_high_mask rows flagged: {np.flatnonzero(res.observation_high_mask)}")
    print(f"  block_indices={res.block_indices}")
    print(f"  block_influence={np.round(res.block_influence, 4)}")
    print(f"  n_high_influence_blocks={res.n_high_influence_blocks}")


def part_b() -> None:
    print("Part B: independent (n=50, h=4, seed 20261208, spike +30 in errors1)")
    rng = np.random.default_rng(20261208)
    base1 = rng.normal(size=50)
    base2 = rng.normal(size=50)
    for spike_row in (10, 49):
        e1 = base1.copy()
        e1[spike_row] += 30.0
        res = compute_dm_influence(e1, base2, h=4)
        covered = sorted({i for s, e in res.block_indices for i in range(s, e)})
        uncovered = sorted(set(range(50)) - set(covered))
        flagged = [res.block_indices[i] for i in np.flatnonzero(res.block_high_mask)]
        print(
            f"  spike at row {spike_row}: obs flagged={np.flatnonzero(res.observation_high_mask)} "
            f"n_blocks={len(res.block_indices)} rows never in a block={uncovered} "
            f"flagged blocks={flagged}"
        )


if __name__ == "__main__":
    part_a()
    part_b()
