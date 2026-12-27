"""
Section 05: Zippto Night Owl — Public Interactive Streamlit Dashboard (M5)
Live App: https://36n6rytkygednfelitaysv.streamlit.app/
Run locally:
    pip install -r 05_dashboard/requirements.txt
    streamlit run 05_dashboard/streamlit_dashboard.py
"""

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "00_dataset"
CLEAN_DIR = ROOT_DIR / "data_clean"

st.set_page_config(
    page_title="Zippto Night Owl · Executive Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)


def fmt_inr_compact(val: float) -> str:
    sign = "-" if val < 0 else ""
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    return f"{sign}₹{av:,.0f}"


@st.cache_data
def load_data():
    orders = pd.read_csv(CLEAN_DIR / "orders_clean.csv")
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    store_nights = pd.read_csv(CLEAN_DIR / "store_nights_since_launch.csv")

    orders = orders.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
    orders = orders.merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")
    orders["experiment_group"] = orders["experiment_group"].fillna("unassigned")

    store_nights["night_date_dt"] = pd.to_datetime(store_nights["night_date"])
    store_nights["week_num"] = (
        ((store_nights["night_date_dt"] - pd.Timestamp("2026-08-03")) // pd.Timedelta(days=7)) + 1
    ).astype(int)
    return orders, store_nights


orders, store_nights = load_data()

# =============================================================================
# SIDEBAR: THEME TOGGLE & M5 FILTERS
# =============================================================================
st.sidebar.markdown("## 🦉 Zippto Night Owl")
dark_mode = st.sidebar.toggle("🌙 Dark Mode", value=False)

# Palette tokens (White + Blue + Orange + Yellow in Light or Dark mode)
if dark_mode:
    BG_APP = "#0e1117"
    BG_SIDEBAR = "#161a23"
    BG_CARD = "#1b202c"
    BG_ELEV = "#232938"
    BORDER_CARD = "rgba(148, 163, 184, 0.22)"
    TXT_MAIN = "#f8fafc"
    TXT_MUTED = "#cbd5e1"
    TXT_DIM = "#94a3b8"
    BLUE = "#60a5fa"
    ORANGE = "#fb923c"
    POS = "#34d399"
    PLOT_TPL = "plotly_dark"
    GRID_COL = "rgba(148, 163, 184, 0.16)"
else:
    BG_APP = "#f8fafc"
    BG_SIDEBAR = "#ffffff"
    BG_CARD = "#ffffff"
    BG_ELEV = "#f1f5f9"
    BORDER_CARD = "#e2e8f0"
    TXT_MAIN = "#0f172a"
    TXT_MUTED = "#334155"
    TXT_DIM = "#64748b"
    BLUE = "#2563eb"
    ORANGE = "#ea580c"
    POS = "#059669"
    PLOT_TPL = "plotly_white"
    GRID_COL = "rgba(15, 23, 42, 0.08)"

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
        color: {TXT_MAIN};
    }}
    [data-testid="stHeader"] {{
        background: transparent !important;
    }}
    .block-container {{
        padding-top: 1.4rem;
        padding-bottom: 2.2rem;
        max-width: 1500px;
    }}
    section[data-testid="stSidebar"] {{
        background-color: {BG_SIDEBAR} !important;
        border-right: 1px solid {BORDER_CARD} !important;
    }}
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {{
        color: {TXT_MAIN};
    }}
    h1, h2, h3, h4, h5, h6,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stMarkdownContainer"] p {{
        color: {TXT_MAIN};
    }}
    /* Fix selectbox, multiselect, buttons & popovers in dark mode */
    [data-baseweb="select"] > div,
    [data-baseweb="popover"] > div,
    [role="listbox"] {{
        background-color: {BG_ELEV} !important;
        color: {TXT_MAIN} !important;
        border-color: {BORDER_CARD} !important;
    }}
    [role="option"] {{
        background-color: {BG_ELEV} !important;
        color: {TXT_MAIN} !important;
    }}
    [role="option"]:hover {{
        background-color: {BG_CARD} !important;
    }}
    [data-baseweb="tag"] {{
        background-color: #2563eb !important;
        color: #ffffff !important;
    }}
    button[kind="secondary"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stDownloadButton"] button {{
        background-color: {BG_ELEV} !important;
        color: {TXT_MAIN} !important;
        border: 1px solid {BORDER_CARD} !important;
    }}
    button[kind="secondary"] p,
    [data-testid="stBaseButton-secondary"] p,
    [data-testid="stDownloadButton"] button p {{
        color: {TXT_MAIN} !important;
    }}
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: {BG_CARD} !important;
        border: 1px solid {BORDER_CARD} !important;
        border-radius: 12px !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
        padding: 4px 6px;
    }}
    .hero-banner {{
        background: linear-gradient(100deg, #0f172a 0%, #1e3a8a 68%, #1d4ed8 100%);
        border-top: 4px solid #f97316;
        border-radius: 13px;
        padding: 18px 24px;
        color: #ffffff !important;
        margin-bottom: 16px;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.14);
    }}
    .hero-kicker {{
        color: #facc15 !important;
        font-size: 11.5px;
        font-weight: 800;
        letter-spacing: 0.09em;
        text-transform: uppercase;
    }}
    .hero-title {{
        font-size: clamp(19px, 1.8vw, 24px);
        font-weight: 800;
        color: #ffffff !important;
        margin: 4px 0 3px;
        letter-spacing: -0.015em;
    }}
    .hero-sub {{
        color: #e2e8f0 !important;
        font-size: 12.8px;
    }}
    .kpi-card {{
        background: {BG_CARD};
        border: 1px solid {BORDER_CARD};
        border-top: 3.5px solid {BLUE};
        border-radius: 11px;
        padding: 13px 15px;
        min-height: 110px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
    }}
    .kpi-card.orange {{ border-top-color: {ORANGE}; }}
    .kpi-card.yellow {{ border-top-color: #eab308; }}
    .kpi-lbl {{
        font-size: 11px;
        color: {TXT_DIM};
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }}
    .kpi-val {{
        font-size: clamp(18px, 1.45vw, 23px);
        font-weight: 800;
        color: {TXT_MAIN};
        margin: 4px 0 2px;
        line-height: 1.15;
    }}
    .kpi-val.neg {{ color: {ORANGE}; }}
    .kpi-val.pos {{ color: {POS}; }}
    .kpi-sub {{
        font-size: 11.5px;
        color: {TXT_MUTED};
    }}
    .chart-hdr {{
        font-size: 14.5px;
        font-weight: 700;
        color: {TXT_MAIN};
        margin: 2px 0 4px 2px;
    }}
    .chart-cap {{
        font-size: 11.5px;
        color: {TXT_DIM};
        margin: 0 0 6px 2px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown("---")
st.sidebar.markdown("#### Filters")

launch_mode = st.sidebar.radio(
    "Launch Period",
    ["Since Launch (Wk 9–16)", "Pre-Launch (Wk 1–8)", "All 16 Weeks"],
    index=0,
)

all_cities = sorted(orders["city"].unique().tolist())
sel_cities = st.sidebar.multiselect("City", all_cities, default=all_cities)

all_bands = ["00-04 Night", "06-22 Day", "22-24 Late Evening"]
available_bands = [b for b in all_bands if b in orders["hour_band"].unique()]
sel_bands = st.sidebar.multiselect("Hour Band", available_bands, default=available_bands)

if launch_mode == "Since Launch (Wk 9–16)":
    wk_min, wk_max = 9, 16
elif launch_mode == "Pre-Launch (Wk 1–8)":
    wk_min, wk_max = 1, 8
else:
    wk_min, wk_max = 1, 16

sel_weeks = st.sidebar.slider(
    "Week Number",
    min_value=1,
    max_value=16,
    value=(wk_min, wk_max),
    key=f"wk_slider_{launch_mode}",
)

all_exp = ["free_delivery", "control"]
sel_exp = st.sidebar.multiselect("Experiment Group", all_exp, default=all_exp)

st.sidebar.markdown("---")
st.sidebar.markdown("🔗 **[Open Ask-the-Data Studio →](https://zippto-qclyeudqtmafq4jurxnbpe.streamlit.app/)**")
st.sidebar.caption("Night = 00:00–04:00 IST · Store cost = ₹2,300/night across 16 night-enabled stores.")

# =============================================================================
# FILTER DATA
# =============================================================================
mask = (
    orders["city"].isin(sel_cities)
    & orders["hour_band"].isin(sel_bands)
    & orders["week_num"].between(sel_weeks[0], sel_weeks[1])
    & orders["experiment_group"].isin(sel_exp)
)
df = orders[mask].copy()

include_night_store_cost = ("00-04 Night" in sel_bands) and (sel_weeks[1] >= 9)
sn_mask = (
    store_nights["city"].isin(sel_cities)
    & store_nights["week_num"].between(max(9, sel_weeks[0]), sel_weeks[1])
)
sn_filtered = store_nights[sn_mask] if include_night_store_cost else store_nights.iloc[0:0]
is_full_exp = set(sel_exp) == set(all_exp)

# =============================================================================
# HEADER BANNER
# =============================================================================
st.markdown(
    f"""
    <div class="hero-banner">
      <div class="hero-kicker">Zippto Night Owl · Operations, Profitability &amp; Experimentation</div>
      <div class="hero-title">Late-Night Delivery Analytics &amp; Unit Economics Dashboard</div>
      <div class="hero-sub">
        Showing Weeks {sel_weeks[0]}–{sel_weeks[1]} · {len(sel_cities)} Cities · {len(sel_bands)} Hour Bands · Fixed Night Store Cost: ₹2,300/store-night
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if df.empty:
    st.warning("No orders match the current filter selection. Please widen your filters in the sidebar.")
    st.stop()

# =============================================================================
# TOP 6 KPI CARDS
# =============================================================================
total_orders = len(df)
gross_gmv = df["gmv"].sum()
net_gmv = df["net_gmv"].sum()
aov = df["gmv"].mean()
on_time_pct = df["is_on_time"].mean() * 100.0
refund_rate_pct = (df["refund_amount"].sum() / gross_gmv * 100.0) if gross_gmv > 0 else 0.0

cust_counts = df.groupby("customer_id")["order_id"].count()
repeat_rate_pct = ((cust_counts >= 2).mean() * 100.0) if len(cust_counts) > 0 else 0.0

var_cm_total = df["cm_before_store"].sum()
fixed_store_cost = sn_filtered["night_store_cost"].sum() if is_full_exp else 0.0
full_cm_total = var_cm_total - fixed_store_cost
cm_per_order = full_cm_total / total_orders
cm_label_note = "After store cost" if is_full_exp else "Variable CM (1 exp group)"

c1, c2, c3, c4, c5, c6 = st.columns(6)
kpis = [
    (c1, "kpi-card", "Delivered Orders", f"{total_orders:,}", f"{df['customer_id'].nunique():,} unique buyers", ""),
    (c2, "kpi-card", "Net GMV", fmt_inr_compact(net_gmv), f"Gross: {fmt_inr_compact(gross_gmv)}", ""),
    (c3, "kpi-card yellow", "AOV (GMV)", f"₹{aov:,.2f}", f"Refund rate: {refund_rate_pct:.2f}%", ""),
    (c4, "kpi-card orange", "Margin / Order", f"{'-' if cm_per_order<0 else '+'}₹{abs(cm_per_order):.2f}", cm_label_note, "neg" if cm_per_order < 0 else "pos"),
    (c5, "kpi-card", "Repeat Rate (2+)", f"{repeat_rate_pct:.2f}%", f"{int((cust_counts>=2).sum()):,} repeat buyers", ""),
    (c6, "kpi-card yellow", "On-Time %", f"{on_time_pct:.2f}%", f"{int(df['is_on_time'].sum()):,} within SLA", ""),
]
for col, cls, lbl, val, sub, val_cls in kpis:
    with col:
        st.markdown(
            f"""
            <div class="{cls}">
              <div class="kpi-lbl">{lbl}</div>
              <div class="kpi-val {val_cls}">{val}</div>
              <div class="kpi-sub">{sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

# =============================================================================
# 3 CHART CARDS (Clean containers + non-clipped labels)
# =============================================================================
ch1, ch2, ch3 = st.columns(3)

with ch1:
    with st.container(border=True):
        st.markdown("<div class='chart-hdr'>Margin per Order by City</div>", unsafe_allow_html=True)
        st.markdown("<div class='chart-cap'>Includes night store costs when 00–04 Night is selected</div>", unsafe_allow_html=True)
        city_agg = df.groupby("city", as_index=False).agg(
            orders=("order_id", "count"),
            cm_before=("cm_before_store", "sum"),
        )
        if is_full_exp:
            sn_city = sn_filtered.groupby("city", as_index=False)["night_store_cost"].sum()
            city_agg = city_agg.merge(sn_city, on="city", how="left")
            city_agg["night_store_cost"] = city_agg["night_store_cost"].fillna(0.0)
        else:
            city_agg["night_store_cost"] = 0.0
        city_agg["cm_per_order"] = (city_agg["cm_before"] - city_agg["night_store_cost"]) / city_agg["orders"]
        city_agg = city_agg.sort_values("cm_per_order")
        city_agg["color"] = np.where(city_agg["cm_per_order"] < 0, "#f97316", "#2563eb")

        c_min = min(city_agg["cm_per_order"].min(), 0)
        c_max = max(city_agg["cm_per_order"].max(), 0)
        pad_x = max(12.0, (c_max - c_min) * 0.28)

        fig1 = px.bar(
            city_agg,
            x="cm_per_order",
            y="city",
            orientation="h",
            text=city_agg["cm_per_order"].map(lambda v: f"{'-' if v<0 else '+'}₹{abs(v):.2f}"),
            color="color",
            color_discrete_map="identity",
            template=PLOT_TPL,
        )
        fig1.update_traces(textposition="outside", cliponaxis=False, textfont=dict(size=12, color=TXT_MAIN))
        fig1.add_vline(x=0, line_width=1, line_color=TXT_DIM)
        fig1.update_layout(
            height=290,
            margin=dict(l=6, r=24, t=8, b=8),
            showlegend=False,
            plot_bgcolor=BG_CARD,
            paper_bgcolor=BG_CARD,
            font=dict(color=TXT_MAIN),
            xaxis=dict(title="CM / Order (₹)", range=[c_min - pad_x if c_min < 0 else -5, c_max + pad_x], gridcolor=GRID_COL),
            yaxis=dict(title=""),
        )
        st.plotly_chart(fig1, width="stretch")

with ch2:
    with st.container(border=True):
        st.markdown("<div class='chart-hdr'>Margin per Order by Hour Band</div>", unsafe_allow_html=True)
        st.markdown("<div class='chart-cap'>Night (₹58 rider + store) vs Day (₹34) &amp; Late Eve (₹42)</div>", unsafe_allow_html=True)
        hb_agg = df.groupby("hour_band", as_index=False).agg(
            orders=("order_id", "count"),
            aov=("gmv", "mean"),
            cm_before=("cm_before_store", "sum"),
        )
        hb_agg["store_cost"] = np.where(hb_agg["hour_band"] == "00-04 Night", fixed_store_cost, 0.0)
        hb_agg["cm_per_order"] = (hb_agg["cm_before"] - hb_agg["store_cost"]) / hb_agg["orders"]
        hb_agg["color"] = np.where(hb_agg["cm_per_order"] < 0, "#f97316", "#2563eb")

        y_min = min(hb_agg["cm_per_order"].min(), 0)
        y_max = max(hb_agg["cm_per_order"].max(), 0)
        pad_y = max(16.0, (y_max - y_min) * 0.24)

        fig2 = px.bar(
            hb_agg,
            x="hour_band",
            y="cm_per_order",
            text=hb_agg["cm_per_order"].map(lambda v: f"{'-' if v<0 else '+'}₹{abs(v):.2f}"),
            color="color",
            color_discrete_map="identity",
            template=PLOT_TPL,
        )
        fig2.update_traces(textposition="outside", cliponaxis=False, textfont=dict(size=12, color=TXT_MAIN))
        fig2.add_hline(y=0, line_width=1, line_color=TXT_DIM)
        fig2.update_layout(
            height=290,
            margin=dict(l=6, r=10, t=12, b=8),
            showlegend=False,
            plot_bgcolor=BG_CARD,
            paper_bgcolor=BG_CARD,
            font=dict(color=TXT_MAIN),
            xaxis=dict(title=""),
            yaxis=dict(title="CM / Order (₹)", range=[y_min - pad_y if y_min < 0 else -10, y_max + pad_y], gridcolor=GRID_COL),
        )
        st.plotly_chart(fig2, width="stretch")

with ch3:
    with st.container(border=True):
        st.markdown("<div class='chart-hdr'>Weekly Orders by Experiment Group</div>", unsafe_allow_html=True)
        st.markdown("<div class='chart-cap'>Tracks free-delivery vs control trend across selected weeks</div>", unsafe_allow_html=True)
        wk_exp = (
            df.groupby(["week_num", "experiment_group"], as_index=False)["order_id"]
            .count()
            .rename(columns={"order_id": "orders"})
            .sort_values("week_num")
        )
        fig3 = px.line(
            wk_exp,
            x="week_num",
            y="orders",
            color="experiment_group",
            markers=True,
            color_discrete_map={"free_delivery": "#2563eb", "control": "#f97316"},
            template=PLOT_TPL,
        )
        fig3.update_traces(line=dict(width=2.6), marker=dict(size=7))
        fig3.update_layout(
            height=290,
            margin=dict(l=6, r=10, t=8, b=8),
            hovermode="x unified",
            plot_bgcolor=BG_CARD,
            paper_bgcolor=BG_CARD,
            font=dict(color=TXT_MAIN),
            xaxis=dict(title="Week", dtick=1, gridcolor=GRID_COL),
            yaxis=dict(title="Delivered Orders", gridcolor=GRID_COL),
            legend=dict(title="", orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1),
        )
        st.plotly_chart(fig3, width="stretch")

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

# =============================================================================
# INTERACTIVE DRILL-DOWN SECTION (City -> Store -> Hour Band -> Order Date)
# =============================================================================
with st.container(border=True):
    st.markdown("#### Interactive Drill-Down (`City → Store → Hour Band → Order Date`)")
    d1, d2, d3 = st.columns(3)
    with d1:
        drill_level = st.selectbox(
            "Drill-Down View",
            ["1. City Summary", "2. Store Breakdown", "3. Hour Band Breakdown", "4. Daily Trend (Order Date)"],
        )
    with d2:
        drill_city = st.selectbox("Focus City (Optional)", ["All Selected Cities"] + sorted(df["city"].unique().tolist()))
    with d3:
        store_opts = (
            sorted(df.loc[df["city"] == drill_city, "store_id"].unique().tolist())
            if drill_city != "All Selected Cities"
            else sorted(df["store_id"].unique().tolist())
        )
        drill_store = st.selectbox("Focus Store (Optional)", ["All Stores"] + store_opts)

    ddf = df.copy()
    dsn = sn_filtered.copy()
    if drill_city != "All Selected Cities":
        ddf = ddf[ddf["city"] == drill_city]
        dsn = dsn[dsn["city"] == drill_city]
    if drill_store != "All Stores":
        ddf = ddf[ddf["store_id"] == drill_store]
        dsn = dsn[dsn["store_id"] == drill_store]

    group_map = {
        "1. City Summary": ["city"],
        "2. Store Breakdown": ["city", "store_id", "night_enabled"],
        "3. Hour Band Breakdown": ["city", "hour_band"],
        "4. Daily Trend (Order Date)": ["order_date_ist"],
    }
    gcols = group_map[drill_level]


    def summarize_drill(sub_df: pd.DataFrame) -> pd.DataFrame:
        agg = sub_df.groupby(gcols, as_index=False).agg(
            orders=("order_id", "count"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            on_time_pct=("is_on_time", lambda s: s.mean() * 100.0),
            var_cm=("cm_before_store", "sum"),
        )
        rep = (
            sub_df.groupby(gcols + ["customer_id"], as_index=False)["order_id"]
            .count()
            .assign(is_rep=lambda x: x["order_id"] >= 2)
            .groupby(gcols, as_index=False)["is_rep"]
            .mean()
            .rename(columns={"is_rep": "repeat_rate_pct"})
        )
        rep["repeat_rate_pct"] *= 100.0
        out = agg.merge(rep, on=gcols, how="left")

        if is_full_exp and ("00-04 Night" in sel_bands) and (sel_weeks[1] >= 9):
            if drill_level == "1. City Summary":
                sc = dsn.groupby("city", as_index=False)["night_store_cost"].sum()
                out = out.merge(sc, on="city", how="left")
            elif drill_level == "2. Store Breakdown":
                sc = dsn.groupby("store_id", as_index=False)["night_store_cost"].sum()
                out = out.merge(sc, on="store_id", how="left")
            elif drill_level == "3. Hour Band Breakdown":
                sc = dsn.groupby("city", as_index=False)["night_store_cost"].sum()
                out = out.merge(sc, on="city", how="left")
                out["night_store_cost"] = np.where(
                    out["hour_band"] == "00-04 Night",
                    out["night_store_cost"].fillna(0.0),
                    0.0,
                )
            else:
                sc = (
                    dsn.groupby("night_date", as_index=False)["night_store_cost"]
                    .sum()
                    .rename(columns={"night_date": "order_date_ist"})
                )
                out = out.merge(sc, on="order_date_ist", how="left")
            out["night_store_cost"] = out["night_store_cost"].fillna(0.0)
        else:
            out["night_store_cost"] = 0.0

        out["cm_per_order"] = (out["var_cm"] - out["night_store_cost"]) / out["orders"]
        return out.drop(columns=["var_cm"])


    if ddf.empty:
        st.info("No orders match this drill-down combination.")
    else:
        drill_tbl = summarize_drill(ddf)
        st.dataframe(
            drill_tbl.style.format(
                {
                    "orders": "{:,}",
                    "net_gmv": "₹{:,.2f}",
                    "aov": "₹{:,.2f}",
                    "on_time_pct": "{:.2f}%",
                    "repeat_rate_pct": "{:.2f}%",
                    "night_store_cost": "₹{:,.0f}",
                    "cm_per_order": lambda v: f"{'-' if v < 0 else '+'}₹{abs(v):,.2f}",
                }
            ),
            width="stretch",
            hide_index=True,
        )
        st.download_button(
            "Download Drill-Down CSV",
            data=drill_tbl.to_csv(index=False).encode("utf-8"),
            file_name="zippto_drilldown_export.csv",
            mime="text/csv",
        )
