"""
Section 08 (Bonus 2): 4-Week Night Demand Forecast (Weeks 17-20)
Uses Weeks 9-16 night order trend with 95% prediction intervals + 4-week steady-state
moving average and city-level allocation.
"""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT_DIR / "data_clean"
OUT_DIR = Path(__file__).resolve().parent


def main():
    clean = pd.read_csv(CLEAN_DIR / "orders_clean.csv")
    sl_night = clean[(clean["since_launch"] == 1) & (clean["is_night"] == 1)]

    weekly = (
        sl_night.groupby("week_num", as_index=False)
        .agg(night_orders=("order_id", "count"), night_gmv=("gmv", "sum"))
        .sort_values("week_num")
    )
    x = weekly["week_num"].values.astype(float)
    y = weekly["night_orders"].values.astype(float)
    slope, intercept, r_val, p_val, _ = stats.linregress(x, y)
    residuals = y - (intercept + slope * x)
    resid_se = np.sqrt(np.sum(residuals**2) / (len(x) - 2))
    t_crit = stats.t.ppf(0.975, df=len(x) - 2)
    ma4 = float(np.mean(y[-4:]))
    city_shares = sl_night["city"].value_counts(normalize=True).to_dict()

    rows = []
    for wk in [17, 18, 19, 20]:
        pred = intercept + slope * wk
        pred_se = resid_se * np.sqrt(1 + 1 / len(x) + ((wk - np.mean(x)) ** 2) / np.sum((x - np.mean(x)) ** 2))
        row = {
            "week": wk,
            "trend_forecast_orders": round(float(pred), 0),
            "pi95_low": round(float(pred - t_crit * pred_se), 0),
            "pi95_high": round(float(pred + t_crit * pred_se), 0),
            "ma4_flat_orders": round(ma4, 0),
        }
        for c, sh in city_shares.items():
            row[f"{c}_est"] = round(float(pred * sh), 0)
        rows.append(row)

    forecast_df = pd.DataFrame(rows)
    forecast_df.to_csv(OUT_DIR / "4week_night_forecast.csv", index=False)

    print(f"Linear trend: slope={slope:.2f} orders/week, R^2={r_val**2:.3f}, p={p_val:.4f}")
    print(f"Recent 4-week average (Weeks 13-16): {ma4:.0f} orders/week")
    print(forecast_df.to_string(index=False))


if __name__ == "__main__":
    main()
