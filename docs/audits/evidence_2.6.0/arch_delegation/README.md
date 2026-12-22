# Evidence for 2.6.0: the tests delegated to arch (#81, #93)

`spa_test`, `reality_check_test` and `pp_test` call arch from 2.6.0. These scripts give the numbers
that the changelog and the docstrings quote. Each has a fixed seed, and each `.out` file is the
output of the command beside it. They were run on Python 3.12 with arch 9.0.0, numpy 2.5.5,
scipy 1.18.1 and statsmodels 0.15.0.

| Script | Command | Output | What it shows |
|---|---|---|---|
| `compare_releases.py` | `python compare_releases.py` | `compare_2.5.0.out`, `compare_2.6.0_branch.out` | The three functions on fixed data, once with release 2.5.0 installed and once with this branch |
| `size_and_power.py` | `python size_and_power.py` | `size_and_power_2.5.0.out`, `size_and_power_2.6.0_branch.out` | Rejection rates at 5%: the designs and seeds of `tests/monte_carlo/test_arch_delegation_size.py` |
| `block_length_rule.py` | `python block_length_rule.py 2000` | `block_length_rule.out` | Size of arch's SPA under the two default block lengths, which decided the default |
| `units_and_ties.py` | `python units_and_ties.py` | `units_and_ties.out` | arch alone on data in very small units, against the wrappers; and how far exact ties move a p-value |
| `e5_design.py` | (imported) | | The data design of the audit's experiment E5, copied from the frozen record |

Run them from this folder, so that `e5_design` imports. The branch's outputs print
`temporalcv 2.5.0` because the version number changes only in the release commit.

## Results

**Fixed data** (500 observations, mean block length 10, 10,000 draws):

| Case | 2.5.0 | This branch |
|---|---|---|
| D2, one better model: `spa_test` `pvalue` | 0.5038 | 0.0023 |
| D2: `spa_test` `statistic` | 87.803 | 3.871 |
| D3, one slightly better model and 40 poor ones: `spa_test` `pvalue` | 0.6923 | 0.0468 |
| D1, ten equal models: `spa_test` `pvalue` | 0.8339 | 0.4592 |
| D3: `reality_check_test` `pvalue` | 0.6695 | 0.8650 |
| D2: `reality_check_test` `statistic` | 87.803 | 5.662 |
| Unit root with AR(1) differences: `pp_test` `statistic` (`lags_used`) | 3.2649 (0) | 1.2148 (15) |

**Rejection rates at 5%:**

| Design | 2.5.0 | This branch |
|---|---|---|
| `spa_test`, five models on the null, 600 data sets | 0.000 | 0.060 |
| `spa_test`, one better model, 200 data sets | 0.000 | 0.700 |
| `pp_test`, unit root with AR(1) differences, 1,000 series | 0.104 | 0.029 |

**Default block length** (2,000 data sets per cell; five models on the null):

| n | AR(1) coefficient | `floor(n^(1/3))` | `floor(sqrt(n))` |
|---|---|---|---|
| 100 | 0.0 | 0.056 | 0.068 |
| 100 | 0.5 | 0.062 | 0.064 |
| 100 | 0.8 | 0.088 | 0.068 |
| 100 | 0.9 | 0.133 | 0.070 |
| 500 | 0.0 | 0.057 | 0.060 |
| 500 | 0.5 | 0.063 | 0.061 |
| 500 | 0.8 | 0.074 | 0.070 |
| 500 | 0.9 | 0.090 | 0.061 |

The standard error of each rate is 0.005 to 0.008. With `floor(sqrt(n))` the rate stays between
6.0% and 7.0%; with `floor(n^(1/3))` it rises with the persistence of the errors. Neither rule
reaches the nominal 5% exactly: five models on the least favourable null are a hard case at these
sample sizes.

**Units** (`units_and_ties.py`). arch compares standard errors with machine epsilon, an absolute
number. The wrappers divide the data by a power of two first.

| Case | arch alone | The wrapper |
|---|---|---|
| SPA statistic, errors of the order of 1 | 3.159 | 3.159 |
| SPA statistic, the same errors × 2⁻³⁰ | 0.0013 | 3.159 |
| Phillips–Perron statistic, a random walk of the order of 1 | −1.064 | −1.064 |
| Phillips–Perron statistic, the same series × 2⁻⁵² | −2.8e32 | −1.064 |

**Ties** (the same script). The loss differential is −1, 0 or 1 with a mean of exactly 0, so
many bootstrap draws equal the observed statistic; arch counts a tie as not exceeding it.
Multiplying the errors by 0.1 breaks the ties by rounding:

| Observations that are not zero, of 500 | p, errors × 1 | p, errors × 0.1 |
|---|---|---|
| 2 | 0.349 | 0.657 |
| 10 | 0.428 | 0.564 |
| 50 | 0.467 | 0.516 |
| 250 | 0.491 | 0.520 |

The two functions warn when a loss differential takes fewer than 20 distinct values, or is one
value in at least 90% of the periods.

## Not shown here

- Hansen's (2005) Table 2 is not reproduced; that is a row of the replication suite (2.7.0).
- One dependence design (AR(1) errors) and one number of models (five) for the block rule.
- The Model Confidence Set and StepM (#91) are not part of this change.
