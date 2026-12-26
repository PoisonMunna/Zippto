"""
Section 02: Unit Economics Margin Build-Up (Python)
Computes GMV -> Net Revenue after discounts -> Rider -> Packaging -> Night Store Cost
by hour band, city, and city x hour band since launch.
"""

from pathlib import Path
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT_DIR / "data_clean"
OUT_DIR = Path(__file__).resolve().parent


def agg_unit_econ(df_sub: pd.DataFrame, group_cols: list, store_cost_fn):
    g = df_sub.groupby(group_cols, as_index=False).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        discount=("discount", "sum"),
        delivery_fee=("delivery_fee", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        cm_before_store=("cm_before_store", "sum"),
        refunds=("refund_amount", "sum"),
    )
    g["night_store_cost"] = g.apply(store_cost_fn, axis=1)
    g["total_cm"] = g["cm_before_store"] - g["night_store_cost"]
    for col in ["gmv", "discount", "delivery_fee", "net_revenue", "rider_cost", "packaging_cost", "night_store_cost", "total_cm"]:
        g[f"{col}_per_order"] = g[col] / g["orders"]
    return g


def main():
    clean = pd.read_csv(CLEAN_DIR / "orders_clean.csv")
    store_nights = pd.read_csv(CLEAN_DIR / "store_nights_since_launch.csv")

    sl = clean[clean["since_launch"] == 1].copy()
    total_store_cost = float(store_nights["night_store_cost"].sum())
    city_store_cost = store_nights.groupby("city")["night_store_cost"].sum().to_dict()

    by_hour_band = agg_unit_econ(
        sl,
        ["hour_band"],
        lambda r: total_store_cost if r["hour_band"] == "00-04 Night" else 0.0,
    )
    by_city = agg_unit_econ(
        sl,
        ["city"],
        lambda r: city_store_cost.get(r["city"], 0.0),
    )
    by_city_hour = agg_unit_econ(
        sl,
        ["city", "hour_band"],
        lambda r: city_store_cost.get(r["city"], 0.0) if r["hour_band"] == "00-04 Night" else 0.0,
    )

    by_hour_band.to_csv(OUT_DIR / "unit_econ_by_hour_band.csv", index=False)
    by_city.to_csv(OUT_DIR / "unit_econ_by_city.csv", index=False)
    by_city_hour.to_csv(OUT_DIR / "unit_econ_by_city_hour_band.csv", index=False)

    print("=== BY HOUR BAND (SINCE LAUNCH) ===")
    print(by_hour_band[["hour_band", "orders", "gmv_per_order", "net_revenue_per_order", "rider_cost_per_order", "packaging_cost_per_order", "night_store_cost_per_order", "total_cm_per_order", "total_cm"]].round(2).to_string(index=False))
    print("\n=== BY CITY x HOUR BAND (SINCE LAUNCH) ===")
    print(by_city_hour[["city", "hour_band", "orders", "gmv_per_order", "net_revenue_per_order", "night_store_cost_per_order", "total_cm_per_order", "total_cm"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
