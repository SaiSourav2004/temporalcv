import warnings; warnings.simplefilter('ignore')
# Step 1
import numpy as np
from sklearn.linear_model import Ridge

# Generate AR(1) time series (high persistence)
np.random.seed(42)
n = 200
phi = 0.95  # High autocorrelation
y = np.zeros(n)
for t in range(1, n):
    y[t] = phi * y[t-1] + np.random.randn() * 0.1


def create_lag_features(data, n_lags=2):
    """Create lag features. Apply INSIDE each CV fold to prevent leakage."""
    X = np.column_stack([np.roll(data, i) for i in range(1, n_lags + 1)])
    return X[n_lags:], data[n_lags:]  # drop wrap-around rows


# Step 1 builds X on the full series only for the up-front gate check
# (the gate splits internally). The walk-forward loop in Step 3 rebuilds X
# inside each fold to enforce the no-leakage discipline.
X, y = create_lag_features(y, n_lags=2)

# Step 2
try:
    from temporalcv import run_gates
    from temporalcv.gates import gate_signal_verification, gate_suspicious_improvement
    
    # Create a simple model
    model = Ridge(alpha=1.0)
    
    # Run the shuffled target test (permutation mode - default)
    # n_shuffles>=100 required for statistical power in permutation mode
    shuffled_result = gate_signal_verification(
        model=model,
        X=X,
        y=y,
        n_shuffles=100,
        random_state=42
    )
    
    print(shuffled_result)
    # GateResult(name='shuffled_target', status=PASS, ...)
    
    # If your model beats shuffled targets, the gate halts so you can investigate
    # whether the signal is a legitimate temporal pattern or data leakage.
    if shuffled_result.status.name == "HALT":
        raise ValueError("Signal detected — investigate (legitimate or leakage?)")
except ValueError as e:
    print('STEP 2 RAISED:', e)
# Step 4
from temporalcv import dm_test

# Get predictions from both models
model.fit(X[:150], y[:150])
model_preds = model.predict(X[150:])
persistence_preds = np.zeros(len(y[150:]))  # Persistence predicts 0 change

# Actual values
actuals = y[150:]

# Compute errors
model_errors = actuals - model_preds
persistence_errors = actuals - persistence_preds

# Diebold-Mariano test
result = dm_test(
    errors_1=model_errors,
    errors_2=persistence_errors,
    h=1,  # 1-step forecast
    loss="absolute"
)

print(f"DM statistic: {result.statistic:.3f}")
print(f"p-value: {result.pvalue:.4f}")
print(f"Significant at 5%: {result.significant_at_05}")

print('persistence_preds unique values:', np.unique(persistence_preds))
print('true persistence (y_{t-1}) = X[150:,0]; first 3:', X[150:153,0], ' vs zeros')
pe=actuals-X[150:,0]; r2=dm_test(model_errors,pe,h=1,loss='absolute'); print('DM vs real persistence: stat=%.3f p=%.4f'%(r2.statistic,r2.pvalue))
print('mean |y| level=%.3f, sd(y)=%.3f'%(np.mean(np.abs(y)),np.std(y)))
