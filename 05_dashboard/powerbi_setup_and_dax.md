# M5 · Dashboard Setup (Streamlit Public App + Power BI)

- **Live Public Streamlit Dashboard (No Login):** https://36n6rytkygednfelitaysv.streamlit.app/
- **Python Streamlit App:** [streamlit_dashboard.py](streamlit_dashboard.py) | [requirements.txt](requirements.txt)
- **Streamlit Visual Preview:** [streamlit_dashboard_preview.png](streamlit_dashboard_preview.png)
- **MySQL Views:** [powerbi_views.sql](powerbi_views.sql)
- **Clean CSV Exports (direct import):** [data_clean/](../data_clean/)

## 0. Run or Deploy the Python Streamlit Dashboard
```powershell
pip install -r 05_dashboard/requirements.txt
streamlit run 05_dashboard/streamlit_dashboard.py
```
To host a **login-free public dashboard link** on **Streamlit Community Cloud**: push this repo to GitHub, go to `share.streamlit.io`, select `05_dashboard/streamlit_dashboard.py` as the main file, and deploy. It includes all 6 KPIs (`Orders`, `Net GMV`, `AOV`, `Margin/Order`, `Repeat Rate %`, `On-Time %`), all 4 filters (`City`, `Hour Band`, `Week`, `Experiment Group`), and interactive drill-down (`City → Store → Hour Band → Order Date`).

## 1. Load Data into MySQL & Connect Power BI
Run the SQL scripts in order:
```powershell
& "C:\Program Files\MySQL\MySQL Server 9.1\bin\mysql.exe" --local-infile=1 -u root -p < 01_data_quality\01_clean_orders.sql
& "C:\Program Files\MySQL\MySQL Server 9.1\bin\mysql.exe" -u root -p < 05_dashboard\powerbi_views.sql
```
In **Power BI Desktop → Get Data → MySQL database** (`Server: localhost`, `Database: zippto_night_owl`), import `vw_pbi_orders`, `vw_pbi_store_nights`, and `vw_pbi_experiment_users` (or import the matching CSVs from `data_clean/` + `00_dataset/stores.csv` + `00_dataset/experiment_assignment.csv`).

## 2. Essential DAX Measures
```dax
Total Orders = COUNTROWS(vw_pbi_orders)
Night Orders = CALCULATE([Total Orders], vw_pbi_orders[is_night] = 1)
Net GMV = SUM(vw_pbi_orders[net_gmv])
AOV (GMV) = AVERAGE(vw_pbi_orders[gmv])
On-Time % = DIVIDE(SUM(vw_pbi_orders[is_on_time]), [Total Orders])
Refund Rate % = DIVIDE(SUM(vw_pbi_orders[refund_amount]), SUM(vw_pbi_orders[gmv]))

Night Buyers = CALCULATE(DISTINCTCOUNT(vw_pbi_orders[customer_id]), vw_pbi_orders[is_night] = 1)
Repeat Night Buyers (2+) =
CALCULATE(
    COUNTROWS(
        FILTER(VALUES(vw_pbi_orders[customer_id]),
               CALCULATE(COUNTROWS(vw_pbi_orders), vw_pbi_orders[is_night] = 1) >= 2)
    )
)
Night Repeat Rate % = DIVIDE([Repeat Night Buyers (2+)], [Night Buyers])

Night Store Cost = SUM(vw_pbi_store_nights[night_store_cost])
Total Contribution Margin =
SUM(vw_pbi_orders[cm_before_store])
- IF(
    SELECTEDVALUE(vw_pbi_orders[day_night]) = "Day"
    || SELECTEDVALUE(vw_pbi_orders[hour_band]) IN {"06-22 Day", "22-24 Late Evening"},
    0,
    [Night Store Cost]
)
CM per Order = DIVIDE([Total Contribution Margin], [Total Orders])
Night Orders per Assigned User =
DIVIDE(SUM(vw_pbi_experiment_users[night_orders_since_launch]), COUNTROWS(vw_pbi_experiment_users))
```

## 3. Filters, Drill-Down & Layout
- **Global Slicers:** `city`, `hour_band`, `week_num`, `experiment_group` (and `launch_phase` defaulted to Post-Launch).
- **Drill-Down Hierarchy:** `city` → `store_id` → `hour_band` → `order_date_ist`.
- **Pages:**
  1. **Executive Overview:** KPI cards (`Orders`, `Net GMV`, `AOV`, `CM/order`, `Repeat Rate %`, `On-Time %`), Night vs Day Margin Waterfall, Weekly Trend (`week_num` 9–16).
  2. **City & Hour-Band Unit Economics:** Drill-down matrix by `city → store_id`, Hour-Band CM/order bar chart, Store-Night density vs break-even (`47.2 orders/night`).
  3. **Experiment & Novelty Decay:** `free_delivery` vs `control` lift (`+14.85%`), Weekly Lift Decay (`+36.57%` Wk 9 → `-0.03%` Wk 16), Variable CM/order (`+₹61.99` vs `+₹37.26`).

## 4. Public No-Login Check
Open the published dashboard URL in an **Incognito browser window** before submitting. Power BI *Publish to web* requires a work/school tenant with admin permission enabled; if unavailable, host the clean views on Looker Studio or Streamlit Community Cloud for the login-free public link while keeping `.pbix` in the repo.
