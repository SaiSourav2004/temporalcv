"""
Reference tests for ``gate_suspicious_improvement`` with ``actuals`` (issue 113).

The gate HALTs a model more than 20% better than persistence. For a stationary AR(1) with
coefficient ``phi`` the conditional mean, the best forecast there is, improves on
persistence by ``1 - sqrt((1 + phi) / 2)`` in RMSE: 29.3% at ``phi = 0``. Release 2.5.0
HALTed it in 100% of series of 500 rows at ``phi = 0`` and in 37.4% at ``phi = 0.3`` (audit
of 2026-12-08, C05 CVG-09;
``docs/audits/evidence_2.6.0/gates/suspicious_improvement_oracle.py``).

With ``actuals`` the gate measures the model against a forecast from the series' own past.
The expected values below are closed forms of AR(1) theory and ``statsmodels`` fits.
"""

from __future__ import annotations

import numpy as np
import pytest
from statsmodels.tsa.ar_model import AutoReg, ar_select_order

import temporalcv.gates as gates_module
from temporalcv.gates import GateStatus, gate_suspicious_improvement, run_gates_stratified


def ar_path(coefficients: tuple[float, ...], n: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """An AR(p) path of ``n`` values after a burn-in of 300, and its innovations."""
    rng = np.random.default_rng(seed)
    shocks = rng.standard_normal(n + 300)
    path = np.zeros(n + 300)
    for t in range(len(coefficients), n + 300):
        path[t] = sum(c * path[t - lag - 1] for lag, c in enumerate(coefficients)) + shocks[t]
    return path[300:], shocks[300:]


def maes(y: np.ndarray, errors: np.ndarray, horizon: int = 1) -> tuple[float, float]:
    """MAE of a forecast with these errors, and of persistence, over the rows that have one."""
    model = float(np.mean(np.abs(errors[horizon:])))
    persistence = float(np.mean(np.abs(y[horizon:] - y[:-horizon])))
    return model, persistence


PHIS = [0.0, 0.3, 0.5, 0.9]


class TestExpectedImprovement:
    """``expected_improvement`` is what the conditional mean gains over persistence."""

    @pytest.mark.parametrize("phi", PHIS)
    @pytest.mark.parametrize(
        ("metric", "closed_form"),
        [
            ("RMSE", lambda rho: 1 - np.sqrt((1 + rho) / 2)),
            ("MAE", lambda rho: 1 - np.sqrt((1 + rho) / 2)),  # Gaussian: MAE is 0.798 RMSE
            ("MSE", lambda rho: 1 - (1 + rho) / 2),
        ],
    )
    def test_closed_form_of_an_ar1(self, phi: float, metric: str, closed_form) -> None:
        """Persistence has MSE ``2 g (1 - phi)`` and the conditional mean ``g (1 - phi^2)``."""
        y, _ = ar_path((phi,), 20_000, 21)

        result = gate_suspicious_improvement(0.9, 1.0, metric_name=metric, actuals=y)

        assert result.details["expected_improvement"] == pytest.approx(closed_form(phi), abs=0.01)
        assert result.details["lag_autocorrelation"] == pytest.approx(phi, abs=0.02)

    @pytest.mark.parametrize("phi", [0.3, 0.5, 0.9])
    def test_closed_form_two_steps_ahead(self, phi: float) -> None:
        """Two steps ahead the autocorrelation that counts is ``phi ** 2``."""
        y, _ = ar_path((phi,), 20_000, 22)

        result = gate_suspicious_improvement(0.9, 1.0, metric_name="RMSE", actuals=y, horizon=2)

        expected = 1 - np.sqrt((1 + phi**2) / 2)
        assert result.details["expected_improvement"] == pytest.approx(expected, abs=0.01)
        assert result.details["lag_autocorrelation"] == pytest.approx(phi**2, abs=0.02)
        assert result.details["horizon"] == 2

    @pytest.mark.parametrize("coefficients", [(0.0,), (0.6,), (1.2, -0.5), (-0.4,)])
    def test_equals_a_statsmodels_autoregression(self, coefficients: tuple[float, ...]) -> None:
        y, _ = ar_path(coefficients, 400, 23)
        selected = ar_select_order(y, maxlag=10, ic="aic", trend="c").ar_lags
        order = max(selected) if selected else 0
        residuals = AutoReg(y, lags=order, trend="c").fit().resid if order else y - y.mean()
        start = max(order, 1)
        residuals = residuals[len(residuals) - (len(y) - start) :]
        persistence = y[start:] - y[start - 1 : -1]
        expected = 1 - float(np.mean(np.abs(residuals)) / np.mean(np.abs(persistence)))

        result = gate_suspicious_improvement(0.9, 1.0, actuals=y)

        assert result.details["ar_order"] == order
        assert result.details["expected_improvement"] == pytest.approx(expected, rel=1e-8)
        assert result.details["n_actuals"] == 400

    def test_a_random_walk_leaves_the_rule_of_2_5_0(self) -> None:
        """On a random walk persistence is the best forecast: nothing is expected."""
        walk = np.cumsum(np.random.default_rng(24).standard_normal(5000))

        result = gate_suspicious_improvement(0.9, 1.0, actuals=walk)

        assert result.details["expected_improvement"] == pytest.approx(0.0, abs=0.005)
        assert result.details["halt_above"] == pytest.approx(0.20, abs=0.005)
        assert result.details["warn_above"] == pytest.approx(0.10, abs=0.005)

    def test_a_series_with_two_lags(self) -> None:
        """
        AR(2) with coefficients 1.2 and -0.5: variance 3.704, lag-1 autocorrelation 0.8.

        Persistence has MSE ``2 * 3.704 * 0.2 = 1.481`` and the conditional mean 1, so
        the conditional mean improves the RMSE by ``1 - sqrt(1 / 1.481)`` = 17.8%. One
        lag alone would give ``1 - sqrt(0.9)`` = 5.1%.
        """
        y, _ = ar_path((1.2, -0.5), 20_000, 25)

        result = gate_suspicious_improvement(0.9, 1.0, metric_name="RMSE", actuals=y)

        assert result.details["expected_improvement"] == pytest.approx(0.178, abs=0.01)
        assert result.details["ar_order"] >= 2


class TestTheLevels:
    """HALT when the model's error is more than ``threshold`` below the own-past forecast's."""

    Y = ar_path((0.3,), 500, 31)[0]

    @pytest.mark.parametrize(("threshold", "warn_threshold"), [(0.20, 0.10), (0.5, 0.25)])
    def test_levels_follow_the_formula(self, threshold: float, warn_threshold: float) -> None:
        expected = gate_suspicious_improvement(0.9, 1.0, actuals=self.Y).details[
            "expected_improvement"
        ]

        result = gate_suspicious_improvement(0.9, 1.0, threshold, warn_threshold, actuals=self.Y)

        halt_above = 1 - (1 - expected) * (1 - threshold)
        assert result.details["halt_above"] == pytest.approx(halt_above)
        assert result.details["warn_above"] == pytest.approx(
            1 - (1 - expected) * (1 - warn_threshold)
        )
        assert result.threshold == result.details["halt_above"]

    def test_the_status_follows_the_levels(self) -> None:
        details = gate_suspicious_improvement(0.9, 1.0, actuals=self.Y).details
        halt_above, warn_above = details["halt_above"], details["warn_above"]

        def status(improvement: float) -> GateStatus:
            return gate_suspicious_improvement(1.0 - improvement, 1.0, actuals=self.Y).status

        assert status(halt_above + 0.001) == GateStatus.HALT
        assert status(halt_above - 0.001) == GateStatus.WARN
        assert status(warn_above + 0.001) == GateStatus.WARN
        assert status(warn_above - 0.001) == GateStatus.PASS
        assert status(details["expected_improvement"]) == GateStatus.PASS

    def test_improvement_beyond_expected(self) -> None:
        """A model as good as the own-past forecast is 0 beyond it; a perfect one is 1."""
        expected = gate_suspicious_improvement(0.9, 1.0, actuals=self.Y).details[
            "expected_improvement"
        ]

        level = gate_suspicious_improvement(1.0 - expected, 1.0, actuals=self.Y)
        perfect = gate_suspicious_improvement(0.0, 1.0, actuals=self.Y)

        assert level.details["improvement_beyond_expected"] == pytest.approx(0.0, abs=1e-12)
        assert perfect.details["improvement_beyond_expected"] == pytest.approx(1.0)
        assert perfect.status == GateStatus.HALT

    def test_the_messages_name_the_expectation(self) -> None:
        halted = gate_suspicious_improvement(0.2, 1.0, actuals=self.Y)
        passed = gate_suspicious_improvement(0.9, 1.0, actuals=self.Y)

        assert halted.message.startswith("Model 80.0% better than baseline (max: ")
        assert "a forecast from the series' own past is expected to be" in halted.message
        assert "is reasonable" in passed.message
        assert halted.metric_value == pytest.approx(0.8)

    def test_infinite_thresholds_switch_the_levels_off(self) -> None:
        off = float("inf")

        result = gate_suspicious_improvement(0.0, 1.0, off, off, actuals=self.Y)

        assert result.status == GateStatus.PASS
        assert result.details["halt_above"] == off

    def test_a_series_the_autoregression_fits_exactly(self, monkeypatch) -> None:
        """No error is left to improve on: nothing is HALTed, and nothing divides by zero."""
        exact = {
            "expected_improvement": 1.0,
            "ar_order": 2,
            "lag_autocorrelation": 0.9,
            "n_actuals": 500,
        }
        monkeypatch.setattr(gates_module, "_own_past_improvement", lambda *_: exact)

        result = gate_suspicious_improvement(0.5, 1.0, actuals=self.Y)

        assert result.status == GateStatus.PASS
        assert result.details["halt_above"] == 1.0
        assert result.details["improvement_beyond_expected"] == 0.0


class TestTheConditionalMeanAndTheLeak:
    """The defect, on one series per coefficient."""

    @pytest.mark.parametrize("phi", PHIS)
    def test_the_conditional_mean_passes(self, phi: float) -> None:
        y, innovations = ar_path((phi,), 500, 41)
        model_mae, persistence_mae = maes(y, innovations)

        result = gate_suspicious_improvement(model_mae, persistence_mae, actuals=y)

        assert result.status == GateStatus.PASS
        closed_form = 1 - np.sqrt((1 + phi) / 2)
        assert result.metric_value == pytest.approx(closed_form, abs=0.04)
        assert result.details["expected_improvement"] == pytest.approx(closed_form, abs=0.04)

    def test_white_noise_was_a_halt_and_still_is_without_actuals(self) -> None:
        """The mean forecast of white noise is 29% better than persistence."""
        y, innovations = ar_path((0.0,), 500, 41)
        model_mae, persistence_mae = maes(y, innovations)
        assert 1 - model_mae / persistence_mae > 0.20  # the rule of 2.5.0

        without = gate_suspicious_improvement(model_mae, persistence_mae)

        assert without.status == GateStatus.HALT
        assert "actuals=" in without.recommendation
        assert "random walk" in without.recommendation

    @pytest.mark.parametrize("phi", PHIS)
    def test_half_the_weight_on_the_outcome_halts(self, phi: float) -> None:
        """Errors half the innovations: an improvement of 51% (phi 0.9) to 65% (phi 0)."""
        y, innovations = ar_path((phi,), 500, 41)
        model_mae, persistence_mae = maes(y, 0.5 * innovations)

        result = gate_suspicious_improvement(model_mae, persistence_mae, actuals=y)

        assert result.status == GateStatus.HALT
        assert result.metric_value == pytest.approx(1 - 0.5 * np.sqrt((1 + phi) / 2), abs=0.04)

    def test_two_steps_ahead(self) -> None:
        """``y[t] - 0.25 * y[t - 2] = e[t] + 0.5 * e[t - 1]`` for an AR(1) with 0.5."""
        y, innovations = ar_path((0.5,), 500, 42)
        errors = innovations + 0.5 * np.concatenate(([0.0], innovations[:-1]))
        model_mae, persistence_mae = maes(y, errors, horizon=2)

        informed = gate_suspicious_improvement(model_mae, persistence_mae, actuals=y, horizon=2)
        leaked = gate_suspicious_improvement(0.5 * model_mae, persistence_mae, actuals=y, horizon=2)

        assert gate_suspicious_improvement(model_mae, persistence_mae).status == GateStatus.HALT
        assert informed.status == GateStatus.PASS
        assert leaked.status == GateStatus.HALT


class TestWithoutActuals:
    """A call without ``actuals`` gives the results of 2.5.0."""

    @pytest.mark.parametrize(
        ("model_metric", "status", "message", "threshold"),
        [
            (0.75, GateStatus.HALT, "Model 25.0% better than baseline (max: 20%)", 0.20),
            (0.85, GateStatus.WARN, "Model 15.0% better than baseline - verify carefully", 0.10),
            (0.95, GateStatus.PASS, "Improvement 5.0% is reasonable", 0.20),
        ],
    )
    def test_statuses_messages_and_thresholds(
        self, model_metric: float, status: GateStatus, message: str, threshold: float
    ) -> None:
        result = gate_suspicious_improvement(model_metric, 1.0)

        assert (result.status, result.message, result.threshold) == (status, message, threshold)
        assert set(result.details) == {"model_mae", "baseline_mae", "improvement_ratio"}

    def test_the_halt_and_the_warn_say_what_the_threshold_assumes(self) -> None:
        for model_metric in (0.75, 0.85):
            recommendation = gate_suspicious_improvement(model_metric, 1.0).recommendation
            assert "close to a random walk" in recommendation
            assert "pass actuals=" in recommendation

    def test_any_metric_name_is_accepted(self) -> None:
        result = gate_suspicious_improvement(0.95, 1.0, metric_name="MAPE")

        assert "model_mape" in result.details


class TestArguments:
    """What the series arguments accept."""

    Y = ar_path((0.3,), 200, 51)[0]

    def test_actuals_and_horizon_are_keyword_only(self) -> None:
        with pytest.raises(TypeError):
            gate_suspicious_improvement(0.9, 1.0, 0.2, 0.1, "MAE", self.Y)  # type: ignore[misc]

    @pytest.mark.parametrize("horizon", [1, 3])
    def test_too_few_values_are_refused(self, horizon: int) -> None:
        needed = 30 + horizon
        with pytest.raises(ValueError, match=f"at least 30 \\+ horizon = {needed} values"):
            gate_suspicious_improvement(0.9, 1.0, actuals=self.Y[: needed - 1], horizon=horizon)

        result = gate_suspicious_improvement(0.9, 1.0, actuals=self.Y[:needed], horizon=horizon)
        assert result.details["n_actuals"] == needed

    def test_two_columns_are_refused(self) -> None:
        with pytest.raises(ValueError, match="actuals must be one-dimensional"):
            gate_suspicious_improvement(0.9, 1.0, actuals=np.zeros((40, 2)))

    @pytest.mark.parametrize("bad", [float("nan"), float("inf")])
    def test_values_that_are_not_finite_are_refused(self, bad: float) -> None:
        y = self.Y.copy()
        y[7] = bad
        with pytest.raises(ValueError, match="actuals"):
            gate_suspicious_improvement(0.9, 1.0, actuals=y)

    def test_a_constant_series_is_refused(self) -> None:
        with pytest.raises(ValueError, match="does not change from row to row"):
            gate_suspicious_improvement(0.9, 1.0, actuals=np.full(50, 3.0))

    @pytest.mark.parametrize("bad", [0, -1, 1.5, True, "1", None])
    def test_horizon_must_be_a_positive_integer(self, bad: object) -> None:
        with pytest.raises(ValueError, match="horizon"):
            gate_suspicious_improvement(0.9, 1.0, actuals=self.Y, horizon=bad)  # type: ignore[arg-type]

    def test_a_horizon_without_actuals_is_refused(self) -> None:
        with pytest.raises(ValueError, match="only together with actuals"):
            gate_suspicious_improvement(0.9, 1.0, horizon=2)

    def test_the_metric_must_be_known_when_actuals_is_given(self) -> None:
        with pytest.raises(ValueError, match="metric_name must be one of"):
            gate_suspicious_improvement(0.9, 1.0, metric_name="MAPE", actuals=self.Y)

    def test_the_metric_name_is_read_in_any_case_of_letters(self) -> None:
        lower = gate_suspicious_improvement(0.9, 1.0, metric_name="rmse", actuals=self.Y)
        upper = gate_suspicious_improvement(0.9, 1.0, metric_name="RMSE", actuals=self.Y)

        assert lower.details["expected_improvement"] == upper.details["expected_improvement"]
        assert "model_rmse" in lower.details

    def test_a_baseline_of_zero_is_still_a_skip(self) -> None:
        result = gate_suspicious_improvement(0.9, 0.0, actuals=self.Y)

        assert result.status == GateStatus.SKIP

    def test_a_list_is_accepted(self) -> None:
        result = gate_suspicious_improvement(0.9, 1.0, actuals=list(self.Y))

        assert result.details["n_actuals"] == 200


class TestStratifiedReport:
    """``run_gates_stratified`` gives the per-regime gate the whole series."""

    def test_the_documented_example(self) -> None:
        """The conditional mean of an AR(1) with 0.5; 2.5.0 reported WARN for two regimes."""
        rng = np.random.default_rng(0)
        y = np.zeros(601)
        for t in range(1, 601):
            y[t] = 0.5 * y[t - 1] + rng.normal()
        actuals, predictions = y[1:], 0.5 * y[:-1]

        report = run_gates_stratified([], actuals, predictions, regimes="auto")

        assert report.status == "PASS"
        improvements = {}
        for regime, regime_report in report.by_regime.items():
            (gate,) = regime_report.gates
            improvements[regime] = round(gate.details["improvement_ratio"], 3)
            assert gate.details["expected_improvement"] == pytest.approx(0.138, abs=0.001)
            assert gate.details["warn_above"] == pytest.approx(0.224, abs=0.001)
            assert gate.details["halt_above"] == pytest.approx(0.310, abs=0.001)
        # The improvements are those of 2.5.0; two of them are above its 10% WARN level
        assert improvements == {"HIGH": 0.185, "LOW": 0.132, "MED": 0.094}

    def test_white_noise_and_its_mean_forecast(self) -> None:
        """Every regime improves on persistence by more than 20%, and none is a HALT."""
        y = np.random.default_rng(3).standard_normal(500)

        report = run_gates_stratified([], y, np.zeros(500), regimes="auto")

        gates = [regime_report.gates[0] for regime_report in report.by_regime.values()]
        assert len(gates) == 3
        assert all(gate.details["improvement_ratio"] > 0.20 for gate in gates)
        assert all(gate.status != GateStatus.HALT for gate in gates)
        assert report.status != "HALT"

    def test_a_leak_is_still_a_halt_in_every_regime(self) -> None:
        y, innovations = ar_path((0.3,), 500, 61)

        report = run_gates_stratified([], y, y - 0.5 * innovations, regimes="auto")

        assert report.status == "HALT"
        for regime_report in report.by_regime.values():
            assert regime_report.gates[0].status == GateStatus.HALT

    def test_a_series_too_short_to_estimate_is_judged_by_the_thresholds(self) -> None:
        """30 rows: the per-regime gate runs as it did in 2.5.0, without the estimate."""
        y = np.random.default_rng(4).standard_normal(30)
        labels = np.array(["A"] * 15 + ["B"] * 15)

        report = run_gates_stratified([], y, np.zeros(30), regimes=labels)

        for regime_report in report.by_regime.values():
            (gate,) = regime_report.gates
            assert "expected_improvement" not in gate.details
            assert gate.threshold in (0.20, 0.10)
