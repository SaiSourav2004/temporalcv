"""
HAC (Heteroskedasticity and Autocorrelation Consistent) Covariance Estimation.

Newey-West and related HAC estimators for valid inference with serially
correlated residuals or scores: kernel weights (Bartlett/Parzen/Quadratic
Spectral), automatic bandwidth selection, a **matrix-accepting** long-run
covariance core (panel-ready), and mean / regression-sandwich standard
errors with optional AR(1) prewhitening.

Ported and modernized from ``dml_ts/dml/hac.py`` (v2.0, issue #9): functions
plus a frozen ``HACResult`` — no stateful estimator class. Value-parity with
the dml_ts implementation is pinned by golden tests for every path that was
correct upstream; deliberate deviations (each found during the port review,
all fail-loud where dml_ts was silent or broken) are listed below.

Deviations from dml_ts (deliberate, documented)
-----------------------------------------------
1. ``HACResult`` carries BOTH ``long_run_variance`` (the long-run variance
   Omega of the series) and ``variance`` (Omega/n — the variance of the MEAN).
   dml_ts's ``get_variance()`` was ambiguous about Omega vs Omega/n, which
   led its own consumer to divide by n twice (dml_ts issue #7:
   TemporalPLRDML standard errors understated by sqrt(n)). **``se`` here is
   the standard error of the mean — never divide it (or ``variance``) by n
   again.**
2. Prewhitening WORKS here. In dml_ts, ``prewhiten=True`` with a design
   matrix always raised (whitened residuals length n-1 vs n rows of X) and
   mean-mode prewhitening never recolored (wrong scale). Here: DEMEAN, fit
   ``e_t -> u_t = e_t - phi*e_{t-1}``, select the (auto) bandwidth on the
   WHITENED series (Andrews & Monahan 1992), estimate, then recolor by
   ``1/(1-phi)^2`` in both modes; X is row-aligned (first row dropped).
   This is *scalar* AR(1) prewhitening of the residuals with a scalar
   recoloring factor — a simplification of full Andrews-Monahan VAR(1)
   prewhitening of the score series. (Demeaning before the phi fit is
   essential: on a nonzero-mean series an un-demeaned fit drives
   phi -> 1 and inflates the recolored SE ~50x — found by review.)
   The whitened sample has n-1 observations while ``variance`` divides by
   the original n, an O(1/n) effect that is asymptotically negligible.
3. A singular ``X'X`` raises ``ValueError`` (dml_ts silently produced
   garbage: ``np.linalg.inv`` does not reliably raise on float-singular
   input, and dml_ts's pseudo-inverse fallback fired only for exact
   singularity).
4. A NEGATIVE long-run variance estimate raises in BOTH modes, as does any
   negative sandwich diagonal — instead of dml_ts's silent
   ``max(0, .)`` clamp (mean-mode, yielding a lying ``se = 0``) or silent
   ``sqrt(negative) = NaN`` (sandwich mode). Every kernel here gives a
   positive semi-definite estimate in exact arithmetic (deviation 8), so a
   negative one comes from rounding, where the estimate is zero within it.
   A non-finite estimate (float64 overflow from huge inputs) also raises in
   all paths.
5. A matrix passed where a single series is required raises (dml_ts
   ``ravel()``-ed, silently concatenating columns into one series).
6. ``optimal_bandwidth(method="andrews", kernel="bartlett")`` uses the
   literature-correct Andrews (1991) constant ``alpha(1) =
   4*rho^2/(1-rho^2)^2`` for the Bartlett (order-1) kernel; dml_ts applied
   the order-2 constant ``alpha(2) = 4*rho^2/(1-rho)^4`` to ALL kernels,
   overestimating Bartlett bandwidths (e.g. 11 vs 6 on the reference
   series). Andrews+Bartlett bandwidths therefore deliberately DIFFER from
   dml_ts. ``rho`` is estimated by the lag-1 sample autocorrelation.
7. ``bandwidth=None`` is not accepted (dml_ts silently mapped it to
   "andrews"); pass an int or an explicit method string.
8. At a bandwidth above 0, the quadratic-spectral kernel weighs every lag of
   the sample with ``QS(j / (bandwidth + 1))``, as Andrews (1991) does, and
   R's ``sandwich`` (``kernHAC`` with ``bw = bandwidth + 1``) up to its last
   weight above ``1e-7``, after which R leaves the weights out. dml_ts, and temporalcv
   through 2.5.0, stopped the sum at the bandwidth: such weights are not of
   positive semi-definite type, and the estimate was negative in 11% of
   samples of an AR(1) with phi = -0.7, n = 40 and bandwidth 3 (#89).

Knowledge Tiers
---------------
[T1] Newey-West long-run variance / sandwich covariance and the Bartlett
     kernel's PSD guarantee (exact arithmetic; floating point can leave
     eigenvalues negative at round-off scale): Newey & West (1987). The
     Parzen and full-sum QS kernels are PSD for the same reason: their
     spectral windows are nonnegative (Andrews 1991).
[T1] Kernel choice and asymptotic optimality of QS: Andrews (1991).
[T2] Automatic bandwidth m = floor(T^(1/3)): a common heuristic at the
     Bartlett-optimal T^(1/3) growth rate (ported from dml_ts). Newey &
     West (1994) use 4*(T/100)^(2/9) as the pilot lag of their data-driven
     bandwidth; ``compute_hac_variance`` in statistical_tests uses it directly
     as the lag count, not here.
[T1] Andrews (1991) AR(1) plug-in (kernel-specific alpha constants) for
     the data-driven bandwidth option.
[T1] AR(1) prewhitening and recoloring: Andrews & Monahan (1992).

References
----------
[T1] Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite,
     heteroskedasticity and autocorrelation consistent covariance matrix.
     Econometrica, 55(3), 703-708.
[T1] Andrews, D. W. K. (1991). Heteroskedasticity and autocorrelation
     consistent covariance matrix estimation. Econometrica, 59(3), 817-858.
[T1] Andrews, D. W. K., & Monahan, J. C. (1992). An improved
     heteroskedasticity and autocorrelation consistent covariance matrix
     estimator. Econometrica, 60(4), 953-966.
[T1] Newey, W. K., & West, K. D. (1994). Automatic lag selection in
     covariance matrix estimation. Review of Economic Studies, 61(4), 631-653.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, ClassVar, Literal

import numpy as np

from temporalcv._integer import floor_cuberoot
from temporalcv._serialization import result_to_dict
from temporalcv._typing import ArrayLike
from temporalcv._validation import check_option

__all__ = [
    "HACResult",
    "bartlett_kernel",
    "long_run_covariance",
    "newey_west_covariance",
    "newey_west_se",
    "optimal_bandwidth",
    "parzen_kernel",
    "quadratic_spectral_kernel",
]

KernelName = Literal["bartlett", "parzen", "quadratic_spectral"]
BandwidthMethod = Literal["auto", "newey_west", "andrews"]


# ---------------------------------------------------------------------------
# Result object
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, eq=False)
class HACResult:
    """
    Result of a HAC standard-error / covariance estimation.

    Attributes
    ----------
    se : float
        HAC standard error **of the mean / coefficient** — the final,
        directly usable standard error. Do NOT divide by n again.
    variance : float
        ``se**2``: the variance of the mean (mean-mode) or the leading
        diagonal element of the sandwich covariance (regression mode).
    long_run_variance : float | None
        The long-run variance Omega of the (possibly prewhitened-then-
        recolored) series — ``variance * n_samples`` in mean-mode; ``None``
        in regression mode (where the "meat" is a matrix, not a scalar).
    covariance : np.ndarray | None
        Full sandwich covariance matrix ``(k, k)`` in regression mode;
        ``None`` in mean-mode.
    bandwidth : int
        Bandwidth actually used (after auto-selection and clamping to one
        less than the working sample length — the whitened length ``n - 1``
        when ``prewhiten=True``). Lag j has weight ``w(j / (bandwidth + 1))``;
        Bartlett and Parzen weigh no lag beyond the bandwidth, and the
        quadratic-spectral kernel weighs every lag.
    kernel : str
        Kernel name used.
    n_samples : int
        Number of observations in the original (pre-whitening) series.
    effective_dof : float
        ``n_samples - bandwidth`` (heuristic effective degrees of freedom,
        kept for dml_ts parity).
    prewhitened : bool
        Whether AR(1) prewhitening/recoloring was applied.
    ar_coef : float | None
        The fitted AR(1) prewhitening coefficient (``None`` iff
        ``prewhitened`` is False).
    """

    SCHEMA_VERSION: ClassVar[int] = 1

    se: float
    variance: float
    long_run_variance: float | None
    covariance: np.ndarray | None
    bandwidth: int
    kernel: str
    n_samples: int
    effective_dof: float
    prewhitened: bool
    ar_coef: float | None

    def __post_init__(self) -> None:
        if not np.isfinite(self.se) or self.se < 0:
            raise ValueError(f"se must be finite and >= 0, got {self.se}")
        if not np.isfinite(self.variance) or self.variance < 0:
            raise ValueError(f"variance must be finite and >= 0, got {self.variance}")
        if self.bandwidth < 0:
            raise ValueError(f"bandwidth must be >= 0, got {self.bandwidth}")
        if self.n_samples < 2:
            raise ValueError(f"n_samples must be >= 2, got {self.n_samples}")
        if self.covariance is not None:
            cov = self.covariance
            if cov.ndim != 2 or cov.shape[0] != cov.shape[1]:
                raise ValueError(f"covariance must be square 2-D, got shape {cov.shape}")
            if not np.all(np.isfinite(cov)):
                raise ValueError("covariance contains non-finite entries")
        if self.prewhitened != (self.ar_coef is not None):
            raise ValueError(
                f"ar_coef must be set iff prewhitened "
                f"(prewhitened={self.prewhitened}, ar_coef={self.ar_coef})"
            )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable mapping of this HAC result."""
        return result_to_dict(self)


# ---------------------------------------------------------------------------
# Kernels
# ---------------------------------------------------------------------------


def bartlett_kernel(lag: int, bandwidth: int) -> float:
    """
    Bartlett (triangular) kernel weight: ``1 - |lag|/(bandwidth+1)``.

    The default HAC kernel — simple and guarantees a positive semi-definite
    estimate (Newey & West 1987).

    Returns 1.0 at lag 0 when ``bandwidth <= 0`` (only the variance term
    survives), and 0.0 beyond the bandwidth.
    """
    if bandwidth <= 0:
        return 1.0 if lag == 0 else 0.0
    if abs(lag) <= bandwidth:
        return 1.0 - abs(lag) / (bandwidth + 1)
    return 0.0


def parzen_kernel(lag: int, bandwidth: int) -> float:
    """
    Parzen kernel weight (flatter top than Bartlett; also PSD-guaranteeing).
    """
    if bandwidth <= 0:
        return 1.0 if lag == 0 else 0.0
    x = abs(lag) / (bandwidth + 1)
    if x <= 0.5:
        return 1.0 - 6 * x**2 + 6 * x**3
    elif x <= 1.0:
        return 2.0 * (1 - x) ** 3
    return 0.0


def quadratic_spectral_kernel(lag: int, bandwidth: int) -> float:
    """
    Quadratic spectral (QS) kernel weight, ``QS(lag / (bandwidth + 1))``.

    Asymptotically MSE-optimal (Andrews 1991). Its support is unbounded: the
    estimators here weigh every lag of the sample with it, as R's ``sandwich``
    does (``kernHAC`` with ``bw = bandwidth + 1``) up to its last weight above
    ``1e-7``, after which R leaves the weights out, and the estimate is then
    positive semi-definite, since the kernel's spectral window is nonnegative.
    Through 2.5.0 the sum stopped at the bandwidth, which is not of positive
    semi-definite type. Where ``lag / (bandwidth + 1)`` is above about 1.19
    some weights are negative; there every weight is at most about
    ``0.21 * ((bandwidth + 1) / lag)**2`` in size. ``bandwidth <= 0`` gives
    weight 0 to every nonzero lag, as for the other kernels (R's QS at
    ``bw = 1`` does not).
    """
    if lag == 0:
        return 1.0
    if bandwidth <= 0:
        return 0.0
    x = 6 * np.pi * lag / (5 * (bandwidth + 1))
    return float(_quadratic_spectral_weights(np.array([x]))[0])


# 3 (-1)**k (2k + 2) / (2k + 3)!, k = 8 down to 0: the series of 3 (sin x / x - cos x) / x**2
# in powers of x**2.
_QS_SERIES = (
    1 / 2252687044608000,
    -1 / 7410154752000,
    1 / 31135104000,
    -1 / 172972800,
    1 / 1330560,
    -1 / 15120,
    1 / 280,
    -1 / 10,
    1.0,
)


def _quadratic_spectral_weights(x: np.ndarray) -> np.ndarray:
    """
    ``3 (sin x / x - cos x) / x**2`` for each ``x > 0``, with an error below ``1e-15``.

    Below ``x = 1`` the two terms agree in their leading digits and their difference
    loses about ``2 log2(1 / x)`` bits (at bandwidth 100,000 the weight of lag 1 came out
    above 1). There the weight is the series ``sum_k 3 (-1)**k (2k + 2) x**(2k) / (2k + 3)!``
    to ``x**16``: the first term left out is below ``2**-59``, and the weight is within a
    unit in its last place.

    Examples
    --------
    >>> import numpy as np
    >>> weights = _quadratic_spectral_weights(np.array([1e-5, 0.5, 2.0]))
    >>> bool(weights[0] < 1.0), bool(np.isclose(weights[1], 3 * (np.sin(0.5) / 0.5 - np.cos(0.5)) / 0.25))
    (True, True)
    """
    small = x < 1.0
    weights = np.empty_like(x)
    square = x[small] ** 2
    series = np.zeros_like(square)
    for coefficient in _QS_SERIES:
        series = series * square + coefficient
    weights[small] = series
    large = x[~small]
    weights[~small] = 3 * (np.sin(large) / large - np.cos(large)) / large**2
    return weights


def _quadratic_spectral_sum(u: np.ndarray, bandwidth: int) -> np.ndarray:
    """
    ``sum_{s,t} QS(|s - t| / (bandwidth + 1)) * u_s u_t'`` over every pair of rows.

    That is ``n * (Gamma_0 + sum_{j=1}^{n-1} w_j (Gamma_j + Gamma_j'))``, with the
    biased (``1/n``) autocovariances of the rows of ``u``: ``U' T U``, with ``T`` the
    symmetric Toeplitz matrix of the weights. ``T U`` is formed by the fast Fourier
    transform of a circulant of size ``2n`` that contains ``T``, in
    ``O(k n log n)`` operations, and ``U' (T U)`` in ``O(k**2 n)``: not the
    ``O(k**2 n**2)`` of a sum over lags. Its rounding error is bounded in norm, by
    about ``eps log2(n)`` times the norms of ``u`` and of the weights, not term by term.

    Examples
    --------
    Three values, bandwidth 1: the weights of lags 1 and 2 are ``QS(1/2)`` and ``QS(1)``.

    >>> import numpy as np
    >>> u = np.array([[1.0], [-2.0], [0.5]])
    >>> w1, w2 = quadratic_spectral_kernel(1, 1), quadratic_spectral_kernel(2, 1)
    >>> direct = 5.25 + 2 * w1 * (-2.0 - 1.0) + 2 * w2 * 0.5
    >>> bool(np.isclose(_quadratic_spectral_sum(u, 1)[0, 0], direct, rtol=1e-14, atol=0))
    True
    """
    n = u.shape[0]
    lags = np.arange(1, n)
    x = 6 * np.pi * lags / (5 * (bandwidth + 1))
    weights = np.concatenate([[1.0], _quadratic_spectral_weights(x)])
    circulant = np.concatenate([weights, [0.0], weights[:0:-1]])
    spectrum = np.fft.rfft(circulant)
    weighted = np.fft.irfft(spectrum[:, None] * np.fft.rfft(u, n=2 * n, axis=0), n=2 * n, axis=0)
    total = u.T @ weighted[:n]
    return np.asarray(0.5 * total + 0.5 * total.T)  # halves first: no overflow near the largest


_KERNELS: dict[str, Callable[[int, int], float]] = {
    "bartlett": bartlett_kernel,
    "parzen": parzen_kernel,
    "quadratic_spectral": quadratic_spectral_kernel,
}


_BANDWIDTH_METHODS = ("auto", "newey_west", "andrews")


def _get_kernel(kernel: str) -> Callable[[int, int], float]:
    check_option("kernel", kernel, tuple(_KERNELS))
    return _KERNELS[kernel]


# ---------------------------------------------------------------------------
# Input hygiene
# ---------------------------------------------------------------------------


def _as_series(x: ArrayLike, name: str) -> np.ndarray:
    """Normalize to a finite 1-D float series; refuse None/complex/matrix."""
    if x is None:
        raise ValueError(f"{name} is None — expected a 1-D numeric series")
    raw = np.asarray(x)
    if np.iscomplexobj(raw):
        raise ValueError(
            f"{name} has complex dtype {raw.dtype} — refusing to silently discard imaginary parts"
        )
    arr = np.asarray(raw, dtype=float)
    if arr.ndim != 1:
        raise ValueError(
            f"{name} must be a 1-D series, got shape {arr.shape} "
            f"(a matrix would be silently concatenated by ravel — pass one series)"
        )
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} contains non-finite values")
    return arr


def _resolve_bandwidth(bandwidth: int | str, series: np.ndarray, kernel: KernelName, n: int) -> int:
    """Resolve an int-or-method bandwidth and clamp to [0, n-1]."""
    if isinstance(bandwidth, str):
        if bandwidth not in _BANDWIDTH_METHODS:
            raise ValueError(
                "bandwidth must be an int >= 0 or one of 'auto', 'newey_west', 'andrews'; "
                f"got {bandwidth!r}."
            )
        bw = optimal_bandwidth(series, method=bandwidth, kernel=kernel)  # type: ignore[arg-type]
    elif isinstance(bandwidth, bool) or not isinstance(bandwidth, (int, np.integer)):
        raise TypeError(
            f"bandwidth must be an int or one of 'auto'/'newey_west'/'andrews', "
            f"got {type(bandwidth).__name__} ({bandwidth!r})"
        )
    else:
        bw = int(bandwidth)
        if bw < 0:
            raise ValueError(f"bandwidth must be >= 0, got {bw}")
    return max(0, min(bw, n - 1))


# ---------------------------------------------------------------------------
# Bandwidth selection
# ---------------------------------------------------------------------------


def optimal_bandwidth(
    residuals: ArrayLike,
    *,
    method: BandwidthMethod = "newey_west",
    kernel: KernelName = "bartlett",
) -> int:
    """
    Automatic lag-truncation bandwidth for HAC estimation.

    Parameters
    ----------
    residuals : ArrayLike
        1-D series (a matrix raises — pass one series).
    method : {"newey_west", "auto", "andrews"}, default "newey_west"
        - ``"newey_west"`` / ``"auto"``: ``floor(T**(1/3))`` — a common
          heuristic at the Bartlett-optimal growth rate, ported from
          dml_ts (Newey & West 1994 use ``4*(T/100)**(2/9)`` as the
          pilot lag of their data-driven bandwidth, not as a bandwidth).
        - ``"andrews"``: AR(1) plug-in (Andrews 1991) with kernel-specific
          constants — ``alpha(1)`` for Bartlett, ``alpha(2)`` for
          Parzen/QS (dml_ts used ``alpha(2)`` everywhere; deviation #6).
          ``rho`` is the lag-1 sample autocorrelation; a (near-)constant
          series raises.
    kernel : {"bartlett", "parzen", "quadratic_spectral"}
        Kernel (affects the Andrews constants only).

    Returns
    -------
    int
        Bandwidth >= 0 (0 when fewer than 2 observations).

    Raises
    ------
    ValueError
        On unknown method/kernel or non-1-D input. Both names are checked for
        every input, a series of fewer than 2 observations included.
    """
    # Both names are checked for EVERY call: before the short-series return below,
    # and for the methods that do not use the kernel.
    _get_kernel(kernel)
    check_option("method", method, _BANDWIDTH_METHODS)
    arr = _as_series(residuals, "residuals")
    n = arr.size
    if n < 2:
        return 0

    if method in ("newey_west", "auto"):
        return floor_cuberoot(n)

    # method == "andrews"
    if n < 3:
        return 0
    raw_rho = np.corrcoef(arr[:-1], arr[1:])[0, 1]
    if not np.isfinite(raw_rho):
        raise ValueError(
            "andrews bandwidth is undefined for a (near-)constant series (zero variance)"
        )
    rho = float(np.clip(raw_rho, -0.99, 0.99))
    if kernel == "bartlett":
        # Andrews (1991): order-1 kernel uses alpha(1) = 4 rho^2 / (1 - rho^2)^2.
        # dml_ts applied alpha(2) here too — deliberate deviation #6.
        alpha_den = (1 - rho**2) ** 2
        alpha = 0.0 if alpha_den < 1e-10 else 4 * rho**2 / alpha_den
        bw = int(1.1447 * (alpha * n) ** (1 / 3))
    else:
        # Order-2 kernels (Parzen, QS): alpha(2) = 4 rho^2 / (1 - rho)^4.
        alpha_den = (1 - rho) ** 4
        alpha = 0.0 if alpha_den < 1e-10 else 4 * rho**2 / alpha_den
        if kernel == "parzen":
            bw = int(2.6614 * (alpha * n) ** (1 / 5))
        else:  # quadratic_spectral
            bw = int(1.3221 * (alpha * n) ** (1 / 5))
    return max(0, min(bw, n - 1))


# ---------------------------------------------------------------------------
# Long-run (co)variance — the matrix-accepting core
# ---------------------------------------------------------------------------


def long_run_covariance(
    scores: ArrayLike,
    *,
    bandwidth: int | str = "newey_west",
    kernel: KernelName = "bartlett",
) -> np.ndarray:
    """
    Kernel-weighted long-run covariance of a score series — panel-ready.

    Computes ``Omega = Gamma_0 + sum_j w(j) * (Gamma_j + Gamma_j')`` over
    ``j = 1, ..., n - 1``, where ``Gamma_j = U[j:]' U[:-j] / n`` are the
    (biased, 1/n) autocovariance matrices of the column-demeaned scores.

    Parameters
    ----------
    scores : ArrayLike
        Score series, shape ``(n,)`` or ``(n, k)``. A 1-D series is treated
        as ``(n, 1)``.
    bandwidth : int | {"auto", "newey_west", "andrews"}, default "newey_west"
        The kernel's scale: lag j has weight ``w(j / (bandwidth + 1))``.
        Bartlett and Parzen weigh no lag beyond it; the quadratic-spectral
        kernel weighs every lag. A bandwidth of n or more is taken as
        ``n - 1``. ``"andrews"`` requires ``k == 1`` (its AR(1) plug-in
        is defined for a single series); for matrices, compute a bandwidth
        explicitly on a chosen series and pass the int.
    kernel : {"bartlett", "parzen", "quadratic_spectral"}
        Kernel weights. Each gives a positive semi-definite estimate in exact
        arithmetic; rounding can leave an eigenvalue of a singular estimate
        slightly below zero (nothing is clamped here — validate with
        :func:`temporalcv.psd` if that matters).

    Returns
    -------
    np.ndarray
        ``(k, k)`` long-run covariance — always 2-D, including ``(1, 1)``
        for a single series. NOT divided by n: this is Omega, the long-run
        covariance of the score process; the covariance of the score MEAN
        is ``Omega / n``.

    Raises
    ------
    ValueError
        On None/complex/non-finite input, ndim > 2, fewer than 2 rows, or
        ``bandwidth="andrews"`` with ``k > 1``.
    """
    if scores is None:
        raise ValueError("scores is None — expected a numeric series or matrix")
    raw = np.asarray(scores)
    if np.iscomplexobj(raw):
        raise ValueError(
            f"scores has complex dtype {raw.dtype} — refusing to silently discard imaginary parts"
        )
    u = np.asarray(raw, dtype=float)
    if u.ndim == 1:
        u = u.reshape(-1, 1)
    if u.ndim != 2:
        raise ValueError(f"scores must be (n,) or (n, k), got shape {u.shape}")
    if not np.all(np.isfinite(u)):
        raise ValueError("scores contains non-finite values")
    n, k = u.shape
    if n < 2:
        raise ValueError(f"Need at least 2 observations, got {n}")
    if isinstance(bandwidth, str) and bandwidth == "andrews" and k > 1:
        raise ValueError(
            "bandwidth='andrews' is defined for a single series (k=1); "
            "compute a bandwidth on a chosen series and pass the int"
        )

    bw_series = u[:, 0]
    bw = _resolve_bandwidth(bandwidth, bw_series, kernel, n)
    kernel_func = _get_kernel(kernel)

    u = u - u.mean(axis=0)
    if kernel == "quadratic_spectral" and bw > 0:
        omega = _quadratic_spectral_sum(u, bw) / n
    else:
        omega = (u.T @ u) / n
        for j in range(1, bw + 1):
            if j >= n:
                break
            gamma_j = (u[j:].T @ u[:-j]) / n
            weight = kernel_func(j, bw)
            omega = omega + weight * (gamma_j + gamma_j.T)
    out = np.asarray((omega + omega.T) / 2.0, dtype=np.float64)
    if not np.all(np.isfinite(out)):
        raise ValueError(
            "long-run covariance is non-finite — score magnitudes likely overflowed float64"
        )
    return out


def _scalar_long_run_variance(residuals: np.ndarray, bandwidth: int, kernel: str) -> float:
    """Scalar long-run variance — identical math to the (1, 1) core.

    Fail-loud deviation #4 from dml_ts: a non-finite estimate (float64
    overflow) or a negative estimate (only through rounding, since every
    kernel's estimate is nonnegative in exact arithmetic) RAISES.
    dml_ts clamped with ``max(0, .)``, which silently turned both cases
    into a lying ``se = 0`` (infinite t-statistics downstream) — and
    ``max(0.0, nan)`` is nan-poisoned to 0.0 by Python comparison
    semantics, so the clamp even laundered overflow into zero.
    """
    n = residuals.size
    e = residuals - residuals.mean()
    if kernel == "quadratic_spectral" and bandwidth > 0:
        omega = float(_quadratic_spectral_sum(e.reshape(-1, 1), bandwidth)[0, 0] / n)
    else:
        kernel_func = _get_kernel(kernel)
        omega = float(np.sum(e**2) / n)
        for j in range(1, bandwidth + 1):
            if j >= n:
                break
            gamma_j = float(np.sum(e[j:] * e[:-j]) / n)
            omega += 2 * kernel_func(j, bandwidth) * gamma_j
    if not np.isfinite(omega):
        raise ValueError(
            "long-run variance is non-finite — residual magnitudes likely overflowed float64"
        )
    if omega < 0:
        raise ValueError(
            f"long-run variance estimate is negative ({omega:.3e}). Every kernel "
            f"here gives a nonnegative estimate in exact arithmetic, so this one is "
            f"zero within the rounding of its sum, and its square root is no "
            f"standard error"
        )
    return omega


# ---------------------------------------------------------------------------
# AR(1) prewhitening (Andrews & Monahan 1992, scalar simplification)
# ---------------------------------------------------------------------------


def _prewhiten(residuals: np.ndarray) -> tuple[np.ndarray, float]:
    """Demean, fit ``e_t = phi*e_{t-1} + u_t`` by OLS; return (u, clipped phi).

    Demeaning BEFORE the phi fit is essential: on a nonzero-mean series an
    un-demeaned fit gives phi ~= mu^2/(mu^2 + sigma^2) -> 1 regardless of
    the true autocorrelation, and the 1/(1-phi)^2 recoloring then inflates
    the SE ~50x silently (review finding). Andrews-Monahan prewhitening is
    defined for mean-zero score series.
    """
    if residuals.size < 3:
        raise ValueError(f"prewhitening requires at least 3 observations, got {residuals.size}")
    e = residuals - residuals.mean()
    e_lag, e_curr = e[:-1], e[1:]
    denom = float(np.sum(e_lag**2))
    if denom == 0.0:
        raise ValueError("prewhitening is undefined for a constant series (zero variance)")
    phi = float(np.clip(np.sum(e_lag * e_curr) / denom, -0.99, 0.99))
    return e_curr - phi * e_lag, phi


# ---------------------------------------------------------------------------
# Newey-West standard errors / sandwich covariance
# ---------------------------------------------------------------------------


def newey_west_se(
    residuals: ArrayLike,
    X: ArrayLike | None = None,
    *,
    bandwidth: int | str = "auto",
    kernel: KernelName = "bartlett",
    prewhiten: bool = False,
) -> HACResult:
    """
    Newey-West HAC standard error of a mean (or regression coefficient).

    With ``X=None`` (mean-mode): the HAC standard error of the sample mean
    of ``residuals`` — e.g. the SE of an estimator with influence
    representation ``theta_hat - theta ~= mean(psi_i)`` when ``residuals``
    are the influence scores. With ``X``: the leading-coefficient SE from
    the sandwich covariance (see :func:`newey_west_covariance`).

    **The returned ``se`` is final — do not divide by n again** (dml_ts
    issue #7 was exactly that mistake against an ambiguous variance
    accessor).

    Parameters
    ----------
    residuals : ArrayLike
        1-D series (residuals or influence scores), n >= 2.
    X : ArrayLike, optional
        Design matrix ``(n, k)``; switches to the sandwich estimator.
    bandwidth : int | {"auto", "newey_west", "andrews"}, default "auto"
        The kernel's scale (see :func:`long_run_covariance`); strings
        auto-select (``"auto"`` == ``"newey_west"``,
        the ``floor(T**(1/3))`` rule). With ``prewhiten=True``, auto
        selection runs on the WHITENED series (Andrews & Monahan 1992).
    kernel : {"bartlett", "parzen", "quadratic_spectral"}
        Kernel weights.
    prewhiten : bool, default False
        Apply AR(1) prewhitening and ``1/(1-phi)^2`` recoloring (requires
        n >= 3).

    Returns
    -------
    HACResult
        With ``se``, ``variance`` (= se**2), ``long_run_variance`` (Omega;
        mean-mode only), ``covariance`` (sandwich mode only), and the
        bandwidth/kernel/prewhitening metadata.

    Raises
    ------
    ValueError
        On invalid inputs, n < 2, or prewhitening with n < 3.

    Examples
    --------
    >>> rng = np.random.default_rng(0)
    >>> e = rng.standard_normal(200)
    >>> result = newey_west_se(e, bandwidth=4)
    >>> bool(result.se > 0)
    True
    >>> round(result.variance * result.n_samples, 12) == round(
    ...     result.long_run_variance, 12
    ... )
    True
    """
    e = _as_series(residuals, "residuals")
    n = e.size
    if n < 2:
        raise ValueError(f"Need at least 2 observations, got {n}")

    if X is not None:
        return newey_west_covariance(e, X, bandwidth=bandwidth, kernel=kernel, prewhiten=prewhiten)

    _get_kernel(kernel)  # an unknown kernel raises before any work
    ar_coef: float | None = None
    if prewhiten:
        work, ar_coef = _prewhiten(e)
    else:
        work = e
    bw = _resolve_bandwidth(bandwidth, work, kernel, work.size)

    omega = _scalar_long_run_variance(work, bw, kernel)
    if ar_coef is not None:
        omega = omega / (1.0 - ar_coef) ** 2

    variance = omega / n
    return HACResult(
        se=float(np.sqrt(variance)),
        variance=float(variance),
        long_run_variance=float(omega),
        covariance=None,
        bandwidth=bw,
        kernel=kernel,
        n_samples=n,
        effective_dof=float(n - bw),
        prewhitened=prewhiten,
        ar_coef=ar_coef,
    )


def newey_west_covariance(
    residuals: ArrayLike,
    X: ArrayLike,
    *,
    bandwidth: int | str = "auto",
    kernel: KernelName = "bartlett",
    prewhiten: bool = False,
) -> HACResult:
    """
    Newey-West sandwich covariance for regression coefficients.

    ``V = (X'X)^-1 * Omega * (X'X)^-1`` with the HAC "meat"
    ``Omega = sum_j w(j) sum_i (e_i x_i)(e_{i+j} x_{i+j})'`` built from the
    score series ``u_i = e_i * x_i``.

    Parameters
    ----------
    residuals : ArrayLike
        Regression residuals, 1-D, length n. These must be residuals FROM
        a regression on this ``X`` (scores ``e_i * x_i`` then have mean
        ~zero by orthogonality, and per standard practice they are NOT
        demeaned here). Feeding raw uncentered data instead of residuals
        gives a silently wrong covariance — for the HAC SE of a raw
        series' mean, use :func:`newey_west_se` (which demeans).
    X : ArrayLike
        Design matrix ``(n, k)`` (a 1-D X is treated as one column).
    bandwidth, kernel, prewhiten
        As in :func:`newey_west_se`. Prewhitening whitens the RESIDUALS
        (scalar AR(1)), drops the first row of X to stay aligned, and
        recolors the covariance by ``1/(1-phi)^2`` — a scalar
        simplification of Andrews-Monahan VAR(1) score prewhitening.

    Returns
    -------
    HACResult
        ``covariance`` holds the ``(k, k)`` sandwich; ``se``/``variance``
        are the leading coefficient's (index 0). ``long_run_variance`` is
        None in this mode.

    Raises
    ------
    ValueError
        On invalid inputs, length mismatch, n < max(2, k), singular ``X'X``
        (rank-deficient design — dml_ts silently used a pseudo-inverse
        here), or a negative diagonal element (only through rounding,
        since every kernel's estimate is positive semi-definite in exact
        arithmetic — dml_ts silently returned NaN).
    """
    e = _as_series(residuals, "residuals")
    if X is None:
        raise ValueError("X is None — use newey_west_se(residuals) for the mean-mode SE")
    raw_x = np.asarray(X)
    if np.iscomplexobj(raw_x):
        raise ValueError(
            f"X has complex dtype {raw_x.dtype} — refusing to silently discard imaginary parts"
        )
    x = np.asarray(raw_x, dtype=float)
    if x.ndim == 1:
        x = x.reshape(-1, 1)
    if x.ndim != 2:
        raise ValueError(f"X must be (n, k), got shape {x.shape}")
    if not np.all(np.isfinite(x)):
        raise ValueError("X contains non-finite values")

    n_original = e.size
    if e.size != x.shape[0]:
        raise ValueError(f"residuals length ({e.size}) != X rows ({x.shape[0]})")

    ar_coef: float | None = None
    if prewhiten:
        e, ar_coef = _prewhiten(e)
        x = x[1:]  # row-align with the whitened residuals (dml_ts crashed here)

    n, k = x.shape
    if n < k:
        raise ValueError(f"Need n >= k, got n={n}, k={k}")
    if n < 2:
        raise ValueError(f"Need at least 2 observations, got {n}")

    bw = _resolve_bandwidth(bandwidth, e, kernel, n)
    kernel_func = _get_kernel(kernel)

    xtx = x.T @ x
    # np.linalg.inv does not reliably raise on float-singular matrices
    # (duplicate columns can "invert" into huge garbage values), so check
    # rank explicitly. dml_ts silently used a pseudo-inverse here.
    if np.linalg.matrix_rank(xtx) < k:
        raise ValueError(
            "X'X is rank-deficient by numpy's default (relative) tolerance — "
            "drop collinear columns, or rescale wildly-scaled columns "
            "(extreme column-scale differences can also trip this check)"
        )
    xtx_inv = np.linalg.inv(xtx)

    u = e.reshape(-1, 1) * x
    if kernel == "quadratic_spectral" and bw > 0:
        omega = _quadratic_spectral_sum(u, bw)
    else:
        omega = u.T @ u
        for j in range(1, bw + 1):
            if j >= n:
                break
            weight = kernel_func(j, bw)
            gamma_j = u[j:].T @ u[:-j]
            omega += weight * (gamma_j + gamma_j.T)

    if not np.all(np.isfinite(omega)):
        raise ValueError(
            "HAC sandwich meat is non-finite — residual/X magnitudes likely overflowed float64"
        )
    cov = xtx_inv @ omega @ xtx_inv
    cov = np.asarray((cov + cov.T) / 2.0, dtype=np.float64)
    if ar_coef is not None:
        cov = cov / (1.0 - ar_coef) ** 2

    diag = np.diag(cov)
    if np.any(diag < 0):
        worst = int(np.argmin(diag))
        raise ValueError(
            f"sandwich covariance has a negative diagonal (index {worst}: "
            f"{diag[worst]:.3e}). Every kernel here gives a positive semi-definite "
            f"estimate in exact arithmetic, so this variance is zero within the "
            f"rounding of its sum, and its square root is no standard error"
        )
    leading = float(cov[0, 0])

    return HACResult(
        se=float(np.sqrt(leading)),
        variance=leading,
        long_run_variance=None,
        covariance=cov,
        bandwidth=bw,
        kernel=kernel,
        n_samples=n_original,
        effective_dof=float(n_original - bw),
        prewhitened=prewhiten,
        ar_coef=ar_coef,
    )
