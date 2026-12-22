"""
Influence diagnostics for statistical tests.

Identifies which observations disproportionately affect test statistics,
helping diagnose whether results are driven by a few influential points.

Knowledge Tier: [T2] - Influence functions are well-established in statistics,
but HAC-adjusted variants for time series are empirical best practice.

References
----------
[T1] Cook, R.D. (1977). Detection of Influential Observation in Linear Regression.
     Technometrics, 19(1), 15-18.
[T2] Künsch, H.R. (1989). The Jackknife and the Bootstrap for General Stationary
     Observations. Annals of Statistics, 17(3), 1217-1241.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any, ClassVar, Literal

import numpy as np

from temporalcv._serialization import result_to_dict
from temporalcv._typing import ArrayLike
from temporalcv._validation import check_option
from temporalcv.statistical_tests import (
    _centred,
    _dm_variance_of_mean,
    _scaled_loss_differential,
    _underflow_ignored,
    _whole_number,
)


@dataclass(frozen=True, slots=True, eq=False)
class InfluenceDiagnostic:
    """
    Result of influence analysis on DM test statistic.

    Provides two views of influence:
    1. observation_influence: Per-observation scores (granular, for exploration)
    2. block_influence: Per-block scores (robust, for decisions)

    Attributes
    ----------
    observation_influence : np.ndarray
        Per-observation influence scores using HAC-adjusted formula.
        ψ_i = (d_i - d̄) / √(HAC_var * n)
    observation_high_mask : np.ndarray
        Boolean mask: True where |observation_influence| > threshold * std
    block_influence : np.ndarray
        Per-block influence scores using block jackknife.
        More robust for autocorrelated data.
    block_high_mask : np.ndarray
        Boolean mask: True where |block_influence| > threshold * std
    block_indices : List[Tuple[int, int]]
        (start, end) indices for each block (end is exclusive)
    n_high_influence_obs : int
        Count of high-influence observations
    n_high_influence_blocks : int
        Count of high-influence blocks
    influence_threshold : float
        Threshold multiplier used (e.g., 2.0 means 2σ)

    Notes
    -----
    **Recommendation**: Use block_influence for decisions as it properly
    accounts for serial correlation in time series. Use observation_influence
    for exploratory analysis to identify specific problematic points.
    """

    SCHEMA_VERSION: ClassVar[int] = 1

    observation_influence: np.ndarray
    observation_high_mask: np.ndarray
    block_influence: np.ndarray
    block_high_mask: np.ndarray
    block_indices: list[tuple[int, int]]
    n_high_influence_obs: int
    n_high_influence_blocks: int
    influence_threshold: float

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable mapping of this diagnostic."""
        return result_to_dict(self)


def _exact_block_sums(d: np.ndarray, blocks: list[tuple[int, int]]) -> np.ndarray:
    """
    For each block given, the sum of ``d - mean(d)`` over its rows: exact, then rounded once.

    Every float is a whole number over a power of two. With one common denominator the
    values are integers, and so is ``n * sum(block) - len(block) * sum(all)``.

    Examples
    --------
    Blocks whose sums are equal lie exactly at the mean, whatever the rounding of the
    floats 0.1 and 0.05:

    >>> import numpy as np
    >>> d = np.array([0.0, 0.0, 0.1, 0.0, 0.05, 0.05, 0.1, 0.0, 0.0])
    >>> _exact_block_sums(d, [(0, 3), (3, 6), (6, 9)]).tolist()
    [0.0, 0.0, 0.0]
    """
    ratios = [x.as_integer_ratio() for x in d.tolist()]
    denominator = max(den for _, den in ratios)
    values = [num * (denominator // den) for num, den in ratios]
    n, total = len(values), sum(values)
    return np.array(
        [
            float(Fraction(n * sum(values[start:end]) - (end - start) * total, n * denominator))
            for start, end in blocks
        ]
    )


@_underflow_ignored
def compute_dm_influence(
    errors1: ArrayLike,
    errors2: ArrayLike,
    h: int = 1,
    loss: Literal["squared", "absolute"] = "squared",
    influence_threshold: float = 2.0,
) -> InfluenceDiagnostic:
    """
    Compute influence of each observation on DM test statistic.

    Provides TWO complementary views:

    1. **Observation-level** (HAC-adjusted influence function):
       - Granular per-observation scores
       - Formula: ψ_i = (d_i - d̄) / √(n * V), where V is the variance of the mean
         that ``dm_test`` uses at the same ``h``. Without the Harvey adjustment the
         DM statistic is d̄ / √V, so ψ_i = (d_i - d̄) * DM / (d̄ * √n).
       - Best for: Exploratory analysis, identifying specific outliers

    2. **Block-level** (Block jackknife):
       - Leave-block-out influence scores
       - Block size = max(h, 1) to account for forecast horizon; the last
         block holds the remaining ``n mod h`` rows when ``h`` does not
         divide ``n``, so every row is in one block
       - Best for: Decision-making, robust to autocorrelation

    Knowledge Tier: [T2] - Combines standard influence theory with
    HAC variance for time series robustness.

    Parameters
    ----------
    errors1 : np.ndarray
        Forecast errors from model 1 (actual - prediction)
    errors2 : np.ndarray
        Forecast errors from model 2 (baseline)
    h : int, default=1
        Forecast horizon, a whole number. The autocovariances up to lag
        ``h - 1`` enter the variance, as in ``dm_test``, and ``h`` is the block
        size. A value below 1 counts as 1.
    loss : {"squared", "absolute"}, default="squared"
        Loss function: "squared" for MSE comparison, "absolute" for MAE.
    influence_threshold : float, default=2.0
        Multiplier for standard deviation to flag high-influence points.
        2.0 means flag if |influence| > 2 * std(influences).

    Returns
    -------
    InfluenceDiagnostic
        Contains both observation-level and block-level influence diagnostics.

    Notes
    -----
    **Caveat**: For time series with autocorrelated errors, observations are
    not independent. The block-level influence accounts for this by using
    non-overlapping blocks of size h. The observation-level influence is
    HAC-adjusted but still treats observations individually.

    .. versionchanged:: 2.5.0
       The rows left over when ``h`` does not divide ``n`` form a last, shorter
       block. Through 2.4.1 they were in no block: with ``n = 50`` and ``h = 4``
       an outlier in row 49 flagged all 12 blocks, none of which contained it.

    .. versionchanged:: 2.6.0
       The observation-level scores are divided by the variance that ``dm_test``
       uses: unit weights up to lag ``h - 1``, with its Bartlett fallback. Through
       2.5.0 the weights were Bartlett's, and at ``h = 1`` the lags went up to
       ``4 * (n / 100) ** (2 / 9)``, which ``dm_test`` never used. Every score of
       one call changes by the same factor. An observation is flagged when its
       loss differential is more than ``influence_threshold`` standard deviations
       from the mean, which does not depend on that factor: the flags are those of
       2.5.0, except where its variance was zero and nothing was flagged, and
       except for an observation exactly at the threshold, which rounding can put
       on either side. The mean is removed in two passes, as in ``dm_test``: where
       the loss differences agree in most digits, the rounding of the mean of one
       pass decided the flags of 2.5.0. Errors whose loss is not finite raise
       ``ValueError``.

    Example
    -------
    >>> import numpy as np
    >>> rng = np.random.default_rng(0)
    >>> actuals = rng.standard_normal(40)
    >>> # model 1 is slightly better (smaller errors) than the baseline
    >>> errors1 = 0.5 * rng.standard_normal(40)
    >>> errors2 = 1.0 * rng.standard_normal(40)
    >>> diag = compute_dm_influence(errors1, errors2, h=4)
    >>> diag.observation_influence.shape
    (40,)
    >>> bool(diag.n_high_influence_blocks >= 0)
    True

    See Also
    --------
    dm_test : The test statistic being analyzed.
    gap_sensitivity_analysis : Complementary sensitivity diagnostic.
    """
    check_option("loss", loss, ("squared", "absolute"))
    errors1 = np.asarray(errors1, dtype=np.float64)
    errors2 = np.asarray(errors2, dtype=np.float64)

    if len(errors1) != len(errors2):
        raise ValueError(f"Error arrays must have same length: {len(errors1)} vs {len(errors2)}")

    n = len(errors1)
    if n < 10:
        raise ValueError(f"Need at least 10 observations for influence analysis, got {n}")

    h = _whole_number(h, "h")
    if h >= n:
        raise ValueError(f"h must be below the number of observations. Got h={h} with n={n}.")

    # The loss differential divided by a power of two, which is exact. Every score is
    # computed in that unit; the block scores are returned in the unit of the losses.
    differential = _scaled_loss_differential(errors1, errors2, loss, ("errors1", "errors2"))
    scaled = differential.values

    # ==========================================================================
    # Observation-level influence (HAC-adjusted)
    # ==========================================================================
    # The values centred in two passes, as in dm_test: with the mean of one pass the
    # centred values are rounding where the loss differential hardly varies.
    centring = _centred(scaled)
    centred = centring.values
    # The variance of the mean that dm_test uses at this horizon
    var_of_mean, _ = _dm_variance_of_mean(scaled, max(h, 1), differential, centring)

    # Influence function: ψ_i = (d_i - d̄) / √(n * V)
    # This measures how much each observation "pulls" the mean
    if var_of_mean > 0:
        obs_influence = centred / np.sqrt(var_of_mean * n)
    else:
        # Degenerate case: all d_i are identical
        obs_influence = np.zeros(n)

    # Flag high-influence observations: more than the threshold in standard deviations
    # from the mean. The scores are the centred values times one positive number, so
    # the comparison is made on the centred values and does not depend on the variance.
    centred_std = np.std(centred)
    if var_of_mean > 0 and centred_std > 0:
        obs_high_mask = np.abs(centred) > influence_threshold * centred_std
    else:
        obs_high_mask = np.zeros(n, dtype=bool)

    # ==========================================================================
    # Block-level influence (block jackknife)
    # ==========================================================================
    block_size = max(h, 1)

    if n // block_size < 2:
        # Not enough for block jackknife, use single-observation blocks
        block_size = 1

    # Every row is in one block: where block_size does not divide n, the last
    # block holds the remaining rows. Through 2.4.1 those rows were in no block,
    # and an outlier among them moved every block's influence by the same amount.
    n_blocks = -(-n // block_size)

    starts = np.arange(0, n, block_size)
    block_indices = [(int(start), min(int(start) + block_size, n)) for start in starts]
    lengths = np.array([end - start for start, end in block_indices], dtype=float)

    # Leave-block-out: the mean of all n values less the mean of the others, times sqrt(n).
    # That difference is the sum of the block's centred values over the number of the
    # others, which keeps it accurate where the two means nearly cancel. Positive influence
    # means removing the block decreases the DM statistic.
    sums = np.add.reduceat(centred, starts)
    sizes = np.add.reduceat(np.abs(centred), starts)
    # Each centred value is off by at most the error of the mean (shift) and eps of itself,
    # and the sum by eps of the sizes for each term: twice that bounds the rounding.
    eps = float(np.finfo(float).eps)
    rounding = 2.0 * (lengths * centring.shift + (lengths + 1.0) * eps * sizes)
    close = np.flatnonzero(np.abs(sums) <= rounding)
    if close.size and np.any(sizes):
        # Blocks whose sums are at the mean, or nearly: their rounding must not pass for
        # influence. (Where every centred value is zero, the series is constant.)
        sums[close] = _exact_block_sums(scaled, [block_indices[b] for b in close])
    scaled_block_influence = sums / (n - lengths) * np.sqrt(n)

    # Flag high-influence blocks, in the unit of the scaled differential: in the unit of
    # the losses the standard deviation of the scores can overflow.
    block_std = np.std(scaled_block_influence)
    if block_std > 0:
        block_high_mask = np.abs(scaled_block_influence) > influence_threshold * block_std
    else:
        block_high_mask = np.zeros(n_blocks, dtype=bool)
    with np.errstate(over="ignore", under="ignore"):  # as in_loss_units: to 0 or infinity
        block_influence = np.ldexp(scaled_block_influence, differential.exponent)

    return InfluenceDiagnostic(
        observation_influence=obs_influence,
        observation_high_mask=obs_high_mask,
        block_influence=block_influence,
        block_high_mask=block_high_mask,
        block_indices=block_indices,
        n_high_influence_obs=int(np.sum(obs_high_mask)),
        n_high_influence_blocks=int(np.sum(block_high_mask)),
        influence_threshold=influence_threshold,
    )
