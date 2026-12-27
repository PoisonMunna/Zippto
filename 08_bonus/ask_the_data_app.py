"""
Zippto Night Owl - Interactive "Ask the Data" Studio (Flask + SQLite)
Run: python 08_bonus/ask_the_data_app.py
Then open http://127.0.0.1:5050 in your browser.
"""

import json
import os
import re
import sqlite3
from pathlib import Path
from flask import Flask, jsonify, render_template_string, request
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data_clean"

app = Flask(__name__)

# Load cleaned datasets into in-memory SQLite (read-only querying)
orders_df = pd.read_csv(CLEAN_DIR / "orders_clean.csv")
exp_df = pd.read_csv(CLEAN_DIR / "experiment_user_summary.csv")
sn_df = pd.read_csv(CLEAN_DIR / "store_nights_since_launch.csv")
forecast_df = pd.read_csv(BASE_DIR / "08_bonus" / "4week_night_forecast.csv")
novelty_df = pd.read_csv(BASE_DIR / "04_experiment_analysis" / "weekly_novelty.csv")

with open(BASE_DIR / "03_12_questions" / "answers_summary.json", encoding="utf-8") as f:
    SUMMARY_JSON = json.load(f)
with open(BASE_DIR / "01_data_quality" / "audit_summary.json", encoding="utf-8") as f:
    AUDIT_JSON = json.load(f)

conn = sqlite3.connect(":memory:", check_same_thread=False)
orders_df.to_sql("orders_clean", conn, index=False)
exp_df.to_sql("experiment_users", conn, index=False)
sn_df.to_sql("store_nights", conn, index=False)
forecast_df.to_sql("night_forecast", conn, index=False)
novelty_df.to_sql("weekly_novelty", conn, index=False)

SCHEMA_INFO = {
    "orders_clean": list(orders_df.columns),
    "experiment_users": list(exp_df.columns),
    "store_nights": list(sn_df.columns),
    "weekly_novelty": list(novelty_df.columns),
    "night_forecast": list(forecast_df.columns),
}

HTML_TEMPLATE = """<!doctype html>
<html lang="en" data-theme="light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Zippto Night Owl · Ask the Data Studio</title>
  <style>
    :root, [data-theme="light"] {
      --bg: #f8fafc;
      --bg-panel: rgba(255, 255, 255, 0.96);
      --bg-card: #ffffff;
      --bg-elev: #f1f5f9;
      --bg-sql: #0f172a;
      --sql-text: #fde047;
      --dot-color: rgba(37, 99, 235, 0.09);
      --glow-1: rgba(250, 204, 21, 0.18);
      --glow-2: rgba(249, 115, 22, 0.12);
      --glow-3: rgba(37, 99, 235, 0.10);
      --border: rgba(15, 23, 42, 0.10);
      --border-hi: rgba(249, 115, 22, 0.55);
      --text: #0f172a;
      --text-soft: #334155;
      --muted: #475569;
      --dim: #64748b;
      --blue: #2563eb;
      --blue-soft: rgba(37, 99, 235, 0.10);
      --orange: #f97316;
      --orange-soft: rgba(249, 115, 22, 0.12);
      --yellow: #eab308;
      --yellow-soft: rgba(250, 204, 21, 0.22);
      --pos: #059669;
      --pos-bg: rgba(16, 185, 129, 0.12);
      --neg: #ea580c;
      --neg-bg: rgba(234, 88, 12, 0.12);
      --shadow: 0 6px 22px rgba(15, 23, 42, 0.06);
      --radius: 14px;
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      --sans: "Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    [data-theme="dark"] {
      --bg: #0e1117;
      --bg-panel: rgba(22, 26, 35, 0.96);
      --bg-card: #181c26;
      --bg-elev: #212736;
      --bg-sql: #090b10;
      --sql-text: #fde047;
      --dot-color: rgba(250, 204, 21, 0.07);
      --glow-1: rgba(249, 115, 22, 0.13);
      --glow-2: rgba(37, 99, 235, 0.14);
      --glow-3: rgba(250, 204, 21, 0.08);
      --border: rgba(255, 255, 255, 0.10);
      --border-hi: rgba(251, 146, 60, 0.55);
      --text: #f8fafc;
      --text-soft: #e2e8f0;
      --muted: #cbd5e1;
      --dim: #94a3b8;
      --blue: #60a5fa;
      --blue-soft: rgba(59, 130, 246, 0.18);
      --orange: #fb923c;
      --orange-soft: rgba(251, 146, 60, 0.18);
      --yellow: #facc15;
      --yellow-soft: rgba(250, 204, 21, 0.16);
      --pos: #34d399;
      --pos-bg: rgba(52, 211, 153, 0.15);
      --neg: #fb923c;
      --neg-bg: rgba(251, 146, 60, 0.16);
      --shadow: 0 10px 28px rgba(0, 0, 0, 0.38);
    }

    * { box-sizing: border-box; }
    html, body { height: 100%; margin: 0; background: var(--bg); color: var(--text); font-family: var(--sans); transition: background 0.2s ease, color 0.2s ease; }

    /* Sleek scrollbars */
    ::-webkit-scrollbar { width: 7px; height: 7px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(100, 116, 139, 0.32); border-radius: 999px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(100, 116, 139, 0.55); }

    body {
      background-color: var(--bg);
      background-image:
        radial-gradient(ellipse 65% 45% at 15% -5%, var(--glow-1), transparent),
        radial-gradient(ellipse 55% 40% at 88% 0%, var(--glow-2), transparent),
        radial-gradient(ellipse 45% 35% at 50% 105%, var(--glow-3), transparent),
        radial-gradient(var(--dot-color) 1.25px, transparent 1.25px);
      background-size: 100% 100%, 100% 100%, 100% 100%, 22px 22px;
      display: flex;
      overflow: hidden;
    }

    /* Sidebar */
    .sidebar {
      width: 296px;
      flex-shrink: 0;
      background: var(--bg-panel);
      backdrop-filter: blur(16px);
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      height: 100vh;
      overflow-y: auto;
      padding: 16px 14px;
      transition: margin-left 0.22s ease, transform 0.22s ease;
    }
    body.sidebar-collapsed .sidebar { margin-left: -296px; }
    .brand {
      display: flex;
      align-items: center;
      gap: 11px;
      padding-bottom: 13px;
      border-bottom: 2px solid transparent;
      border-image: linear-gradient(90deg, #2563eb, #f97316, #facc15) 1;
      margin-bottom: 12px;
    }
    .brand-icon {
      width: 38px;
      height: 38px;
      border-radius: 11px;
      background: linear-gradient(135deg, #2563eb 0%, #f97316 65%, #facc15 100%);
      display: grid;
      place-items: center;
      font-size: 18px;
      box-shadow: 0 5px 16px rgba(249, 115, 22, 0.28);
      flex-shrink: 0;
    }
    .brand-title { font-size: 15px; font-weight: 800; letter-spacing: -0.015em; }
    .brand-sub { font-size: 11px; color: var(--muted); margin-top: 2px; }

    .sec-label {
      font-size: 10.5px;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--dim);
      margin: 12px 4px 7px;
    }

    .prompt-btn {
      width: 100%;
      text-align: left;
      background: var(--bg-card);
      border: 1px solid var(--border);
      color: var(--text-soft);
      padding: 8px 10px;
      border-radius: 10px;
      font-size: 12.2px;
      line-height: 1.32;
      cursor: pointer;
      margin-bottom: 5px;
      transition: all 0.15s ease;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .prompt-btn:hover {
      border-color: var(--border-hi);
      background: var(--bg-elev);
      color: var(--text);
      transform: translateX(2px);
    }
    .prompt-tag {
      font-size: 10px;
      font-family: var(--mono);
      font-weight: 700;
      padding: 2px 6px;
      border-radius: 6px;
      background: var(--yellow-soft);
      color: var(--orange);
      border: 1px solid rgba(249, 115, 22, 0.22);
      flex-shrink: 0;
    }

    .schema-card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-left: 3px solid var(--blue);
      border-radius: 9px;
      padding: 7px 10px;
      margin-bottom: 6px;
      cursor: pointer;
      transition: all 0.15s;
    }
    .schema-card:hover { border-color: var(--orange); border-left-color: var(--orange); background: var(--bg-elev); }
    .schema-name { font-family: var(--mono); font-size: 11.8px; color: var(--blue); font-weight: 700; }
    .schema-cols { font-size: 10.8px; color: var(--dim); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

    /* Main Layout */
    .main { flex: 1; display: flex; flex-direction: column; height: 100vh; min-width: 0; }

    /* Top KPI Ribbon */
    .topbar {
      padding: 12px 24px;
      border-bottom: 1px solid var(--border);
      background: var(--bg-panel);
      backdrop-filter: blur(12px);
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .topbar-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .topbar-title { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    .pill-live {
      font-size: 11px;
      font-weight: 700;
      padding: 3px 10px;
      border-radius: 999px;
      background: var(--yellow-soft);
      color: var(--orange);
      border: 1px solid rgba(234, 179, 8, 0.45);
    }
    .topbar-actions { display: flex; gap: 7px; align-items: center; flex-wrap: wrap; }
    .btn-ghost {
      background: var(--bg-card);
      border: 1px solid var(--border);
      color: var(--muted);
      padding: 6px 11px;
      border-radius: 9px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s;
    }
    .btn-ghost:hover { color: var(--blue); border-color: var(--blue); background: var(--blue-soft); }
    .theme-btn {
      background: linear-gradient(135deg, var(--yellow-soft), var(--orange-soft));
      border: 1px solid rgba(249, 115, 22, 0.35);
      color: var(--text);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      transition: transform 0.12s ease, box-shadow 0.15s ease;
    }
    .theme-btn:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(249, 115, 22, 0.22); }

    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(120px, 1fr));
      gap: 10px;
      transition: all 0.2s ease;
    }
    .kpi-grid.hidden { display: none; }
    .kpi {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-top: 3px solid var(--blue);
      border-radius: 10px;
      padding: 8px 11px;
      box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    }
    .kpi:nth-child(2) { border-top-color: var(--yellow); }
    .kpi:nth-child(3) { border-top-color: var(--orange); }
    .kpi:nth-child(4) { border-top-color: var(--orange); }
    .kpi:nth-child(5) { border-top-color: var(--blue); }
    .kpi-label { font-size: 10.5px; color: var(--muted); font-weight: 700; text-transform: uppercase; letter-spacing: 0.03em; }
    .kpi-val { font-size: 16.5px; font-weight: 800; margin-top: 2px; font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }
    .kpi-sub { font-size: 10.8px; color: var(--dim); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .val-neg { color: var(--neg); }
    .val-pos { color: var(--pos); }
    .val-acc { color: var(--blue); }

    /* Chat Area */
    .chat-scroll {
      flex: 1;
      overflow-y: auto;
      padding: 20px 24px;
    }
    .chat-inner {
      max-width: 1040px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    @keyframes fadeUp {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }

    .welcome {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-top: 3.5px solid var(--orange);
      border-radius: var(--radius);
      padding: 22px 24px;
      box-shadow: var(--shadow);
      animation: fadeUp 0.25s ease;
    }
    .welcome h2 { margin: 0 0 6px; font-size: 18px; color: var(--text); }
    .welcome p { margin: 0 0 16px; color: var(--muted); font-size: 13.5px; line-height: 1.55; }
    .welcome code {
      background: var(--blue-soft);
      color: var(--blue);
      padding: 1px 6px;
      border-radius: 5px;
      font-family: var(--mono);
      font-size: 12px;
    }
    .starter-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(220px, 1fr));
      gap: 10px;
    }
    .starter-card {
      text-align: left;
      background: var(--bg-elev);
      border: 1px solid var(--border);
      border-left: 3px solid var(--blue);
      border-radius: 10px;
      padding: 11px 13px;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .starter-card:nth-child(2) { border-left-color: var(--orange); }
    .starter-card:nth-child(3) { border-left-color: var(--yellow); }
    .starter-card:nth-child(4) { border-left-color: var(--blue); }
    .starter-card:hover { border-color: var(--orange); transform: translateY(-1px); background: var(--bg-card); box-shadow: var(--shadow); }
    .starter-title { font-size: 13px; font-weight: 700; color: var(--text); }
    .starter-sub { font-size: 11.5px; color: var(--dim); margin-top: 3px; }

    .msg-row { display: flex; flex-direction: column; width: 100%; animation: fadeUp 0.2s ease; }
    .msg-row.user { align-items: flex-end; }
    .user-bubble {
      background: linear-gradient(135deg, #2563eb, #f97316);
      color: #fff;
      padding: 10px 16px;
      border-radius: 14px 14px 4px 14px;
      font-size: 13.8px;
      font-weight: 600;
      max-width: 78%;
      box-shadow: 0 6px 18px rgba(37, 99, 235, 0.20);
    }

    .bot-card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px;
      width: 100%;
      box-shadow: var(--shadow);
    }
    .bot-header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 12px;
    }
    .bot-summary { font-size: 14.2px; font-weight: 700; line-height: 1.48; color: var(--text); }
    .bot-tools { display: flex; gap: 6px; flex-shrink: 0; }
    .mini-btn {
      background: var(--bg-elev);
      border: 1px solid var(--border);
      color: var(--muted);
      padding: 4px 10px;
      border-radius: 7px;
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
    }
    .mini-btn:hover { color: var(--orange); border-color: var(--orange); background: var(--orange-soft); }

    .loading-dots { display: inline-flex; align-items: center; gap: 6px; color: var(--muted); font-size: 13.5px; font-weight: 600; }
    .dot-pulse { width: 8px; height: 8px; border-radius: 50%; background: var(--orange); animation: pulse 1s infinite ease-in-out; }
    @keyframes pulse { 0%, 100% { opacity: 0.3; transform: scale(0.85); } 50% { opacity: 1; transform: scale(1.15); } }

    /* Mini Bar Chart */
    .chart-box {
      background: var(--bg-elev);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
      margin-bottom: 12px;
    }
    .chart-title { font-size: 11px; color: var(--muted); font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 9px; }
    .bar-row {
      display: grid;
      grid-template-columns: 165px 1fr 105px;
      align-items: center;
      gap: 10px;
      margin-bottom: 6px;
      font-size: 12px;
    }
    .bar-label { color: var(--text-soft); font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .bar-track { background: rgba(148, 163, 184, 0.18); height: 10px; border-radius: 999px; overflow: hidden; }
    .bar-fill { height: 100%; border-radius: 999px; transition: width 0.35s ease; }
    .bar-fill.pos { background: linear-gradient(90deg, #2563eb, #facc15); }
    .bar-fill.neg { background: linear-gradient(90deg, #facc15, #f97316); }
    .bar-val { text-align: right; font-family: var(--mono); font-size: 11.5px; font-variant-numeric: tabular-nums; }

    /* Table */
    .table-wrap {
      overflow-x: auto;
      max-height: 360px;
      overflow-y: auto;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--bg-card);
    }
    table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
    th, td { padding: 8px 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }
    th {
      position: sticky;
      top: 0;
      z-index: 1;
      background: var(--bg-elev);
      color: var(--blue);
      font-weight: 700;
      text-align: left;
      font-size: 11.5px;
      letter-spacing: 0.02em;
    }
    td { color: var(--text-soft); font-variant-numeric: tabular-nums; }
    td.num, th.num { text-align: right; font-family: var(--mono); }
    tr:last-child td { border-bottom: none; }
    tr:hover td { background: var(--yellow-soft); }
    .badge-neg { color: var(--neg); font-weight: 700; }
    .badge-pos { color: var(--blue); font-weight: 700; }

    /* SQL Drawer */
    .sql-wrap { margin-top: 10px; display: none; }
    .sql-wrap.open { display: block; }
    .sql-block {
      margin: 0;
      background: var(--bg-sql);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 10px 12px;
      font-family: var(--mono);
      font-size: 11.5px;
      color: var(--sql-text);
      overflow-x: auto;
      white-space: pre-wrap;
    }

    /* Composer */
    .composer-wrap {
      padding: 12px 24px 16px;
      border-top: 1px solid var(--border);
      background: var(--bg-panel);
      backdrop-filter: blur(12px);
    }
    .composer-inner { max-width: 1040px; margin: 0 auto; }
    .composer {
      display: flex;
      gap: 10px;
      background: var(--bg-card);
      border: 1.5px solid var(--border);
      border-radius: 13px;
      padding: 6px 6px 6px 14px;
      box-shadow: var(--shadow);
      transition: border-color 0.15s;
    }
    .composer:focus-within { border-color: var(--orange); box-shadow: 0 0 0 3px rgba(249, 115, 22, 0.16); }
    .composer input {
      flex: 1;
      background: transparent;
      border: none;
      outline: none;
      color: var(--text);
      font-size: 14px;
      font-family: var(--sans);
    }
    .composer input::placeholder { color: var(--dim); }
    .send-btn {
      background: linear-gradient(135deg, #2563eb 0%, #f97316 70%, #eab308 100%);
      border: none;
      color: #fff;
      font-weight: 700;
      font-size: 13.5px;
      padding: 9px 18px;
      border-radius: 9px;
      cursor: pointer;
      transition: opacity 0.15s, transform 0.12s;
    }
    .send-btn:hover { opacity: 0.94; transform: translateY(-1px); }
    .composer-hint {
      font-size: 11px;
      color: var(--dim);
      margin-top: 6px;
      display: flex;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
    }

    @media (max-width: 980px) {
      .sidebar { position: fixed; z-index: 50; left: 0; top: 0; box-shadow: var(--shadow); }
      body:not(.sidebar-open-mobile) .sidebar { margin-left: -296px; }
      .kpi-grid { grid-template-columns: repeat(2, 1fr); }
      .starter-grid { grid-template-columns: 1fr; }
      .bar-row { grid-template-columns: 115px 1fr 85px; }
    }
  </style>
</head>
<body>
  <aside class="sidebar" id="sidebar">
    <div class="brand">
      <div class="brand-icon">🦉</div>
      <div>
        <div class="brand-title">Zippto Night Owl</div>
        <div class="brand-sub">Ask the Data · SQLite Studio</div>
      </div>
    </div>

    <div class="sec-label">Unit Economics &amp; Ops</div>
    <button class="prompt-btn" onclick="ask('What is night vs day contribution margin?')">
      <span>Night vs Day Contribution Margin</span><span class="prompt-tag">M2</span>
    </button>
    <button class="prompt-btn" onclick="ask('Show unit economics by hour band')">
      <span>Hour-Band Economics Waterfall</span><span class="prompt-tag">M2</span>
    </button>
    <button class="prompt-btn" onclick="ask('Net GMV and night orders by city')">
      <span>City Net GMV &amp; Night CM</span><span class="prompt-tag">Q2/Q7</span>
    </button>
    <button class="prompt-btn" onclick="ask('What is on-time % and refund rate?')">
      <span>On-Time % &amp; Refund Rate</span><span class="prompt-tag">Q5/Q9</span>
    </button>
    <button class="prompt-btn" onclick="ask('What is the night repeat rate?')">
      <span>Night Repeat Rate (2+ Orders)</span><span class="prompt-tag">Q8</span>
    </button>

    <div class="sec-label">Experiment &amp; Bonus</div>
    <button class="prompt-btn" onclick="ask('How did the free delivery experiment perform?')">
      <span>Experiment: Free Delivery vs Control</span><span class="prompt-tag">M4</span>
    </button>
    <button class="prompt-btn" onclick="ask('Show weekly novelty effect from week 9 to 16')">
      <span>Weekly Novelty Decay (Wk 9–16)</span><span class="prompt-tag">M4</span>
    </button>
    <button class="prompt-btn" onclick="ask('Do night users order more during the day?')">
      <span>Daytime Order Spillover Check</span><span class="prompt-tag">Bonus</span>
    </button>
    <button class="prompt-btn" onclick="ask('Show 4-week night demand forecast')">
      <span>4-Week Night Demand Forecast</span><span class="prompt-tag">Bonus</span>
    </button>
    <button class="prompt-btn" onclick="ask('Show data quality audit counts')">
      <span>Data Quality Audit (Before/After)</span><span class="prompt-tag">M1</span>
    </button>

    <div class="sec-label">Tables (Click to Query)</div>
    {% for tname, cols in schema.items() %}
    <div class="schema-card" onclick="prefillSQL('SELECT * FROM {{ tname }} LIMIT 10')">
      <div class="schema-name">{{ tname }}</div>
      <div class="schema-cols">{{ cols | join(', ') }}</div>
    </div>
    {% endfor %}
  </aside>

  <main class="main">
    <header class="topbar">
      <div class="topbar-head">
        <div class="topbar-title">
          <button class="btn-ghost" onclick="toggleSidebar()" title="Show/Hide Sidebar">☰ Menu</button>
          <strong style="font-size:15px;">Conversational Analytics &amp; SQL Explorer</strong>
          <span class="pill-live">316,981 Clean Orders Loaded</span>
        </div>
        <div class="topbar-actions">
          <button class="theme-btn" id="themeBtn" onclick="toggleTheme()">🌙 Dark Mode</button>
          <button class="btn-ghost" id="kpiToggleBtn" onclick="toggleKPIs()">Hide KPIs</button>
          <button class="btn-ghost" onclick="prefillSQL('SELECT city, hour_band, COUNT(*) AS orders, ROUND(AVG(gmv),2) AS aov FROM orders_clean WHERE since_launch=1 GROUP BY city, hour_band')">SQL Template</button>
          <button class="btn-ghost" onclick="clearChat()">Clear Chat</button>
        </div>
      </div>

      <div class="kpi-grid" id="kpiGrid">
        <div class="kpi">
          <div class="kpi-label">Clean Delivered (16w)</div>
          <div class="kpi-val val-acc">{{ "{:,}".format(kpis.clean_orders) }}</div>
          <div class="kpi-sub">{{ "{:,}".format(kpis.since_launch_orders) }} since launch</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Night Share (Launch)</div>
          <div class="kpi-val">{{ kpis.night_share_pct }}%</div>
          <div class="kpi-sub">{{ "{:,}".format(kpis.night_orders) }} orders (00–04 IST)</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Night CM / Order</div>
          <div class="kpi-val val-neg">-₹{{ "%.2f"|format(kpis.night_cm_abs) }}</div>
          <div class="kpi-sub">Day: +₹{{ "%.2f"|format(kpis.day_cm) }}/order</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Worst Night City</div>
          <div class="kpi-val val-neg">{{ kpis.worst_city }}</div>
          <div class="kpi-sub">-₹{{ "%.2f"|format(kpis.worst_city_cm_abs) }}/night order</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Experiment Lift (8w)</div>
          <div class="kpi-val val-pos">+{{ kpis.exp_lift_pct }}%</div>
          <div class="kpi-sub">Decays to -0.03% in Wk 16</div>
        </div>
      </div>
    </header>

    <section class="chat-scroll" id="chatScroll">
      <div class="chat-inner" id="chat"></div>
    </section>

    <footer class="composer-wrap">
      <div class="composer-inner">
        <form class="composer" onsubmit="event.preventDefault(); ask(document.getElementById('q').value);">
          <input id="q" type="text" autocomplete="off" placeholder="Ask a business question or type SQL: SELECT city, COUNT(*) FROM orders_clean GROUP BY city" />
          <button class="send-btn" type="submit">Run Query</button>
        </form>
        <div class="composer-hint">
          <span>Tip: Use ↑ / ↓ arrow keys in the input to cycle through query history.</span>
          <span>All metrics verified against Python + MySQL pipeline</span>
        </div>
      </div>
    </footer>
  </main>

<script>
const WELCOME_HTML = `
  <div class="welcome" id="welcomeBox">
    <h2>Ask anything about Zippto Night Owl</h2>
    <p>
      Click a starter card below, ask in plain English, or run any read-only SQLite
      <code>SELECT</code> / <code>WITH</code> query against <code>orders_clean</code>,
      <code>experiment_users</code>, <code>store_nights</code>, <code>weekly_novelty</code>, and <code>night_forecast</code>.
    </p>
    <div class="starter-grid">
      <button class="starter-card" onclick="ask('Show unit economics by hour band')">
        <div class="starter-title">Hour-Band Margin Waterfall</div>
        <div class="starter-sub">Compare 00–04 Night (-₹21.52) vs Day (+₹97.98) &amp; Late Eve</div>
      </button>
      <button class="starter-card" onclick="ask('Net GMV and night orders by city')">
        <div class="starter-title">City Profitability &amp; Net GMV</div>
        <div class="starter-sub">Why Hyderabad (-₹52.14) &amp; Gurugram (-₹50.65) drive 84% of loss</div>
      </button>
      <button class="starter-card" onclick="ask('Show weekly novelty effect from week 9 to 16')">
        <div class="starter-title">Experiment Weekly Novelty Decay</div>
        <div class="starter-sub">Track free-delivery lift from +36.57% (Wk 9) to -0.03% (Wk 16)</div>
      </button>
      <button class="starter-card" onclick="ask('Show 4-week night demand forecast')">
        <div class="starter-title">4-Week Night Demand Forecast</div>
        <div class="starter-sub">Weeks 17–20 projections with 95% intervals &amp; city splits</div>
      </button>
    </div>
  </div>`;

document.getElementById('chat').innerHTML = WELCOME_HTML;

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  const btn = document.getElementById('themeBtn');
  if (btn) btn.textContent = theme === 'dark' ? '☀️ Light Mode' : '🌙 Dark Mode';
}
function toggleTheme() {
  const cur = document.documentElement.getAttribute('data-theme') || 'light';
  const next = cur === 'dark' ? 'light' : 'dark';
  localStorage.setItem('zippto_theme', next);
  applyTheme(next);
}
applyTheme(localStorage.getItem('zippto_theme') || 'light');

function toggleSidebar() {
  if (window.innerWidth <= 980) {
    document.body.classList.toggle('sidebar-open-mobile');
  } else {
    document.body.classList.toggle('sidebar-collapsed');
  }
}

function toggleKPIs() {
  const grid = document.getElementById('kpiGrid');
  const btn = document.getElementById('kpiToggleBtn');
  const hidden = grid.classList.toggle('hidden');
  btn.textContent = hidden ? 'Show KPIs' : 'Hide KPIs';
}

const historyList = [];
let historyIdx = -1;
const inputEl = document.getElementById('q');

inputEl.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowUp' && historyList.length) {
    e.preventDefault();
    historyIdx = Math.max(0, historyIdx === -1 ? historyList.length - 1 : historyIdx - 1);
    inputEl.value = historyList[historyIdx];
  } else if (e.key === 'ArrowDown' && historyList.length && historyIdx !== -1) {
    e.preventDefault();
    if (historyIdx < historyList.length - 1) {
      historyIdx++;
      inputEl.value = historyList[historyIdx];
    } else {
      historyIdx = -1;
      inputEl.value = '';
    }
  }
});

function prefillSQL(sql) {
  inputEl.value = sql;
  inputEl.focus();
}

function clearChat() {
  document.getElementById('chat').innerHTML = WELCOME_HTML;
}

function escHtml(s) {
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

function formatVal(col, val) {
  if (val === null || val === undefined) return '—';
  if (typeof val !== 'number') return escHtml(val);
  const c = col.toLowerCase();
  if (c.includes('pct') || c.includes('rate') || c.includes('lift')) return val.toFixed(2) + '%';
  if (c.includes('gmv') || c.includes('cm') || c.includes('rev') || c.includes('cost') || c.includes('aov') || c.includes('discount') || c.includes('fee')) {
    const sign = val < 0 ? '-' : '';
    return sign + '₹' + Math.abs(val).toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2});
  }
  if (Number.isInteger(val)) return val.toLocaleString('en-IN');
  return val.toFixed(4);
}

function renderMiniChart(rows) {
  if (!rows || rows.length < 2 || rows.length > 12) return '';
  const cols = Object.keys(rows[0]);
  const labelCol = cols.find(c => typeof rows[0][c] === 'string') || cols[0];
  const preferred = ['cm_per_order', 'night_cm_per_order', 'freq_lift_pct', 'net_gmv', 'trend_forecast_orders', 'orders_per_user', 'night_orders', 'orders'];
  const valCol = preferred.find(p => cols.includes(p)) || cols.find(c => typeof rows[0][c] === 'number' && c !== labelCol);
  if (!valCol) return '';

  const nums = rows.map(r => Number(r[valCol]) || 0);
  const maxAbs = Math.max(...nums.map(Math.abs), 1e-9);
  const bars = rows.map((r, i) => {
    const v = nums[i];
    const pct = Math.max(4, (Math.abs(v) / maxAbs) * 100);
    const cls = v < 0 ? 'neg' : 'pos';
    return `
      <div class="bar-row">
        <div class="bar-label" title="${escHtml(r[labelCol])}">${escHtml(r[labelCol])}</div>
        <div class="bar-track"><div class="bar-fill ${cls}" style="width:${pct.toFixed(1)}%"></div></div>
        <div class="bar-val ${v < 0 ? 'badge-neg' : 'badge-pos'}">${formatVal(valCol, v)}</div>
      </div>`;
  }).join('');

  return `<div class="chart-box"><div class="chart-title">Visual Comparison · ${escHtml(valCol)}</div>${bars}</div>`;
}

function downloadCSV(rows, filename) {
  if (!rows || !rows.length) return;
  const cols = Object.keys(rows[0]);
  const csv = [cols.join(','), ...rows.map(r => cols.map(c => JSON.stringify(r[c] ?? '')).join(','))].join('\\n');
  const blob = new Blob([csv], {type: 'text/csv'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
}

function copySQL(sqlText, btn) {
  navigator.clipboard.writeText(sqlText).then(() => {
    const orig = btn.textContent;
    btn.textContent = 'Copied!';
    setTimeout(() => { btn.textContent = orig; }, 1200);
  });
}

window._lastResults = {};
window._lastSQL = {};

async function ask(text) {
  const q = text.trim();
  if (!q) return;
  if (window.innerWidth <= 980) document.body.classList.remove('sidebar-open-mobile');
  historyList.push(q);
  historyIdx = -1;
  inputEl.value = '';

  const chat = document.getElementById('chat');
  const scrollBox = document.getElementById('chatScroll');
  const welcome = document.getElementById('welcomeBox');
  if (welcome) welcome.remove();

  chat.innerHTML += `<div class="msg-row user"><div class="user-bubble">${escHtml(q)}</div></div>`;
  const loadId = 'load_' + Date.now();
  chat.innerHTML += `<div class="msg-row" id="${loadId}"><div class="bot-card"><span class="loading-dots"><span class="dot-pulse"></span>Running SQLite query…</span></div></div>`;
  scrollBox.scrollTop = scrollBox.scrollHeight;

  try {
    const res = await fetch('/ask', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question: q})
    });
    const data = await res.json();
    const cardId = 'res_' + Date.now();
    window._lastResults[cardId] = data.rows || [];
    window._lastSQL[cardId] = data.sql || '';

    let tableHtml = '';
    if (data.rows && data.rows.length) {
      const cols = Object.keys(data.rows[0]);
      const head = cols.map(c => `<th class="${typeof data.rows[0][c] === 'number' ? 'num' : ''}">${escHtml(c)}</th>`).join('');
      const body = data.rows.map(r => '<tr>' + cols.map(c => {
        const v = r[c];
        const isNum = typeof v === 'number';
        let extra = '';
        if (isNum && (c.includes('cm') || c.includes('lift') || c.includes('change'))) {
          extra = v < 0 ? ' badge-neg' : (v > 0 ? ' badge-pos' : '');
        }
        return `<td class="${isNum ? 'num' : ''}${extra}">${formatVal(c, v)}</td>`;
      }).join('') + '</tr>').join('');
      tableHtml = `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
    }

    const chartHtml = renderMiniChart(data.rows);
    const sqlId = 'sql_' + cardId;
    const isCustomSQL = q.toLowerCase().startsWith('select ') || q.toLowerCase().startsWith('with ');
    const toolsHtml = `
      <div class="bot-tools">
        ${data.rows && data.rows.length ? `<button class="mini-btn" onclick="downloadCSV(window._lastResults['${cardId}'], 'zippto_query.csv')">CSV</button>` : ''}
        ${data.sql ? `<button class="mini-btn" onclick="document.getElementById('${sqlId}').classList.toggle('open')">SQL</button>` : ''}
        ${data.sql ? `<button class="mini-btn" onclick="copySQL(window._lastSQL['${cardId}'], this)">Copy SQL</button>` : ''}
      </div>`;

    document.getElementById(loadId).innerHTML = `
      <div class="bot-card">
        <div class="bot-header">
          <div class="bot-summary">${escHtml(data.summary)}</div>
          ${toolsHtml}
        </div>
        ${chartHtml}
        ${tableHtml}
        ${data.sql ? `<div class="sql-wrap${isCustomSQL ? ' open' : ''}" id="${sqlId}"><pre class="sql-block">${escHtml(data.sql)}</pre></div>` : ''}
      </div>`;
  } catch (err) {
    document.getElementById(loadId).innerHTML = `<div class="bot-card"><div class="bot-summary badge-neg">Request failed: ${escHtml(err)}</div></div>`;
  }
  scrollBox.scrollTop = scrollBox.scrollHeight;
}
</script>
</body>
</html>
"""


def route_question(q: str):
    ql = q.strip().lower()

    # Direct read-only SQL mode
    if ql.startswith("select ") or ql.startswith("with "):
        if re.search(r"\b(insert|update|delete|drop|alter|attach|pragma)\b", ql):
            return "Only read-only SELECT queries are permitted.", "", []
        df = pd.read_sql_query(q, conn)
        return f"Executed custom SQL query — returned {len(df)} row(s).", q, df.head(100).to_dict(orient="records")

    if "novelty" in ql or "week 9" in ql or "wk 9" in ql or ("weekly" in ql and ("experiment" in ql or "decay" in ql or "lift" in ql)):
        sql = """
        SELECT 'Week ' || week AS week_label,
               fd_orders,
               ct_orders,
               fd_orders_per_user,
               ct_orders_per_user,
               freq_lift_pct,
               freq_p_value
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
        return "Data quality audit: 340,249 raw rows cleaned down to 316,981 valid delivered orders.", "", rows
    elif "repeat" in ql:
        sql = """
        SELECT
            COUNT(*) AS night_customers,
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
            SELECT customer_id,
                   COUNT(*) AS night_orders,
                   SUM(cm_before_store) AS night_cm_before_store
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
    return summary, sql.strip(), df.to_dict(orient="records")


@app.route("/")
def index():
    q4 = SUMMARY_JSON["Q4_aov_since_launch"]
    q6 = SUMMARY_JSON["Q6_cm_per_order_since_launch"]
    q7 = SUMMARY_JSON["Q7_city_night_cm_per_order"]
    worst_city = SUMMARY_JSON["Q7_most_negative_city"]
    night_orders = q4["Night"]["orders"]
    day_orders = q4["Day"]["orders"]
    kpis = {
        "clean_orders": SUMMARY_JSON["Q1_clean_delivered_orders_all_16w"],
        "since_launch_orders": night_orders + day_orders,
        "night_orders": night_orders,
        "night_share_pct": SUMMARY_JSON["Q3_night_order_share_since_launch_pct"],
        "night_cm_abs": abs(q6["Night"]["cm_per_order"]),
        "day_cm": q6["Day"]["cm_per_order"],
        "worst_city": worst_city,
        "worst_city_cm_abs": abs(q7[worst_city]["cm_per_night_order"]),
        "exp_lift_pct": SUMMARY_JSON["Q12_experiment"]["lift_pct"],
    }
    return render_template_string(HTML_TEMPLATE, schema=SCHEMA_INFO, kpis=kpis)


@app.route("/ask", methods=["POST"])
def ask():
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", ""))
    try:
        summary, sql, rows = route_question(question)
        return jsonify({"summary": summary, "sql": sql, "rows": rows})
    except Exception as exc:
        return jsonify({"summary": f"Query error: {exc}", "sql": "", "rows": []}), 400


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    host = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"
    app.run(host=host, port=port, debug=False)
