# Zippto Night Owl — Profitability, Experiment & Growth Analysis

**Stack:** Python (`pandas`, `numpy`, `scipy`, `Streamlit`, `Plotly`, `Flask`) · MySQL 8.0 / 9.x · Power BI  

### Live Links (Public · No Login Required)
- **Live Executive Dashboard (Streamlit):** https://36n6rytkygednfelitaysv.streamlit.app/
- **Live "Ask the Data" Studio (Bonus · Streamlit):** https://zippto-qclyeudqtmafq4jurxnbpe.streamlit.app/
- **Full Analytical Report & 1-Page CFO Memo (PDF):** [Zippto_Night_Owl_Report.pdf](Zippto_Night_Owl_Report.pdf) *(includes 1-page CFO Memo + all 12 Business Questions & Repo SQL Queries)*

---

## Project Structure (Mapped to Evaluation Checklist)

| Folder | Checklist Area | Points | Key Files |
|---|---|---:|---|
| [00_dataset/](00_dataset/) | Given Dataset & Questions | — | Raw CSVs/JSON, [questions.md](00_dataset/questions.md), [DATASET_README.md](00_dataset/DATASET_README.md) |
| [01_data_quality/](01_data_quality/) | **M1 · Data Quality** | 12 | [01_clean_orders.py](01_data_quality/01_clean_orders.py), [01_clean_orders.sql](01_data_quality/01_clean_orders.sql), [data_quality_report.md](01_data_quality/data_quality_report.md) |
| [02_unit_economics/](02_unit_economics/) | **M2 · Unit Economics** | 18 | [unit_economics.py](02_unit_economics/unit_economics.py), [unit_economics.sql](02_unit_economics/unit_economics.sql), [unit_economics_summary.md](02_unit_economics/unit_economics_summary.md) |
| [03_12_questions/](03_12_questions/) | **M3 · 12 Questions** | 20 | [solve_12_questions.py](03_12_questions/solve_12_questions.py), [12_questions.sql](03_12_questions/12_questions.sql), [answers_table.md](03_12_questions/answers_table.md) |
| [04_experiment_analysis/](04_experiment_analysis/) | **M4 · Experiment Readout** | 20 | [experiment_analysis.py](04_experiment_analysis/experiment_analysis.py), [experiment_analysis.sql](04_experiment_analysis/experiment_analysis.sql), [experiment_readout.md](04_experiment_analysis/experiment_readout.md) |
| [05_dashboard/](05_dashboard/) | **M5 · Dashboard (Streamlit + Power BI)** | 12 | [streamlit_dashboard.py](05_dashboard/streamlit_dashboard.py), [streamlit_dashboard_preview.png](05_dashboard/streamlit_dashboard_preview.png), [powerbi_views.sql](05_dashboard/powerbi_views.sql), [powerbi_setup_and_dax.md](05_dashboard/powerbi_setup_and_dax.md) |
| [06_cfo_memo/](06_cfo_memo/) | **M6 · CFO Memo (1 Page)** | 10 | [cfo_memo.md](06_cfo_memo/cfo_memo.md) |
| [07_ai_judgment/](07_ai_judgment/) | **M7 · AI Judgment** | 8 | [ai_judgment.md](07_ai_judgment/ai_judgment.md) |
| [08_bonus/](08_bonus/) | **Bonus (+30 pts)** | +30 | [day_order_spillover.py](08_bonus/day_order_spillover.py), [night_demand_forecast.py](08_bonus/night_demand_forecast.py), [ask_the_data_streamlit.py](08_bonus/ask_the_data_streamlit.py), [ask_the_data_app.py](08_bonus/ask_the_data_app.py) |
| `data_clean/` | Cleaned Exports | — | `orders_clean.csv`, `refunds_clean.csv`, `store_nights_since_launch.csv`, `experiment_user_summary.csv` |

---

## Executive Summary (3-Line Pitch)
> Built an end-to-end Python + MySQL + Power BI pipeline cleaning 340,249 raw Zippto rows (fixing 102,224 UTC timestamps, 3,702 duplicates, 102,359 city spellings, and 10,005 `+6h`-shifted refunds) to answer all 12 questions and model unit economics across 896 store-nights. Proved Night Owl loses ₹21.52/order (-₹6.32L) due to low store density in Hyderabad (-₹52.14/order) and Gurugram (-₹50.65/order)—not rider pay—and showed that waiving the ₹25 delivery fee yields +14.85% cumulative lift that decays to -0.03% by Week 16 while cutting variable margin by 40% with zero daytime habit spillover.

---

## How to Run End-to-End

### 1. Python Pipeline
```powershell
python 01_data_quality/01_clean_orders.py
python 02_unit_economics/unit_economics.py
python 03_12_questions/solve_12_questions.py
python 04_experiment_analysis/experiment_analysis.py
python 08_bonus/day_order_spillover.py
python 08_bonus/night_demand_forecast.py
```

### 2. MySQL Pipeline (MySQL 8.0 / 9.x)
```powershell
mysql --local-infile=1 -u root -p < 01_data_quality/01_clean_orders.sql
mysql -u root -p < 02_unit_economics/unit_economics.sql
mysql -u root -p < 03_12_questions/12_questions.sql
mysql -u root -p < 04_experiment_analysis/experiment_analysis.sql
mysql -u root -p < 05_dashboard/powerbi_views.sql
```

### 3. Interactive Streamlit Dashboard ([Live App](https://36n6rytkygednfelitaysv.streamlit.app/))
```bash
pip install -r requirements.txt
streamlit run 05_dashboard/streamlit_dashboard.py
```

### 4. Bonus "Ask the Data" Interactive Studio ([Live App](https://zippto-qclyeudqtmafq4jurxnbpe.streamlit.app/))
```bash
# Streamlit (same cloud config as 05_dashboard/streamlit_dashboard.py):
streamlit run 08_bonus/ask_the_data_streamlit.py

# Or standalone Flask app:
python 08_bonus/ask_the_data_app.py
# Open http://127.0.0.1:5050 (supports Light & Dark mode)
```
