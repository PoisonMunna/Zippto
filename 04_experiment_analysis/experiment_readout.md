# M4 · Experiment Readout (`free_delivery` vs. `control`)

- **Scripts:** [experiment_analysis.py](experiment_analysis.py) | [experiment_analysis.sql](experiment_analysis.sql)
- **Outputs:** [experiment_metrics.json](experiment_metrics.json) | [weekly_novelty.csv](weekly_novelty.csv)

## 1. Randomisation & Sample Ratio Mismatch (SRM) Checks — **PASSED**
- **Group Split (SRM):** `21,098` `free_delivery` vs. `20,902` `control` (`50.23%` vs. `49.77%`, $\chi^2 = 0.915$, $p = 0.339$ — no SRM).
- **City Balance:** $\chi^2 = 2.406$, $p = 0.492$ — balanced across all 4 cities.
- **Pre-Launch Baseline (Weeks 1–8):** Orders/user `3.4076` vs. `3.4141` ($p = 0.826$); GMV/user `₹1,961.78` vs. `₹1,972.91` ($p = 0.534$).

## 2. Primary Readout (Since Launch, Weeks 9–16)
| Metric | `free_delivery` | `control` | Diff (95% CI) | Rel. Lift | p-value | Significant? |
|---|---:|---:|---|---:|---:|---|
| **Night Conversion (% ≥1 order)** | 21.53% | 21.18% | +0.35 pp `[-0.43, +1.14]` | +1.67% | `0.377` | No |
| **Frequency (Night orders / user)** | 0.7467 | 0.6501 | +0.0966 `[+0.067, +0.126]` | **+14.85%** | `1.66e-10` | **Yes** |
| **Frequency (Orders / night buyer)** | 3.4685 | 3.0703 | +0.3982 `[+0.329, +0.467]` | **+12.97%** | `2.17e-29` | **Yes** |
| **Night AOV (GMV)** | ₹475.54 | ₹474.54 | +₹0.99 `[-4.19, +6.18]` | +0.21% | `0.707` | No |
| **Net Revenue / night order** | ₹102.26 | ₹126.99 | -₹24.73 `[-25.86, -23.59]` | **-19.47%** | `< 1e-16` | **Yes** |
| **Variable CM / night order** | +₹37.26 | +₹61.99 | -₹24.73 `[-25.86, -23.59]` | **-39.89%** | `< 1e-16` | **Yes** |
| **Variable CM / assigned user** | +₹27.82 | +₹40.30 | -₹12.48 `[-14.16, -10.80]` | **-30.96%** | `5.50e-48` | **Yes** |

## 3. Weekly Novelty Effect Check (Weeks 9–16)
| Week | `free_delivery` Orders/User | `control` Orders/User | Freq Lift (%) | p-value | Conv Lift (%) |
|---:|---:|---:|---:|---:|---:|
| **Wk 9** | 0.10840 | 0.07937 | **+36.57%** | `< 0.0001` | +29.68% |
| **Wk 10** | 0.10034 | 0.07889 | **+27.19%** | `< 0.0001` | +20.71% |
| **Wk 11** | 0.09536 | 0.08511 | **+12.05%** | `0.0023` | +8.24% |
| **Wk 12** | 0.09044 | 0.07904 | **+14.42%** | `0.0004` | +10.95% |
| **Wk 13** | 0.08830 | 0.08014 | **+10.19%** | `0.0112` | +7.80% |
| **Wk 14** | 0.09167 | 0.08148 | **+12.51%** | `0.0017` | +9.46% |
| **Wk 15** | 0.08797 | 0.08186 | +7.47% | `0.0620` | +6.21% |
| **Wk 16** | 0.08423 | 0.08425 | **-0.03%** | `0.9940` | -3.38% |

**Conclusion:** The free-delivery subsidy showed a sharp launch novelty spike (+36.57% in Week 9) that **decayed completely to zero by Week 16 (-0.03%, p = 0.994)** while destroying **39.9%** of per-order variable margin.
