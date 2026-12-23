# Regime indicators and later rows (#133)

Evidence for the change that adds `train_size` to `create_regime_indicators` and
`classify_regimes_from_changepoints`, and says in the docstrings that changepoint detection is
offline. The audit of 2026-12-08 found the problem (05 CVG-14): the regime indicators of a row
used later rows, while the module listed "creating regime indicators as features" among its uses
and said nothing of later rows.

## What changed

- **What the documentation says.** Both detectors find a changepoint with the rows after it. The
  variance detector compares the `window` rows on either side of each row, so that a changepoint
  at row `i` is found from the rows up to `i + window + min_segment_length - 2`, and it sets its
  threshold from the differences of the whole series. PELT minimizes a cost over the whole series,
  with a penalty that scales with its length and its noise. The labels of
  `classify_regimes_from_changepoints` come from statistics of whole segments, against thresholds
  taken across segments. The module docstring, both detectors, `detect_changepoints`, the two
  functions, `docs/api/changepoint.md` and the table of `docs/tutorials/feature_engineering_safety.md`
  now say this, and how to build features.
- **`train_size`**, keyword-only, in both functions: the number of training rows, the first ones.
  The changepoints must lie in them (a changepoint at or after `train_size` raises `ValueError`),
  the segment values and the thresholds come from them alone, and every later row takes the label
  of the last training segment, the regime known when training ends. `is_regime_change` and
  `periods_since_change` depend only on the changepoints and the position of a row, and are
  unchanged. Where `train_size` is the length of the series, the result is the default's.
- **The default**, `train_size=None`, is unchanged: every row is used. It describes a series; it
  does not give features.

## Scripts and outputs

- `lookahead.py` draws series of 120 rows, normal noise with standard deviation 0.5 and a level
  shift of 3 at row 60, and runs both detectors with the defaults of `detect_changepoints`. Its
  docstring states the three parts. It ran under arch's environment, which has ruptures 1.1.10,
  in about seven minutes on one core. Output: `lookahead_branch.out`; its first line is the start
  of the SHA-256 of the `changepoint.py` that was imported.

## Results

### 1. Where a changepoint is found, on the first rows of one series

On the series of seed 133, the variance detector finds the shift at row 60 first on 67 rows, and
places it there at row 59; on all 120 rows, at 60. PELT finds it first on 62 rows, at row 58, and
on 63 rows at 59; on all 120 rows, at 60.

### 2. Indicators of a row from the whole series, against those known at that row

For each row `t` from 19 to 119, the indicators built from a detection on the whole series against
those built from a detection on rows 0 to `t`. Mean number of the 101 rows that differ, over 200
series, and the share of series with such a row:

| indicator | variance | | PELT | |
|---|---|---|---|---|
| `is_regime_change` | 3.98 | 99.5% | 2.01 | 67.0% |
| `periods_since_change` | 7.25 | 100% | 10.99 | 100% |
| `regime_labels` | 0.02 | 1.5% | 7.18 | 60.5% |

Until a detection on rows 0 to `t` finds the shift, `periods_since_change` known at `t` counts
from the start of the series, where the one from the whole series counts from the shift.

### 3. Changepoints from the training rows, with and without `train_size`

The changepoints of the first `train_size` rows, and the rows after them replaced by
`10 + 5 z`, `z` standard normal. Rows of 120 whose indicators change, over 200 series:

| train_size | detector | with `train_size`, at most | without, mean | of them training rows |
|---|---|---|---|---|
| 40 | variance | 0 | 0.0 | 0.0 |
| 70 | variance | 0 | 117.6 | 68.6 |
| 100 | variance | 0 | 118.8 | 99.0 |
| 40 | PELT | 0 | 11.9 | 3.9 |
| 70 | PELT | 0 | 115.6 | 66.9 |
| 100 | PELT | 0 | 112.7 | 93.6 |

Without `train_size`, the later rows set the label of the last training segment and, through the
thresholds, of every segment: at 70 training rows they changed the labels of 68.6 of the 70
training rows. With 40 training rows the variance detector finds no changepoint, and one segment
alone is always `"MEDIUM"`.

## Limits

- One kind of series: one level shift, normal noise. The counts depend on the shift, the noise and
  the parameters of the detectors.
- `train_size` makes the indicators of the rows after the training rows a function of the training
  rows. Within the training rows, the indicators of a row still use the later training rows: a
  model fitted on them sees, in training, changepoints found with hindsight that it sees at
  prediction time only after the detection lag. That does not reach the test rows. The online mode
  of the audit's option A, in which the indicators of every row use only the rows up to it, is not
  built.
- The default is unchanged, so code that calls the two functions without `train_size` gets the
  same numbers as in 2.5.0.

## Reproduce

From this folder, with the repository's `src` on `PYTHONPATH` (PELT needs `ruptures`):

```bash
python lookahead.py
```
