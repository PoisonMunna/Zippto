"""
Section 03: Solve & Verify the 12 Business Questions (Python)
Reads cleaned tables from data_clean/ and raw audit counts from 00_dataset/orders.csv.
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "00_dataset"
CLEAN_DIR = ROOT_DIR / "data_clean"
OUT_DIR = Path(__file__).resolve().parent


def main():
    raw = pd.read_csv(RAW_DIR / "orders.csv", dtype=str, keep_default_na=False)
    clean = pd.read_csv(CLEAN_DIR / "orders_clean.csv")
    store_nights = pd.read_csv(CLEAN_DIR / "store_nights_since_launch.csv")
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv", dtype=str, keep_default_na=False)

    sl = clean[clean["since_launch"] == 1].copy()
    total_night_store_cost = float(store_nights["night_store_cost"].sum())

    # Q1: Clean delivered orders (all 16 weeks)
    q1 = len(clean)

    # Q2: Net GMV by city since launch, ranked
    q2 = (
        sl.groupby("city", as_index=False)
        .agg(orders=("order_id", "count"), gross_gmv=("gmv", "sum"), refunds=("refund_amount", "sum"), net_gmv=("net_gmv", "sum"))
        .sort_values("net_gmv", ascending=False)
        .reset_index(drop=True)
    )
    q2["rank"] = q2.index + 1

    # Q3: Night order share since launch (%)
    night_cnt = int((sl["is_night"] == 1).sum())
    total_sl = len(sl)
    q3_pct = night_cnt / total_sl * 100.0

    # Q4: AOV (GMV) Night vs Day since launch
    q4 = sl.groupby("day_night")["gmv"].agg(orders="count", aov="mean", total_gmv="sum")

    # Q5: On-time % Night vs Day since launch
    q5 = sl.groupby("day_night")["is_on_time"].agg(orders="count", on_time_orders="sum", on_time_pct=lambda s: s.mean() * 100.0)

    # Q6: Contribution margin per order since launch
    q6 = sl.groupby("day_night").agg(
        orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        cm_before_store=("cm_before_store", "sum"),
    )
    q6["night_store_cost"] = np.where(q6.index == "Night", total_night_store_cost, 0.0)
    q6["contribution_margin"] = q6["cm_before_store"] - q6["night_store_cost"]
    q6["cm_per_order"] = q6["contribution_margin"] / q6["orders"]

    # Q7: City with most negative CM per night order
    city_sc = store_nights.groupby("city")["night_store_cost"].sum()
    q7 = (
        sl[sl["is_night"] == 1]
        .groupby("city")
        .agg(night_orders=("order_id", "count"), cm_before_store=("cm_before_store", "sum"))
    )
    q7["night_store_cost"] = q7.index.map(city_sc)
    q7["contribution_margin"] = q7["cm_before_store"] - q7["night_store_cost"]
    q7["cm_per_night_order"] = q7["contribution_margin"] / q7["night_orders"]
    q7 = q7.sort_values("cm_per_night_order")

    # Q8: Night repeat rate
    cust_night = sl[sl["is_night"] == 1].groupby("customer_id")["order_id"].count()
    repeat_cnt = int((cust_night >= 2).sum())
    q8_pct = repeat_cnt / len(cust_night) * 100.0

    # Q9: Refund rate (refunded GMV as % of GMV)
    q9 = sl.groupby("day_night").agg(gross_gmv=("gmv", "sum"), refunded_gmv=("refund_amount", "sum"))
    q9["refund_rate_pct"] = q9["refunded_gmv"] / q9["gross_gmv"] * 100.0

    # Q10: Duplicate order rows removed
    q10 = int(raw["order_id"].duplicated().sum())

    # Q11: Raw rows stamped in UTC
    q11 = int(raw["created_at"].str.endswith("Z").sum())

    # Q12: Experiment lift
    exp_u = exp.copy()
    exp_u["night_orders"] = exp_u["customer_id"].map(cust_night).fillna(0).astype(int)
    q12 = exp_u.groupby("experiment_group").agg(
        assigned_users=("customer_id", "count"),
        night_orders=("night_orders", "sum"),
        orders_per_user=("night_orders", "mean"),
    )
    fd_rate = float(q12.loc["free_delivery", "orders_per_user"])
    ct_rate = float(q12.loc["control", "orders_per_user"])
    lift_pct = (fd_rate - ct_rate) / ct_rate * 100.0

    summary = {
        "Q1_clean_delivered_orders_all_16w": q1,
        "Q2_net_gmv_by_city_since_launch": q2.round(2).to_dict(orient="records"),
        "Q3_night_order_share_since_launch_pct": round(q3_pct, 2),
        "Q4_aov_since_launch": q4.round(2).to_dict(orient="index"),
        "Q5_ontime_pct_since_launch": q5.round(2).to_dict(orient="index"),
        "Q6_cm_per_order_since_launch": q6.round(2).to_dict(orient="index"),
        "Q7_city_night_cm_per_order": q7.round(2).to_dict(orient="index"),
        "Q7_most_negative_city": str(q7.index[0]),
        "Q8_night_repeat_rate_pct": round(q8_pct, 2),
        "Q9_refund_rate_pct_since_launch": q9.round(2).to_dict(orient="index"),
        "Q10_duplicate_order_rows_removed": q10,
        "Q11_raw_rows_utc": q11,
        "Q12_experiment": {
            "groups": q12.round(6).to_dict(orient="index"),
            "lift_pct": round(lift_pct, 2),
        },
    }
    with open(OUT_DIR / "answers_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
