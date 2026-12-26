"""
Section 08 (Bonus 1): Do Night Users Order More During the Day Too?
Runs both:
1. Causal experiment test: free_delivery (night-only waiver) vs control on day orders/user
2. Difference-in-Differences (DiD): pre-launch vs post-launch day orders for night adopters vs non-adopters
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "00_dataset"
CLEAN_DIR = ROOT_DIR / "data_clean"
OUT_DIR = Path(__file__).resolve().parent


def welch_diff(a: np.ndarray, b: np.ndarray) -> dict:
    m1, m2 = float(np.mean(a)), float(np.mean(b))
    s1, s2 = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))
    se = np.sqrt(s1 / len(a) + s2 / len(b))
    t_stat, p_val = stats.ttest_ind(a, b, equal_var=False)
    diff = m1 - m2
    return {
        "mean_group_1": round(m1, 4),
        "mean_group_2": round(m2, 4),
        "diff": round(diff, 4),
        "ci95_diff": [round(diff - 1.96 * se, 4), round(diff + 1.96 * se, 4)],
        "t_stat": round(float(t_stat), 4),
        "p_value": round(float(p_val), 6),
    }


def main():
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv", dtype=str, keep_default_na=False)
    clean = pd.read_csv(CLEAN_DIR / "orders_clean.csv")

    pre = clean[clean["since_launch"] == 0]
    sl = clean[clean["since_launch"] == 1]

    pre_u = pre.groupby("customer_id").size().rename("pre_orders")
    post_day_u = sl[sl["is_night"] == 0].groupby("customer_id").size().rename("post_day_orders")
    post_night_u = sl[sl["is_night"] == 1].groupby("customer_id").size().rename("post_night_orders")

    u = exp.join(pre_u, on="customer_id").join(post_day_u, on="customer_id").join(post_night_u, on="customer_id").fillna(0)
    u["is_night_adopter"] = (u["post_night_orders"] >= 1).astype(int)
    u["day_change"] = u["post_day_orders"] - u["pre_orders"]

    fd = u[u["experiment_group"] == "free_delivery"]
    ct = u[u["experiment_group"] == "control"]
    adopters = u[u["is_night_adopter"] == 1]
    non_adopters = u[u["is_night_adopter"] == 0]

    res = {
        "causal_experiment_day_orders_fd_vs_control": welch_diff(fd["post_day_orders"].values, ct["post_day_orders"].values),
        "night_adopter_count": int(len(adopters)),
        "non_adopter_count": int(len(non_adopters)),
        "pre_launch_orders_adopter_vs_non": welch_diff(adopters["pre_orders"].values, non_adopters["pre_orders"].values),
        "post_launch_day_orders_adopter_vs_non": welch_diff(adopters["post_day_orders"].values, non_adopters["post_day_orders"].values),
        "did_day_orders_change_adopter_vs_non": welch_diff(adopters["day_change"].values, non_adopters["day_change"].values),
    }

    with open(OUT_DIR / "day_spillover_results.json", "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)

    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
