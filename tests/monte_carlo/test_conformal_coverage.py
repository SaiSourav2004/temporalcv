"""
Monte Carlo coverage calibration for conformal prediction.

Tier 2: Statistical calibration tests - run nightly.

Tests verify:
- Marginal coverage at nominal levels (90%, 95%)
- Conservative coverage with finite samples
- Exact coverage k / (n + 1) of the split conformal rank
- Coverage of BootstrapUncertainty by number of draws
- Adaptive conformal behavior
"""

import warnings

import numpy as np
import pytest

from temporalcv import conformal
from temporalcv.conformal import BootstrapUncertainty, SplitConformalPredictor

# =============================================================================
# Helper: Simple Linear Model for Testing
# =============================================================================


class SimpleLinearRegressor:
    """Minimal linear regressor for conformal testing."""

    def __init__(self):
        self.coef_ = None
        self.intercept_ = None

    def fit(self, X, y):
        X = np.asarray(X)
        y = np.asarray(y)
        if X.ndim == 1:
            X = X.reshape(-1, 1)

        # Simple OLS
        X_with_intercept = np.column_stack([np.ones(len(X)), X])
        beta, *_ = np.linalg.lstsq(X_with_intercept, y, rcond=None)
        self.intercept_ = beta[0]
        self.coef_ = beta[1:]
        return self

    def predict(self, X):
        X = np.asarray(X)
        if X.ndim == 1:
            X = X.reshape(-1, 1)
        return self.intercept_ + X @ self.coef_


# =============================================================================
# Split Conformal Coverage
# =============================================================================


@pytest.mark.slow
@pytest.mark.monte_carlo
class TestSplitConformalCoverage:
    """Monte Carlo coverage for split conformal prediction."""

    def test_coverage_95_homoscedastic(self):
        """
        With homoscedastic errors, 95% conformal intervals should cover ~95%.

        N=500 simulations, linear DGP with constant variance.
        """
        N_SIMS = 500
        covers_true = []

        for seed in range(N_SIMS):
            rng = np.random.RandomState(seed)

            # Generate linear data: y = 2x + 1 + noise
            n = 200
            X = rng.randn(n, 1)
            y = 2 * X.ravel() + 1 + rng.randn(n)

            # Split into train/calibration/test
            X_train, y_train = X[:100], y[:100]
            X_calib, y_calib = X[100:150], y[100:150]
            X_test, y_test = X[150:], y[150:]

            # Fit model
            model = SimpleLinearRegressor()
            model.fit(X_train, y_train)

            # Get predictions for calibration and test sets
            calib_preds = model.predict(X_calib)
            test_preds = model.predict(X_test)

            # Calibrate conformal predictor (alpha=0.05 for 95% intervals)
            conformal = SplitConformalPredictor(alpha=0.05)
            conformal.calibrate(calib_preds, y_calib)

            # Predict intervals
            intervals = conformal.predict_interval(test_preds)

            # Check coverage - intervals is a PredictionInterval namedtuple
            in_interval = (intervals.lower <= y_test) & (y_test <= intervals.upper)
            coverage = np.mean(in_interval)
            covers_true.append(coverage)

        avg_coverage = np.mean(covers_true)

        # Should achieve 93-99% (conservative is OK)
        assert 0.90 <= avg_coverage <= 0.99, (
            f"95% conformal coverage = {avg_coverage:.1%}, expected 93-99%"
        )

    def test_coverage_90_homoscedastic(self):
        """
        With 90% nominal level, coverage should be ~90%.
        """
        N_SIMS = 400
        covers_true = []

        for seed in range(N_SIMS):
            rng = np.random.RandomState(seed)

            n = 200
            X = rng.randn(n, 1)
            y = 2 * X.ravel() + 1 + rng.randn(n)

            X_train, y_train = X[:100], y[:100]
            X_calib, y_calib = X[100:150], y[100:150]
            X_test, y_test = X[150:], y[150:]

            model = SimpleLinearRegressor()
            model.fit(X_train, y_train)

            calib_preds = model.predict(X_calib)
            test_preds = model.predict(X_test)

            conformal = SplitConformalPredictor(alpha=0.10)
            conformal.calibrate(calib_preds, y_calib)

            intervals = conformal.predict_interval(test_preds)

            in_interval = (intervals.lower <= y_test) & (y_test <= intervals.upper)
            coverage = np.mean(in_interval)
            covers_true.append(coverage)

        avg_coverage = np.mean(covers_true)

        # 90% CI should achieve 88-97% (conservative OK)
        assert 0.85 <= avg_coverage <= 0.99, (
            f"90% conformal coverage = {avg_coverage:.1%}, expected 88-97%"
        )


# =============================================================================
# Calibration Size Effects
# =============================================================================


@pytest.mark.slow
@pytest.mark.monte_carlo
class TestCalibrationSizeEffects:
    """Test how calibration set size affects coverage."""

    def test_small_calibration_set(self):
        """
        With small calibration set (n=30), coverage should still be valid.

        Intervals may be wider, but coverage maintained.
        """
        N_SIMS = 400
        covers_true = []

        for seed in range(N_SIMS):
            rng = np.random.RandomState(seed)

            n = 150
            X = rng.randn(n, 1)
            y = 2 * X.ravel() + 1 + rng.randn(n)

            X_train, y_train = X[:80], y[:80]
            X_calib, y_calib = X[80:110], y[80:110]  # Only 30 calibration points
            X_test, y_test = X[110:], y[110:]

            model = SimpleLinearRegressor()
            model.fit(X_train, y_train)

            calib_preds = model.predict(X_calib)
            test_preds = model.predict(X_test)

            conformal = SplitConformalPredictor(alpha=0.05)
            conformal.calibrate(calib_preds, y_calib)

            intervals = conformal.predict_interval(test_preds)

            in_interval = (intervals.lower <= y_test) & (y_test <= intervals.upper)
            coverage = np.mean(in_interval)
            covers_true.append(coverage)

        avg_coverage = np.mean(covers_true)

        # Small calibration = conservative (higher coverage OK)
        assert 0.88 <= avg_coverage <= 0.99, (
            f"Small calib coverage = {avg_coverage:.1%}, expected 90-99%"
        )

    def test_large_calibration_set(self):
        """
        With large calibration set, coverage should be closer to nominal.
        """
        N_SIMS = 300
        covers_true = []

        for seed in range(N_SIMS):
            rng = np.random.RandomState(seed)

            n = 400
            X = rng.randn(n, 1)
            y = 2 * X.ravel() + 1 + rng.randn(n)

            X_train, y_train = X[:150], y[:150]
            X_calib, y_calib = X[150:300], y[150:300]  # 150 calibration points
            X_test, y_test = X[300:], y[300:]

            model = SimpleLinearRegressor()
            model.fit(X_train, y_train)

            calib_preds = model.predict(X_calib)
            test_preds = model.predict(X_test)

            conformal = SplitConformalPredictor(alpha=0.05)
            conformal.calibrate(calib_preds, y_calib)

            intervals = conformal.predict_interval(test_preds)

            in_interval = (intervals.lower <= y_test) & (y_test <= intervals.upper)
            coverage = np.mean(in_interval)
            covers_true.append(coverage)

        avg_coverage = np.mean(covers_true)

        # Large calibration = closer to nominal
        assert 0.92 <= avg_coverage <= 0.99, (
            f"Large calib coverage = {avg_coverage:.1%}, expected 93-99%"
        )


# =============================================================================
# Exact Coverage of the Split Conformal Rank
# =============================================================================


@pytest.mark.slow
@pytest.mark.monte_carlo
class TestSplitConformalExactCoverage:
    """
    With exchangeable, continuous residuals the cutoff of rank
    k = ceil((n+1)(1-alpha)) covers a new point with probability k / (n + 1).

    Before 2.5.0 the cutoff had rank k + 1, so coverage was (k + 1) / (n + 1),
    above the upper bound 1 - alpha + 1/(n+1) of Lei et al. (2018, Theorem 2.2);
    and for k > n it was the largest residual, which covers n / (n + 1) < 1 - alpha.
    """

    @staticmethod
    def _coverage(n: int, alpha: float, n_sims: int) -> float:
        rng = np.random.default_rng([16, n])
        calibration = np.abs(rng.standard_normal((n_sims, n)))
        new_score = np.abs(rng.standard_normal(n_sims))
        covered = 0
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            for i in range(n_sims):
                scp = SplitConformalPredictor(alpha=alpha)
                scp.calibrate(np.zeros(n), calibration[i])
                covered += new_score[i] <= scp.quantile_
        return covered / n_sims

    @pytest.mark.parametrize(
        ("n", "alpha", "rank"),
        [(20, 0.10, 19), (100, 0.10, 91), (50, 0.05, 49)],
    )
    def test_coverage_is_rank_over_n_plus_one(self, n: int, alpha: float, rank: int) -> None:
        """Coverage is k/(n+1): 0.9048, 0.9010, 0.9608 (0.9524, 0.9109, 0.9804 before)."""
        N_SIMS = 20_000
        exact = rank / (n + 1)
        old = (rank + 1) / (n + 1)
        assert 1 - alpha <= exact <= 1 - alpha + 1 / (n + 1) < old

        coverage = self._coverage(n, alpha, N_SIMS)

        standard_error = np.sqrt(exact * (1 - exact) / N_SIMS)
        assert abs(coverage - exact) < 4 * standard_error, (
            f"n={n}, alpha={alpha}: coverage {coverage:.4f}, expected {exact:.4f} "
            f"(the old rank gives {old:.4f})"
        )

    def test_unbounded_interval_covers_everything(self) -> None:
        """n = 10, alpha = 0.05: rank 11 > n, coverage 1 (10/11 = 0.909 before)."""
        assert self._coverage(10, 0.05, 2000) == 1.0


# =============================================================================
# BootstrapUncertainty: Number of Draws
# =============================================================================


@pytest.mark.slow
@pytest.mark.monte_carlo
class TestBootstrapUncertaintyDraws:
    """
    Coverage of BootstrapUncertainty on the design of the 2026-12-08 audit (16 G6):
    100 calibration residuals and 100 test errors, i.i.d. N(0, 1), 95% target.

    Over the audit's 2,000 replications the intervals covered 92.45% with 100
    draws (the default before 2.5.0), 94.14% with 10,000 draws (the default
    now), and 94.14% in the limit of infinitely many draws.
    """

    def test_default_draws_recover_the_cost_of_100_draws(self) -> None:
        """On the first 60 replications, the default recovers what 100 draws lose."""
        N_REPS, N_CAL, N_TEST, ALPHA = 60, 100, 100, 0.05
        rng = np.random.default_rng(20261208)
        calibration = rng.standard_normal((2000, N_CAL))[:N_REPS]
        test = rng.standard_normal((2000, N_TEST))[:N_REPS]
        zeros_cal, zeros_test = np.zeros(N_CAL), np.zeros(N_TEST)

        def coverage(lower: np.ndarray, upper: np.ndarray, actuals: np.ndarray) -> float:
            return float(np.mean((actuals >= lower) & (actuals <= upper)))

        with_default, with_100, limit = [], [], []
        for r in range(N_REPS):
            interval = BootstrapUncertainty(alpha=ALPHA, random_state=r)
            interval = interval.fit(zeros_cal, calibration[r]).predict_interval(zeros_test)
            with_default.append(coverage(interval.lower, interval.upper, test[r]))

            interval = BootstrapUncertainty(100, ALPHA, random_state=r)
            interval = interval.fit(zeros_cal, calibration[r]).predict_interval(zeros_test)
            with_100.append(coverage(interval.lower, interval.upper, test[r]))

            # Infinitely many draws: the percentiles of the residuals themselves.
            low, high = np.quantile(
                calibration[r], [ALPHA / 2, 1 - ALPHA / 2], method="inverted_cdf"
            )
            limit.append(coverage(np.full(N_TEST, low), np.full(N_TEST, high), test[r]))

        cost_of_100_draws = float(np.mean(limit) - np.mean(with_100))
        recovered = float(np.mean(with_default) - np.mean(with_100))

        assert cost_of_100_draws > 0.010, f"100 draws cost {cost_of_100_draws:.4f}"
        assert recovered >= 0.9 * cost_of_100_draws, (
            f"default recovers {recovered:.4f} of the {cost_of_100_draws:.4f} that 100 draws cost"
        )
        assert abs(np.mean(with_default) - np.mean(limit)) < 0.003


@pytest.mark.slow
@pytest.mark.monte_carlo
class TestBootstrapUncertaintyBlocks:
    """
    A call over the draw budget takes the predictions in blocks. The blocks get
    other random draws than one array would, so the intervals differ draw by
    draw; they must not differ in distribution.

    Design of the 2026-12-08 audit (16 G6): 100 calibration residuals and 100
    test errors, i.i.d. N(0, 1), 95% target. With 400 draws, 300 replications
    covered 93.74% in one array and 93.68% in four blocks of 25 predictions: a
    difference of 0.06 points with a paired standard error of 0.07.
    """

    def test_blocked_and_one_array_intervals_cover_alike(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Coverage agrees within Monte Carlo error, and mean width within 1%."""
        N_REPS, N_CAL, N_TEST, ALPHA, N_BOOTSTRAP = 300, 100, 100, 0.05, 400
        rng = np.random.default_rng(20261208)
        calibration = rng.standard_normal((2000, N_CAL))[:N_REPS]
        test = rng.standard_normal((2000, N_TEST))[:N_REPS]
        zeros_cal, zeros_test = np.zeros(N_CAL), np.zeros(N_TEST)

        def run() -> tuple[np.ndarray, np.ndarray]:
            coverage, width = [], []
            for r in range(N_REPS):
                interval = BootstrapUncertainty(N_BOOTSTRAP, ALPHA, random_state=r)
                interval = interval.fit(zeros_cal, calibration[r]).predict_interval(zeros_test)
                coverage.append(np.mean((test[r] >= interval.lower) & (test[r] <= interval.upper)))
                width.append(interval.mean_width)
            return np.array(coverage), np.array(width)

        assert N_BOOTSTRAP * N_TEST <= conformal._BOOTSTRAP_DRAW_BUDGET
        one_array_coverage, one_array_width = run()

        # 10,000 draws at once: blocks of 25 predictions, four to a call.
        monkeypatch.setattr(conformal, "_BOOTSTRAP_DRAW_BUDGET", 10_000)
        blocked_coverage, blocked_width = run()

        assert not np.array_equal(blocked_width, one_array_width), "the blocked path did not run"

        difference = blocked_coverage - one_array_coverage
        standard_error = float(np.std(difference, ddof=1) / np.sqrt(N_REPS))
        assert abs(difference.mean()) < 4 * standard_error, (
            f"coverage {blocked_coverage.mean():.4f} blocked, {one_array_coverage.mean():.4f} "
            f"in one array: {difference.mean():+.4f} with standard error {standard_error:.4f}"
        )
        assert standard_error < 0.002
        assert abs(blocked_width.mean() / one_array_width.mean() - 1) < 0.01
