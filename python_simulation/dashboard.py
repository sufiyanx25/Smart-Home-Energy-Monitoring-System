# -*- coding: utf-8 -*-
"""
==============================================================
Smart Home Energy Monitoring System
File:    python_simulation/dashboard.py
Purpose: Real-time Plotly Dash web dashboard. Reads from the
         CSV log file and displays live gauges, line charts,
         an appliance status table, and alert indicators.
         Auto-refreshes every 2 seconds.
==============================================================
Run:  python python_simulation/dashboard.py
URL:  http://127.0.0.1:8050
==============================================================
"""

import os
import sys

# No stdout wrapping required since prints are 100% ASCII-safe

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output
from datetime import datetime

# ─────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────
LOG_FILE     = os.path.join(os.path.dirname(__file__), '..', 'data', 'energy_log.csv')
REFRESH_MS   = 2000    # Dashboard refresh interval (milliseconds)
PORT         = 8050    # Dash server port
MAX_ROWS     = 500     # Maximum CSV rows to load for chart performance

# Color theme
COLORS = {
    'background': '#0f172a',     # Deep navy background
    'card':       '#1e293b',     # Card surface
    'border':     '#334155',     # Subtle borders
    'text':       '#f1f5f9',     # Primary text (light)
    'muted':      '#94a3b8',     # Muted text
    'primary':    '#38bdf8',     # Sky blue accent
    'success':    '#4ade80',     # Green (normal)
    'warning':    '#facc15',     # Yellow (caution)
    'danger':     '#f87171',     # Red (alert)
    'purple':     '#c084fc',     # Purple for cost
}

# ─────────────────────────────────────────────────────────────
# DATA LOADING
# ─────────────────────────────────────────────────────────────
def load_data() -> pd.DataFrame:
    """
    Load the most recent rows from the energy log CSV file.

    Returns:
        pd.DataFrame with parsed timestamps, or an empty DataFrame
        if the log file doesn't exist yet.
    """
    if not os.path.exists(LOG_FILE):
        return pd.DataFrame(columns=[
            'Timestamp', 'Appliance', 'Status', 'Voltage_V',
            'Current_A', 'Power_W', 'Energy_kWh', 'Cost_INR', 'Alert'
        ])

    try:
        df = pd.read_csv(LOG_FILE)
        df = df.tail(MAX_ROWS)
        df['Timestamp'] = pd.to_datetime(df['Timestamp'])
        df['Power_W']   = pd.to_numeric(df['Power_W'],   errors='coerce').fillna(0)
        df['Energy_kWh']= pd.to_numeric(df['Energy_kWh'],errors='coerce').fillna(0)
        df['Cost_INR']  = pd.to_numeric(df['Cost_INR'],  errors='coerce').fillna(0)
        df['Voltage_V'] = pd.to_numeric(df['Voltage_V'], errors='coerce').fillna(0)
        df['Current_A'] = pd.to_numeric(df['Current_A'], errors='coerce').fillna(0)
        return df
    except Exception as e:
        print(f"[Dashboard] Error loading CSV: {e}")
        return pd.DataFrame()

def get_totals(df: pd.DataFrame) -> dict:
    """
    Compute system-wide totals from the last row of data.

    Args:
        df: Full log DataFrame.

    Returns:
        Dictionary with total_power, total_energy, total_cost,
        voltage, current, and alert status.
    """
    if df.empty:
        return {'power': 0, 'energy': 0, 'cost': 0,
                'voltage': 230, 'current': 0, 'alert': False}

    latest = df[df['Timestamp'] == df['Timestamp'].max()]
    return {
        'power':   latest['Power_W'].sum(),
        'energy':  latest['Energy_kWh'].sum(),
        'cost':    latest['Cost_INR'].sum(),
        'voltage': latest['Voltage_V'].mean(),
        'current': latest['Current_A'].sum(),
        'alert':   bool(latest['Alert'].any()) if 'Alert' in latest.columns else False,
    }

# ─────────────────────────────────────────────────────────────
# PLOTLY FIGURE BUILDERS
# ─────────────────────────────────────────────────────────────
def build_gauge(title: str, value: float, max_val: float,
                unit: str, color: str) -> go.Figure:
    """
    Build a Plotly Indicator gauge for a single metric.

    Args:
        title (str):   Display label.
        value (float): Current reading.
        max_val (float): Maximum scale value.
        unit (str):    Unit suffix displayed under value.
        color (str):   Gauge arc color (hex).
    """
    fig = go.Figure(go.Indicator(
        mode   = "gauge+number",
        value  = value,
        title  = {'text': f"<b>{title}</b>", 'font': {'color': COLORS['text'], 'size': 14}},
        number = {'suffix': f" {unit}", 'font': {'color': COLORS['text'], 'size': 20}},
        gauge  = {
            'axis': {'range': [0, max_val], 'tickcolor': COLORS['muted'],
                     'tickfont': {'color': COLORS['muted']}},
            'bar':  {'color': color, 'thickness': 0.3},
            'bgcolor': COLORS['card'],
            'bordercolor': COLORS['border'],
            'steps': [
                {'range': [0,         max_val * 0.6], 'color': '#1e3a5f'},
                {'range': [max_val * 0.6, max_val * 0.85], 'color': '#713f12'},
                {'range': [max_val * 0.85, max_val],  'color': '#7f1d1d'},
            ],
            'threshold': {
                'line':  {'color': COLORS['danger'], 'width': 4},
                'thickness': 0.85,
                'value': max_val * 0.85,
            }
        }
    ))
    fig.update_layout(
        paper_bgcolor = COLORS['background'],
        plot_bgcolor  = COLORS['background'],
        margin        = dict(t=40, b=10, l=20, r=20),
        height        = 200,
    )
    return fig


def build_power_chart(df: pd.DataFrame) -> go.Figure:
    """
    Build a multi-line time-series chart showing power consumption
    per appliance over time.

    Args:
        df: Log DataFrame from load_data().
    """
    fig = go.Figure()

    if df.empty:
        fig.update_layout(title="No data yet — start the simulator")
        return fig

    palette = [COLORS['primary'], COLORS['success'], COLORS['warning'],
               COLORS['purple'], COLORS['danger']]

    for idx, app_name in enumerate(df['Appliance'].unique()):
        subset = df[df['Appliance'] == app_name].sort_values('Timestamp')
        fig.add_trace(go.Scatter(
            x    = subset['Timestamp'],
            y    = subset['Power_W'],
            name = app_name,
            mode = 'lines',
            line = {'color': palette[idx % len(palette)], 'width': 2},
            fill = 'tozeroy',
            fillcolor = f"rgba{tuple(int(palette[idx % len(palette)].lstrip('#')[i:i+2], 16) for i in (0, 2, 4)) + (0.05,)}",
        ))

    fig.update_layout(
        title       = {'text': '⚡ Live Power Consumption by Appliance', 'font': {'color': COLORS['text']}},
        xaxis_title = 'Time',
        yaxis_title = 'Power (W)',
        paper_bgcolor = COLORS['background'],
        plot_bgcolor  = COLORS['card'],
        font          = {'color': COLORS['muted']},
        legend        = {'bgcolor': COLORS['card'], 'bordercolor': COLORS['border']},
        xaxis         = {'gridcolor': COLORS['border'], 'showgrid': True},
        yaxis         = {'gridcolor': COLORS['border'], 'showgrid': True},
        margin        = dict(t=50, b=40, l=60, r=20),
        height        = 300,
    )
    return fig


def build_energy_chart(df: pd.DataFrame) -> go.Figure:
    """
    Build a stacked bar chart showing cumulative energy (kWh)
    per appliance at each timestamp.

    Args:
        df: Log DataFrame from load_data().
    """
    fig = go.Figure()

    if df.empty:
        return fig

    palette = [COLORS['primary'], COLORS['success'], COLORS['warning'],
               COLORS['purple'], COLORS['danger']]

    for idx, app_name in enumerate(df['Appliance'].unique()):
        subset = df[df['Appliance'] == app_name].sort_values('Timestamp')
        fig.add_trace(go.Bar(
            x     = subset['Timestamp'],
            y     = subset['Energy_kWh'],
            name  = app_name,
            marker_color = palette[idx % len(palette)],
        ))

    fig.update_layout(
        barmode     = 'stack',
        title       = {'text': '🔋 Cumulative Energy Consumed (kWh)', 'font': {'color': COLORS['text']}},
        xaxis_title = 'Time',
        yaxis_title = 'Energy (kWh)',
        paper_bgcolor = COLORS['background'],
        plot_bgcolor  = COLORS['card'],
        font          = {'color': COLORS['muted']},
        legend        = {'bgcolor': COLORS['card'], 'bordercolor': COLORS['border']},
        xaxis         = {'gridcolor': COLORS['border']},
        yaxis         = {'gridcolor': COLORS['border']},
        margin        = dict(t=50, b=40, l=60, r=20),
        height        = 280,
    )
    return fig


def build_appliance_table(df: pd.DataFrame) -> list:
    """
    Build a formatted list of the latest appliance status records
    for the DataTable component.

    Args:
        df: Log DataFrame from load_data().

    Returns:
        List of dicts for Dash DataTable data prop.
    """
    if df.empty:
        return []

    latest_ts = df['Timestamp'].max()
    latest    = df[df['Timestamp'] == latest_ts].copy()
    latest['Cost_INR'] = latest['Cost_INR'].map('₹{:.4f}'.format)
    latest['Power_W']  = latest['Power_W'].map('{:.1f} W'.format)
    latest['Energy_kWh'] = latest['Energy_kWh'].map('{:.5f}'.format)
    return latest[['Appliance','Status','Voltage_V','Current_A','Power_W','Energy_kWh','Cost_INR']].to_dict('records')


# ─────────────────────────────────────────────────────────────
# DASH APP LAYOUT
# ─────────────────────────────────────────────────────────────
app = dash.Dash(__name__, title="Energy Monitor Dashboard")
app.layout = html.Div(style={'backgroundColor': COLORS['background'],
                             'minHeight': '100vh', 'fontFamily': 'Segoe UI, sans-serif',
                             'padding': '20px'}, children=[

    # ── Header ──
    html.Div(style={'textAlign': 'center', 'marginBottom': '24px'}, children=[
        html.H1("⚡ Smart Home Energy Monitor",
                style={'color': COLORS['primary'], 'margin': '0', 'fontSize': '2rem'}),
        html.P("Real-Time Household Electrical Monitoring Dashboard",
               style={'color': COLORS['muted'], 'margin': '4px 0'}),
        html.Div(id='last-update', style={'color': COLORS['muted'], 'fontSize': '0.8rem'}),
    ]),

    # ── Alert Banner ──
    html.Div(id='alert-banner', style={'marginBottom': '16px'}),

    # ── Gauge Row ──
    html.Div(style={'display': 'grid', 'gridTemplateColumns': 'repeat(4, 1fr)',
                    'gap': '16px', 'marginBottom': '16px'}, children=[
        html.Div(style={'backgroundColor': COLORS['card'], 'borderRadius': '12px',
                        'border': f'1px solid {COLORS["border"]}', 'padding': '10px'},
                 children=[dcc.Graph(id='gauge-voltage', config={'displayModeBar': False})]),
        html.Div(style={'backgroundColor': COLORS['card'], 'borderRadius': '12px',
                        'border': f'1px solid {COLORS["border"]}', 'padding': '10px'},
                 children=[dcc.Graph(id='gauge-current', config={'displayModeBar': False})]),
        html.Div(style={'backgroundColor': COLORS['card'], 'borderRadius': '12px',
                        'border': f'1px solid {COLORS["border"]}', 'padding': '10px'},
                 children=[dcc.Graph(id='gauge-power',   config={'displayModeBar': False})]),
        html.Div(style={'backgroundColor': COLORS['card'], 'borderRadius': '12px',
                        'border': f'1px solid {COLORS["border"]}', 'padding': '10px'},
                 children=[dcc.Graph(id='gauge-cost',    config={'displayModeBar': False})]),
    ]),

    # ── Charts ──
    html.Div(style={'display': 'grid', 'gridTemplateColumns': '1fr 1fr',
                    'gap': '16px', 'marginBottom': '16px'}, children=[
        html.Div(style={'backgroundColor': COLORS['card'], 'borderRadius': '12px',
                        'border': f'1px solid {COLORS["border"]}', 'padding': '16px'},
                 children=[dcc.Graph(id='chart-power', config={'displayModeBar': False})]),
        html.Div(style={'backgroundColor': COLORS['card'], 'borderRadius': '12px',
                        'border': f'1px solid {COLORS["border"]}', 'padding': '16px'},
                 children=[dcc.Graph(id='chart-energy', config={'displayModeBar': False})]),
    ]),

    # ── Appliance Status Table ──
    html.Div(style={'backgroundColor': COLORS['card'], 'borderRadius': '12px',
                    'border': f'1px solid {COLORS["border"]}', 'padding': '20px'}, children=[
        html.H3("🔌 Appliance Status (Live)", style={'color': COLORS['text'], 'marginTop': '0'}),
        dash_table.DataTable(
            id='appliance-table',
            style_table={'overflowX': 'auto'},
            style_header={'backgroundColor': COLORS['background'], 'color': COLORS['primary'],
                          'fontWeight': 'bold', 'border': f'1px solid {COLORS["border"]}'},
            style_cell={'backgroundColor': COLORS['card'], 'color': COLORS['text'],
                        'border': f'1px solid {COLORS["border"]}', 'textAlign': 'center',
                        'padding': '10px'},
            style_data_conditional=[
                {'if': {'filter_query': '{Status} = ON'}, 'color': COLORS['success']},
                {'if': {'filter_query': '{Status} = OFF'}, 'color': COLORS['muted']},
            ],
        ),
    ]),

    # ── Auto-refresh interval ──
    dcc.Interval(id='interval', interval=REFRESH_MS, n_intervals=0),
])


# ─────────────────────────────────────────────────────────────
# CALLBACKS
# ─────────────────────────────────────────────────────────────
@app.callback(
    [Output('gauge-voltage',   'figure'),
     Output('gauge-current',   'figure'),
     Output('gauge-power',     'figure'),
     Output('gauge-cost',      'figure'),
     Output('chart-power',     'figure'),
     Output('chart-energy',    'figure'),
     Output('appliance-table', 'data'),
     Output('appliance-table', 'columns'),
     Output('alert-banner',    'children'),
     Output('last-update',     'children')],
    [Input('interval', 'n_intervals')]
)
def update_dashboard(n):
    """
    Master callback: triggered every REFRESH_MS milliseconds.
    Reloads the CSV and refreshes all dashboard components.
    """
    df      = load_data()
    totals  = get_totals(df)

    # ── Gauges ──
    g_voltage = build_gauge("Voltage",  totals['voltage'],  260,    "V",  COLORS['primary'])
    g_current = build_gauge("Current",  totals['current'],  20,     "A",  COLORS['success'])
    g_power   = build_gauge("Power",    totals['power'],    5000,   "W",  COLORS['warning'])
    g_cost    = build_gauge("Cost",     totals['cost'],     1000,   "₹", COLORS['purple'])

    # ── Charts ──
    c_power   = build_power_chart(df)
    c_energy  = build_energy_chart(df)

    # ── Table ──
    table_data = build_appliance_table(df)
    table_cols = [{"name": c, "id": c} for c in
                  ['Appliance','Status','Voltage_V','Current_A','Power_W','Energy_kWh','Cost_INR']]

    # ── Alert Banner ──
    if totals['alert']:
        banner = html.Div(
            "🚨  ALERT ACTIVE — High consumption or safety threshold exceeded!",
            style={'backgroundColor': COLORS['danger'], 'color': 'white',
                   'borderRadius': '8px', 'padding': '12px 20px',
                   'fontWeight': 'bold', 'textAlign': 'center', 'fontSize': '1rem'}
        )
    else:
        banner = html.Div(
            "✅  All systems normal",
            style={'backgroundColor': '#14532d', 'color': COLORS['success'],
                   'borderRadius': '8px', 'padding': '12px 20px',
                   'fontWeight': 'bold', 'textAlign': 'center'}
        )

    last_update = f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

    return (g_voltage, g_current, g_power, g_cost,
            c_power, c_energy,
            table_data, table_cols,
            banner, last_update)


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print(f"\n[INFO] Energy Monitor Dashboard")
    print(f"    Open browser: http://127.0.0.1:{PORT}")
    print(f"    Reading from: {LOG_FILE}")
    print(f"    Auto-refresh: every {REFRESH_MS // 1000}s\n")
    app.run(debug=False, port=PORT)
