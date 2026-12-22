"""
Example 19: FAILURE CASE — Missing Gap for Multi-Step Forecasting
==================================================================

Two Leaks in a Multi-Step Forecast
----------------------------------
A forecast made h steps ahead can use only what is known at its forecast
origin, h steps before its target. A backtest of it can leak in two ways.

1. Through the features. Forecasting 4 steps ahead, the row of y[t] is
   forecast at the origin t - 4. Its lag-1 feature is y[t-1], three steps
   after the origin. Lags 1 to 3 are not known at the origin; lags of 4 and
   more are.

2. Through a missing gap. A fold fits one model and forecasts every test
   row with it. The first test row is forecast at an origin 4 steps before
   it, so the last training rows have targets that were not yet observed
   then. The gap of a splitter leaves those rows out.

The gap separates training rows from test rows. It does not change the
features of a test row: the features must be lagged by at least the horizon.

This example demonstrates:

1. A 4-step forecast with both leaks: lags 1-4, and a one-row gap
2. The correct 4-step forecast: lags 4-7, and WalkForwardCV(horizon=4)
3. Which leak is which, from the two backtests that have one leak each
4. One gate for each leak: gate_suspicious_improvement for the features,
   gate_temporal_boundary for the gap

Key Concepts
------------
- Forecast origin: the time the forecast is made, h steps before its target
- Forecast horizon: steps ahead to predict
- Features: lagged by at least the horizon
- Gap: WalkForwardCV(horizon=h) leaves h rows out between the last training
  row and the first test row
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.model_selection import cross_val_score

# temporalcv imports
from temporalcv import WalkForwardCV
from temporalcv.gates import gate_suspicious_improvement, gate_temporal_boundary
from temporalcv.viz import CVFoldsDisplay, MetricComparisonDisplay

# sphinx_gallery_thumbnail_number = 1

# Forecast 4 steps ahead: the row of y[t] is forecast at the origin t - 4.
HORIZON = 4

# =============================================================================
# PART 1: Generate AR(1) Data
# =============================================================================


def generate_ar_data(
    n_samples: int = 500,
    ar_coef: float = 0.85,
    noise_std: float = 0.5,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate AR(1) process for demonstrating gap leakage.

    AR(1) data is ideal for this demonstration because:
    - Strong autocorrelation makes lag features very informative
    - The information value of lag features decays with horizon
    - Lags shorter than the horizon hold information that a forecast
      made at the origin does not have

    Parameters
    ----------
    n_samples : int
        Number of samples.
    ar_coef : float
        AR(1) coefficient (higher = more persistent).
    noise_std : float
        Innovation standard deviation.
    seed : int
        Random seed.

    Returns
    -------
    pd.DataFrame
        DataFrame with target and lagged features (lags 1 to 7).
    """
    rng = np.random.default_rng(seed)

    # Generate AR(1) process
    y = np.zeros(n_samples)
    y[0] = rng.normal(0, noise_std)
    for t in range(1, n_samples):
        y[t] = ar_coef * y[t - 1] + rng.normal(0, noise_std)

    # Create DataFrame
    df = pd.DataFrame({"y": y})

    # Add lagged features: lags 1-3 for the leaky backtests, 4-7 for the correct one
    for lag in range(1, 8):
        df[f"y_lag{lag}"] = df["y"].shift(lag)

    df.index = pd.date_range("2020-01-01", periods=n_samples, freq="D")
    df = df.dropna()

    return df


print("=" * 70)
print("EXAMPLE 19: FAILURE CASE — MISSING GAP FOR MULTI-STEP FORECASTING")
print("=" * 70)

# Generate data
df = generate_ar_data(n_samples=500, ar_coef=0.85, seed=42)

print(f"\n📊 Generated AR(1) data: {len(df)} samples")
print("   AR coefficient: 0.85 (strong persistence)")
print(
    f"   Autocorrelation at lag 1: {np.corrcoef(df['y'][1:].values, df['y'][:-1].values)[0, 1]:.3f}"
)

# =============================================================================
# PART 2: The Problem — Two Different Leaks
# =============================================================================

print("\n" + "=" * 70)
print("PART 2: THE PROBLEM — TWO DIFFERENT LEAKS")
print("=" * 70)

print(
    """
Scenario: forecasting 4 steps ahead (horizon=4)

The row of y[t] is forecast at the origin t - 4. Take a test fold that
starts at row 101: its first row, y[101], is forecast at the origin 97.

LEAK 1, THE FEATURES (no splitter fixes this)
- Known at the origin 97: y[97], y[96], y[95], ... (lags 4 and more)
- y_lag1 of row 101 is y[100], three steps after the origin: NOT known
- Lags 1 to 3 hold values after the origin in every test row, whatever
  the gap

LEAK 2, THE GAP (the splitter fixes this)
- The fold's model is fitted once and forecasts every row of the fold
- WalkForwardCV(horizon=1) leaves out one row, 100: training ends at row
  99, and the targets y[98] and y[99] were observed after the origin 97
- WalkForwardCV(horizon=4) leaves out rows 97 to 100: training ends at
  row 96, and every training target was observed by the origin of every
  test row

CORRECT: lags 4 to 7 as features, and WalkForwardCV(horizon=4).
"""
)

# =============================================================================
# PART 3: WRONG Approach — Lags 1-4 and a One-Row Gap
# =============================================================================

print("\n" + "=" * 70)
print("PART 3: WRONG APPROACH — LAGS 1-4 AND horizon=1 FOR A 4-STEP FORECAST")
print("=" * 70)

y = df["y"].values
X_leaky = df[["y_lag1", "y_lag2", "y_lag3", "y_lag4"]].values  # Lags 1-3: after the origin
X_lagged = df[["y_lag4", "y_lag5", "y_lag6", "y_lag7"]].values  # All known at the origin


def cv_mae(X: np.ndarray, cv: WalkForwardCV) -> float:
    """Mean absolute error of a Ridge model over the test folds of ``cv``."""
    scores = cross_val_score(Ridge(alpha=1.0), X, y, cv=cv, scoring="neg_mean_absolute_error")
    return float(-scores.mean())


def print_folds(cv: WalkForwardCV, n_folds: int = 2) -> None:
    """Print the rows of the first folds of ``cv`` against the forecast origin."""
    for fold_idx, (train_idx, test_idx) in enumerate(cv.split(X_lagged)):
        if fold_idx >= n_folds:
            break
        train_end, test_start = int(train_idx[-1]), int(test_idx[0])
        origin = test_start - HORIZON  # The first test row is forecast here
        gap = test_start - train_end - 1
        rows = "row" if gap == 1 else "rows"
        print(
            f"   Fold {fold_idx + 1}: train ends at row {train_end}, test starts at row "
            f"{test_start}, forecast at the origin {origin}"
        )
        if train_end > origin:
            late = ", ".join(f"y[{row}]" for row in range(origin + 1, train_end + 1))
            print(f"            Gap: {gap} {rows}. Training targets {late} came after the origin")
        else:
            print(
                f"            Gap: {gap} {rows}. Every training target was observed by the origin"
            )


# WRONG: lags 1-4, and WalkForwardCV with horizon=1 (a one-row gap)
wfcv_wrong = WalkForwardCV(
    window_type="expanding",
    window_size=200,
    horizon=1,  # WRONG for 4-step ahead forecast!
    test_size=50,
    n_splits=5,
)

mae_wrong = cv_mae(X_leaky, wfcv_wrong)

print("❌ WRONG: lags 1-4 as features, and horizon=1 for a 4-step ahead forecast")
print(f"   Mean MAE: {mae_wrong:.4f}")
print("   Too low: lags 1-3 are observed after the origin (leak 1), and so are")
print("   the last training targets of each fold (leak 2).")

print("\n🔍 What's happening in each fold:")
print_folds(wfcv_wrong)
print("   In every test row, y_lag1 to y_lag3 come after the row's origin.")

# =============================================================================
# PART 4: CORRECT Approach — Lags 4-7 and a Four-Row Gap
# =============================================================================

print("\n" + "=" * 70)
print("PART 4: CORRECT APPROACH — LAGS 4-7 AND horizon=4")
print("=" * 70)

# CORRECT: lags 4-7, and WalkForwardCV with horizon=4
wfcv_correct = WalkForwardCV(
    window_type="expanding",
    window_size=200,
    horizon=HORIZON,  # CORRECT: 4-step ahead forecast, a four-row gap
    test_size=50,
    n_splits=5,
)

mae_correct = cv_mae(X_lagged, wfcv_correct)

print("✅ CORRECT: lags 4-7 as features, and horizon=4 for a 4-step ahead forecast")
print(f"   Mean MAE: {mae_correct:.4f}")
print("   This is the honest performance estimate.")

print("\n🔍 What's happening in each fold:")
print_folds(wfcv_correct)
print("   In every test row, y_lag4 is the value at the row's origin.")

# =============================================================================
# PART 5: Which Leak Is Which
# =============================================================================

print("\n" + "=" * 70)
print("PART 5: WHICH LEAK IS WHICH")
print("=" * 70)

# The two backtests with one leak each
mae_features_leak = cv_mae(X_leaky, wfcv_correct)  # Lags 1-4, the gap set
mae_gap_leak = cv_mae(X_lagged, wfcv_wrong)  # Lags 4-7, no gap

# Baseline: predict y[t] = y[t-4] (4-step persistence) on the same test rows.
# Both splitters tile the same test folds back from the last row.
test_rows = np.concatenate([test_idx for _, test_idx in wfcv_correct.split(X_lagged)])
naive_mae = float(np.mean(np.abs(y[test_rows] - df["y_lag4"].values[test_rows])))

backtests = [
    # features, splitter, leaks, X, cv, MAE
    ("lags 1-4", "horizon=1", "features and gap", X_leaky, wfcv_wrong, mae_wrong),
    ("lags 1-4", "horizon=4", "features", X_leaky, wfcv_correct, mae_features_leak),
    ("lags 4-7", "horizon=1", "gap", X_lagged, wfcv_wrong, mae_gap_leak),
    ("lags 4-7", "horizon=4", "none (CORRECT)", X_lagged, wfcv_correct, mae_correct),
]

print("\n📊 Four 4-step backtests: features × gap")
print("-" * 70)
print(f"{'Features':<12} {'Splitter':<12} {'Leaks':<20} {'MAE':<10} {'vs Naive':<10}")
print("-" * 70)
print(f"{'Naive (y_lag4), same test rows':<46} {naive_mae:<10.4f} {'(baseline)':<10}")
for features, splitter, leaks, _, _, mae in backtests:
    change = (mae - naive_mae) / naive_mae * 100
    print(f"{features:<12} {splitter:<12} {leaks:<20} {mae:<10.4f} {change:+.1f}%")
print("-" * 70)

features_effect = (mae_features_leak - mae_correct) / mae_correct * 100
gap_effect = (mae_gap_leak - mae_correct) / mae_correct * 100
first_train, first_test = next(iter(wfcv_wrong.split(X_lagged)))
n_late = int(first_train[-1]) - (int(first_test[0]) - HORIZON)  # Targets after the origin

print("\n⚠️  Reality check, against the CORRECT backtest (lags 4-7, horizon=4):")
for label, mae, effect in [
    ("Leak 1 alone (lags 1-4, horizon=4):", mae_features_leak, features_effect),
    ("Leak 2 alone (lags 4-7, horizon=1):", mae_gap_leak, gap_effect),
]:
    print(f"   {label:<37} MAE {mae:.4f} against {mae_correct:.4f} ({effect:+.2f}%)")
print(
    f"""
Nearly all of the difference comes from the features: lags 1-3 turn the
4-step forecast into a 1-step one, and no splitter changes that.

The missing gap leaks as well, but on this series and model it hardly moves
the MAE. Without it, each fold trains on {n_late} targets observed after the
origin of its first test row, {n_late} rows in a Ridge fit on {len(first_train)} or more, and only
the first {n_late} of its {wfcv_wrong.test_size} test rows are forecast before those targets were
observed. A missing gap can leak more when the targets overlap, as targets
that sum or difference the next h values do. Set the gap in any case. Here
the MAE does not show that it is missing; the indices do (Part 6).
"""
)

# =============================================================================
# PART 6: Validation with Gates
# =============================================================================

print("\n" + "=" * 70)
print("PART 6: VALIDATION WITH GATES — ONE FOR EACH LEAK")
print("=" * 70)

print("\n📊 Gate results:")
print("-" * 70)
print(f"{'Features':<12} {'Splitter':<12} {'suspicious_improvement':<24} {'temporal_boundary':<20}")
print("-" * 70)
for features, splitter, _, X_backtest, cv, mae in backtests:
    # HALT if more than 25% better than a forecast from y's own past, 4 steps ahead
    improvement = gate_suspicious_improvement(
        model_metric=mae,
        baseline_metric=naive_mae,  # Persistence y[t-4] on the same rows
        threshold=0.25,
        warn_threshold=0.15,
        actuals=y,  # Lets the gate estimate that forecast
        horizon=HORIZON,
    )
    # HALT if a fold leaves fewer than HORIZON rows between training and test
    boundary = [
        gate_temporal_boundary(
            train_end_idx=int(train_idx[-1]), test_start_idx=int(test_idx[0]), horizon=HORIZON
        ).status.name
        for train_idx, test_idx in cv.split(X_backtest)
    ]
    worst = "HALT" if "HALT" in boundary else boundary[0]
    folds = f"{worst} in {boundary.count(worst)} of {len(boundary)} folds"
    print(f"{features:<12} {splitter:<12} {improvement.status.name:<24} {folds:<20}")
print("-" * 70)

print(
    """
gate_suspicious_improvement compares the MAE with persistence and with what
the series' own past allows 4 steps ahead. It HALTs lags 1-4, with the gap
or without it, and passes lags 4-7.

gate_temporal_boundary(train_end, test_start, horizon=4) checks the indices
of each fold. It HALTs horizon=1, whatever the features.

Neither gate sees the other leak.
"""
)

# =============================================================================
# PART 7: Why This Matters
# =============================================================================

print("\n" + "=" * 70)
print("PART 7: WHY THIS MATTERS")
print("=" * 70)

print(
    """
1. A LAG SHORTER THAN THE HORIZON IS NOT KNOWN AT THE ORIGIN
   - For y[t] forecast at t - 4, y_lag1 = y[t-1] comes three steps later
   - The backtest scores a 1-step forecast as a 4-step one
   - In production the value is not there, and neither is the accuracy

2. THE GAP SEPARATES TRAINING ROWS FROM TEST ROWS
   - It keeps every training target before the origin of every test row
   - It changes no feature: no splitter fixes a lag that is too short
   - sklearn's TimeSeriesSplit has had a gap parameter since version 0.24

3. HOW MUCH A MISSING GAP LEAKS DEPENDS ON THE MODEL AND THE TARGET
   - Here it is too small to see in the MAE
   - Overlapping targets (sums or changes over the next h steps) can leak more
   - Set it anyway, and check it from the indices
"""
)

# =============================================================================
# PART 8: Key Takeaways
# =============================================================================

print("\n" + "=" * 70)
print("PART 8: KEY TAKEAWAYS")
print("=" * 70)

print(
    """
1. LAG THE FEATURES BY THE HORIZON
   - A feature of the row of y[t], forecast h steps ahead, must be known
     at t - h: lags of h or more, rolling windows that end at t - h
   - Or forecast recursively: feed 1-step forecasts back in as lags 1 to h-1
   - No splitter changes the features of a row

2. SET THE GAP TO THE HORIZON
   - WalkForwardCV(horizon=h) leaves h rows out between training and test
   - Every training target is then observed by the origin of every test row

3. THE BUGS ARE SILENT
   - No error messages, just inflated accuracy
   - Backtest looks great, production fails
   - Only discovered when deployed (expensive!)

4. ONE GATE FOR EACH LEAK
   - gate_suspicious_improvement(..., actuals=y, horizon=h): lags too short
   - gate_temporal_boundary(train_end, test_start, horizon=h): a missing gap

The pattern: features lagged by at least h, and gap = horizon.
"""
)

print("\n" + "=" * 70)
print("Example 19 complete.")
print("=" * 70)

# %%
# The Two Splitters
# -----------------
# The WRONG splitter (horizon=1) leaves one row between training and test.
# The CORRECT splitter (horizon=4) leaves four. The plot shows rows, not
# features: lags 1-3 leak with either splitter.

import matplotlib.pyplot as plt

fig, axes = plt.subplots(2, 1, figsize=(10, 6))

# Wrong: horizon=1
CVFoldsDisplay.from_cv(wfcv_wrong, X_lagged, y).plot(
    ax=axes[0], title="WRONG: horizon=1 (a one-row gap for a 4-step forecast)"
)

# Correct: horizon=4
CVFoldsDisplay.from_cv(wfcv_correct, X_lagged, y).plot(
    ax=axes[1], title="CORRECT: horizon=4 (a four-row gap)"
)

plt.tight_layout()
plt.show()

# %%
# MAE of the Four Backtests
# -------------------------
# Lags 1-3 make the MAE far lower than a forecast made 4 steps ahead can
# reach. The missing gap hardly moves it. The lowest bar is not marked as the
# best: it is the backtest with both leaks.

results = {
    "Naive\n(y_lag4)": {"MAE": naive_mae},
    "Lags 1-4\nhorizon=1": {"MAE": mae_wrong},
    "Lags 1-4\nhorizon=4": {"MAE": mae_features_leak},
    "Lags 4-7\nhorizon=1": {"MAE": mae_gap_leak},
    "CORRECT\nLags 4-7\nhorizon=4": {"MAE": mae_correct},
}

display = MetricComparisonDisplay.from_dict(
    results, baseline="Naive\n(y_lag4)", lower_is_better={"MAE": True}
)
display.plot(
    title="4-Step Forecast: Leak Through the Features and the Gap",
    show_values=True,
    show_best=False,
)
plt.show()
