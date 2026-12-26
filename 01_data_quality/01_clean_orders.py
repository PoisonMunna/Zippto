"""
Section 01: Data Quality Audit & Cleaning Pipeline
Reads raw files from 00_dataset/, audits all planted data quality issues
(duplicates, city spellings, UTC vs IST timestamps, negative refund rows,
test orders, cancelled orders), and exports cleaned tables to data_clean/.
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "00_dataset"
CLEAN_DIR = ROOT_DIR / "data_clean"
OUT_DIR = Path(__file__).resolve().parent
CLEAN_DIR.mkdir(exist_ok=True)

LAUNCH_TS = pd.Timestamp("2026-09-28 00:00:00")
CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}


def main():
    orders = pd.read_csv(RAW_DIR / "orders.csv", dtype=str, keep_default_na=False)
    stores = pd.read_csv(RAW_DIR / "stores.csv", dtype=str, keep_default_na=False)
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv", dtype=str, keep_default_na=False)
    rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")
    with open(RAW_DIR / "cost_sheet.json", encoding="utf-8") as f:
        costs = json.load(f)

    raw_rows = len(orders)

    # 1. UTC vs IST timestamp check & conversion
    is_utc = orders["created_at"].str.endswith("Z")
    utc_rows = int(is_utc.sum())

    ts_naive = pd.to_datetime(
        orders["created_at"].str.replace("T", " ", regex=False).str.replace("Z", "", regex=False)
    )
    ts_ist = ts_naive.copy()
    ts_ist.loc[is_utc] = ts_naive.loc[is_utc] + pd.Timedelta(hours=5, minutes=30)
    if ts_ist.isna().any():
        raise ValueError("Unparseable timestamps found")

    orders["created_at_ist"] = ts_ist
    utc_df = orders[is_utc].copy()
    utc_naive_night = ts_naive.loc[is_utc].dt.hour.isin([0, 1, 2, 3])
    utc_ist_night = utc_df["created_at_ist"].dt.hour.isin([0, 1, 2, 3])
    raw_shifted_out = int((utc_naive_night & ~utc_ist_night).sum())
    raw_shifted_in = int((~utc_naive_night & utc_ist_night).sum())
    raw_shifted_launch = int(((ts_naive.loc[is_utc] >= LAUNCH_TS) != (utc_df["created_at_ist"] >= LAUNCH_TS)).sum())

    # 2. City spellings normalization
    city_spelling_counts = orders["city"].value_counts().to_dict()
    orders["city_clean"] = orders["city"].str.strip().str.lower().map(CITY_MAP)
    if orders["city_clean"].isna().any():
        raise ValueError("Unmapped city values found")
    non_canonical_city_rows = int((orders["city"] != orders["city_clean"]).sum())

    # Numeric conversions
    for col in ["gmv", "discount", "delivery_fee"]:
        orders[col] = orders[col].astype(float)
    orders["promised_minutes"] = pd.to_numeric(orders["promised_minutes"], errors="coerce")
    orders["delivered_minutes"] = pd.to_numeric(orders["delivered_minutes"], errors="coerce")
    orders["is_test_bool"] = orders["is_test"].str.lower() == "true"

    # 3. Duplicate removal by order_id
    dup_total = int(orders["order_id"].duplicated().sum())
    exact_dup = int(orders.duplicated().sum())
    orders_dedup = orders.drop_duplicates(subset=["order_id"], keep="first").copy()

    # 4. Refund rows (-R suffix) linked by base order_id
    refunds = orders_dedup[orders_dedup["status"] == "REFUNDED"].copy()
    refunds["base_order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
    refunds["refund_amount"] = -refunds["gmv"]

    # 5. Exclude test & cancelled orders -> keep DELIVERED non-test orders
    test_unique = int(orders_dedup["is_test_bool"].sum())
    cancelled_non_test_unique = int(
        ((orders_dedup["status"] == "CANCELLED") & (~orders_dedup["is_test_bool"])).sum()
    )
    deliv = orders_dedup[
        (orders_dedup["status"] == "DELIVERED") & (~orders_dedup["is_test_bool"])
    ].copy()

    # Join refunds onto delivered orders
    refund_agg = refunds.groupby("base_order_id")["refund_amount"].sum()
    deliv["refund_amount"] = deliv["order_id"].map(refund_agg).fillna(0.0)
    deliv["net_gmv"] = deliv["gmv"] - deliv["refund_amount"]
    deliv["is_refunded"] = (deliv["refund_amount"] > 0).astype(int)

    # Time & cost features
    deliv["order_date_ist"] = deliv["created_at_ist"].dt.date
    deliv["order_hour_ist"] = deliv["created_at_ist"].dt.hour
    deliv["is_night"] = deliv["order_hour_ist"].isin([0, 1, 2, 3]).astype(int)
    deliv["day_night"] = np.where(deliv["is_night"] == 1, "Night", "Day")
    deliv["hour_band"] = np.select(
        [
            deliv["order_hour_ist"].between(0, 3),
            deliv["order_hour_ist"].between(4, 5),
            deliv["order_hour_ist"].between(6, 21),
        ],
        ["00-04 Night", "04-06 Early Morning", "06-22 Day"],
        default="22-24 Late Evening",
    )
    deliv["week_num"] = (((deliv["created_at_ist"] - pd.Timestamp("2026-08-03")) // pd.Timedelta(days=7)) + 1).astype(int)
    deliv["since_launch"] = (deliv["created_at_ist"] >= LAUNCH_TS).astype(int)
    deliv["is_on_time"] = (deliv["delivered_minutes"] <= deliv["promised_minutes"]).astype(int)

    deliv = deliv.merge(rider_cost, left_on="order_hour_ist", right_on="hour", how="left")
    deliv["packaging_cost"] = float(costs["packaging_cost_per_order"])
    deliv["net_revenue"] = float(costs["gross_margin_on_goods"]) * (deliv["gmv"] - deliv["discount"]) + deliv["delivery_fee"]
    deliv["cm_before_store"] = deliv["net_revenue"] - deliv["rider_cost_per_order"] - deliv["packaging_cost"]

    # Clean UTC shift impact on delivered orders
    clean_utc = deliv[deliv["source_system"] == "legacy_pos"]
    clean_naive_h = (clean_utc["created_at_ist"] - pd.Timedelta(hours=5, minutes=30)).dt.hour
    clean_ist_h = clean_utc["order_hour_ist"]
    clean_shifted_out = int((clean_naive_h.isin([0, 1, 2, 3]) & ~clean_ist_h.isin([0, 1, 2, 3])).sum())
    clean_shifted_in = int((~clean_naive_h.isin([0, 1, 2, 3]) & clean_ist_h.isin([0, 1, 2, 3])).sum())

    # Export cleaned CSVs
    orders_export = deliv[
        [
            "order_id", "customer_id", "store_id", "rider_id", "city_clean",
            "created_at_ist", "order_date_ist", "order_hour_ist", "source_system",
            "status", "gmv", "discount", "delivery_fee", "promo_code",
            "promised_minutes", "delivered_minutes", "is_on_time", "is_night",
            "day_night", "hour_band", "week_num", "since_launch",
            "refund_amount", "net_gmv", "is_refunded",
            "rider_cost_per_order", "packaging_cost", "net_revenue", "cm_before_store",
        ]
    ].rename(columns={"city_clean": "city"})
    orders_export.to_csv(CLEAN_DIR / "orders_clean.csv", index=False)

    refunds[
        ["order_id", "base_order_id", "customer_id", "store_id", "city_clean", "created_at_ist", "source_system", "refund_amount"]
    ].rename(columns={"city_clean": "city"}).to_csv(CLEAN_DIR / "refunds_clean.csv", index=False)

    # Full store-nights calendar since launch (includes zero-order store-nights)
    all_nights = pd.date_range(LAUNCH_TS.date(), deliv.loc[deliv["since_launch"] == 1, "order_date_ist"].max(), freq="D").date
    night_stores = stores[stores["night_enabled"] == "True"][["store_id", "city"]].copy()
    store_nights = night_stores.assign(key=1).merge(pd.DataFrame({"night_date": all_nights, "key": 1}), on="key").drop(columns="key")
    store_nights["night_store_cost"] = float(costs["night_store_cost_per_store_per_night_inr"])
    sn_counts = (
        deliv[(deliv["since_launch"] == 1) & (deliv["is_night"] == 1)]
        .groupby(["store_id", "order_date_ist"])
        .size()
        .rename("night_orders")
        .reset_index()
        .rename(columns={"order_date_ist": "night_date"})
    )
    store_nights = store_nights.merge(sn_counts, on=["store_id", "night_date"], how="left")
    store_nights["night_orders"] = store_nights["night_orders"].fillna(0).astype(int)
    store_nights.to_csv(CLEAN_DIR / "store_nights_since_launch.csv", index=False)

    # Experiment summary export
    cust_night_cnt = deliv[(deliv["since_launch"] == 1) & (deliv["is_night"] == 1)].groupby("customer_id")["order_id"].count()
    exp_users = exp.copy()
    exp_users["night_orders_since_launch"] = exp_users["customer_id"].map(cust_night_cnt).fillna(0).astype(int)
    exp_users.to_csv(CLEAN_DIR / "experiment_user_summary.csv", index=False)

    audit = {
        "raw_rows": raw_rows,
        "after_dedup_rows": len(orders_dedup),
        "final_clean_delivered_orders": len(deliv),
        "since_launch_delivered_orders": int((deliv["since_launch"] == 1).sum()),
        "duplicates": {
            "removed": dup_total,
            "exact_row_duplicates": exact_dup,
            "cross_system_or_city_casing_duplicates": dup_total - exact_dup,
        },
        "utc_vs_ist": {
            "raw_utc_rows": utc_rows,
            "raw_shifted_out_of_night": raw_shifted_out,
            "raw_shifted_into_night": raw_shifted_in,
            "raw_shifted_across_launch": raw_shifted_launch,
            "clean_delivered_shifted_out_of_night": clean_shifted_out,
            "clean_delivered_shifted_into_night": clean_shifted_in,
        },
        "city_spellings": {
            "non_canonical_rows_fixed": non_canonical_city_rows,
            "raw_value_counts": city_spelling_counts,
            "clean_city_counts": orders_export["city"].value_counts().to_dict(),
        },
        "refunds": {
            "raw_refund_rows": int((orders["status"] == "REFUNDED").sum()),
            "unique_refunds_linked": len(refunds),
        },
        "test_and_cancelled": {
            "raw_test_rows": int((orders["is_test"] == "True").sum()),
            "unique_test_excluded": test_unique,
            "raw_cancelled_rows": int((orders["status"] == "CANCELLED").sum()),
            "unique_non_test_cancelled_excluded": cancelled_non_test_unique,
        },
    }
    with open(OUT_DIR / "audit_summary.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
