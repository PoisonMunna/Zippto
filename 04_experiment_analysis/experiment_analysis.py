"""
Section 04: Experiment Analysis (Python)
Checks SRM & baseline balance, measures treatment effect on conversion,
frequency, AOV, net revenue, and variable CM with p-values & 95% CIs,
and tests for weekly novelty decay across Weeks 9-16.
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


def two_prop_ztest(x1: int, n1: int, x2: int, n2: int) -> dict:
    p1, p2 = x1 / n1, x2 / n2
    p_pool = (x1 + x2) / (n1 + n2)
    se_pool = np.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se_pool
    pval = 2 * (1 - stats.norm.cdf(abs(z)))
    se_diff = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return {
        "p_treatment": p1,
        "p_control": p2,
        "diff": p1 - p2,
        "rel_lift_pct": (p1 - p2) / p2 * 100.0,
        "ci95_diff": [p1 - p2 - 1.96 * se_diff, p1 - p2 + 1.96 * se_diff],
        "z_stat": float(z),
        "p_value": float(pval),
    }


def welch_diff(a: np.ndarray, b: np.ndarray) -> dict:
    m1, m2 = float(np.mean(a)), float(np.mean(b))
    s1, s2 = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))
    n1, n2 = len(a), len(b)
    se = np.sqrt(s1 / n1 + s2 / n2)
    t_stat, p_val = stats.ttest_ind(a, b, equal_var=False)
    diff = m1 - m2
    return {
        "mean_treatment": m1,
        "mean_control": m2,
        "diff": diff,
        "rel_lift_pct": (diff / m2 * 100.0) if m2 != 0 else None,
        "ci95_diff": [diff - 1.96 * se, diff + 1.96 * se],
        "t_stat": float(t_stat),
        "p_value": float(p_val),
    }


def main():
    customers = pd.read_csv(RAW_DIR / "customers.csv", dtype=str, keep_default_na=False)
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv", dtype=str, keep_default_na=False)
    clean = pd.read_csv(CLEAN_DIR / "orders_clean.csv")

    exp_full = exp.merge(customers[["customer_id", "city", "signup_date"]], on="customer_id", how="left")
    pre = clean[clean["since_launch"] == 0]
    sl = clean[clean["since_launch"] == 1]
    sl_night = sl[sl["is_night"] == 1]

    pre_user = pre.groupby("customer_id").agg(pre_orders=("order_id", "count"), pre_gmv=("gmv", "sum"))
    post_night_user = sl_night.groupby("customer_id").agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_net_rev=("net_revenue", "sum"),
        night_cm_before_store=("cm_before_store", "sum"),
    )

    u = exp_full.merge(pre_user, on="customer_id", how="left").merge(post_night_user, on="customer_id", how="left").fillna(0)
    u["converted_night"] = (u["night_orders"] >= 1).astype(int)

    fd_u = u[u["experiment_group"] == "free_delivery"]
    ct_u = u[u["experiment_group"] == "control"]
    n_fd, n_ct = len(fd_u), len(ct_u)

    # 1. Randomisation & SRM checks
    srm_chi2, srm_p = stats.chisquare([n_fd, n_ct], [len(u) / 2, len(u) / 2])
    city_chi2, city_p, _, _ = stats.chi2_contingency(pd.crosstab(u["experiment_group"], u["city"]))
    pre_orders_bal = welch_diff(fd_u["pre_orders"].values, ct_u["pre_orders"].values)
    pre_gmv_bal = welch_diff(fd_u["pre_gmv"].values, ct_u["pre_gmv"].values)

    # 2. Primary metrics
    conv_res = two_prop_ztest(int(fd_u["converted_night"].sum()), n_fd, int(ct_u["converted_night"].sum()), n_ct)
    freq_all_res = welch_diff(fd_u["night_orders"].values, ct_u["night_orders"].values)
    freq_buyers_res = welch_diff(fd_u.loc[fd_u["night_orders"] > 0, "night_orders"].values, ct_u.loc[ct_u["night_orders"] > 0, "night_orders"].values)

    sl_night_exp = sl_night.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
    fd_ord = sl_night_exp[sl_night_exp["experiment_group"] == "free_delivery"]
    ct_ord = sl_night_exp[sl_night_exp["experiment_group"] == "control"]

    aov_res = welch_diff(fd_ord["gmv"].values, ct_ord["gmv"].values)
    net_rev_order_res = welch_diff(fd_ord["net_revenue"].values, ct_ord["net_revenue"].values)
    cm_order_res = welch_diff(fd_ord["cm_before_store"].values, ct_ord["cm_before_store"].values)
    cm_user_res = welch_diff(fd_u["night_cm_before_store"].values, ct_u["night_cm_before_store"].values)

    # 3. Weekly novelty decay (Weeks 9-16)
    weekly_rows = []
    for wk in sorted(sl_night["week_num"].unique()):
        wk_df = sl_night_exp[sl_night_exp["week_num"] == wk]
        wk_cnt = wk_df.groupby("customer_id")["order_id"].count()
        fd_w = fd_u["customer_id"].map(wk_cnt).fillna(0).values
        ct_w = ct_u["customer_id"].map(wk_cnt).fillna(0).values

        w_freq = welch_diff(fd_w, ct_w)
        w_conv = two_prop_ztest(int((fd_w > 0).sum()), n_fd, int((ct_w > 0).sum()), n_ct)
        weekly_rows.append(
            {
                "week": int(wk),
                "fd_orders": int(fd_w.sum()),
                "ct_orders": int(ct_w.sum()),
                "fd_orders_per_user": round(w_freq["mean_treatment"], 5),
                "ct_orders_per_user": round(w_freq["mean_control"], 5),
                "freq_lift_pct": round(w_freq["rel_lift_pct"], 2),
                "freq_p_value": round(w_freq["p_value"], 6),
                "fd_conv_pct": round(w_conv["p_treatment"] * 100, 2),
                "ct_conv_pct": round(w_conv["p_control"] * 100, 2),
                "conv_lift_pct": round(w_conv["rel_lift_pct"], 2),
            }
        )

    novelty_df = pd.DataFrame(weekly_rows)
    novelty_df.to_csv(OUT_DIR / "weekly_novelty.csv", index=False)

    results = {
        "randomisation_check": {
            "n_free_delivery": n_fd,
            "n_control": n_ct,
            "srm_chi2": float(srm_chi2),
            "srm_p_value": float(srm_p),
            "city_balance_chi2": float(city_chi2),
            "city_balance_p_value": float(city_p),
            "pre_orders_balance": pre_orders_bal,
            "pre_gmv_balance": pre_gmv_bal,
        },
        "conversion": conv_res,
        "frequency_per_assigned_user": freq_all_res,
        "frequency_per_night_buyer": freq_buyers_res,
        "aov_per_night_order": aov_res,
        "net_revenue_per_night_order": net_rev_order_res,
        "cm_before_store_per_night_order": cm_order_res,
        "cm_before_store_per_assigned_user": cm_user_res,
        "weekly_novelty": weekly_rows,
    }
    with open(OUT_DIR / "experiment_metrics.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("SRM p-value:", round(srm_p, 4), "| City balance p-value:", round(city_p, 4))
    print("Conversion lift:", round(conv_res["rel_lift_pct"], 2), "% p=", round(conv_res["p_value"], 4))
    print("Frequency/user lift:", round(freq_all_res["rel_lift_pct"], 2), "% p=", freq_all_res["p_value"])
    print("AOV diff:", round(aov_res["diff"], 2), "p=", round(aov_res["p_value"], 4))
    print("Var CM/order diff:", round(cm_order_res["diff"], 2), "p=", cm_order_res["p_value"])
    print("\nWeekly Novelty:")
    print(novelty_df.to_string(index=False))


if __name__ == "__main__":
    main()
