# Bonus Analyses Summary (+30 pts)

## 1. Do Night Users Order More During the Day Too?
- **Scripts:** [day_order_spillover.py](day_order_spillover.py) | [day_order_spillover.sql](day_order_spillover.sql)
- **Causal Test (`free_delivery` vs. `control`):** Post-launch daytime orders/user = `3.4539` vs. `3.4213` (`+0.0326`, 95% CI `[-0.0260, +0.0912]`, $p = 0.275$) → **No causal daytime spillover**.
- **Difference-in-Differences (Night Adopters `n=8,968` vs. Non-Adopters `n=33,032`):**
  - Pre-launch (Weeks 1–8): `3.4539` vs. `3.3991` ($p = 0.130$)
  - Post-launch daytime (Weeks 9–16): `3.4391` vs. `3.4373` ($p = 0.960$)
  - DiD (Post minus Pre): **`-0.0530` orders/user** (`[-0.1141, +0.0081]`, $p = 0.089$) → **Night buyers do not order more during the day**.

## 2. 4-Week Night Demand Forecast (Weeks 17–20)
- **Script & CSV:** [night_demand_forecast.py](night_demand_forecast.py) | [4week_night_forecast.csv](4week_night_forecast.csv)
- **Method:** OLS linear trend across Weeks 9–16 (`slope = -51.61 orders/week`, $R^2 = 0.705$, $p = 0.0091$, driven by `free_delivery` novelty decay) paired with the recent 4-week steady-state average (`3,570 orders/week`):

| Week | Trend Forecast (95% PI) | Steady-State 4W Avg | Bengaluru | Mumbai | Gurugram | Hyderabad |
|---:|---:|---:|---:|---:|---:|---:|
| **Week 17** | **3,436** `(3,162 – 3,710)` | 3,570 | 1,179 | 1,051 | 613 | 593 |
| **Week 18** | **3,384** `(3,091 – 3,678)` | 3,570 | 1,161 | 1,035 | 604 | 584 |
| **Week 19** | **3,332** `(3,017 – 3,648)` | 3,570 | 1,144 | 1,019 | 595 | 575 |
| **Week 20** | **3,281** `(2,942 – 3,620)` | 3,570 | 1,126 | 1,003 | 586 | 566 |

## 3. "Ask the Data" Interactive Studio (Streamlit + Flask)
- **Live Public Streamlit Studio (No Login):** https://zippto-qclyeudqtmafq4jurxnbpe.streamlit.app/
- **Streamlit App (Same Cloud Config as Main Dashboard):** [ask_the_data_streamlit.py](ask_the_data_streamlit.py) — deployed on **Streamlit Community Cloud** with `Main file path: 08_bonus/ask_the_data_streamlit.py` (or run locally: `streamlit run 08_bonus/ask_the_data_streamlit.py`).
- **Flask App (Local or Gunicorn/Render):** [ask_the_data_app.py](ask_the_data_app.py) — reads `PORT` env var when hosted (`0.0.0.0:$PORT`) and defaults locally to `127.0.0.1:5050` (`python 08_bonus/ask_the_data_app.py`).
- **Features:** White + Blue + Orange + Yellow UI with Dark/Light mode toggle, live KPI strip, one-click M1–M4 & Bonus questions, auto-rendered comparison bar charts, CSV export, SQL drawer, and custom read-only SQLite `SELECT` / `WITH` query execution.
