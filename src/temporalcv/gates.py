"""
Validation Gates Module.

Three-stage validation framework with HALT/PASS/WARN/SKIP decisions:

1. **External validation**: Signal verification (shuffled target), Synthetic AR(1)
2. **Internal validation**: Suspicious improvement detection
3. **Statistical validation**: Residual diagnostics

The key insight: if a model beats a shuffled-target baseline, it has detected
*signal*. That signal could be a legitimate temporal pattern OR data leakage —
HALT means investigate, not "leakage confirmed". The default test is a
**block-permutation** test (Künsch 1989) which preserves short-range temporal
dependence; an effect-size heuristic is available for fast development checks.

Knowledge Tiers
---------------
[T1] Block-permutation test preserves temporal dependence (Künsch 1989)
[T1] Shuffled target test destroys temporal structure (permutation test principle)
[T1] AR(1) optimal 1-step MAE = σ√(2/π) ≈ 0.798σ (standard statistics result)
[T1] Walk-forward validation framework (Tashman 2000)
[T2] Signal verification via shuffled target (myga-forecasting-v2 validation)
[T2] "External-first" validation ordering (synthetic → shuffled → internal)
[T3] 5% p-value threshold for permutation test (standard but arbitrary)
[T3] 20% improvement threshold for effect-size heuristic (fast dev check only)
[T3] Tolerance factor 1.5 for AR(1) bounds (allows for finite-sample variation)

Example
-------
>>> import numpy as np
>>> from sklearn.linear_model import Ridge
>>> from temporalcv.gates import (
...     run_gates,
...     gate_signal_verification,
...     gate_suspicious_improvement,
...     gate_temporal_boundary,
... )
>>>
>>> # AR(1) series with a lag-1 feature, so the model has genuine signal
>>> rng = np.random.default_rng(0)
>>> series = np.zeros(300)
>>> for t in range(1, 300):
...     series[t] = 0.7 * series[t - 1] + rng.standard_normal()
>>> X = series[:-1].reshape(-1, 1)
>>> y = series[1:]
>>> model = Ridge()
>>>
>>> # Does the model have signal? HALT is expected of a model that works: read it by itself
>>> gate_signal_verification(model, X, y, random_state=0).status.name
'HALT'
>>>
>>> # The report to stop on: is the gain over persistence plausible, and the gap long enough?
>>> report = run_gates(gates=[
...     gate_suspicious_improvement(model_metric=0.95, baseline_metric=1.0),
...     gate_temporal_boundary(train_end_idx=99, test_start_idx=101, horizon=1),
... ])
>>> report.status
'PASS'

References
----------
[T1] Hewamalage, H., Bergmeir, C. & Bandara, K. (2023). Forecast evaluation
     for data scientists: Common pitfalls and best practices.
     International Journal of Forecasting, 39(3), 1238-1268.
[T1] Tashman, L.J. (2000). Out-of-sample tests of forecasting accuracy:
     An analysis and review. International Journal of Forecasting, 16(4), 437-450.
[T1] Optimal MAE for N(0,σ) = σ√(2/π): Standard result from order statistics.
     For AR(1) with innovation variance σ², the 1-step forecast error is σ·ε_t,
     hence MAE = E[|σ·ε|] = σ·√(2/π) when ε ~ N(0,1).
[T2] Three-stage validation: External validation first catches gross errors before
     trusting internal metrics. Principle established in myga-forecasting-v2.
"""

from __future__ import annotations

import math
import numbers
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, ClassVar, Literal, cast

import numpy as np

from temporalcv._serialization import result_to_dict
from temporalcv._typing import ArrayLike
from temporalcv._validation import (
    check_option,
    check_option_or,
    fresh_copy,
    require_finite,
    require_not_nan,
)
from temporalcv.cv import WalkForwardCV
from temporalcv.protocols import SupportsFitPredict

# What a block length may be besides the keyword "auto".
_INTEGER = (int, np.integer)


class GateStatus(str, Enum):
    """
    Validation gate status.

    Each member equals its name, so ``status == "HALT"`` and
    ``status == GateStatus.HALT`` hold together, for a gate and for a report.
    """

    HALT = "HALT"  # Needs an explanation before going on
    WARN = "WARN"  # Caution - continue but verify
    PASS = "PASS"  # The check found nothing; not clearance to deploy
    SKIP = "SKIP"  # Insufficient data to run gate

    def __str__(self) -> str:
        """Print as ``GateStatus.HALT`` on every supported Python version."""
        return f"{type(self).__name__}.{self.name}"


def _aggregate_status(gates: list[GateResult]) -> str:
    """
    Return HALT if any gate HALTed, else WARN if any WARNed, else PASS if any PASSed.

    When every gate was skipped, or there was none, nothing was judged: SKIP, not PASS.
    """
    statuses = {gate.status for gate in gates}
    for status in (GateStatus.HALT, GateStatus.WARN, GateStatus.PASS):
        if status in statuses:
            return status.name
    return GateStatus.SKIP.name


@dataclass(frozen=True, slots=True, eq=False)
class GateResult:
    """
    Result from a validation gate.

    Attributes
    ----------
    name : str
        Gate identifier (e.g., "shuffled_target", "synthetic_ar1")
    status : GateStatus
        HALT, WARN, PASS, or SKIP
    message : str
        Human-readable description of result
    metric_value : float, optional
        Primary metric for this gate (e.g., improvement ratio)
    threshold : float, optional
        Threshold used for decision
    details : dict
        Additional metrics and diagnostics
    recommendation : str
        What to do if not PASS
    """

    SCHEMA_VERSION: ClassVar[int] = 1

    name: str
    status: GateStatus
    message: str
    metric_value: float | None = None
    threshold: float | None = None
    details: dict[str, Any] = field(default_factory=dict)
    recommendation: str = ""

    def __str__(self) -> str:
        """Format as [STATUS] name: message."""
        return f"[{self.status.value}] {self.name}: {self.message}"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable mapping of this gate result."""
        return result_to_dict(self)


@dataclass(frozen=True, slots=True, eq=False)
class ValidationReport:
    """
    Complete validation report across all gates.

    Attributes
    ----------
    gates : list[GateResult]
        Results from all gates run
    """

    SCHEMA_VERSION: ClassVar[int] = 1

    gates: list[GateResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable mapping (nests each gate's to_dict())."""
        return result_to_dict(self)

    @property
    def status(self) -> str:
        """
        Overall status: HALT if any HALT, WARN if any WARN, PASS if any PASS, else SKIP.

        Returns
        -------
        str
            "HALT", "WARN", "PASS", or "SKIP". "SKIP" means that no gate judged
            anything: the report is empty, or every gate was skipped.
        """
        return _aggregate_status(self.gates)

    @property
    def failures(self) -> list[GateResult]:
        """Return gates that HALTed."""
        return [g for g in self.gates if g.status == GateStatus.HALT]

    @property
    def warnings(self) -> list[GateResult]:
        """Return gates that WARNed."""
        return [g for g in self.gates if g.status == GateStatus.WARN]

    def summary(self) -> str:
        """Return human-readable summary."""
        lines = [
            "=" * 60,
            "VALIDATION REPORT",
            "=" * 60,
            "",
        ]

        for gate in self.gates:
            lines.append(f"  {gate}")

        lines.extend(
            [
                "",
                "=" * 60,
                f"OVERALL STATUS: {self.status}",
                "=" * 60,
            ]
        )

        if self.failures:
            lines.append("")
            lines.append("HALTED GATES (require investigation):")
            for gate in self.failures:
                lines.append(f"  - {gate.name}: {gate.recommendation}")

        return "\n".join(lines)


# =============================================================================
# DRY Helper: Centralized CV Metric Computation
# =============================================================================


def _clone_model(model: Any) -> Any:
    """A fresh copy of the model for one fit; the caller's object is never fitted.

    Through 2.4.1 an object that ``sklearn.base.clone`` refused was returned
    itself, so one instance was fitted on the real target and on every shuffle.
    """
    return fresh_copy(model)


def _compute_cv_mae(
    model: SupportsFitPredict,
    X: np.ndarray,
    y: np.ndarray,
    n_cv_splits: int = 3,
    extra_gap: int = 0,
    return_errors: bool = False,
) -> float | tuple[float, np.ndarray]:
    """Compute out-of-sample MAE using walk-forward CV.

    Centralized CV computation to avoid duplication across gate functions.
    Clones model per fold to prevent state contamination from warm-start
    or incremental learning algorithms.

    Parameters
    ----------
    model : SupportsFitPredict
        Model with fit(X, y) and predict(X) methods.
    X : np.ndarray
        Feature matrix.
    y : np.ndarray
        Target array.
    n_cv_splits : int, default=3
        Number of walk-forward splits.
    extra_gap : int, default=0
        Extra gap between train and test (in addition to horizon).
    return_errors : bool, default=False
        If True, return (mae, errors_array) instead of just mae.

    Returns
    -------
    mae : float
        Mean absolute error across all folds.
    errors : np.ndarray, optional
        Raw absolute errors (only if return_errors=True).
    """

    n = len(y)
    cv = WalkForwardCV(
        n_splits=n_cv_splits,
        window_type="expanding",
        extra_gap=extra_gap,
        test_size=max(1, n // (n_cv_splits + 1)),
    )

    all_errors: list[float] = []
    for train_idx, test_idx in cv.split(X, y):
        fold_model = _clone_model(model)
        fold_model.fit(X[train_idx], y[train_idx])
        preds = np.asarray(fold_model.predict(X[test_idx]))
        errors = np.abs(y[test_idx] - preds)
        all_errors.extend(errors.tolist())

    errors_arr = np.array(all_errors) if all_errors else np.array([])
    mae = float(np.mean(errors_arr)) if len(errors_arr) > 0 else 0.0

    if return_errors:
        return mae, errors_arr
    return mae


def _require_finite_mae(mae: float, target: str = "target") -> None:
    """Raise if the model's predictions left no finite error to judge."""
    if not math.isfinite(mae):
        raise ValueError(
            f"The model's out-of-sample MAE is {mae}: it returned non-finite predictions "
            f"on at least one fold of the {target}. Check that the model fits before "
            "running the gate."
        )


# =============================================================================
# The shuffled-target signal test and its result
# =============================================================================

_SIGNAL_PRESENT = (
    "Signal present: the model predicts out of sample better than it does when the target "
    "is shuffled. A model that works does this; by itself it is not evidence of leakage. "
    "Next, check that the signal is plausible: gate_suspicious_improvement against "
    "persistence, and gate_synthetic_ar1."
)
_NO_SIGNAL = (
    "No detectable signal: the model predicts no better than it does when the target is "
    "shuffled. Check the features and the horizon."
)


@dataclass(frozen=True, slots=True, eq=False)
class SignalTestResult:
    """
    Result of the shuffled-target signal test, :func:`predictive_signal_test`.

    The test asks one question: does the model predict out of sample better than it
    does when the target is shuffled? The answer is ``has_signal``. It is a finding
    about the model, not a verdict on it: a model that works has signal, and so does a
    model that sees the future.

    Attributes
    ----------
    has_signal : bool
        True when the test found signal: ``pvalue < alpha`` for
        ``method="permutation"``, ``improvement_ratio > threshold`` for
        ``method="effect_size"``.
    pvalue : float
        Permutation p-value, ``(1 + k) / (1 + n_shuffles)``, where ``k`` counts the
        shuffles on which the model did at least as well as on the real target
        (Phipson & Smyth 2010). Computed for both methods.
    improvement_ratio : float
        ``1 - mae_model / mae_shuffled``.
    mae_model : float
        Out-of-sample MAE on the real target.
    mae_shuffled : float
        Mean out-of-sample MAE over the shuffled targets.
    method : str
        ``"permutation"`` or ``"effect_size"``: the rule that decided ``has_signal``.
    alpha : float
        Significance level of the permutation rule.
    threshold : float
        Improvement the effect-size rule requires.
    n_shuffles : int
        Number of shuffled targets used.
    details : dict
        Every other quantity: the MAE of each shuffle, the block size, the settings,
        and the bootstrap interval when one was asked for.

    See Also
    --------
    predictive_signal_test : Runs the test.
    gate_signal_verification : The same test as a gate that HALTs on signal.

    Notes
    -----
    .. versionadded:: 2.5.0
    """

    SCHEMA_VERSION: ClassVar[int] = 1

    has_signal: bool
    pvalue: float
    improvement_ratio: float
    mae_model: float
    mae_shuffled: float
    method: str
    alpha: float
    threshold: float
    n_shuffles: int
    details: dict[str, Any] = field(default_factory=dict)

    @property
    def interpretation(self) -> str:
        """What the finding means and what to check next, in one or two sentences."""
        return _SIGNAL_PRESENT if self.has_signal else _NO_SIGNAL

    def _evidence(self) -> str:
        """The numbers behind ``has_signal``, for a gate message."""
        if self.method == "permutation":
            relation = "<" if self.has_signal else ">="
            return f"p={self.pvalue:.4f} {relation} α={self.alpha}"
        relation = ">" if self.has_signal else "<="
        return f"improvement {self.improvement_ratio:.1%} {relation} {self.threshold:.1%}"

    def to_gate(self, on_signal: Literal["pass", "halt"] = "pass") -> GateResult:
        """
        Turn the finding into a gate result, for a report.

        Parameters
        ----------
        on_signal : {"pass", "halt"}, default="pass"
            What signal means for the report.

            - ``"pass"``: the gate ``predictive_signal`` is PASS when the model has
              signal and WARN when it has none. A report then says HALT only when a
              gate found something wrong.
            - ``"halt"``: the gate ``signal_verification`` is HALT when the model has
              signal and PASS when it has none, as :func:`gate_signal_verification`
              returns it.

        Returns
        -------
        GateResult
            ``metric_value`` and ``threshold`` hold the p-value and ``alpha`` for the
            permutation rule, the improvement ratio and ``threshold`` otherwise.

        Raises
        ------
        ValueError
            If ``on_signal`` is neither ``"pass"`` nor ``"halt"``.

        Notes
        -----
        No signal is WARN, not HALT, under ``"pass"``: a test with few shuffles or
        little data can miss signal that is there, and a model without signal is of
        no use but leaks nothing.
        """
        check_option("on_signal", on_signal, ("pass", "halt"))
        if self.method == "permutation":
            metric_value, threshold = self.pvalue, self.alpha
        else:
            metric_value, threshold = self.improvement_ratio, self.threshold
        details = dict(self.details)

        if on_signal == "halt":
            return self._to_halting_gate(metric_value, threshold, details)
        return GateResult(
            name="predictive_signal",
            status=GateStatus.PASS if self.has_signal else GateStatus.WARN,
            message=(
                f"Signal present ({self._evidence()})"
                if self.has_signal
                else f"No detectable signal ({self._evidence()})"
            ),
            metric_value=metric_value,
            threshold=threshold,
            details=details,
            recommendation=self.interpretation,
        )

    def _to_halting_gate(
        self, metric_value: float, threshold: float, details: dict[str, Any]
    ) -> GateResult:
        """The gate of ``gate_signal_verification``: HALT on signal, PASS without."""
        if self.method == "permutation":
            message = (
                f"Permutation test: p={self.pvalue:.4f} < α={self.alpha} (model has signal)"
                if self.has_signal
                else f"Permutation test: p={self.pvalue:.4f} >= α={self.alpha} "
                "(no significant signal)"
            )
        else:
            message = (
                f"Model beats shuffled by {self.improvement_ratio:.1%} (has signal)"
                if self.has_signal
                else f"Model improvement {self.improvement_ratio:.1%} shows no significant signal"
            )
        recommendation = (
            "Model has predictive signal. Investigate source: "
            "legitimate temporal patterns (expected for AR models) "
            "OR data leakage (check feature engineering)."
            if self.has_signal
            else "Model shows no predictive signal. Check feature relevance."
        )
        return GateResult(
            name="signal_verification",
            status=GateStatus.HALT if self.has_signal else GateStatus.PASS,
            message=message,
            metric_value=metric_value,
            threshold=threshold,
            details=details,
            recommendation=recommendation,
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable mapping of this result."""
        return result_to_dict(self)


# =============================================================================
# Stage 1: External Validation Gates
# =============================================================================


def _shuffled_target_test(
    model: SupportsFitPredict,
    X: ArrayLike,
    y: ArrayLike,
    *,
    n_shuffles: int | None,
    threshold: float,
    n_cv_splits: int,
    permutation: str,
    block_size: int | str,
    random_state: int | None,
    method: str,
    alpha: float,
    strict: bool,
    bootstrap_ci: bool,
    n_bootstrap: int,
    bootstrap_alpha: float,
    bootstrap_block_length: int | str,
    stacklevel: int,
) -> SignalTestResult:
    """Run the shuffled-target test; ``stacklevel`` points warnings at the public caller."""
    X = np.asarray(X)
    y = np.asarray(y)

    # Validate method parameter
    check_option("method", method, ("effect_size", "permutation"))

    # The gate HALTs when p < alpha, and no p-value is 0 or below
    if method == "permutation" and not alpha > 0:
        raise ValueError(f"alpha must be > 0, got {alpha}")
    require_not_nan(threshold=threshold)

    require_finite(X=X, y=y)

    # Validate shapes
    if X.shape[0] != len(y):
        raise ValueError(
            f"X and y must have same number of samples. "
            f"Got X.shape[0]={X.shape[0]}, len(y)={len(y)}"
        )

    check_option("permutation", permutation, ("iid", "block"))
    check_option_or("block_size", block_size, ("auto",), "an integer", _INTEGER)
    check_option_or(
        "bootstrap_block_length", bootstrap_block_length, ("auto",), "an integer", _INTEGER
    )

    # Set default n_shuffles based on method
    if n_shuffles is None:
        if method == "effect_size":
            n_shuffles = 5  # Fast heuristic
        else:  # permutation
            n_shuffles = 100  # Statistically rigorous

    # Handle strict mode: override n_shuffles for adequate statistical power
    effective_n_shuffles = n_shuffles
    if strict and method == "permutation":
        effective_n_shuffles = max(n_shuffles, 199)  # p-value resolution of 0.005
    if method == "permutation" and 1 / (effective_n_shuffles + 1) >= alpha:
        # The gate HALTs when p < alpha, and the smallest p-value is 1 / (n_shuffles + 1)
        smallest_n = math.floor(1 / alpha)
        if 1 / (smallest_n + 1) >= alpha:  # 1 / alpha was rounded down
            smallest_n += 1
        warnings.warn(
            f"n_shuffles={effective_n_shuffles} gives the permutation test limited statistical "
            f"power: it can never HALT at alpha={alpha}. The smallest achievable p-value is "
            f"1/{effective_n_shuffles + 1} ≈ {1 / (effective_n_shuffles + 1):.3f}, and HALT needs "
            f"p < alpha. Use n_shuffles >= {smallest_n}. See Phipson & Smyth (2010).",
            UserWarning,
            stacklevel=stacklevel,
        )

    n = len(y)
    rng = np.random.default_rng(random_state)

    # Compute block size for block permutation
    if permutation == "block":
        if block_size == "auto":
            # Kunsch (1989) recommendation: n^(1/3)
            computed_block_size = max(1, int(round(n ** (1 / 3))))
        else:
            computed_block_size = int(block_size)
            if computed_block_size < 1:
                raise ValueError(f"block_size must be >= 1, got {block_size}")
    else:
        computed_block_size = 1  # Not used for IID

    def block_permute(arr: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        """
        Block permutation: shuffle blocks to preserve local autocorrelation.

        [T1] Per Kunsch (1989): dividing data into non-overlapping blocks
        and permuting blocks preserves within-block dependence structure.
        """
        n_arr = len(arr)
        n_blocks = max(1, n_arr // computed_block_size)

        # Create block indices
        block_indices = []
        for i in range(n_blocks):
            start = i * computed_block_size
            end = min((i + 1) * computed_block_size, n_arr)
            block_indices.append(list(range(start, end)))

        # Handle remainder
        remainder_start = n_blocks * computed_block_size
        if remainder_start < n_arr:
            block_indices.append(list(range(remainder_start, n_arr)))

        # Shuffle block order
        rng.shuffle(block_indices)

        # Reconstruct permuted array
        permuted_indices = [idx for block in block_indices for idx in block]
        return arr[permuted_indices]

    # Compute out-of-sample MAE on real target using DRY helper
    result = _compute_cv_mae(model, X, y, n_cv_splits=n_cv_splits, return_errors=True)
    mae_real, errors_real = result  # type: ignore[misc]
    _require_finite_mae(mae_real)

    # Compute out-of-sample MAE on shuffled targets
    shuffled_maes: list[float] = []
    for _ in range(effective_n_shuffles):
        # Apply permutation strategy
        y_shuffled = block_permute(y, rng) if permutation == "block" else rng.permutation(y)

        # Use DRY helper (model cloning happens inside)
        shuffle_model = _clone_model(model)
        mae_shuffled = cast(
            float,
            _compute_cv_mae(shuffle_model, X, y_shuffled, n_cv_splits=n_cv_splits),
        )
        # A NaN compares as "worse than the model", and would count as evidence of signal
        _require_finite_mae(mae_shuffled, "shuffled target")
        shuffled_maes.append(mae_shuffled)

    mae_shuffled_avg = float(np.mean(shuffled_maes))

    # Improvement ratio: positive = model beats shuffled (suspicious)
    if mae_shuffled_avg > 0:
        improvement_ratio = 1 - (mae_real / mae_shuffled_avg)
    else:
        warnings.warn(
            "Shuffled target MAE is zero - model achieves perfect predictions on shuffled data. "
            "This is highly unusual and indicates a degenerate case. "
            "improvement_ratio will be 0.0 (cannot compute meaningful comparison). "
            "Check: (1) constant target values, (2) data preprocessing issues, "
            "(3) model memorization.",
            UserWarning,
            stacklevel=stacklevel,
        )
        improvement_ratio = 0.0

    # Compute p-value for permutation test mode
    # Per Phipson & Smyth (2010): p = (1 + count(shuffled <= observed)) / (1 + n)
    # A lower model MAE = better, so we count shuffled MAEs that are <= model MAE
    # (i.e., how often shuffled model does at least as well as real model)
    n_shuffled_at_least_as_good = sum(1 for s_mae in shuffled_maes if s_mae <= mae_real)
    pvalue = (1 + n_shuffled_at_least_as_good) / (1 + effective_n_shuffles)

    if method == "permutation":
        has_signal = pvalue < alpha  # the model reliably beats the shuffled targets
    else:
        has_signal = improvement_ratio > threshold

    details = {
        "signal_detected": has_signal,
        "interpretation": _SIGNAL_PRESENT if has_signal else _NO_SIGNAL,
        "mae_real": mae_real,
        "mae_shuffled_avg": mae_shuffled_avg,
        "mae_shuffled_all": shuffled_maes,
        "improvement_ratio": improvement_ratio,
        "pvalue": pvalue,
        "method": method,
        "n_shuffles": n_shuffles,
        "n_shuffles_effective": effective_n_shuffles,
        "strict": strict,
        "min_pvalue": 1 / (effective_n_shuffles + 1),
        "n_cv_splits": n_cv_splits,
        "evaluation_method": "walk_forward_cv",
        "permutation": permutation,
        "block_size": computed_block_size if permutation == "block" else None,
    }

    # Compute bootstrap CI for MAE if requested
    if bootstrap_ci and len(errors_real) >= 2:
        from temporalcv.inference.block_bootstrap_ci import bootstrap_ci_mae

        ci_result = bootstrap_ci_mae(
            errors_real,
            n_bootstrap=n_bootstrap,
            block_length=bootstrap_block_length,
            alpha=bootstrap_alpha,
            random_state=random_state,
        )
        details.update(
            {
                "ci_lower": ci_result.ci_lower,
                "ci_upper": ci_result.ci_upper,
                "ci_alpha": ci_result.alpha,
                "bootstrap_std": ci_result.std_error,
                "n_bootstrap": ci_result.n_bootstrap,
                "bootstrap_block_length": ci_result.block_length,
            }
        )

    return SignalTestResult(
        has_signal=has_signal,
        pvalue=pvalue,
        improvement_ratio=improvement_ratio,
        mae_model=mae_real,
        mae_shuffled=mae_shuffled_avg,
        method=method,
        alpha=alpha,
        threshold=threshold,
        n_shuffles=effective_n_shuffles,
        details=details,
    )


def gate_signal_verification(
    model: SupportsFitPredict,
    X: ArrayLike,
    y: ArrayLike,
    n_shuffles: int | None = None,
    threshold: float = 0.05,
    n_cv_splits: int = 3,
    permutation: Literal["iid", "block"] = "block",
    block_size: int | Literal["auto"] = "auto",
    random_state: int | None = None,
    *,
    method: Literal["effect_size", "permutation"] = "permutation",
    alpha: float = 0.05,
    strict: bool = False,
    bootstrap_ci: bool = False,
    n_bootstrap: int = 100,
    bootstrap_alpha: float = 0.05,
    bootstrap_block_length: int | Literal["auto"] = "auto",
) -> GateResult:
    """
    Signal verification test: confirm model has predictive power.

    Tests whether a model significantly outperforms a shuffled-target
    baseline. HALT indicates the model has learned signal — this could
    be legitimate temporal patterns OR data leakage.

    Interpretation:
    - HALT: Model has signal → expected of a model that works; find its source
    - PASS: Model has no detectable signal → concerning (learned nothing)

    The gate returns no other status. It cannot tell legitimate signal from leakage:
    compare with persistence (``gate_suspicious_improvement``) for that.

    This gate is a diagnostic, not a stop condition: in a report, its HALT makes the
    report HALT for a model that works. :func:`predictive_signal_test` runs the same
    test and returns the finding as ``has_signal``; its ``to_gate()`` gives a gate
    that is PASS when the model has signal.

    Parameters
    ----------
    model : SupportsFitPredict
        Model with fit(X, y) and predict(X) methods
    X : array-like of shape (n_samples, n_features)
        Feature matrix
    y : array-like of shape (n_samples,)
        Target vector
    n_shuffles : int, optional
        Number of shuffled targets to generate. Defaults depend on ``method``:

        - ``method="effect_size"``: default=5 (fast heuristic)
        - ``method="permutation"``: default=100 (statistically rigorous)

        **Power analysis** [T1]: With n permutations, the minimum achievable
        p-value is 1/(n+1), and the gate HALTs when p < ``alpha``. For alpha = 0.05,
        use n >= 20. For alpha = 0.01, use n >= 100. With fewer, the permutation test
        can never HALT, and the gate warns. See Phipson & Smyth (2010).
    threshold : float, default=0.05
        Maximum allowed improvement ratio over shuffled baseline.
        Only used when ``method="effect_size"``.
    n_cv_splits : int, default=3
        Number of walk-forward CV splits for out-of-sample evaluation.
        Uses expanding window CV to ensure proper temporal evaluation.
    permutation : {"iid", "block"}, default="block"
        Permutation strategy for null hypothesis:

        - "iid": Standard random permutation
        - "block": Block permutation that preserves local autocorrelation
          [T1] Per Kunsch (1989), Politis & Romano (1994)
    block_size : int or "auto", default="auto"
        Block size for block permutation. "auto" uses n^(1/3) per Kunsch (1989).
        Ignored if permutation="iid".
    random_state : int, optional
        Random seed for reproducibility
    method : {"effect_size", "permutation"}, default="permutation"
        Statistical method for decision:

        - "effect_size": Compare improvement ratio to threshold (fast, heuristic).
          HALT if model_mae < shuffled_mae * (1 - threshold). Default n_shuffles=5.
        - "permutation": True permutation test with p-value (rigorous).
          HALT if p-value < alpha. Default n_shuffles=100. Per Phipson & Smyth (2010),
          p-value = (1 + count(shuffled_mae <= model_mae)) / (1 + n_shuffles).
    alpha : float, default=0.05
        Significance level for permutation test. Only used when ``method="permutation"``.
    strict : bool, default=False
        If True and method="permutation", override n_shuffles to max(n_shuffles, 199)
        for p-value resolution of 0.005. Recommended for publication.
    bootstrap_ci : bool, default=False
        If True, compute block bootstrap confidence interval for MAE.
        Results added to details dict as ci_lower, ci_upper, etc.
    n_bootstrap : int, default=100
        Number of bootstrap replications for CI.
    bootstrap_alpha : float, default=0.05
        Significance level for CI (1 - alpha CI).
    bootstrap_block_length : int or "auto", default="auto"
        Block length for bootstrap. "auto" uses n^(1/3) per Kunsch (1989).

    Returns
    -------
    GateResult
        HALT if model significantly beats shuffled baseline (has signal).
        ``details["signal_detected"]`` is that finding as a boolean, and
        ``details["interpretation"]`` says what it means and what to check next.

    Notes
    -----
    .. versionchanged:: 2.5.0
       ``details`` gained ``signal_detected`` and ``interpretation``. The statuses,
       the messages and every other key are unchanged.

    **Signal Verification vs Leakage Detection**:

    This gate answers: "Does my model have predictive signal?" A HALT result
    means yes — but signal can come from legitimate temporal patterns OR
    data leakage. Use this as a diagnostic:

    - **HALT → Investigate**: Confirm signal is legitimate (e.g., AR model
      with proper lagged features) or identify leakage source
    - **PASS → Concerning**: Model learned nothing from features

    For legitimate temporal models (e.g., AR with proper lagged features),
    HALT is expected and confirms the gate is working correctly.

    **Method Selection Guide**:

    - Use ``method="permutation"`` (default) for rigorous statistical testing.
      The p-value answers: "What's the probability of seeing this result by chance?"
    - Use ``method="effect_size"`` for quick sanity checks during development.
      The effect size answers: "How much better is the model than shuffled?"

    Uses WalkForwardCV internally to compute out-of-sample MAE, avoiding
    the bias of in-sample evaluation that could mask or exaggerate leakage.

    The block permutation (default) preserves local autocorrelation structure
    per Kunsch (1989). Both schemes are valid on a persistent target, and
    conservative: where the features carry no information about the target,
    neither HALTs more often than ``alpha``. In the 2026-12-08 audit
    (cross-audit synthesis, E6: n = 200, ``Ridge``, an AR(1) target with
    coefficient up to 0.95, 1,000 replications a cell) no such cell exceeded
    the exact level, 0.0495, by more than 1.3 standard errors; under
    persistence the mean p-value was 0.70 to 0.92 and the HALT rate fell to
    1.5%. Persistence of the target is therefore not a source of false
    positives under either scheme. A HALT on honest lagged features is not a
    false positive either: lags carry signal, and the gate reports signal
    (there they HALTed in 91.5% to 100% of runs at a coefficient of 0.5 or
    more).

    Models are cloned for each shuffle to prevent state leakage from
    warm-start or incremental learning algorithms.

    Complexity: O(n_shuffles × n_cv_splits × model_fit_time)

    References
    ----------
    [T1] Kunsch, H.R. (1989). The Jackknife and the Bootstrap for General
         Stationary Observations. Annals of Statistics, 17(3), 1217-1241.
    [T1] Politis, D.N. & Romano, J.P. (1994). The Stationary Bootstrap.
         JASA, 89(428), 1303-1313.
    [T1] Phipson, B. & Smyth, G.K. (2010). Permutation P-values Should Never
         Be Zero: Calculating Exact P-values When Permutations Are Randomly
         Drawn. Statistical Applications in Genetics and Molecular Biology,
         9(1), Article 39. https://doi.org/10.2202/1544-6115.1585

    Examples
    --------
    Build an AR(1) series with a lag-1 feature so the model has genuine signal:

    >>> import numpy as np
    >>> from sklearn.linear_model import Ridge
    >>> rng = np.random.default_rng(0)
    >>> series = np.zeros(300)
    >>> for t in range(1, 300):
    ...     series[t] = 0.7 * series[t - 1] + rng.standard_normal()
    >>> X = series[:-1].reshape(-1, 1)
    >>> y = series[1:]
    >>> model = Ridge()

    Quick check during development (effect size mode):

    >>> result = gate_signal_verification(model, X, y, method="effect_size", random_state=0)
    >>> bool(np.isfinite(result.metric_value))
    True

    Rigorous testing for publication (permutation mode, default):

    >>> result = gate_signal_verification(
    ...     model, X, y, method="permutation", n_shuffles=99, random_state=0
    ... )
    >>> bool(0.0 < result.details["pvalue"] <= 1.0)
    True

    Interpreting results:

    >>> if result.status == GateStatus.HALT:
    ...     # Model has signal - could be legitimate or leakage
    ...     msg = "Model has signal - investigate source"
    ... else:
    ...     # Model has NO signal - concerning
    ...     msg = "Model learned nothing from features"
    >>> isinstance(msg, str)
    True

    See Also
    --------
    predictive_signal_test : The same test, returning ``has_signal`` and not a status.
    gate_synthetic_ar1 : Test against theoretical AR(1) bounds.
    gate_suspicious_improvement : Check for implausible improvement ratios.
    WalkForwardCV : The CV strategy used internally.
    """
    return _shuffled_target_test(
        model,
        X,
        y,
        n_shuffles=n_shuffles,
        threshold=threshold,
        n_cv_splits=n_cv_splits,
        permutation=permutation,
        block_size=block_size,
        random_state=random_state,
        method=method,
        alpha=alpha,
        strict=strict,
        bootstrap_ci=bootstrap_ci,
        n_bootstrap=n_bootstrap,
        bootstrap_alpha=bootstrap_alpha,
        bootstrap_block_length=bootstrap_block_length,
        stacklevel=3,
    ).to_gate(on_signal="halt")


def predictive_signal_test(
    model: SupportsFitPredict,
    X: ArrayLike,
    y: ArrayLike,
    *,
    n_shuffles: int | None = None,
    threshold: float = 0.05,
    n_cv_splits: int = 3,
    permutation: Literal["iid", "block"] = "block",
    block_size: int | Literal["auto"] = "auto",
    random_state: int | None = None,
    method: Literal["effect_size", "permutation"] = "permutation",
    alpha: float = 0.05,
    strict: bool = False,
    bootstrap_ci: bool = False,
    n_bootstrap: int = 100,
    bootstrap_alpha: float = 0.05,
    bootstrap_block_length: int | Literal["auto"] = "auto",
) -> SignalTestResult:
    """
    Shuffled-target signal test: does the model predict better than on a shuffled target?

    The model is scored out of sample by walk-forward cross-validation, once on the
    target and once on each of ``n_shuffles`` shuffled copies of it. If it does
    reliably better on the real target, it has signal.

    This is the test inside :func:`gate_signal_verification`, with the same
    arguments and the same numbers. The gate reports signal as HALT; this function
    reports it as ``has_signal`` and leaves the meaning to the caller. Signal is
    expected of a model that works, and a model that sees the future has it too:
    the test cannot tell the two apart. Compare with persistence
    (``gate_suspicious_improvement``) for that.

    Parameters
    ----------
    model : SupportsFitPredict
        Model with ``fit(X, y)`` and ``predict(X)``. Each fit uses a fresh copy; the
        object passed in is not fitted.
    X : array-like of shape (n_samples, n_features)
        Feature matrix.
    y : array-like of shape (n_samples,)
        Target vector.
    n_shuffles : int, optional
        Number of shuffled targets. Default 100 for ``method="permutation"`` and 5
        for ``method="effect_size"``. The smallest p-value is ``1 / (n_shuffles + 1)``,
        so ``alpha=0.05`` needs at least 20 shuffles (Phipson & Smyth 2010); with
        fewer, the test warns that it cannot find signal.
    threshold : float, default=0.05
        Improvement over the shuffled targets that ``method="effect_size"`` requires.
    n_cv_splits : int, default=3
        Number of expanding walk-forward splits.
    permutation : {"iid", "block"}, default="block"
        How the target is shuffled. ``"block"`` permutes blocks of consecutive rows,
        which keeps the dependence inside a block (Künsch 1989). ``"iid"`` permutes
        single rows.
    block_size : int or "auto", default="auto"
        Rows per block for ``permutation="block"``; ``"auto"`` is ``n ** (1/3)``,
        rounded.
    random_state : int, optional
        Seed of the shuffles.
    method : {"effect_size", "permutation"}, default="permutation"
        The rule for ``has_signal``: ``pvalue < alpha`` for ``"permutation"``,
        ``improvement_ratio > threshold`` for ``"effect_size"``.
    alpha : float, default=0.05
        Significance level of the permutation rule.
    strict : bool, default=False
        With ``method="permutation"``, use at least 199 shuffles.
    bootstrap_ci : bool, default=False
        Add a block-bootstrap confidence interval for the model's MAE to ``details``.
    n_bootstrap : int, default=100
        Bootstrap replications for that interval.
    bootstrap_alpha : float, default=0.05
        One minus its confidence level.
    bootstrap_block_length : int or "auto", default="auto"
        Its block length; ``"auto"`` is ``n ** (1/3)``.

    Returns
    -------
    SignalTestResult
        ``has_signal``, the p-value, the improvement ratio, both MAEs and the
        details. ``result.to_gate()`` turns it into a gate result for ``run_gates``.

    Raises
    ------
    ValueError
        If an option is not one of its accepted values, if ``X`` and ``y`` differ in
        length or hold non-finite values, if ``alpha`` is not positive, or if the
        model returns non-finite predictions.
    TypeError
        If the model can be neither cloned nor deep-copied.

    See Also
    --------
    gate_signal_verification : The same test as a gate that HALTs on signal.
    gate_suspicious_improvement : Is the gain over a baseline plausible?
    run_gates : Aggregates gate results into a report.

    Notes
    -----
    .. versionadded:: 2.5.0

    References
    ----------
    Künsch, H.R. (1989). The Jackknife and the Bootstrap for General Stationary
    Observations. Annals of Statistics, 17(3), 1217-1241.

    Phipson, B. & Smyth, G.K. (2010). Permutation P-values Should Never Be Zero.
    Statistical Applications in Genetics and Molecular Biology, 9(1), Article 39.

    Examples
    --------
    An AR(1) series and its first lag as the feature, so the model has signal:

    >>> import numpy as np
    >>> from sklearn.linear_model import Ridge
    >>> from temporalcv.gates import predictive_signal_test, run_gates
    >>> rng = np.random.default_rng(0)
    >>> series = np.zeros(300)
    >>> for t in range(1, 300):
    ...     series[t] = 0.7 * series[t - 1] + rng.standard_normal()
    >>> X, y = series[:-1].reshape(-1, 1), series[1:]
    >>> result = predictive_signal_test(Ridge(), X, y, n_shuffles=99, random_state=0)
    >>> result.has_signal
    True
    >>> result.pvalue
    0.01

    In a report, signal is a pass:

    >>> run_gates([result.to_gate()]).status
    'PASS'
    >>> result.to_gate(on_signal="halt").status.name
    'HALT'
    """
    return _shuffled_target_test(
        model,
        X,
        y,
        n_shuffles=n_shuffles,
        threshold=threshold,
        n_cv_splits=n_cv_splits,
        permutation=permutation,
        block_size=block_size,
        random_state=random_state,
        method=method,
        alpha=alpha,
        strict=strict,
        bootstrap_ci=bootstrap_ci,
        n_bootstrap=n_bootstrap,
        bootstrap_alpha=bootstrap_alpha,
        bootstrap_block_length=bootstrap_block_length,
        stacklevel=3,
    )


def gate_synthetic_ar1(
    model: SupportsFitPredict,
    phi: float = 0.95,
    sigma: float = 1.0,
    n_samples: int = 500,
    n_lags: int = 5,
    tolerance: float = 1.5,
    n_cv_splits: int = 3,
    random_state: int | None = None,
    *,
    bootstrap_ci: bool = False,
    n_bootstrap: int = 100,
    bootstrap_alpha: float = 0.05,
    bootstrap_block_length: int | Literal["auto"] = "auto",
) -> GateResult:
    """
    Synthetic AR(1) test: theoretical bound verification.

    Test model on synthetic AR(1) process where optimal forecast is
    phi * y_{t-1}. Model MAE should not significantly beat theoretical optimum.

    For AR(1): y_t = phi * y_{t-1} + sigma * epsilon_t

    Theoretical optimal 1-step MAE = sigma * sqrt(2/pi) ≈ 0.798 * sigma

    Parameters
    ----------
    model : SupportsFitPredict
        Model with fit(X, y) and predict(X) methods
    phi : float, default=0.95
        AR(1) coefficient (persistence parameter). Must be in (-1, 1) for
        stationarity.
    sigma : float, default=1.0
        Innovation standard deviation
    n_samples : int, default=500
        Number of samples to generate. Must be > n_lags.
    n_lags : int, default=5
        Number of lagged features to create
    tolerance : float, default=1.5
        How much better model can be than theoretical optimum.
        ratio < 1/tolerance triggers HALT.
    n_cv_splits : int, default=3
        Number of walk-forward CV splits for out-of-sample evaluation.
    random_state : int, optional
        Random seed for reproducibility
    bootstrap_ci : bool, default=False
        If True, compute block bootstrap confidence interval for MAE.
        Results added to details dict as ci_lower, ci_upper, etc.
    n_bootstrap : int, default=100
        Number of bootstrap replications for CI.
    bootstrap_alpha : float, default=0.05
        Significance level for CI (1 - alpha CI).
    bootstrap_block_length : int or "auto", default="auto"
        Block length for bootstrap. "auto" uses n^(1/3) per Kunsch (1989).

    Returns
    -------
    GateResult
        HALT if model beats theoretical bound by too much

    Raises
    ------
    ValueError
        If phi is not in (-1, 1) (non-stationary) or n_samples <= n_lags.

    Notes
    -----
    If a model significantly beats the theoretical optimum on AR(1) data,
    it's likely exploiting lookahead bias or has implementation bugs.

    Uses WalkForwardCV internally to compute out-of-sample MAE, avoiding
    in-sample evaluation bias.

    Complexity: O(n_cv_splits × model_fit_time)

    See Also
    --------
    gate_signal_verification : Signal verification via permutation test.
    gate_theoretical_bounds : Test against an autoregression fitted to real data.
    """
    require_finite(sigma=sigma)
    require_not_nan(tolerance=tolerance)

    # Validate phi for stationarity
    check_option_or(
        "bootstrap_block_length", bootstrap_block_length, ("auto",), "an integer", _INTEGER
    )
    if not (-1 < phi < 1):
        raise ValueError(
            f"phi must be in (-1, 1) for stationarity. Got phi={phi}. "
            f"Values outside this range produce non-stationary or explosive series."
        )

    # Validate n_samples > n_lags
    if n_samples <= n_lags:
        raise ValueError(
            f"n_samples must be > n_lags to have data for prediction. "
            f"Got n_samples={n_samples}, n_lags={n_lags}."
        )

    rng = np.random.default_rng(random_state)

    # Generate AR(1) process
    y_full = np.zeros(n_samples + n_lags)
    y_full[0] = rng.normal(0, sigma / np.sqrt(1 - phi**2))  # Stationary initialization

    for t in range(1, len(y_full)):
        y_full[t] = phi * y_full[t - 1] + sigma * rng.normal()

    # Create lagged features (proper temporal alignment)
    y = y_full[n_lags:]  # Target: y_t
    X = np.column_stack([y_full[n_lags - lag : -lag] for lag in range(1, n_lags + 1)])

    len(y)

    # Compute out-of-sample MAE using DRY helper
    result = _compute_cv_mae(model, X, y, n_cv_splits=n_cv_splits, return_errors=True)
    model_mae, errors_arr = result  # type: ignore[misc]
    _require_finite_mae(model_mae)

    # Theoretical optimal MAE for AR(1) 1-step forecast
    # Optimal predictor is phi * y_{t-1}, error is sigma * epsilon
    # MAE of N(0, sigma) = sigma * sqrt(2/pi)
    theoretical_mae = sigma * np.sqrt(2 / np.pi)

    ratio = model_mae / theoretical_mae

    details = {
        "model_mae": model_mae,
        "theoretical_mae": theoretical_mae,
        "phi": phi,
        "sigma": sigma,
        "n_samples": n_samples,
        "n_lags": n_lags,
        "n_cv_splits": n_cv_splits,
        "evaluation_method": "walk_forward_cv",
    }

    # Compute bootstrap CI for MAE if requested
    if bootstrap_ci and len(errors_arr) >= 2:
        from temporalcv.inference.block_bootstrap_ci import bootstrap_ci_mae

        ci_result = bootstrap_ci_mae(
            errors_arr,
            n_bootstrap=n_bootstrap,
            block_length=bootstrap_block_length,
            alpha=bootstrap_alpha,
            random_state=random_state,
        )
        details.update(
            {
                "ci_lower": ci_result.ci_lower,
                "ci_upper": ci_result.ci_upper,
                "ci_alpha": ci_result.alpha,
                "bootstrap_std": ci_result.std_error,
                "n_bootstrap": ci_result.n_bootstrap,
                "bootstrap_block_length": ci_result.block_length,
            }
        )

    if ratio < 1 / tolerance:
        return GateResult(
            name="synthetic_ar1",
            status=GateStatus.HALT,
            message=f"Model MAE {model_mae:.4f} << theoretical {theoretical_mae:.4f} (ratio={ratio:.2f})",
            metric_value=ratio,
            threshold=1 / tolerance,
            details=details,
            recommendation="Model beats theoretical optimum. Check for lookahead bias.",
        )

    return GateResult(
        name="synthetic_ar1",
        status=GateStatus.PASS,
        message=f"Model MAE ratio {ratio:.2f} is within bounds",
        metric_value=ratio,
        threshold=1 / tolerance,
        details=details,
    )


# =============================================================================
# Stage 2: Internal Validation Gates
# =============================================================================


_IMPROVEMENT_METRICS = ("MAE", "RMSE", "MSE")


def _own_past_improvement(actuals: np.ndarray, horizon: int, metric: str) -> dict[str, Any]:
    """
    Estimate what a forecast from a series' own past gains over persistence.

    An autoregression is fitted to ``actuals``: ``y[t]`` on a constant and
    ``y[t - horizon], ..., y[t - horizon - p + 1]``, the order ``p`` by AIC from 0 to
    ``min(10, (n - horizon) // 10)``. Its residuals stand for the errors of the best
    forecast that uses only the series' own past, and ``y[t] - y[t - horizon]`` are
    the errors of persistence on the same rows. The expected improvement is
    ``1 - metric(residuals) / metric(persistence errors)``, and not below 0.

    For a stationary AR(1) with coefficient ``phi`` at ``horizon=1`` the value tends
    to ``1 - sqrt((1 + phi) / 2)`` for MAE and RMSE: 0.293 at ``phi = 0`` and 0.025
    at ``phi = 0.9``.

    Parameters
    ----------
    actuals : np.ndarray
        One-dimensional, finite, at least ``30 + horizon`` values.
    horizon : int
        Forecast horizon of the persistence baseline, at least 1.
    metric : str
        ``"MAE"``, ``"RMSE"`` or ``"MSE"``.

    Returns
    -------
    dict
        ``expected_improvement``, ``ar_order``, ``lag_autocorrelation`` (at lag
        ``horizon``) and ``n_actuals``.

    Raises
    ------
    ValueError
        If persistence has no error on ``actuals`` (a constant series).

    Examples
    --------
    >>> noise = np.random.default_rng(0).standard_normal(2000)
    >>> estimate = _own_past_improvement(noise, horizon=1, metric="RMSE")
    >>> round(estimate["expected_improvement"], 3), estimate["ar_order"]
    (0.296, 0)
    """
    n = len(actuals)
    order = _ar_order_by_aic(actuals, max_order=min(10, (n - horizon) // 10), horizon=horizon)
    errors = _autoregression(actuals, order, horizon)[2]
    # The residuals start at row order + horizon - 1; persistence needs row horizon
    start = max(order, 1) + horizon - 1
    errors = errors[len(errors) - (n - start) :]
    persistence = actuals[start:] - actuals[start - horizon : n - horizon]
    if not np.any(persistence):
        raise ValueError(
            "actuals does not change from row to row, so persistence has no error on it "
            "and an improvement over persistence is not defined"
        )
    if metric == "MAE":
        ratio = float(np.mean(np.abs(errors)) / np.mean(np.abs(persistence)))
    else:
        ratio = float(np.mean(errors**2) / np.mean(persistence**2))
        ratio = math.sqrt(ratio) if metric == "RMSE" else ratio
    acf = _compute_acf(actuals, max_lag=horizon)
    return {
        "expected_improvement": min(1.0, max(0.0, 1.0 - ratio)),
        "ar_order": order,
        "lag_autocorrelation": float(acf[horizon - 1]) if len(acf) >= horizon else 0.0,
        "n_actuals": n,
    }


def gate_suspicious_improvement(
    model_metric: float,
    baseline_metric: float,
    threshold: float = 0.20,
    warn_threshold: float = 0.10,
    metric_name: str = "MAE",
    *,
    actuals: ArrayLike | None = None,
    horizon: int = 1,
) -> GateResult:
    """
    Check for suspiciously large improvement over baseline.

    A model that beats the persistence forecast by much more than the series
    allows may have seen the outcome. How much a series allows depends on its
    persistence. On a random walk persistence is the best forecast from the
    series' own past, and a model 20% better is suspicious. On a series with
    little persistence a correct model beats persistence by a wide margin: the
    conditional mean of an AR(1) with coefficient ``phi`` improves on it by
    ``1 - sqrt((1 + phi) / 2)``, which is 29% at ``phi = 0``, 19% at 0.3, 13%
    at 0.5 and 3% at 0.9.

    **Pass** ``actuals`` **unless the series is close to a random walk.** With
    it, the gate estimates from the series what a forecast from its own past
    gains over persistence, and measures the model against that forecast.
    Without it, the gate compares the improvement with ``threshold`` directly:
    a rule calibrated on one series with lag-1 autocorrelation above 0.99, which
    HALTs a correct model whenever the autocorrelation is below about 0.28.

    Parameters
    ----------
    model_metric : float
        Model's error metric (lower is better)
    baseline_metric : float
        Error metric of the persistence forecast ``y[t - horizon]`` on the same rows
    threshold : float, default=0.20
        HALT above this. Without ``actuals``: the improvement
        ``1 - model_metric / baseline_metric``. With ``actuals``: the improvement
        over the forecast from the series' own past (see Notes).
    warn_threshold : float, default=0.10
        WARN above this, in the same terms as ``threshold``
    metric_name : str, default="MAE"
        Name of metric for messages. With ``actuals`` it also selects how the
        expected improvement is computed, and must be ``"MAE"``, ``"RMSE"`` or
        ``"MSE"`` in any case of letters.
    actuals : ArrayLike, optional
        The observed series, consecutive in time: the test period's outcomes, or
        a longer stretch that includes them. At least ``30 + horizon`` values.
        Keyword-only.

        .. versionadded:: 2.6.0
    horizon : int, default=1
        Forecast horizon of the persistence baseline. Used with ``actuals``
        only. Keyword-only.

        .. versionadded:: 2.6.0

    Returns
    -------
    GateResult
        HALT if the improvement exceeds the HALT level, WARN if it exceeds the
        WARN level, SKIP if ``baseline_metric`` is not positive.
        ``metric_value`` is the improvement over the baseline. With ``actuals``,
        ``details`` also holds ``expected_improvement``, ``halt_above`` and
        ``warn_above`` (the two levels, as improvements over the baseline),
        ``improvement_beyond_expected``, ``ar_order``, ``lag_autocorrelation``,
        ``horizon`` and ``n_actuals``.

    Raises
    ------
    ValueError
        If a metric is not finite or a threshold is NaN. With ``actuals``: if it
        is not one-dimensional and finite, has fewer than ``30 + horizon``
        values or does not change, if ``horizon`` is not a positive integer, or
        if ``metric_name`` is not MAE, RMSE or MSE. If ``horizon`` is given
        without ``actuals``.

    Notes
    -----
    With ``actuals`` the gate fits an autoregression to the series (order by
    AIC, up to 10 lags) and takes ``expected_improvement``, ``E``, as one minus
    the ratio of the metric of its residuals to the metric of the persistence
    errors ``y[t] - y[t - horizon]``. The error of the forecast from the
    series' own past is then estimated as ``baseline_metric * (1 - E)``, and the
    gate HALTs when the model's error is more than ``threshold`` below it::

        model_metric < baseline_metric * (1 - E) * (1 - threshold)

    which is an improvement over the baseline above
    ``halt_above = 1 - (1 - E) * (1 - threshold)``. With ``E = 0``, a random
    walk, this is the rule without ``actuals``.

    The improvement is ``1 - model_metric / baseline_metric``, so 0.20 means a
    baseline error more than 1.25 times the model's.

    The autoregression sees 10 lags at most. For a series with a longer season,
    persistence is the wrong baseline: use the seasonal naive forecast.

    How often the gate HALTs the conditional mean of an AR(1), the best
    forecast there is, in 4,000 series of 500 rows per coefficient
    (``docs/audits/evidence_2.6.0/gates/suspicious_improvement_oracle.py``):

    ===========  ===============  ============
    Coefficient  without actuals  with actuals
    ===========  ===============  ============
    0.0          100.0%           0.0%
    0.3          37.4%            0.0%
    0.5          0.0% (WARN 99%)  0.0%
    0.9          0.0%             0.0%
    ===========  ===============  ============

    With ``actuals`` it was not WARN in any of them either. A forecast with half
    its weight on the outcome was HALTed in every series, with and without.

    .. versionchanged:: 2.6.0
       ``actuals`` and ``horizon`` are new. A call without ``actuals`` gives the
       results of 2.5.0.

    Examples
    --------
    White noise: the mean forecast is correct and 29% better than persistence.

    >>> import numpy as np
    >>> y = np.random.default_rng(0).standard_normal(500)
    >>> model_mae = float(np.mean(np.abs(y[1:] - 0.0)))
    >>> persistence_mae = float(np.mean(np.abs(y[1:] - y[:-1])))
    >>> gate_suspicious_improvement(model_mae, persistence_mae).status.name
    'HALT'
    >>> informed = gate_suspicious_improvement(model_mae, persistence_mae, actuals=y)
    >>> informed.status.name
    'PASS'
    >>> round(informed.details["expected_improvement"], 2), round(informed.threshold, 2)
    (0.3, 0.44)

    See Also
    --------
    gate_signal_verification : Tests whether the model has any signal.
    gate_theoretical_bounds : Check against the bound of a fitted autoregression.
    """
    require_finite(model_metric=model_metric, baseline_metric=baseline_metric)
    require_not_nan(threshold=threshold, warn_threshold=warn_threshold)
    series = _validated_actuals(actuals, horizon, metric_name)

    if baseline_metric <= 0:
        return GateResult(
            name="suspicious_improvement",
            status=GateStatus.SKIP,
            message="Baseline metric is zero or negative",
            details={"model_metric": model_metric, "baseline_metric": baseline_metric},
        )

    # Improvement ratio: higher = model is better
    improvement = 1 - (model_metric / baseline_metric)

    details: dict[str, Any] = {
        f"model_{metric_name.lower()}": model_metric,
        f"baseline_{metric_name.lower()}": baseline_metric,
        "improvement_ratio": improvement,
    }
    if series is not None:
        return _improvement_against_own_past(
            improvement, threshold, warn_threshold, details, series, horizon, metric_name
        )

    random_walk_note = (
        " The threshold assumes a series close to a random walk, where persistence is "
        "nearly the best forecast from the series' own past. On a series with less "
        "persistence a correct model improves more: pass actuals= to allow for it."
    )
    if improvement > threshold:
        return GateResult(
            name="suspicious_improvement",
            status=GateStatus.HALT,
            message=f"Model {improvement:.1%} better than baseline (max: {threshold:.0%})",
            metric_value=improvement,
            threshold=threshold,
            details=details,
            recommendation=(
                "Check that the baseline is the persistence forecast, then leave features out "
                "one at a time to find one that could not be known when the forecast was made."
                + random_walk_note
            ),
        )

    if improvement > warn_threshold:
        return GateResult(
            name="suspicious_improvement",
            status=GateStatus.WARN,
            message=f"Model {improvement:.1%} better than baseline - verify carefully",
            metric_value=improvement,
            threshold=warn_threshold,
            details=details,
            recommendation="Verify with external validation before trusting." + random_walk_note,
        )

    return GateResult(
        name="suspicious_improvement",
        status=GateStatus.PASS,
        message=f"Improvement {improvement:.1%} is reasonable",
        metric_value=improvement,
        threshold=threshold,
        details=details,
    )


def _validated_actuals(
    actuals: ArrayLike | None, horizon: int, metric_name: str
) -> np.ndarray | None:
    """
    Check the series arguments of ``gate_suspicious_improvement``; return the series.

    Returns ``None`` when ``actuals`` is ``None``. Raises ``ValueError`` for a
    ``horizon`` that is not a positive integer or is given without ``actuals``, for
    a series that is not one-dimensional, finite and at least ``30 + horizon`` long,
    and for a ``metric_name`` other than MAE, RMSE or MSE when a series is given.

    Examples
    --------
    >>> _validated_actuals(None, 1, "MAPE") is None
    True
    >>> _validated_actuals(np.arange(40.0), 1, "mae").shape
    (40,)
    """
    horizon = _require_integer("horizon", horizon)
    if horizon < 1:
        raise ValueError(f"horizon must be >= 1, got {horizon}")
    if actuals is None:
        if horizon != 1:
            raise ValueError(
                f"horizon={horizon} has an effect only together with actuals; pass the series"
            )
        return None
    series = np.asarray(actuals, dtype=np.float64)
    require_finite(actuals=series)
    if series.ndim != 1:
        raise ValueError(f"actuals must be one-dimensional, got shape {series.shape}")
    if len(series) < 30 + horizon:
        raise ValueError(
            f"actuals needs at least 30 + horizon = {30 + horizon} values to estimate the "
            f"persistence of the series, got {len(series)}"
        )
    if metric_name.upper() not in _IMPROVEMENT_METRICS:
        raise ValueError(
            f"with actuals, metric_name must be one of {_IMPROVEMENT_METRICS} (the expected "
            f"improvement depends on the metric), got {metric_name!r}"
        )
    return series


def _improvement_against_own_past(
    improvement: float,
    threshold: float,
    warn_threshold: float,
    details: dict[str, Any],
    actuals: np.ndarray,
    horizon: int,
    metric_name: str,
) -> GateResult:
    """
    Judge an improvement over persistence against the forecast from the series' own past.

    ``expected`` is the improvement of that forecast (``_own_past_improvement``). The
    model HALTs when its error is more than ``threshold`` below that forecast's error,
    which is an improvement over the baseline above ``1 - (1 - expected) * (1 - threshold)``.

    Examples
    --------
    >>> noise = np.random.default_rng(0).standard_normal(500)
    >>> result = _improvement_against_own_past(0.30, 0.20, 0.10, {}, noise, 1, "MAE")
    >>> result.status.name, round(result.details["halt_above"], 2)
    ('PASS', 0.44)
    """
    estimate = _own_past_improvement(actuals, horizon, metric_name.upper())
    expected = estimate["expected_improvement"]
    remaining = 1.0 - expected
    if remaining > 0:
        halt_above = 1.0 - remaining * (1.0 - threshold)
        warn_above = 1.0 - remaining * (1.0 - warn_threshold)
        beyond = 1.0 - (1.0 - improvement) / remaining
    else:
        # The autoregression fits the series exactly: no error is left to improve on
        halt_above = warn_above = 1.0
        beyond = 0.0
    details = {
        **details,
        **estimate,
        "horizon": horizon,
        "halt_above": halt_above,
        "warn_above": warn_above,
        "improvement_beyond_expected": beyond,
    }
    expectation = (
        f"a forecast from the series' own past is expected to be {expected:.1%} better "
        f"than persistence"
    )
    if improvement > halt_above:
        return GateResult(
            name="suspicious_improvement",
            status=GateStatus.HALT,
            message=(
                f"Model {improvement:.1%} better than baseline (max: {halt_above:.1%}; "
                f"{expectation})"
            ),
            metric_value=improvement,
            threshold=halt_above,
            details=details,
            recommendation=(
                "Check that the baseline is the persistence forecast, then leave features out "
                "one at a time to find one that could not be known when the forecast was made."
            ),
        )
    if improvement > warn_above:
        return GateResult(
            name="suspicious_improvement",
            status=GateStatus.WARN,
            message=(
                f"Model {improvement:.1%} better than baseline - verify carefully "
                f"(WARN above {warn_above:.1%}; {expectation})"
            ),
            metric_value=improvement,
            threshold=warn_above,
            details=details,
            recommendation="Verify with external validation before trusting.",
        )
    return GateResult(
        name="suspicious_improvement",
        status=GateStatus.PASS,
        message=f"Improvement {improvement:.1%} is reasonable ({expectation})",
        metric_value=improvement,
        threshold=halt_above,
        details=details,
    )


def _require_integer(name: str, value: object) -> int:
    """
    Return ``value`` as an ``int``, or raise ``ValueError`` naming ``name``.

    A boolean, a float (NaN and infinity included), a string and ``None`` are refused.
    NumPy integers are accepted, because indices taken from a split have that type.

    Examples
    --------
    >>> _require_integer("horizon", 3)
    3
    >>> _require_integer("horizon", 2.5)
    Traceback (most recent call last):
        ...
    ValueError: horizon must be an integer, got 2.5
    """
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    return int(value)


def gate_temporal_boundary(
    train_end_idx: int,
    test_start_idx: int,
    horizon: int,
    extra_gap: int = 0,
) -> GateResult:
    """
    Verify temporal boundary enforcement.

    Ensures proper separation between training end and test start for h-step forecasts.

    Parameters
    ----------
    train_end_idx : int
        Last index of training data (inclusive)
    test_start_idx : int
        First index of test data
    horizon : int
        Forecast horizon (h)
    extra_gap : int, default=0
        Additional separation beyond horizon requirement

    Returns
    -------
    GateResult
        HALT if temporal boundary is violated

    Raises
    ------
    ValueError
        If any of the four values is not an integer, if ``horizon < 1``, or if
        ``extra_gap < 0``. The splitters refuse the same values. A negative extra
        gap would cancel the horizon, and the gate would pass adjacent folds.

    Notes
    -----
    For h-step ahead forecasting, at least h rows are left out between the last
    training observation and the first test observation.

    Required: test_start_idx - train_end_idx - 1 >= horizon + extra_gap

    A test block that starts at or before ``train_end_idx`` is a HALT, not an
    error: it is the violation that the gate reports.

    Examples
    --------
    >>> gate_temporal_boundary(train_end_idx=99, test_start_idx=105, horizon=5).status.name
    'PASS'
    >>> gate_temporal_boundary(train_end_idx=99, test_start_idx=100, horizon=5).status.name
    'HALT'
    >>> gate_temporal_boundary(train_end_idx=99, test_start_idx=100, horizon=5, extra_gap=-5)
    Traceback (most recent call last):
        ...
    ValueError: extra_gap must be >= 0, got -5

    See Also
    --------
    WalkForwardCV : CV class that enforces separation automatically.
    """
    train_end_idx = _require_integer("train_end_idx", train_end_idx)
    test_start_idx = _require_integer("test_start_idx", test_start_idx)
    horizon = _require_integer("horizon", horizon)
    extra_gap = _require_integer("extra_gap", extra_gap)
    if horizon < 1:
        raise ValueError(f"horizon must be >= 1, got {horizon}")
    if extra_gap < 0:
        raise ValueError(f"extra_gap must be >= 0, got {extra_gap}")

    required_gap = horizon + extra_gap
    actual_gap = test_start_idx - train_end_idx - 1

    details = {
        "train_end_idx": train_end_idx,
        "test_start_idx": test_start_idx,
        "horizon": horizon,
        "extra_gap": extra_gap,
        "required_gap": required_gap,
        "actual_gap": actual_gap,
    }

    if actual_gap < required_gap:
        return GateResult(
            name="temporal_boundary",
            status=GateStatus.HALT,
            message=f"Gap {actual_gap} < required {required_gap} for h={horizon}",
            metric_value=actual_gap,
            threshold=required_gap,
            details=details,
            recommendation=f"Increase separation between train and test. Need {required_gap - actual_gap} more periods.",
        )

    return GateResult(
        name="temporal_boundary",
        status=GateStatus.PASS,
        message=f"Gap {actual_gap} >= required {required_gap}",
        metric_value=actual_gap,
        threshold=required_gap,
        details=details,
    )


# =============================================================================
# Residual Diagnostics Gate
# =============================================================================


def _compute_acf(x: np.ndarray, max_lag: int) -> np.ndarray:
    """
    Compute sample autocorrelation function (ACF) for lags 1 to max_lag.

    Parameters
    ----------
    x : np.ndarray
        Time series (residuals), assumed to be centered
    max_lag : int
        Maximum lag to compute

    Returns
    -------
    np.ndarray
        ACF values for lags 1, 2, ..., max_lag

    Knowledge Tier: [T1] Standard ACF formula (Box-Jenkins)
    """
    n = len(x)
    x = x - np.mean(x)  # Center the series
    gamma_0 = np.sum(x**2) / n  # Variance (lag 0 autocovariance)

    if gamma_0 == 0:
        # Constant residuals → no autocorrelation
        return cast(np.ndarray, np.zeros(max_lag))

    acf_values = np.zeros(max_lag)
    for k in range(1, max_lag + 1):
        gamma_k = np.sum(x[k:] * x[:-k]) / n
        acf_values[k - 1] = gamma_k / gamma_0

    return cast(np.ndarray, acf_values)


def _ljung_box_test(residuals: np.ndarray, max_lag: int) -> tuple[float, float]:
    """
    Ljung-Box test for autocorrelation in residuals.

    Implements the Ljung-Box Q statistic [T1]:
        Q = n(n+2) Σ_{k=1}^{m} ρ_k² / (n-k)

    Under H₀ (no autocorrelation), Q ~ χ²(m).

    Parameters
    ----------
    residuals : np.ndarray
        Model residuals
    max_lag : int
        Number of lags to test

    Returns
    -------
    tuple[float, float]
        (Q statistic, p-value)

    Knowledge Tier: [T1] Ljung & Box (1978). Biometrika 65(2), 297-303.
    """
    from scipy import stats

    n = len(residuals)
    if n <= max_lag:
        # Not enough data for test
        return 0.0, 1.0

    acf = _compute_acf(residuals, max_lag)

    # Ljung-Box Q statistic
    # Q = n(n+2) Σ ρ_k² / (n-k) for k=1 to max_lag
    Q = 0.0
    for k in range(1, max_lag + 1):
        Q += (acf[k - 1] ** 2) / (n - k)
    Q *= n * (n + 2)

    # P-value from chi-squared distribution with max_lag degrees of freedom
    p_value = 1.0 - stats.chi2.cdf(Q, df=max_lag)

    return float(Q), float(p_value)


def _autoregression(
    x: np.ndarray, order: int, horizon: int = 1
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Regress ``x[t]`` on a constant and ``order`` earlier values by least squares.

    The earlier values are ``x[t - horizon], ..., x[t - horizon - order + 1]``: with
    ``horizon=1`` the ``order`` previous values, and with a longer horizon the values a
    forecast made ``horizon`` steps ahead can use.

    Returns the design matrix, the coefficients (the intercept first) and the
    residuals of the regression. The first ``order + horizon - 1`` values of ``x``
    serve as lags only.

    Examples
    --------
    >>> design, coefficients, errors = _autoregression(np.array([1.0, 3.0, 7.0, 15.0]), 1)
    >>> design.shape, [round(float(c), 6) for c in coefficients]
    ((3, 2), [1.0, 2.0])
    >>> _autoregression(np.arange(8.0), order=1, horizon=3)[0].shape
    (5, 2)
    """
    n = len(x)
    start = order + horizon - 1
    lags = [x[order - lag : n - lag - horizon + 1] for lag in range(1, order + 1)]
    design = np.column_stack([np.ones(n - start), *lags])
    coefficients = np.linalg.lstsq(design, x[start:], rcond=None)[0]
    return design, coefficients, x[start:] - design @ coefficients


def _ar_order_by_aic(x: np.ndarray, max_order: int, horizon: int = 1) -> int:
    """
    Return the autoregressive order from 0 to ``max_order`` with the lowest AIC.

    Every order is fitted to the same rows, ``x[max_order + horizon - 1:]``, so the
    values are comparable; with ``horizon=1`` that is the rule of ``select_lag_aic``,
    which gives the same order. AIC is ``m * log(SSR / m) + 2 * (order + 1)`` for
    ``m`` rows. The lowest order wins a tie, and an order that fits the rows exactly
    is returned at once. ``horizon`` has the meaning it has in ``_autoregression``.

    Examples
    --------
    >>> rng = np.random.default_rng(0)
    >>> shocks = rng.standard_normal(500)
    >>> x = np.zeros(500)
    >>> for t in range(2, 500):
    ...     x[t] = 0.5 * x[t - 1] + 0.3 * x[t - 2] + shocks[t]
    >>> _ar_order_by_aic(x, max_order=6)
    2
    """
    start = max_order + horizon - 1
    rows = len(x) - start
    best_order, best_aic = 0, math.inf
    for order in range(max_order + 1):
        columns = [np.ones(rows)] + [
            x[max_order - lag : len(x) - lag - horizon + 1] for lag in range(1, order + 1)
        ]
        design = np.column_stack(columns)
        target = x[start:]
        errors = target - design @ np.linalg.lstsq(design, target, rcond=None)[0]
        sum_of_squares = float(errors @ errors)
        if sum_of_squares <= 0:
            return order
        aic = rows * math.log(sum_of_squares / rows) + 2 * (order + 1)
        if aic < best_aic:
            best_order, best_aic = order, aic
    return best_order


def _mean_zero_test(residuals: np.ndarray, max_order: int) -> dict[str, Any]:
    """
    Test that the mean of ``residuals`` is zero, allowing for autocorrelation.

    The residuals are regressed on a constant and their first ``p`` lags,
    ``e[t] = c + a_1 e[t-1] + ... + a_p e[t-p] + u[t]``, with ``p`` chosen by AIC
    from 0 to ``max_order`` (``_ar_order_by_aic``). The mean of a stationary
    autoregression is ``c / (1 - a_1 - ... - a_p)``, so the mean is zero exactly
    when ``c`` is zero, and the test is the t test of the intercept. The errors
    ``u`` of that regression are not autocorrelated when the order is adequate,
    which is what the t test needs. With ``p = 0`` it is the one-sample t test.

    Parameters
    ----------
    residuals : np.ndarray
        One-dimensional, finite.
    max_order : int
        Largest autoregressive order tried.

    Returns
    -------
    dict
        ``statistic`` (the t statistic of the intercept), ``p_value`` (two-sided,
        Student's t), ``ar_order`` (the order chosen), ``degrees_of_freedom``, and
        ``method``. Constant residuals have no spread to test against: the p-value
        is 1 when they are all zero and 0 otherwise, and ``ar_order`` is 0.

    Examples
    --------
    >>> rng = np.random.default_rng(0)
    >>> shocks = rng.standard_normal(400)
    >>> persistent = np.zeros(400)
    >>> for t in range(1, 400):
    ...     persistent[t] = 0.8 * persistent[t - 1] + shocks[t]
    >>> test = _mean_zero_test(persistent, max_order=10)
    >>> test["ar_order"] >= 1, bool(test["p_value"] > 0.05)
    (True, True)
    """
    from scipy import stats

    method = "t test of the intercept of an autoregression, order by AIC"
    if np.ptp(residuals) == 0:
        mean = float(residuals[0])
        return {
            "statistic": 0.0 if mean == 0 else math.copysign(math.inf, mean),
            "p_value": 1.0 if mean == 0 else 0.0,
            "ar_order": 0,
            "degrees_of_freedom": len(residuals) - 1,
            "method": method,
        }

    order = _ar_order_by_aic(residuals, max_order)
    design, coefficients, errors = _autoregression(residuals, order)
    dof = len(errors) - (order + 1)
    error_variance = float(errors @ errors) / dof
    # The intercept's variance is the first diagonal element of s^2 (X'X)^-1. pinv
    # gives a finite answer when a lag is an exact linear function of the others.
    intercept_variance = error_variance * float(np.linalg.pinv(design.T @ design)[0, 0])
    intercept = float(coefficients[0])
    if intercept_variance > 0:
        statistic = intercept / math.sqrt(intercept_variance)
        p_value = float(2 * stats.t.sf(abs(statistic), dof))
    else:
        # The autoregression fits exactly: no error to measure the intercept against.
        statistic = 0.0 if intercept == 0 else math.copysign(math.inf, intercept)
        p_value = 1.0 if intercept == 0 else 0.0
    return {
        "statistic": float(statistic),
        "p_value": p_value,
        "ar_order": order,
        "degrees_of_freedom": dof,
        "method": method,
    }


def gate_residual_diagnostics(
    residuals: ArrayLike,
    max_lag: int = 10,
    significance: float = 0.05,
    halt_on_autocorr: bool = False,
    halt_on_normality: bool = False,
    *,
    halt_on_bias: bool = True,
) -> GateResult:
    """
    Check residual quality via diagnostic tests.

    This gate runs three diagnostic tests on model residuals:

    1. **Ljung-Box test** [T1]: Detects residual autocorrelation
       - H₀: Residuals are white noise
       - Significant autocorrelation suggests model misspecification
       - Custom implementation to avoid statsmodels dependency

    2. **Jarque-Bera test** [T1]: Detects non-normality
       - H₀: Residuals are normally distributed
       - Non-normality may affect confidence intervals
       - Uses scipy.stats.jarque_bera

    3. **Mean-zero t-test** [T1]: Detects systematic bias
       - H₀: Mean(residuals) = 0
       - Non-zero mean indicates biased predictions
       - Allows autocorrelated residuals: the residuals are regressed on a
         constant and their own lags (the order is chosen by AIC, up to
         ``min(max_lag, n // 10)``), and the test is the t test of the
         intercept. When AIC chooses no lag, it is the one-sample t test
         (``scipy.stats.ttest_1samp``).

    Parameters
    ----------
    residuals : array-like
        Model residuals (actuals - predictions), consecutive in time
    max_lag : int, default=10
        Maximum lag for Ljung-Box test. Higher values test more lags
        but reduce power. Also the largest autoregressive order tried in the
        test of the mean, where it is capped at ``n // 10``.
    significance : float, default=0.05
        Significance level of each of the three tests [T3]
    halt_on_autocorr : bool, default=False
        If True, HALT on significant autocorrelation; otherwise WARN
    halt_on_normality : bool, default=False
        If True, HALT on non-normality; otherwise WARN
    halt_on_bias : bool, default=True
        If True, HALT on a mean that differs significantly from zero;
        otherwise WARN. Keyword-only.

        .. versionadded:: 2.6.0

    Returns
    -------
    GateResult
        - PASS: All tests pass
        - WARN: Some tests fail but not configured to HALT
        - HALT: Tests fail and configured to HALT
        - SKIP: Insufficient data (n < 30)

        ``details["tests"]["mean_zero"]`` holds ``statistic``, ``p_value``,
        ``mean``, ``std``, ``ar_order`` (the number of lags AIC chose),
        ``degrees_of_freedom`` and ``method``.

    Notes
    -----
    **The three tests are not corrected for one another.** Each runs at
    ``significance``, so the chance that at least one rejects on residuals that
    are fine is larger: at most three times ``significance``. On Gaussian white
    noise of 200 rows at the default 0.05 the gate was WARN or HALT in 14.3% of
    20,000 series, and HALT (the test of the mean) in 5.5%.

    **Size of the test of the mean.** On zero-mean AR(1) residuals of 200 rows
    (20,000 series per coefficient) the test rejected at the 5% level in 5.5%
    of series at coefficient 0, 6.0% at 0.6 and 7.2% at 0.9; at 500 rows in
    5.0%, 5.3% and 6.1%. Close to a unit root and in short samples it rejects
    too often: 12.8% at coefficient 0.9 with 50 rows. The script and its output
    are in ``docs/audits/evidence_2.6.0/gates/`` (``residual_mean_test.py``).

    .. versionchanged:: 2.6.0
       The test of the mean allows autocorrelated residuals. Through 2.5.0 it
       was the one-sample t test, which assumes independent residuals: on the
       zero-mean AR(1) residuals of 200 rows above it rejected, and the gate
       HALTed, in 32.5% of series at coefficient 0.6 and 65.7% at 0.9.
       Residuals for which AIC chooses no lag get the same statistic and
       p-value as before.

    Knowledge Tiers
    ---------------
    [T1] Ljung-Box: Ljung & Box (1978). Biometrika 65(2), 297-303.
    [T1] Jarque-Bera: Jarque & Bera (1987). International Statistical Review 55(2).
    [T1] t-test: Standard hypothesis testing
    [T3] significance=0.05 default is conventional but arbitrary

    Example
    -------
    >>> import numpy as np
    >>> rng = np.random.default_rng(0)
    >>> y_actual = rng.standard_normal(100)
    >>> y_predicted = y_actual + rng.standard_normal(100) * 0.1
    >>> residuals = y_actual - y_predicted
    >>> result = gate_residual_diagnostics(residuals, max_lag=10)
    >>> result.status.name in {"PASS", "WARN", "HALT", "SKIP"}
    True
    >>> isinstance(result.details["failing_tests"], list)
    True

    See Also
    --------
    gate_signal_verification : Run before residual diagnostics for signal check.
    dm_test : Uses similar autocorrelation concepts via HAC variance.
    """
    from scipy import stats

    residuals = np.asarray(residuals, dtype=np.float64)

    require_finite(residuals=residuals)
    if residuals.ndim != 1:
        raise ValueError(f"residuals must be one-dimensional, got shape {residuals.shape}")

    n = len(residuals)

    # Minimum sample size for reliable tests
    MIN_SAMPLES = 30

    if n < MIN_SAMPLES:
        return GateResult(
            name="residual_diagnostics",
            status=GateStatus.SKIP,
            message=f"Insufficient data: n={n} < {MIN_SAMPLES} required for residual tests",
            details={"n_samples": n, "min_required": MIN_SAMPLES},
            recommendation="Collect more data before running residual diagnostics",
        )

    # Ensure max_lag is reasonable
    max_lag = min(max_lag, n // 3)  # Rule of thumb: don't test more than n/3 lags
    if max_lag < 1:
        max_lag = 1

    # === Run diagnostic tests ===
    test_results: dict[str, dict[str, Any]] = {}
    failing_tests: list[str] = []

    # 1. Ljung-Box test for autocorrelation
    lb_stat, lb_pval = _ljung_box_test(residuals, max_lag)
    test_results["ljung_box"] = {
        "statistic": lb_stat,
        "p_value": lb_pval,
        "max_lag": max_lag,
        "significant": lb_pval < significance,
    }
    if lb_pval < significance:
        failing_tests.append("ljung_box")

    # 2. Jarque-Bera test for normality
    jb_stat, jb_pval = stats.jarque_bera(residuals)
    test_results["jarque_bera"] = {
        "statistic": float(jb_stat),
        "p_value": float(jb_pval),
        "skewness": float(stats.skew(residuals)),
        "kurtosis": float(stats.kurtosis(residuals)),
        "significant": jb_pval < significance,
    }
    if jb_pval < significance:
        failing_tests.append("jarque_bera")

    # 3. Mean-zero t-test, with the residuals' own lags as regressors
    mean_test = _mean_zero_test(residuals, max_order=min(max_lag, n // 10))
    test_results["mean_zero"] = {
        "statistic": mean_test["statistic"],
        "p_value": mean_test["p_value"],
        "mean": float(np.mean(residuals)),
        "std": float(np.std(residuals, ddof=1)),
        "ar_order": mean_test["ar_order"],
        "degrees_of_freedom": mean_test["degrees_of_freedom"],
        "method": mean_test["method"],
        "significant": mean_test["p_value"] < significance,
    }
    if mean_test["p_value"] < significance:
        failing_tests.append("mean_zero")

    # === Determine gate status ===
    details = {
        "n_samples": n,
        "significance": significance,
        "tests": test_results,
        "failing_tests": failing_tests,
    }

    if not failing_tests:
        return GateResult(
            name="residual_diagnostics",
            status=GateStatus.PASS,
            message="All residual diagnostics passed",
            metric_value=0.0,
            threshold=significance,
            details=details,
        )

    # Check which failures warrant HALT vs WARN
    halt_reasons = []
    if "ljung_box" in failing_tests and halt_on_autocorr:
        halt_reasons.append("autocorrelation")
    if "jarque_bera" in failing_tests and halt_on_normality:
        halt_reasons.append("non-normality")
    if "mean_zero" in failing_tests and halt_on_bias:
        halt_reasons.append("bias")

    if halt_reasons:
        return GateResult(
            name="residual_diagnostics",
            status=GateStatus.HALT,
            message=f"Residual diagnostics failed: {', '.join(halt_reasons)}",
            metric_value=float(len(failing_tests)),
            threshold=significance,
            details=details,
            recommendation=(
                "Investigate model specification. "
                + (
                    "Autocorrelation suggests missing temporal structure. "
                    if "autocorrelation" in halt_reasons
                    else ""
                )
                + ("Bias suggests systematic prediction error. " if "bias" in halt_reasons else "")
                + (
                    "Non-normality may affect confidence intervals."
                    if "non-normality" in halt_reasons
                    else ""
                )
            ),
        )

    # WARN for failures without halt flags
    return GateResult(
        name="residual_diagnostics",
        status=GateStatus.WARN,
        message=f"Residual diagnostics: {len(failing_tests)} test(s) failed",
        metric_value=float(len(failing_tests)),
        threshold=significance,
        details=details,
        recommendation=(
            f"Review failing tests: {', '.join(failing_tests)}. "
            "These may not be critical but warrant investigation."
        ),
    )


# =============================================================================
# Theoretical Bounds Gate
# =============================================================================


def _tolerance_ratio(tolerance: float) -> float:
    """
    Return ``tolerance`` as a ratio of at least 1, or raise ``ValueError``.

    Through 2.5.0 ``gate_theoretical_bounds`` read ``tolerance`` as a fraction: 0.10
    meant HALT below ``0.90 * bound``. A value below 1 is still read that way, with a
    ``FutureWarning``, and becomes the ratio ``1 / (1 - tolerance)``.

    Examples
    --------
    >>> _tolerance_ratio(1.25)
    1.25
    >>> import warnings
    >>> with warnings.catch_warnings():
    ...     warnings.simplefilter("ignore", FutureWarning)
    ...     ratio = _tolerance_ratio(0.2)
    >>> round(ratio, 12)
    1.25
    """
    require_not_nan(tolerance=tolerance)
    if tolerance >= 1:
        return float(tolerance)
    if tolerance < 0:
        raise ValueError(
            f"tolerance must be a ratio of at least 1 (HALT below bound / tolerance), "
            f"got {tolerance!r}"
        )
    ratio = 1.0 / (1.0 - tolerance)
    warnings.warn(
        f"gate_theoretical_bounds: tolerance={tolerance!r} is below 1, so it is read as the "
        f"fraction it was through 2.5.0 (HALT below {1 - tolerance:g} times the bound). "
        f"tolerance is a ratio now, as in gate_synthetic_ar1 and check_against_ar1_bounds: "
        f"pass tolerance={ratio:.6g} for the same rule. A value below 1 will raise "
        f"ValueError in 3.0.0.",
        FutureWarning,
        stacklevel=3,
    )
    return ratio


def gate_theoretical_bounds(
    model_mae: float,
    y_train: ArrayLike,
    tolerance: float = 1.1,
    *,
    n_test: int | None = None,
    alpha: float = 0.05,
) -> GateResult:
    """
    Check whether a model's MAE is below what the series' own past allows.

    The gate fits an autoregression to the training series, its order chosen by
    AIC, and takes the mean absolute residual of that fit as the bound: an
    estimate of the expected absolute error of the best one-step forecast that
    uses only the series' own past values. A model whose out-of-sample MAE is
    clearly below the bound may have seen the outcome. "Clearly" has two parts:
    ``tolerance``, a margin for a model that is honestly a little better than
    the autoregression, and a margin for sampling error, because the bound and
    ``model_mae`` are both estimates.

    HALT when::

        model_mae < bound / tolerance - z * standard_error

    where ``z`` is the standard normal quantile of ``1 - alpha`` and
    ``standard_error = s * sqrt(1 / m + 1 / n_test)``, with ``s`` the standard
    deviation of the absolute residuals and ``m`` their number. The term
    ``1 / m`` is the sampling error of the bound and ``1 / n_test`` that of
    ``model_mae``.

    The value is a bound only for a one-step forecast that uses the series'
    own past. A forecast can honestly fall below it when the model uses
    another regressor, or when the test period is calmer than the training
    period: with a regressor that explains 64% of the variance, the correct
    model was HALTed in 99.6% of 20,000 series. Do not run this gate on such a
    model, and read a HALT as a reason to look, not as proof of leakage.

    Knowledge Tier: [T1] - an autoregression fitted by least squares, and a
    one-sided test of a difference of two means.

    Parameters
    ----------
    model_mae : float
        Model's out-of-sample MAE of one-step forecasts (must be computed on
        held-out data)
    y_train : ArrayLike
        Training target series the autoregression is fitted to, consecutive in
        time. Requires n >= 30 samples.
    tolerance : float, default=1.1
        A ratio of at least 1: the gate can HALT only below ``bound / tolerance``.
        The same meaning as in ``gate_synthetic_ar1`` and
        ``check_against_ar1_bounds``. ``float("inf")`` switches the HALT off.

        .. versionchanged:: 2.6.0
           Through 2.5.0 this was a fraction with default 0.10 (HALT below
           ``0.90 * bound``). A value below 1 is still read as that fraction,
           with a ``FutureWarning``; it will raise in 3.0.0. The fraction ``f``
           is the ratio ``1 / (1 - f)``.
    n_test : int, optional
        The number of forecasts that ``model_mae`` is the mean of. Keyword-only.
        Without it the margin leaves out the sampling error of ``model_mae``:
        the gate warns with ``FutureWarning`` and HALTs too often when the test
        period is short. It will be required in 3.0.0.

        .. versionadded:: 2.6.0
    alpha : float, default=0.05
        The one-sided level of the sampling margin, in (0, 0.5]. Keyword-only.
        With ``tolerance=1`` it is the largest chance of a HALT or WARN for the
        forecast whose errors are the innovations themselves.

        .. versionadded:: 2.6.0

    Returns
    -------
    GateResult
        - PASS: ``model_mae`` is not below the threshold
        - HALT: ``model_mae`` is below the threshold
        - WARN: ``model_mae`` is below the threshold, but the residuals of the
          autoregression are autocorrelated (Ljung-Box at 5%), so its lags do
          not describe the series and the bound may not apply
        - SKIP: insufficient data (n < 30)

        ``threshold`` is the value below which the gate HALTs. ``details`` holds
        ``theoretical_mae`` (the bound), ``threshold``, ``tolerance`` (the
        ratio), ``standard_error``, ``margin`` (``z * standard_error``),
        ``alpha``, ``n_test``, ``n_residuals``, ``ar_order``,
        ``ar_coefficients`` (lag 1 first), ``sigma_innovation``,
        ``phi_estimate`` (the lag-1 autocorrelation of ``y_train``),
        ``n_samples`` and ``ar1_assumption_warning`` (True when the Ljung-Box
        test rejects; the key keeps its name from the AR(1) of earlier releases).

    Raises
    ------
    ValueError
        If ``model_mae`` or ``y_train`` holds a value that is not finite, if
        ``y_train`` is not one-dimensional, if ``tolerance`` is NaN or negative,
        if ``n_test`` is not a positive integer, or if ``alpha`` is not in (0, 0.5].

    Warns
    -----
    FutureWarning
        If ``n_test`` is not given, or if ``tolerance`` is below 1.

    Notes
    -----
    1. The order ``p`` is chosen by AIC from 0 to ``min(10, n // 10)``, every
       order fitted to the same rows.
    2. The residuals are those of the least-squares regression of ``y[t]`` on
       a constant and ``y[t-1], ..., y[t-p]``.
    3. The bound is ``mean(|e|)``. It needs no assumption about the shape of
       the innovations; ``details["sigma_innovation"]`` is their standard
       deviation.
    4. ``standard_error`` treats the absolute errors as independent with the
       spread of the training residuals. The residuals of a fitted
       autoregression are a little smaller than the errors of a forecast, so
       the bound is a little low and the gate HALTs less often, not more.

    How often the gate HALTs the forecast whose errors are the true innovations
    (20,000 series per case, ``n_test`` given, default ``tolerance`` and
    ``alpha``; ``docs/audits/evidence_2.6.0/gates/theoretical_bounds_oracle.py``):
    Gaussian AR(1) with 100 training and 100 test rows, 0.2%; Laplace and
    Student t(3) innovations, 0.2% to 0.5%; an AR(2), 0.2%; 1,000 training and
    50 test rows, 0.4% (10.6% when ``n_test`` is left out). With ``tolerance=1``
    the rate was 2.7% to 4.7% in each of these cases, against a level of 5%. A forecast
    with half its weight on the outcome was HALTed in 99.6% to 99.9% of series.

    .. versionchanged:: 2.6.0
       The threshold has a sampling margin; the bound is the mean absolute
       residual of an autoregression whose order is chosen by AIC; and
       residuals that are autocorrelated give WARN where they gave HALT.
       Through 2.5.0 the bound was ``sigma * sqrt(2 / pi)`` from an AR(1),
       which is right for Gaussian innovations and one lag only, and the
       threshold was ``0.90 * bound`` whatever the sample sizes. The forecast
       whose errors are the innovations was HALTed in 13% to 14% of Gaussian
       AR(1) series with 100 training and 100 test rows, in 50% to 67% of
       series with Laplace innovations, in 56% to 94% with Student t(3)
       innovations, and in 76% of series from an AR(2).

    Example
    -------
    >>> import numpy as np
    >>> rng = np.random.default_rng(0)
    >>> y_train = np.zeros(300)
    >>> for t in range(1, 300):
    ...     y_train[t] = 0.7 * y_train[t - 1] + rng.standard_normal()
    >>> plausible = gate_theoretical_bounds(model_mae=0.85, y_train=y_train, n_test=100)
    >>> plausible.status.name
    'PASS'
    >>> too_good = gate_theoretical_bounds(model_mae=0.40, y_train=y_train, n_test=100)
    >>> too_good.status.name
    'HALT'
    >>> bool(too_good.threshold < too_good.details["theoretical_mae"] / 1.1)
    True

    See Also
    --------
    gate_synthetic_ar1 : Test on synthetic AR(1) with known parameters.
    gate_suspicious_improvement : Complementary improvement check.
    """
    from scipy import stats

    y = np.asarray(y_train, dtype=np.float64)
    require_finite(model_mae=model_mae, y_train=y)
    if y.ndim != 1:
        raise ValueError(f"y_train must be one-dimensional, got shape {y.shape}")
    n = len(y)
    ratio = _tolerance_ratio(tolerance)
    if n_test is not None:
        n_test = _require_integer("n_test", n_test)
        if n_test < 1:
            raise ValueError(f"n_test must be >= 1, got {n_test}")
    if isinstance(alpha, bool) or not isinstance(alpha, numbers.Real) or not 0 < alpha <= 0.5:
        raise ValueError(f"alpha must be a number in (0, 0.5], got {alpha!r}")

    # Minimum sample size for reliable ACF estimation
    if n < 30:
        return GateResult(
            name="theoretical_bounds",
            status=GateStatus.SKIP,
            message=f"Insufficient data for AR(1) estimation (n={n}, need 30)",
            metric_value=model_mae,
            threshold=np.nan,
            details={"n_samples": n, "min_required": 30},
            recommendation="Collect more training data for theoretical bounds check.",
        )

    if n_test is None:
        warnings.warn(
            "gate_theoretical_bounds was called without n_test, the number of forecasts "
            "behind model_mae. The margin then leaves out the sampling error of model_mae, "
            "and the gate HALTs too often when the test period is short. Pass n_test=...; "
            "it will be required in 3.0.0.",
            FutureWarning,
            stacklevel=2,
        )

    # The residuals of an autoregression, its order by AIC, stand for the innovations
    acf = _compute_acf(y, max_lag=1)
    phi = acf[0] if len(acf) > 0 else 0.0
    constant = bool(np.ptp(y) == 0)
    order = 0 if constant else _ar_order_by_aic(y, max_order=min(10, n // 10))
    _, coefficients, innovations = _autoregression(y, order)
    if constant:
        # Least squares leaves rounding error of 1e-16 where the residuals are zero
        innovations = np.zeros_like(y)
    absolute = np.abs(innovations)
    n_residuals = len(innovations)

    sigma_innovation = float(np.std(innovations, ddof=1))
    theoretical_mae = float(np.mean(absolute))

    # Sampling error of the bound (1 / m) and of the model's MAE (1 / n_test)
    variance_terms = 1.0 / n_residuals + (1.0 / n_test if n_test is not None else 0.0)
    standard_error = float(np.std(absolute, ddof=1)) * math.sqrt(variance_terms)
    margin = float(stats.norm.ppf(1.0 - alpha)) * standard_error
    threshold = theoretical_mae / ratio - margin

    # Do the lags describe the series? Ljung-Box on the residuals of the autoregression
    ar1_warning = False
    ar1_warning_message = None
    if len(innovations) >= 30 and np.ptp(innovations) > 0:
        max_lag_for_test = min(10, len(innovations) // 3)
        if max_lag_for_test >= 1:
            _, lb_pvalue = _ljung_box_test(innovations, max_lag=max_lag_for_test)
            if lb_pvalue < 0.05:
                ar1_warning = True
                ar1_warning_message = (
                    f"The residuals of the AR({order}) fit show autocorrelation (Ljung-Box "
                    f"p={lb_pvalue:.4f}). The series has dynamics that {order} lag(s) do not "
                    "describe; the bound may not apply."
                )

    details = {
        "phi_estimate": float(phi),
        "ar_order": order,
        "ar_coefficients": [float(c) for c in coefficients[1:]],
        "sigma_innovation": sigma_innovation,
        "theoretical_mae": theoretical_mae,
        "threshold": threshold,
        "tolerance": ratio,
        "standard_error": standard_error,
        "margin": margin,
        "alpha": float(alpha),
        "n_test": n_test,
        "n_residuals": n_residuals,
        "n_samples": n,
        "ar1_assumption_warning": ar1_warning,
    }
    if ar1_warning_message:
        details["ar1_assumption_message"] = ar1_warning_message

    below = (
        f"Model MAE ({model_mae:.4f}) is below the threshold ({threshold:.4f}): the bound "
        f"of an AR({order}) fit, {theoretical_mae:.4f}, divided by the tolerance {ratio:g}, "
        f"less a sampling margin of {margin:.4f}"
    )
    if model_mae < threshold and ar1_warning:
        return GateResult(
            name="theoretical_bounds",
            status=GateStatus.WARN,
            message=(
                f"{below}. The residuals of that fit are autocorrelated, so its lags do "
                f"not describe this series and the bound may not apply"
            ),
            metric_value=model_mae,
            threshold=threshold,
            details=details,
            recommendation=(
                "A model that uses dynamics the autoregression misses (a long lag, a season) "
                "can honestly fall below this bound. Compare the model with a time-series "
                "model that has those terms, and check the features for leakage."
            ),
        )

    if model_mae < threshold:
        return GateResult(
            name="theoretical_bounds",
            status=GateStatus.HALT,
            message=below,
            metric_value=model_mae,
            threshold=threshold,
            details=details,
            recommendation=(
                "The model is more accurate than a forecast from the series' own past can "
                "be expected to be. Investigate for: (1) data leakage in features, "
                "(2) evaluation on rows the model was fitted to, (3) target encoding. "
                "A model with another regressor can honestly fall below this bound."
            ),
        )

    # PASS - model MAE is plausible
    status_msg = "Model MAE is within theoretical bounds"
    if ar1_warning:
        status_msg += " (note: the residuals of the autoregression are autocorrelated)"

    return GateResult(
        name="theoretical_bounds",
        status=GateStatus.PASS,
        message=status_msg,
        metric_value=model_mae,
        threshold=threshold,
        details=details,
        recommendation="",
    )


# =============================================================================
# Gate Runner
# =============================================================================


GateFunction = Callable[..., GateResult]


def run_gates(
    gates: list[GateResult],
) -> ValidationReport:
    """
    Aggregate gate results into a validation report.

    Parameters
    ----------
    gates : list[GateResult]
        Pre-computed gate results

    Returns
    -------
    ValidationReport
        Aggregated validation report

    Example
    -------
    >>> results = [
    ...     gate_suspicious_improvement(model_metric=0.8, baseline_metric=1.0),
    ...     gate_temporal_boundary(train_end_idx=99, test_start_idx=105, horizon=5),
    ... ]
    >>> report = run_gates(results)
    >>> report.status in {"HALT", "WARN", "PASS"}
    True
    >>> len(report.gates)
    2
    """
    return ValidationReport(gates=gates)


# =============================================================================
# Regime-Stratified Validation
# =============================================================================


@dataclass(frozen=True, slots=True, eq=False)
class StratifiedValidationReport:
    """
    Validation report with regime stratification.

    Provides both overall gate results and per-regime breakdowns,
    exposing issues that aggregate metrics might hide.

    Attributes
    ----------
    overall : ValidationReport
        Gate results on full dataset
    by_regime : Dict[str, ValidationReport]
        Gate results per regime
    regime_counts : Dict[str, int]
        Sample counts per regime
    masked_regimes : List[str]
        Regimes with n < min_n (excluded from stratification)

    Knowledge Tier: [T2] - Regime-conditional evaluation from myga-forecasting-v4

    Notes
    -----
    Only numeric gates (gate_suspicious_improvement, gate_theoretical_bounds)
    are run per-regime. Gates requiring model fitting (shuffled_target,
    synthetic_ar1) are only run overall.
    """

    SCHEMA_VERSION: ClassVar[int] = 1

    overall: ValidationReport
    by_regime: dict[str, ValidationReport]
    regime_counts: dict[str, int]
    masked_regimes: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable mapping (nests overall + per-regime reports)."""
        return result_to_dict(self)

    @property
    def status(self) -> str:
        """
        Overall status: HALT if any HALT, WARN if any WARN, PASS if any PASS, else SKIP.

        Checks both overall and per-regime results.
        """
        gates = list(self.overall.gates)
        for report in self.by_regime.values():
            gates.extend(report.gates)
        return _aggregate_status(gates)

    def summary(self) -> str:
        """Return human-readable summary with regime breakdown."""
        lines = [
            "=" * 60,
            "STRATIFIED VALIDATION REPORT",
            "=" * 60,
            "",
            "OVERALL RESULTS:",
        ]

        for gate in self.overall.gates:
            lines.append(f"  {gate}")

        if self.by_regime:
            lines.append("")
            lines.append("-" * 60)
            lines.append("PER-REGIME RESULTS:")

            for regime, report in sorted(self.by_regime.items()):
                n = self.regime_counts.get(regime, 0)
                lines.append(f"  [{regime}] (n={n}):")
                for gate in report.gates:
                    lines.append(f"    {gate}")

        if self.masked_regimes:
            lines.append("")
            lines.append(f"MASKED REGIMES (insufficient data): {self.masked_regimes}")

        lines.extend(
            [
                "",
                "=" * 60,
                f"OVERALL STATUS: {self.status}",
                "=" * 60,
            ]
        )

        return "\n".join(lines)


def run_gates_stratified(
    overall_gates: list[GateResult],
    actuals: ArrayLike,
    predictions: ArrayLike,
    regimes: np.ndarray | Literal["auto"] | None = None,
    min_n_per_regime: int = 10,
    volatility_window: int = 13,
    improvement_threshold: float = 0.20,
    warning_threshold: float = 0.10,
) -> StratifiedValidationReport:
    """
    Run validation gates overall + stratified by regime.

    Provides regime-conditional validation to expose issues hidden
    by aggregate metrics. One gate is run per regime:
    ``gate_suspicious_improvement``, on the model's errors and the errors of
    the persistence forecast ``actuals[t - 1]`` over the rows of that regime.

    Knowledge Tier: [T2] - Regime-conditional evaluation from myga-forecasting-v4

    Parameters
    ----------
    overall_gates : List[GateResult]
        Pre-computed gate results for overall dataset
    actuals : ArrayLike
        Actual values, consecutive in time (for regime classification and
        per-regime metrics). The persistence forecast of row ``t`` is
        ``actuals[t - 1]``, so row 0 enters no per-regime metric.
    predictions : ArrayLike
        Model predictions (for per-regime metrics)
    regimes : array | "auto" | None, default=None
        Regime labels:
        - None: No stratification (returns overall only)
        - "auto": the volatility regime of each row, from the
          ``volatility_window`` changes that end one row earlier. The cut-offs
          between LOW, MED and HIGH are percentiles of that rolling volatility
          over the whole series, as in :func:`classify_volatility_regime`.
        - array: one label per row. Labels chosen with a row's own outcome
          make the per-regime comparison conditional on that outcome.
    min_n_per_regime : int, default=10
        Minimum samples per regime. Below this, regime is masked.
    volatility_window : int, default=13
        Window for auto volatility classification (13 weeks ~ 1 quarter)
    improvement_threshold : float, default=0.20
        ``threshold`` of the per-regime ``gate_suspicious_improvement`` (HALT)
    warning_threshold : float, default=0.10
        ``warn_threshold`` of the per-regime ``gate_suspicious_improvement`` (WARN)

    Returns
    -------
    StratifiedValidationReport
        Overall + per-regime gate results

    Notes
    -----
    Regime stratification exposes issues that aggregate metrics hide:
    - Model may pass overall but fail in HIGH volatility regime
    - FLAT direction regime may have artificially good metrics
    - Per-regime sample sizes affect reliability

    Each regime's improvement is judged against what a forecast from the
    series' own past gains over persistence, estimated from the whole of
    ``actuals`` (``gate_suspicious_improvement`` with ``actuals``), when the
    series has at least 31 rows; a shorter series is judged against the two
    thresholds directly.

    A regime is a subset of rows, so a per-regime improvement is noisier than
    the overall one, and the report takes the worst of several. For the exact
    conditional mean of an AR(1), in 4,000 series per case, the report was HALT
    in at most 0.1% of series, and WARN in 15.6% of series of 200 rows and 4.3%
    of series of 500 rows at coefficient 0, in 6.4% and 0.2% at coefficient
    0.3, and in 2.5% and 0.0% at coefficient 0.5.

    .. versionchanged:: 2.6.0
       The per-regime gate allows for the persistence of the series. In 2.5.0
       it compared each regime's improvement with 20% directly, and the report
       was HALT for the conditional mean above in 100% of series at coefficient
       0 and in 85% to 87% at coefficient 0.3.


    .. versionchanged:: 2.5.0
       Three corrections. The persistence error of a regime is
       ``|actuals[t] - actuals[t - 1]|`` over its rows; it was the mean absolute
       difference between consecutive rows of the regime, which can be many
       periods apart. With ``regimes="auto"`` a row's regime comes from the
       changes before it; the window used to include the row's own change, so
       the regime selected on the persistence error it was compared with.
       ``gate_theoretical_bounds`` is no longer run per regime: it fitted an
       AR(1) to the scattered rows of a regime. Through 2.4.1 the report was
       HALT for the exact conditional mean in 32 of those 50 series of 600 rows.

    Example
    -------
    >>> import numpy as np
    >>> rng = np.random.default_rng(0)
    >>> actuals = rng.standard_normal(200)
    >>> predictions = actuals + rng.standard_normal(200) * 0.3
    >>> overall = [
    ...     gate_suspicious_improvement(model_metric=0.8, baseline_metric=1.0),
    ... ]
    >>> report = run_gates_stratified(
    ...     overall, actuals, predictions, regimes="auto"
    ... )
    >>> report.status in {"HALT", "WARN", "PASS"}
    True

    """
    from temporalcv.regimes import (
        classify_volatility_regime,
        get_regime_counts,
        mask_low_n_regimes,
    )

    check_option_or("regimes", regimes, ("auto",), "an array with one label per row (or None)")
    actuals = np.asarray(actuals)
    predictions = np.asarray(predictions)

    # Create overall report
    overall_report = ValidationReport(gates=overall_gates)

    # If no stratification, return overall only
    if regimes is None:
        return StratifiedValidationReport(
            overall=overall_report,
            by_regime={},
            regime_counts={},
            masked_regimes=[],
        )

    require_finite(actuals=actuals, predictions=predictions)

    if actuals.ndim != 1 or predictions.shape != actuals.shape:
        raise ValueError(
            f"actuals and predictions must be 1-D arrays of one length; got shapes "
            f"{actuals.shape} and {predictions.shape}."
        )

    # Get regime labels
    if isinstance(regimes, str):
        # classify_volatility_regime labels row t from a window that ends with the
        # change into row t, which is the persistence error of row t. Moving the
        # labels one row forward makes the regime of a row a fact known before it.
        same_row = classify_volatility_regime(actuals, window=volatility_window, basis="changes")
        regime_labels = np.concatenate((["MED"], same_row[:-1])) if len(same_row) else same_row
    else:
        regime_labels = np.asarray(regimes)
        if regime_labels.shape != actuals.shape:
            raise ValueError(
                f"regimes must hold one label per row of actuals; got shape "
                f"{regime_labels.shape} for {actuals.shape}."
            )

    # Row 0 has no persistence forecast. Both error series start at row 1, so the
    # model and the baseline are compared on the same rows.
    model_errors = np.abs(actuals[1:] - predictions[1:])
    persistence_errors = np.abs(np.diff(actuals))

    # Get counts and mask low-n regimes
    regime_counts = get_regime_counts(regime_labels)
    masked_labels = mask_low_n_regimes(regime_labels, min_n=min_n_per_regime, mask_value="MASKED")

    # Identify masked regimes
    masked_regimes = [r for r, c in regime_counts.items() if c < min_n_per_regime]

    # Run numeric gates per-regime
    by_regime: dict[str, ValidationReport] = {}
    unique_regimes = [r for r in np.unique(masked_labels) if r != "MASKED"]

    for regime in unique_regimes:
        regime_rows = (masked_labels == regime)[1:]
        if not regime_rows.any():
            by_regime[str(regime)] = ValidationReport(gates=[])
            continue

        # Compute per-regime metrics
        regime_model_mae = float(np.mean(model_errors[regime_rows]))
        regime_persistence_mae = float(np.mean(persistence_errors[regime_rows]))

        # Run numeric gates
        regime_gates: list[GateResult] = []

        # gate_suspicious_improvement, against the forecast from the series' own past
        # when the series is long enough to estimate its persistence
        if regime_persistence_mae > 0:
            improvement_result = gate_suspicious_improvement(
                model_metric=regime_model_mae,
                baseline_metric=regime_persistence_mae,
                threshold=improvement_threshold,
                warn_threshold=warning_threshold,
                actuals=actuals if len(actuals) >= 31 else None,
            )
            # Add regime context to message
            improvement_result = GateResult(
                name=improvement_result.name,
                status=improvement_result.status,
                message=f"[{regime}] {improvement_result.message}",
                metric_value=improvement_result.metric_value,
                threshold=improvement_result.threshold,
                details={
                    **improvement_result.details,
                    "regime": str(regime),
                    "n_rows": int(regime_rows.sum()),
                },
                recommendation=improvement_result.recommendation,
            )
            regime_gates.append(improvement_result)

        by_regime[str(regime)] = ValidationReport(gates=regime_gates)

    return StratifiedValidationReport(
        overall=overall_report,
        by_regime=by_regime,
        regime_counts=regime_counts,
        masked_regimes=masked_regimes,
    )


# =============================================================================
# Public API
# =============================================================================

__all__ = [
    # Enums and dataclasses
    "GateStatus",
    "GateResult",
    "ValidationReport",
    "StratifiedValidationReport",
    "SignalTestResult",
    # The shuffled-target test, as a finding and as a gate
    "predictive_signal_test",
    # Gate functions
    "gate_signal_verification",
    "gate_synthetic_ar1",
    "gate_suspicious_improvement",
    "gate_temporal_boundary",
    "gate_residual_diagnostics",
    "gate_theoretical_bounds",
    # Runners
    "run_gates",
    "run_gates_stratified",
    # Internal helpers (exposed for testing)
    "_ljung_box_test",
]
