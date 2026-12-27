"""
Section 08 (Bonus 3): Zippto Night Owl — "Ask the Data" Interactive Studio (Streamlit)
Live App: https://zippto-qclyeudqtmafq4jurxnbpe.streamlit.app/
Matches the exact UI/UX of 08_bonus/ask_the_data_app.py and the same GitHub +
Streamlit Community Cloud deployment config as 05_dashboard/streamlit_dashboard.py.

Run locally:
    streamlit run 08_bonus/ask_the_data_streamlit.py
Deploy on Streamlit Community Cloud (share.streamlit.io):
    Main file path: 08_bonus/ask_the_data_streamlit.py
"""

import json
import re
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT_DIR / "data_clean"

st.set_page_config(
    page_title="Zippto Night Owl · Ask the Data Studio",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def init_db_and_metadata():
    orders_df = pd.read_csv(CLEAN_DIR / "orders_clean.csv")
    exp_df = pd.read_csv(CLEAN_DIR / "experiment_user_summary.csv")
    sn_df = pd.read_csv(CLEAN_DIR / "store_nights_since_launch.csv")
    forecast_df = pd.read_csv(ROOT_DIR / "08_bonus" / "4week_night_forecast.csv")
    novelty_df = pd.read_csv(ROOT_DIR / "04_experiment_analysis" / "weekly_novelty.csv")

    with open(ROOT_DIR / "03_12_questions" / "answers_summary.json", encoding="utf-8") as f:
        summary_json = json.load(f)
    with open(ROOT_DIR / "01_data_quality" / "audit_summary.json", encoding="utf-8") as f:
        audit_json = json.load(f)

    conn = sqlite3.connect(":memory:", check_same_thread=False)
    orders_df.to_sql("orders_clean", conn, index=False)
    exp_df.to_sql("experiment_users", conn, index=False)
    sn_df.to_sql("store_nights", conn, index=False)
    forecast_df.to_sql("night_forecast", conn, index=False)
    novelty_df.to_sql("weekly_novelty", conn, index=False)

    schema_info = {
        "orders_clean": list(orders_df.columns),
        "experiment_users": list(exp_df.columns),
        "store_nights": list(sn_df.columns),
        "weekly_novelty": list(novelty_df.columns),
        "night_forecast": list(forecast_df.columns),
    }
    return conn, summary_json, audit_json, schema_info


conn, SUMMARY_JSON, AUDIT_JSON, SCHEMA_INFO = init_db_and_metadata()


def route_question(q: str):
    ql = q.strip().lower()

    if ql.startswith("select ") or ql.startswith("with "):
        if re.search(r"\b(insert|update|delete|drop|alter|attach|pragma)\b", ql):
            return "Only read-only SELECT queries are permitted.", "", pd.DataFrame()
        df = pd.read_sql_query(q, conn)
        return f"Executed custom SQL query — returned {len(df)} row(s).", q, df.head(100)

    if "novelty" in ql or "week 9" in ql or "wk 9" in ql or ("weekly" in ql and ("experiment" in ql or "decay" in ql or "lift" in ql)):
        sql = """
        SELECT 'Week ' || week AS week_label,
               fd_orders, ct_orders, fd_orders_per_user, ct_orders_per_user,
               freq_lift_pct, freq_p_value
        FROM weekly_novelty
        ORDER BY week
        """
        summary = "Novelty decay confirmed: Free-delivery lift started at +36.57% in Week 9 (p<0.0001) and decayed steadily to -0.03% in Week 16 (p=0.994)."
    elif "forecast" in ql or "next 4" in ql or "week 17" in ql or "predict" in ql:
        sql = """
        SELECT 'Week ' || CAST(week AS INTEGER) AS forecast_week,
               CAST(trend_forecast_orders AS INTEGER) AS trend_forecast_orders,
               CAST(pi95_low AS INTEGER) AS pi95_low,
               CAST(pi95_high AS INTEGER) AS pi95_high,
               CAST(ma4_flat_orders AS INTEGER) AS steady_4w_avg,
               CAST(Bengaluru_est AS INTEGER) AS bengaluru_est,
               CAST(Mumbai_est AS INTEGER) AS mumbai_est,
               CAST(Gurugram_est AS INTEGER) AS gurugram_est,
               CAST(Hyderabad_est AS INTEGER) AS hyderabad_est
        FROM night_forecast
        ORDER BY week
        """
        summary = "4-week night demand forecast (Weeks 17–20): Linear trend projects 3,436 → 3,281 orders/week (95% PI), while steady-state plateau sits around 3,570 orders/week."
    elif "day" in ql and ("spillover" in ql or "more during" in ql or "adopter" in ql):
        sql = """
        WITH day_counts AS (
            SELECT customer_id, COUNT(*) AS day_orders
            FROM orders_clean
            WHERE since_launch = 1 AND is_night = 0
            GROUP BY customer_id
        )
        SELECT e.experiment_group,
               COUNT(*) AS assigned_users,
               ROUND(AVG(COALESCE(d.day_orders, 0)), 4) AS day_orders_per_user,
               ROUND(AVG(e.night_orders_since_launch), 4) AS night_orders_per_user
        FROM experiment_users e
        LEFT JOIN day_counts d ON e.customer_id = d.customer_id
        GROUP BY e.experiment_group
        """
        summary = "No daytime spillover: Free-delivery users placed 3.4539 day orders/user vs 3.4213 in control (p=0.275, NS); DiD for night adopters vs non-adopters is -0.053 (p=0.089)."
    elif "audit" in ql or "quality" in ql or "duplicate" in ql or "utc" in ql or "clean" in ql:
        a = AUDIT_JSON
        excl = a["test_and_cancelled"]["unique_test_excluded"] + a["test_and_cancelled"]["unique_non_test_cancelled_excluded"]
        rows = [
            {"stage": "1. Raw rows (orders.csv)", "rows": a["raw_rows"], "note": f"Includes {a['utc_vs_ist']['raw_utc_rows']:,} legacy_pos rows in UTC"},
            {"stage": "2. Duplicate order_ids removed", "rows": -a["duplicates"]["removed"], "note": f"{a['duplicates']['exact_row_duplicates']:,} exact + {a['duplicates']['cross_system_or_city_casing_duplicates']:,} cross-system/casing"},
            {"stage": "3. Unique refunds linked (-R)", "rows": -a["refunds"]["unique_refunds_linked"], "note": "Stamped +6h after order; joined by order_id"},
            {"stage": "4. Cancelled & test excluded", "rows": -excl, "note": f"{a['test_and_cancelled']['unique_test_excluded']:,} test + {a['test_and_cancelled']['unique_non_test_cancelled_excluded']:,} non-test cancelled"},
            {"stage": "5. Final clean delivered orders", "rows": a["final_clean_delivered_orders"], "note": f"{a['final_clean_delivered_orders'] - a['since_launch_delivered_orders']:,} pre-launch + {a['since_launch_delivered_orders']:,} since launch"},
        ]
        return "Data quality audit: 340,249 raw rows cleaned down to 316,981 valid delivered orders.", "", pd.DataFrame(rows)
    elif "repeat" in ql:
        sql = """
        SELECT COUNT(*) AS night_customers,
               SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers_2plus,
               ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
        FROM (
            SELECT customer_id, COUNT(*) AS night_orders
            FROM orders_clean
            WHERE since_launch = 1 AND is_night = 1
            GROUP BY customer_id
        )
        """
        summary = "Night repeat rate is 85.72% — 7,687 out of 8,968 night buyers placed 2 or more night orders since launch."
    elif "experiment" in ql or "free delivery" in ql or "control" in ql or "lift" in ql:
        sql = """
        WITH user_night AS (
            SELECT customer_id, COUNT(*) AS night_orders, SUM(cm_before_store) AS night_cm_before_store
            FROM orders_clean
            WHERE since_launch = 1 AND is_night = 1
            GROUP BY customer_id
        )
        SELECT e.experiment_group,
               COUNT(*) AS assigned_users,
               COALESCE(SUM(u.night_orders), 0) AS night_orders,
               ROUND(AVG(COALESCE(u.night_orders, 0)), 4) AS orders_per_user,
               ROUND(100.0 * AVG(CASE WHEN COALESCE(u.night_orders, 0) >= 1 THEN 1.0 ELSE 0.0 END), 2) AS conversion_pct,
               ROUND(SUM(u.night_cm_before_store) / SUM(u.night_orders), 2) AS var_cm_per_order
        FROM experiment_users e
        LEFT JOIN user_night u ON e.customer_id = u.customer_id
        GROUP BY e.experiment_group
        """
        summary = "Free delivery lifted night orders/user +14.85% (p=1.66e-10) with flat conversion (+1.67%, p=0.377) and -39.9% lower variable CM/order (Rs 37.26 vs Rs 61.99)."
    elif "hour" in ql or "band" in ql:
        sql = """
        SELECT o.hour_band,
               COUNT(*) AS orders,
               ROUND(AVG(o.gmv), 2) AS avg_gmv,
               ROUND(AVG(o.net_revenue), 2) AS avg_net_rev,
               ROUND(AVG(o.rider_cost_per_order), 2) AS rider_cost,
               ROUND((SUM(o.cm_before_store) - CASE WHEN o.hour_band='00-04 Night' THEN (SELECT SUM(night_store_cost) FROM store_nights) ELSE 0 END)/COUNT(*), 2) AS cm_per_order
        FROM orders_clean o
        WHERE o.since_launch = 1
        GROUP BY o.hour_band
        """
        summary = "Unit economics by hour band: 00–04 Night loses -Rs 21.52/order after store costs, while 06–22 Day (+Rs 97.98) and 22–24 Late Evening (+Rs 90.02) are profitable."
    elif "city" in ql or "gmv" in ql or "hyderabad" in ql or "bengaluru" in ql or "mumbai" in ql or "gurugram" in ql:
        sql = """
        SELECT o.city,
               COUNT(*) AS total_orders,
               SUM(o.is_night) AS night_orders,
               ROUND(SUM(o.net_gmv), 2) AS net_gmv,
               ROUND((SUM(CASE WHEN o.is_night=1 THEN o.cm_before_store ELSE 0 END) - sn.store_cost)/SUM(o.is_night), 2) AS night_cm_per_order
        FROM orders_clean o
        JOIN (SELECT city, SUM(night_store_cost) AS store_cost FROM store_nights GROUP BY city) sn
          ON o.city = sn.city
        WHERE o.since_launch = 1
        GROUP BY o.city, sn.store_cost
        ORDER BY net_gmv DESC
        """
        summary = "Bengaluru ranks #1 in Net GMV (Rs 3.21 Cr) and is near night break-even (-Rs 1.77/order). Hyderabad has the worst night CM (-Rs 52.14/order)."
    elif "week" in ql or "trend" in ql:
        sql = """
        SELECT 'Week ' || week_num AS week_label,
               SUM(is_night) AS night_orders,
               COUNT(DISTINCT CASE WHEN is_night=1 THEN customer_id END) AS unique_night_buyers,
               ROUND(AVG(CASE WHEN is_night=1 THEN gmv END), 2) AS night_aov
        FROM orders_clean
        WHERE since_launch = 1
        GROUP BY week_num
        ORDER BY week_num
        """
        summary = "Night volume started at 3,946 orders in Week 9 and plateaued around ~3,570 orders/week in Weeks 12–16."
    elif "time" in ql or "refund" in ql or "sla" in ql:
        sql = """
        SELECT day_night,
               COUNT(*) AS orders,
               ROUND(100.0 * AVG(is_on_time), 2) AS on_time_pct,
               ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
        FROM orders_clean
        WHERE since_launch = 1
        GROUP BY day_night
        """
        summary = "Night orders beat daytime on-time SLA (80.31% vs 66.58%) but experience 50% higher refund rates (2.72% vs 1.81%)."
    else:
        sql = """
        SELECT o.day_night,
               COUNT(*) AS orders,
               ROUND(AVG(o.gmv), 2) AS aov_gmv,
               ROUND(AVG(o.net_revenue), 2) AS avg_net_rev,
               ROUND((SUM(o.cm_before_store) - CASE WHEN o.day_night='Night' THEN (SELECT SUM(night_store_cost) FROM store_nights) ELSE 0 END)/COUNT(*), 2) AS cm_per_order
        FROM orders_clean o
        WHERE o.since_launch = 1
        GROUP BY o.day_night
        """
        summary = "Since launch: Night CM is -Rs 21.52/order (29,343 orders) vs Day CM +Rs 97.17/order (144,383 orders)."

    df = pd.read_sql_query(sql, conn)
    return summary, sql.strip(), df


def format_dataframe(df: pd.DataFrame):
    fmt = {}
    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            continue
        cl = col.lower()
        if any(k in cl for k in ["pct", "rate", "lift"]):
            fmt[col] = "{:.2f}%"
        elif any(k in cl for k in ["gmv", "cm", "rev", "cost", "aov", "discount", "fee"]):
            fmt[col] = lambda v: "—" if pd.isna(v) else f"{'-' if v < 0 else ''}₹{abs(v):,.2f}"
        elif pd.api.types.is_integer_dtype(df[col]):
            fmt[col] = "{:,}"
        else:
            fmt[col] = "{:.4f}"
    return df.style.format(fmt)


# =============================================================================
# SESSION STATE & THEME
# =============================================================================
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None
if "show_kpis" not in st.session_state:
    st.session_state.show_kpis = True

# Sidebar Brand (exact match to ask_the_data_app.py)
st.sidebar.markdown(
    """
    <div style="display:flex;align-items:center;gap:11px;padding-bottom:13px;border-bottom:2px solid #f97316;margin-bottom:10px;">
      <div style="width:38px;height:38px;border-radius:11px;background:linear-gradient(135deg,#2563eb 0%,#f97316 65%,#facc15 100%);display:grid;place-items:center;font-size:18px;box-shadow:0 5px 16px rgba(249,115,22,0.28);">🦉</div>
      <div>
        <div style="font-size:15px;font-weight:800;letter-spacing:-0.015em;">Zippto Night Owl</div>
        <div style="font-size:11px;opacity:0.75;">Ask the Data · SQLite Studio</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)
dark_mode = st.sidebar.toggle("🌙 Dark Mode", value=False)

if dark_mode:
    BG_APP, BG_SIDEBAR, BG_CARD, BG_ELEV = "#0e1117", "#161a23", "#181c26", "#222736"
    BORDER_CARD = "rgba(148, 163, 184, 0.22)"
    TXT_MAIN, TXT_MUTED, TXT_DIM, PLOT_TPL = "#f8fafc", "#cbd5e1", "#94a3b8", "plotly_dark"
    BLUE, ORANGE, POS, YELLOW = "#60a5fa", "#fb923c", "#34d399", "#facc15"
    DOT_COL = "rgba(250, 204, 21, 0.08)"
    GRID_COL = "rgba(148, 163, 184, 0.16)"
    PILL_BG, PILL_TXT = "rgba(250, 204, 21, 0.16)", "#facc15"
else:
    BG_APP, BG_SIDEBAR, BG_CARD, BG_ELEV = "#f8fafc", "#ffffff", "#ffffff", "#f1f5f9"
    BORDER_CARD = "rgba(15, 23, 42, 0.11)"
    TXT_MAIN, TXT_MUTED, TXT_DIM, PLOT_TPL = "#0f172a", "#334155", "#64748b", "plotly_white"
    BLUE, ORANGE, POS, YELLOW = "#2563eb", "#ea580c", "#059669", "#eab308"
    DOT_COL = "rgba(37, 99, 235, 0.09)"
    GRID_COL = "rgba(15, 23, 42, 0.08)"
    PILL_BG, PILL_TXT = "rgba(250, 204, 21, 0.24)", "#ea580c"

st.markdown(
    f"""
    <style>
    :root {{
        --background-color: {BG_APP};
        --secondary-background-color: {BG_CARD};
        --text-color: {TXT_MAIN};
        --gdg-bg-cell: {BG_CARD};
        --gdg-bg-cell-medium: {BG_ELEV};
        --gdg-bg-header: {BG_ELEV};
        --gdg-bg-header-hovered: {BG_ELEV};
        --gdg-text-dark: {TXT_MAIN};
        --gdg-text-medium: {TXT_MUTED};
        --gdg-text-light: {TXT_DIM};
        --gdg-text-header: {BLUE};
        --gdg-border-color: {BORDER_CARD};
    }}
    .stApp {{
        background-color: {BG_APP};
        background-image:
            radial-gradient(ellipse 65% 45% at 15% -5%, rgba(250, 204, 21, 0.14), transparent),
            radial-gradient(ellipse 55% 40% at 88% 0%, rgba(249, 115, 22, 0.11), transparent),
            radial-gradient({DOT_COL} 1.25px, transparent 1.25px);
        background-size: 100% 100%, 100% 100%, 22px 22px;
        color: {TXT_MAIN};
    }}
    [data-testid="stHeader"] {{ background: transparent !important; }}
    .block-container {{ padding-top: 1.25rem; padding-bottom: 2.2rem; max-width: 1180px; }}

    /* Sidebar & Text */
    section[data-testid="stSidebar"] {{
        background-color: {BG_SIDEBAR} !important;
        border-right: 1px solid {BORDER_CARD} !important;
    }}
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] div {{
        color: {TXT_MAIN};
    }}
    h1, h2, h3, h4, h5, h6,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li {{
        color: {TXT_MAIN};
    }}
    [data-testid="stMarkdownContainer"] code {{
        background-color: {BG_ELEV} !important;
        color: {BLUE} !important;
        padding: 1px 6px;
        border-radius: 5px;
    }}

    /* Cards & Containers */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: {BG_CARD} !important;
        border: 1px solid {BORDER_CARD} !important;
        border-radius: 14px !important;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.10);
    }}

    /* Buttons (fix white-on-white in dark mode) */
    button[kind="secondary"],
    button[kind="primary"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stDownloadButton"] button {{
        background-color: {BG_ELEV} !important;
        color: {TXT_MAIN} !important;
        border: 1px solid {BORDER_CARD} !important;
        border-radius: 10px !important;
        transition: all 0.15s ease;
    }}
    button[kind="secondary"] p,
    [data-testid="stBaseButton-secondary"] p,
    [data-testid="stDownloadButton"] button p {{
        color: {TXT_MAIN} !important;
    }}
    button[kind="secondary"]:hover,
    [data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stDownloadButton"] button:hover {{
        border-color: {ORANGE} !important;
        background-color: {BG_CARD} !important;
    }}

    /* Bottom Chat Input Dock (fix bright white dock in dark mode) */
    [data-testid="stBottom"],
    [data-testid="stBottom"] > div,
    [data-testid="stBottomBlockContainer"] {{
        background: {BG_APP} !important;
        border-top: 1px solid {BORDER_CARD} !important;
    }}
    [data-testid="stChatInput"],
    [data-testid="stChatInput"] > div {{
        background-color: {BG_CARD} !important;
        border-color: {BORDER_CARD} !important;
        color: {TXT_MAIN} !important;
    }}
    [data-testid="stChatInput"] textarea {{
        background-color: {BG_CARD} !important;
        color: {TXT_MAIN} !important;
        caret-color: {ORANGE} !important;
    }}
    [data-testid="stChatInput"] textarea::placeholder {{
        color: {TXT_DIM} !important;
    }}
    [data-testid="stChatInput"] button {{
        background-color: {BLUE} !important;
        color: #ffffff !important;
    }}

    /* Expander & SQL Code Blocks */
    [data-testid="stExpander"],
    [data-testid="stExpander"] details,
    [data-testid="stExpander"] summary,
    [data-testid="stExpanderDetails"] {{
        background-color: {BG_ELEV} !important;
        color: {TXT_MAIN} !important;
        border-color: {BORDER_CARD} !important;
        border-radius: 10px !important;
    }}
    [data-testid="stExpander"] summary p {{
        color: {TXT_MAIN} !important;
        font-weight: 600;
    }}
    [data-testid="stCode"],
    [data-testid="stCode"] pre,
    [data-testid="stCode"] code {{
        background-color: #090b10 !important;
        color: #fde047 !important;
    }}

    /* Custom UI Elements */
    .sec-hdr {{
        font-size: 10.5px; font-weight: 700; letter-spacing: 0.08em;
        text-transform: uppercase; color: {TXT_DIM}; margin: 10px 0 6px;
    }}
    .topbar-row {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 8px; }}
    .pill-live {{
        font-size: 11px; font-weight: 700; padding: 3px 10px; border-radius: 999px;
        background: {PILL_BG}; color: {PILL_TXT}; border: 1px solid rgba(234, 179, 8, 0.45);
    }}
    .kpi-card {{
        background: {BG_CARD}; border: 1px solid {BORDER_CARD}; border-top: 3px solid {BLUE};
        border-radius: 10px; padding: 9px 12px; min-height: 92px;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
    }}
    .kpi-card.orange {{ border-top-color: {ORANGE}; }}
    .kpi-card.yellow {{ border-top-color: {YELLOW}; }}
    .kpi-lbl {{ font-size: 10.5px; color: {TXT_MUTED}; font-weight: 700; text-transform: uppercase; letter-spacing: 0.03em; }}
    .kpi-val {{ font-size: 18px; font-weight: 800; color: {TXT_MAIN}; margin: 3px 0 2px; }}
    .kpi-val.neg {{ color: {ORANGE}; }}
    .kpi-val.pos {{ color: {POS}; }}
    .kpi-val.acc {{ color: {BLUE}; }}
    .kpi-sub {{ font-size: 11px; color: {TXT_DIM}; }}
    .user-bubble {{
        background: linear-gradient(135deg, #2563eb, #f97316);
        color: #ffffff !important; padding: 10px 16px; border-radius: 14px 14px 4px 14px;
        font-size: 14px; font-weight: 600; display: inline-block;
        max-width: 78%; float: right; box-shadow: 0 6px 18px rgba(37, 99, 235, 0.22); margin: 4px 0 8px;
    }}
    .clearfix {{ clear: both; }}
    </style>
    """,
    unsafe_allow_html=True,
)

# Sidebar Grouped Prompts (matching ask_the_data_app.py)
st.sidebar.markdown("<div class='sec-hdr'>Unit Economics &amp; Ops</div>", unsafe_allow_html=True)
ops_presets = [
    ("Night vs Day Contribution Margin · M2", "What is night vs day contribution margin?"),
    ("Hour-Band Economics Waterfall · M2", "Show unit economics by hour band"),
    ("City Net GMV & Night CM · Q2/Q7", "Net GMV and night orders by city"),
    ("On-Time % & Refund Rate · Q5/Q9", "What is on-time % and refund rate?"),
    ("Night Repeat Rate (2+ Orders) · Q8", "What is the night repeat rate?"),
]
for idx, (lbl, qtxt) in enumerate(ops_presets):
    if st.sidebar.button(lbl, key=f"ops_{idx}", width="stretch"):
        st.session_state.pending_prompt = qtxt

st.sidebar.markdown("<div class='sec-hdr'>Experiment &amp; Bonus</div>", unsafe_allow_html=True)
exp_presets = [
    ("Free Delivery vs Control · M4", "How did the free delivery experiment perform?"),
    ("Weekly Novelty Decay (Wk 9–16) · M4", "Show weekly novelty effect from week 9 to 16"),
    ("Daytime Order Spillover · Bonus", "Do night users order more during the day?"),
    ("4-Week Night Forecast · Bonus", "Show 4-week night demand forecast"),
    ("Data Quality Audit · M1", "Show data quality audit counts"),
]
for idx, (lbl, qtxt) in enumerate(exp_presets):
    if st.sidebar.button(lbl, key=f"exp_{idx}", width="stretch"):
        st.session_state.pending_prompt = qtxt

st.sidebar.markdown("<div class='sec-hdr'>Tables (Click to Query)</div>", unsafe_allow_html=True)
for t_idx, (tname, cols) in enumerate(SCHEMA_INFO.items()):
    if st.sidebar.button(f"🗄️ {tname}", key=f"tbl_{t_idx}", width="stretch", help=", ".join(cols)):
        st.session_state.pending_prompt = f"SELECT * FROM {tname} LIMIT 10"

st.sidebar.markdown("---")
st.sidebar.markdown("🔗 **[Open Executive Dashboard →](https://36n6rytkygednfelitaysv.streamlit.app/)**")

# =============================================================================
# TOPBAR ACTIONS & KPI RIBBON
# =============================================================================
t_left, t_b1, t_b2, t_b3 = st.columns([3.4, 1.0, 1.1, 1.0])
with t_left:
    st.markdown(
        "<div class='topbar-row'><strong style='font-size:16px;'>Conversational Analytics &amp; SQL Explorer</strong>"
        "<span class='pill-live'>316,981 Clean Orders Loaded</span></div>",
        unsafe_allow_html=True,
    )
with t_b1:
    if st.button("Show KPIs" if not st.session_state.show_kpis else "Hide KPIs", width="stretch"):
        st.session_state.show_kpis = not st.session_state.show_kpis
        st.rerun()
with t_b2:
    if st.button("SQL Template", width="stretch"):
        st.session_state.pending_prompt = "SELECT city, hour_band, COUNT(*) AS orders, ROUND(AVG(gmv),2) AS aov FROM orders_clean WHERE since_launch=1 GROUP BY city, hour_band"
with t_b3:
    if st.button("Clear Chat", width="stretch"):
        st.session_state.messages = []
        st.rerun()

if st.session_state.show_kpis:
    q4 = SUMMARY_JSON["Q4_aov_since_launch"]
    q6 = SUMMARY_JSON["Q6_cm_per_order_since_launch"]
    q7 = SUMMARY_JSON["Q7_city_night_cm_per_order"]
    worst_city = SUMMARY_JSON["Q7_most_negative_city"]
    kpi_items = [
        ("kpi-card", "Clean Delivered (16w)", f"{SUMMARY_JSON['Q1_clean_delivered_orders_all_16w']:,}", f"{q4['Night']['orders'] + q4['Day']['orders']:,} since launch", "acc"),
        ("kpi-card yellow", "Night Share (Launch)", f"{SUMMARY_JSON['Q3_night_order_share_since_launch_pct']}%", f"{q4['Night']['orders']:,} orders (00–04 IST)", ""),
        ("kpi-card orange", "Night CM / Order", f"-₹{abs(q6['Night']['cm_per_order']):.2f}", f"Day: +₹{q6['Day']['cm_per_order']:.2f}/order", "neg"),
        ("kpi-card orange", "Worst Night City", worst_city, f"-₹{abs(q7[worst_city]['cm_per_night_order']):.2f}/night order", "neg"),
        ("kpi-card", "Experiment Lift (8w)", f"+{SUMMARY_JSON['Q12_experiment']['lift_pct']}%", "Decays to -0.03% in Wk 16", "pos"),
    ]
    k_cols = st.columns(5)
    for c, (cls, lbl, val, sub, vcls) in zip(k_cols, kpi_items):
        with c:
            st.markdown(
                f"<div class='{cls}'><div class='kpi-lbl'>{lbl}</div><div class='kpi-val {vcls}'>{val}</div><div class='kpi-sub'>{sub}</div></div>",
                unsafe_allow_html=True,
            )
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

# =============================================================================
# CHAT INPUT & ROUTING
# =============================================================================
user_input = st.chat_input("Ask a business question or type SQL: SELECT city, COUNT(*) FROM orders_clean GROUP BY city")
active_q = st.session_state.pending_prompt or user_input
st.session_state.pending_prompt = None

if active_q:
    try:
        summary, sql, df_res = route_question(active_q)
    except Exception as exc:
        summary, sql, df_res = f"Query error: {exc}", "", pd.DataFrame()
    st.session_state.messages.append({"q": active_q, "summary": summary, "sql": sql, "df": df_res})

# =============================================================================
# WELCOME STATE (2x2 Starter Analysis Cards matching Flask)
# =============================================================================
if not st.session_state.messages:
    with st.container(border=True):
        st.markdown("### Ask anything about Zippto Night Owl")
        st.markdown(
            "Click a starter card below, ask in plain English, or run any read-only SQLite "
            "`SELECT` / `WITH` query against `orders_clean`, `experiment_users`, `store_nights`, "
            "`weekly_novelty`, and `night_forecast`."
        )
        starters = [
            ("Hour-Band Margin Waterfall\nCompare 00–04 Night (-₹21.52) vs Day (+₹97.98) & Late Eve", "Show unit economics by hour band"),
            ("City Profitability & Net GMV\nWhy Hyderabad (-₹52.14) & Gurugram (-₹50.65) drive 84% of loss", "Net GMV and night orders by city"),
            ("Experiment Weekly Novelty Decay\nTrack free-delivery lift from +36.57% (Wk 9) to -0.03% (Wk 16)", "Show weekly novelty effect from week 9 to 16"),
            ("4-Week Night Demand Forecast\nWeeks 17–20 projections with 95% intervals & city splits", "Show 4-week night demand forecast"),
        ]
        r1c1, r1c2 = st.columns(2)
        r2c1, r2c2 = st.columns(2)
        for col, (idx, (label, prompt)) in zip([r1c1, r1c2, r2c1, r2c2], enumerate(starters)):
            with col:
                if st.button(label, key=f"starter_{idx}", width="stretch"):
                    st.session_state.pending_prompt = prompt
                    st.rerun()

# =============================================================================
# RENDER CONVERSATION CARDS (Matching Flask Cards + Diverging Bars)
# =============================================================================
for msg_idx, msg in enumerate(st.session_state.messages):
    st.markdown(f"<div class='user-bubble'>{msg['q']}</div><div class='clearfix'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(f"**{msg['summary']}**")
        df_res = msg["df"]
        if isinstance(df_res, pd.DataFrame) and not df_res.empty:
            num_cols = df_res.select_dtypes(include="number").columns.tolist()
            str_cols = [c for c in df_res.columns if c not in num_cols]
            if str_cols and num_cols and 2 <= len(df_res) <= 12:
                preferred = ["cm_per_order", "night_cm_per_order", "freq_lift_pct", "net_gmv", "trend_forecast_orders", "orders_per_user", "night_orders", "orders"]
                y_col = next((p for p in preferred if p in num_cols), num_cols[0])
                chart_df = df_res.copy()
                chart_df["_bar_col"] = np.where(chart_df[y_col] < 0, "#f97316", "#2563eb")
                fig = px.bar(
                    chart_df,
                    x=y_col,
                    y=str_cols[0],
                    orientation="h",
                    color="_bar_col",
                    color_discrete_map="identity",
                    text=chart_df[y_col].map(lambda v: f"{v:,.2f}" if isinstance(v, float) else f"{v:,}"),
                    template=PLOT_TPL,
                )
                fig.update_traces(textposition="outside", cliponaxis=False)
                v_min = min(float(chart_df[y_col].min()), 0.0)
                v_max = max(float(chart_df[y_col].max()), 0.0)
                pad = max(1.0, (v_max - v_min) * 0.24)
                fig.update_layout(
                    height=max(210, len(chart_df) * 34 + 55),
                    margin=dict(l=8, r=24, t=24, b=8),
                    showlegend=False,
                    title=dict(text=f"Visual Comparison · {y_col}", font=dict(size=12, color=TXT_MUTED)),
                    plot_bgcolor=BG_ELEV,
                    paper_bgcolor=BG_ELEV,
                    font=dict(color=TXT_MAIN),
                    xaxis=dict(title="", range=[v_min - pad if v_min < 0 else 0, v_max + pad], gridcolor=GRID_COL),
                    yaxis=dict(title="", autorange="reversed"),
                )
                st.plotly_chart(fig, width="stretch", key=f"chart_{msg_idx}")

            st.dataframe(format_dataframe(df_res), width="stretch", hide_index=True)

            b1, _ = st.columns([1.2, 4.8])
            with b1:
                st.download_button(
                    "Download CSV",
                    data=df_res.to_csv(index=False).encode("utf-8"),
                    file_name=f"zippto_ask_{msg_idx + 1}.csv",
                    mime="text/csv",
                    key=f"dl_{msg_idx}",
                    width="stretch",
                )

        if msg["sql"]:
            is_custom = msg["q"].strip().lower().startswith(("select ", "with "))
            with st.expander("View SQL Query", expanded=is_custom):
                st.code(msg["sql"], language="sql")
