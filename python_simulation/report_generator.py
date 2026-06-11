"""
==============================================================
Smart Home Energy Monitoring System
File:    python_simulation/report_generator.py
Purpose: Reads energy_log.csv and generates:
           - reports/energy_report.csv (summarized daily data)
           - reports/energy_report.pdf (formatted PDF report with
             title, statistics table, and Matplotlib charts)
==============================================================
Dependencies: pandas, matplotlib, fpdf2
==============================================================
"""

import sys
import io

# No stdout wrapping required since prints are 100% ASCII-safe

import os
import csv
import pandas as pd
import matplotlib
matplotlib.use('Agg')   # Non-interactive backend for file rendering
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.gridspec import GridSpec
from datetime import datetime
from fpdf import FPDF
from colorama import Fore, Style, init

init(autoreset=True)

# ─────────────────────────────────────────────────────────────
# PATH CONFIGURATION
# ─────────────────────────────────────────────────────────────
BASE_DIR     = os.path.join(os.path.dirname(__file__), '..')
LOG_FILE     = os.path.join(BASE_DIR, 'data',    'energy_log.csv')
REPORT_DIR   = os.path.join(BASE_DIR, 'reports')
CSV_REPORT   = os.path.join(REPORT_DIR, 'energy_report.csv')
PDF_REPORT   = os.path.join(REPORT_DIR, 'energy_report.pdf')
CHART_FILE   = os.path.join(REPORT_DIR, '_chart_temp.png')   # Temp chart image for PDF


# ─────────────────────────────────────────────────────────────
# DATA LOADING & AGGREGATION
# ─────────────────────────────────────────────────────────────
def load_and_aggregate() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load the energy log CSV and compute daily summary statistics.

    Returns:
        Tuple of (raw_df, daily_df) where daily_df contains:
          - Date, Total_Energy_kWh, Total_Cost_INR, Peak_Power_W,
            Avg_Voltage_V, Avg_Current_A, Alert_Count
    """
    if not os.path.exists(LOG_FILE):
        raise FileNotFoundError(f"Log file not found: {LOG_FILE}\n"
                                "Run the simulator first to generate data.")

    # Load raw CSV
    df = pd.read_csv(LOG_FILE)
    df['Timestamp']  = pd.to_datetime(df['Timestamp'], errors='coerce')
    df['Power_W']    = pd.to_numeric(df['Power_W'],    errors='coerce').fillna(0)
    df['Energy_kWh'] = pd.to_numeric(df['Energy_kWh'], errors='coerce').fillna(0)
    df['Cost_INR']   = pd.to_numeric(df['Cost_INR'],   errors='coerce').fillna(0)
    df['Voltage_V']  = pd.to_numeric(df['Voltage_V'],  errors='coerce').fillna(0)
    df['Current_A']  = pd.to_numeric(df['Current_A'],  errors='coerce').fillna(0)
    df['Alert']      = df['Alert'].astype(str).str.lower().isin(['true', '1', 'yes'])
    df['Date']       = df['Timestamp'].dt.date

    # Group by date and aggregate
    daily = df.groupby('Date').agg(
        Total_Energy_kWh  = ('Energy_kWh', 'sum'),
        Total_Cost_INR    = ('Cost_INR',   'sum'),
        Peak_Power_W      = ('Power_W',    'max'),
        Avg_Voltage_V     = ('Voltage_V',  'mean'),
        Avg_Current_A     = ('Current_A',  'mean'),
        Alert_Count       = ('Alert',      'sum'),
        Readings          = ('Power_W',    'count'),
    ).reset_index()

    daily['Avg_Voltage_V'] = daily['Avg_Voltage_V'].round(1)
    daily['Avg_Current_A'] = daily['Avg_Current_A'].round(3)
    daily['Total_Energy_kWh'] = daily['Total_Energy_kWh'].round(4)
    daily['Total_Cost_INR']   = daily['Total_Cost_INR'].round(2)
    daily['Peak_Power_W']     = daily['Peak_Power_W'].round(1)

    return df, daily


def load_appliance_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate total energy and cost per appliance.

    Args:
        df: Raw log DataFrame.

    Returns:
        DataFrame with per-appliance totals.
    """
    summary = df.groupby('Appliance').agg(
        Total_Energy_kWh = ('Energy_kWh', 'sum'),
        Total_Cost_INR   = ('Cost_INR',   'sum'),
        Peak_Power_W     = ('Power_W',    'max'),
        ON_Count         = ('Status',     lambda x: (x == 'ON').sum()),
    ).reset_index()
    summary['Total_Energy_kWh'] = summary['Total_Energy_kWh'].round(4)
    summary['Total_Cost_INR']   = summary['Total_Cost_INR'].round(4)
    summary['Peak_Power_W']     = summary['Peak_Power_W'].round(1)
    return summary.sort_values('Total_Cost_INR', ascending=False)


# ─────────────────────────────────────────────────────────────
# CSV REPORT GENERATION
# ─────────────────────────────────────────────────────────────
def generate_csv_report(daily_df: pd.DataFrame):
    """
    Save the daily aggregated summary to reports/energy_report.csv.

    Args:
        daily_df: Aggregated daily DataFrame from load_and_aggregate().
    """
    os.makedirs(REPORT_DIR, exist_ok=True)
    daily_df.to_csv(CSV_REPORT, index=False)
    print(Fore.GREEN + f"  [OK] CSV report saved -> {CSV_REPORT}")


# ─────────────────────────────────────────────────────────────
# CHART GENERATION
# ─────────────────────────────────────────────────────────────
def generate_charts(df: pd.DataFrame, daily_df: pd.DataFrame,
                    app_summary: pd.DataFrame):
    """
    Generate a multi-panel Matplotlib chart image to embed in the PDF.

    Panels:
      1. Daily Energy Consumption (bar chart)
      2. Daily Cost (line chart)
      3. Per-Appliance Cost Pie Chart
      4. Power over Time (line chart, last 200 readings)

    Args:
        df:          Raw log DataFrame.
        daily_df:    Daily aggregated DataFrame.
        app_summary: Per-appliance summary DataFrame.
    """
    fig = plt.figure(figsize=(16, 10), facecolor='#0f172a')
    gs  = GridSpec(2, 2, figure=fig, hspace=0.4, wspace=0.3)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, 0])
    ax4 = fig.add_subplot(gs[1, 1])

    palette = ['#38bdf8', '#4ade80', '#facc15', '#c084fc', '#f87171']

    def _style_ax(ax, title):
        ax.set_facecolor('#1e293b')
        ax.set_title(title, color='white', fontsize=11, pad=10)
        ax.tick_params(colors='#94a3b8')
        for spine in ax.spines.values():
            spine.set_color('#334155')
        ax.xaxis.label.set_color('#94a3b8')
        ax.yaxis.label.set_color('#94a3b8')

    # ── Panel 1: Daily Energy Bar Chart ──
    if not daily_df.empty:
        dates = [str(d) for d in daily_df['Date']]
        ax1.bar(dates, daily_df['Total_Energy_kWh'], color='#38bdf8', alpha=0.85)
        ax1.set_xlabel('Date')
        ax1.set_ylabel('Energy (kWh)')
        ax1.tick_params(axis='x', rotation=30)
    _style_ax(ax1, 'Daily Energy Consumption (kWh)')

    # ── Panel 2: Daily Cost Line Chart ──
    if not daily_df.empty:
        dates = [str(d) for d in daily_df['Date']]
        ax2.plot(dates, daily_df['Total_Cost_INR'],
                 color='#facc15', linewidth=2, marker='o', markersize=5)
        ax2.fill_between(range(len(dates)), daily_df['Total_Cost_INR'],
                         alpha=0.2, color='#facc15')
        ax2.set_xlabel('Date')
        ax2.set_ylabel('Cost (Rs)')
        ax2.tick_params(axis='x', rotation=30)
    _style_ax(ax2, 'Daily Electricity Cost (Rs)')

    # ── Panel 3: Per-Appliance Cost Pie ──
    if not app_summary.empty:
        wedge_colors = palette[:len(app_summary)]
        wedges, texts, autotexts = ax3.pie(
            app_summary['Total_Cost_INR'],
            labels    = app_summary['Appliance'],
            colors    = wedge_colors,
            autopct   = '%1.1f%%',
            startangle= 90,
            textprops = {'color': 'white', 'fontsize': 9},
        )
        for a in autotexts:
            a.set_color('#0f172a')
            a.set_fontsize(8)
    _style_ax(ax3, 'Appliance Cost Share (%)')

    # ── Panel 4: Power Over Time (last 200 readings) ──
    tail = df.tail(200).sort_values('Timestamp')
    for idx, app_name in enumerate(tail['Appliance'].unique()):
        subset = tail[tail['Appliance'] == app_name]
        ax4.plot(subset['Timestamp'], subset['Power_W'],
                 label=app_name, color=palette[idx % len(palette)], linewidth=1.5)
    ax4.set_xlabel('Time')
    ax4.set_ylabel('Power (W)')
    ax4.legend(loc='upper right', fontsize=7,
               facecolor='#1e293b', edgecolor='#334155', labelcolor='white')
    ax4.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    ax4.tick_params(axis='x', rotation=30)
    _style_ax(ax4, 'Live Power Trend (Last 200 Readings)')

    # ── Save chart ──
    plt.savefig(CHART_FILE, dpi=120, bbox_inches='tight',
                facecolor='#0f172a', edgecolor='none')
    plt.close()
    print(Fore.GREEN + f"  [OK] Charts generated -> {CHART_FILE}")


# ─────────────────────────────────────────────────────────────
# PDF REPORT GENERATION
# ─────────────────────────────────────────────────────────────
class EnergyPDF(FPDF):
    """
    Custom FPDF subclass for the energy report.
    Overrides header and footer for branded layout.
    """

    def header(self):
        """Render the page header with project title and logo text."""
        self.set_fill_color(15, 23, 42)    # Dark navy background
        self.rect(0, 0, 210, 25, 'F')
        self.set_text_color(56, 189, 248)  # Sky blue
        self.set_font('Helvetica', 'B', 16)
        self.cell(0, 12, '   Smart Home Energy Monitoring System', ln=True)
        self.set_text_color(148, 163, 184)
        self.set_font('Helvetica', '', 9)
        self.cell(0, 8, f'  Energy Usage Report  |  Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}', ln=True)
        self.ln(4)

    def footer(self):
        """Render the page footer with page number."""
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(148, 163, 184)
        self.cell(0, 10, f'Smart Home Energy Monitor | Page {self.page_no()}', align='C')

    def section_title(self, title: str):
        """Render a styled section heading."""
        self.set_fill_color(30, 58, 95)
        self.set_text_color(56, 189, 248)
        self.set_font('Helvetica', 'B', 12)
        self.cell(0, 9, f'  {title}', ln=True, fill=True)
        self.ln(3)

    def stat_row(self, label: str, value: str):
        """Render a key-value statistic row."""
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(148, 163, 184)
        self.cell(80, 7, label)
        self.set_font('Helvetica', '', 10)
        self.set_text_color(241, 245, 249)
        self.cell(0, 7, value, ln=True)

    def table_header(self, cols: list, widths: list):
        """Render a table header row."""
        self.set_fill_color(15, 23, 42)
        self.set_text_color(56, 189, 248)
        self.set_font('Helvetica', 'B', 9)
        for col, w in zip(cols, widths):
            self.cell(w, 8, col, border=1, fill=True, align='C')
        self.ln()

    def table_row(self, values: list, widths: list, even: bool = True):
        """Render a table data row with alternating row colors."""
        fill_color = (30, 41, 59) if even else (15, 23, 42)
        self.set_fill_color(*fill_color)
        self.set_text_color(241, 245, 249)
        self.set_font('Helvetica', '', 8)
        for val, w in zip(values, widths):
            self.cell(w, 7, str(val), border=1, fill=True, align='C')
        self.ln()


def generate_pdf_report(df: pd.DataFrame, daily_df: pd.DataFrame,
                        app_summary: pd.DataFrame):
    """
    Generate a fully formatted PDF energy usage report.

    Sections:
      1. Project Overview
      2. Summary Statistics
      3. Daily Consumption Table
      4. Per-Appliance Summary Table
      5. Charts (embedded Matplotlib image)

    Args:
        df:          Raw log DataFrame.
        daily_df:    Daily summary DataFrame.
        app_summary: Per-appliance summary DataFrame.
    """
    pdf = EnergyPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # ── Background ──
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 297, 'F')

    # ── Section 1: Project Overview ──
    pdf.section_title('1. Project Overview')
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(148, 163, 184)
    overview = (
        "This report summarises the electrical energy consumption data collected by the "
        "Smart Home Energy Monitoring System. It covers real-time measurements from five "
        "household appliances: Fan, Air Conditioner, Refrigerator, Washing Machine, and Geyser. "
        "All cost estimations use the Indian residential electricity tariff of Rs. 6 per kWh."
    )
    pdf.multi_cell(0, 6, overview)
    pdf.ln(4)

    # ── Section 2: Summary Statistics ──
    pdf.section_title('2. Summary Statistics')
    total_energy = daily_df['Total_Energy_kWh'].sum() if not daily_df.empty else 0
    total_cost   = daily_df['Total_Cost_INR'].sum()   if not daily_df.empty else 0
    peak_power   = daily_df['Peak_Power_W'].max()     if not daily_df.empty else 0
    total_alerts = daily_df['Alert_Count'].sum()      if not daily_df.empty else 0
    date_range   = (f"{daily_df['Date'].min()} to {daily_df['Date'].max()}"
                    if not daily_df.empty else 'N/A')
    total_rows   = len(df)
 
    pdf.stat_row('Report Period:',        str(date_range))
    pdf.stat_row('Total Readings:',       f"{total_rows:,}")
    pdf.stat_row('Total Energy Used:',    f"{total_energy:.4f} kWh")
    pdf.stat_row('Total Estimated Cost:', f"Rs. {total_cost:.4f}")
    pdf.stat_row('Peak Power Recorded:',  f"{peak_power:.1f} W")
    pdf.stat_row('Total Alerts Triggered:',f"{int(total_alerts)}")
    pdf.stat_row('Tariff Rate Applied:',  'Rs. 6.00 / kWh')
    pdf.ln(6)

    # ── Section 3: Daily Consumption Table ──
    if not daily_df.empty:
        pdf.section_title('3. Daily Energy Consumption')
        cols   = ['Date', 'Energy (kWh)', 'Cost (Rs)', 'Peak (W)',
                  'Avg V (V)', 'Avg I (A)', 'Alerts']
        widths = [28, 30, 22, 24, 24, 22, 18]
        pdf.table_header(cols, widths)
        for i, row in daily_df.iterrows():
            values = [
                str(row['Date']),
                f"{row['Total_Energy_kWh']:.4f}",
                f"Rs. {row['Total_Cost_INR']:.4f}",
                f"{row['Peak_Power_W']:.1f}",
                f"{row['Avg_Voltage_V']:.1f}",
                f"{row['Avg_Current_A']:.3f}",
                str(int(row['Alert_Count'])),
            ]
            pdf.table_row(values, widths, even=(i % 2 == 0))
        pdf.ln(6)

    # ── Section 4: Per-Appliance Summary ──
    if not app_summary.empty:
        pdf.section_title('4. Per-Appliance Energy Summary')
        cols   = ['Appliance', 'Total kWh', 'Total Cost (Rs)', 'Peak Power (W)']
        widths = [48, 36, 40, 40]
        pdf.table_header(cols, widths)
        for i, row in app_summary.iterrows():
            values = [
                row['Appliance'],
                f"{row['Total_Energy_kWh']:.4f}",
                f"Rs. {row['Total_Cost_INR']:.4f}",
                f"{row['Peak_Power_W']:.1f}",
            ]
            pdf.table_row(values, widths, even=(i % 2 == 0))
        pdf.ln(6)

    # ── Section 5: Charts ──
    if os.path.exists(CHART_FILE):
        pdf.add_page()
        pdf.section_title('5. Energy Usage Charts')
        # Full-width chart image — A4 width = 190mm usable
        pdf.image(CHART_FILE, x=10, y=None, w=190)
        # Clean up temp chart file
        os.remove(CHART_FILE)

    # ── Save PDF ──
    pdf.output(PDF_REPORT)
    print(Fore.GREEN + f"  [OK] PDF report saved  -> {PDF_REPORT}")


# ─────────────────────────────────────────────────────────────
# MAIN REPORT GENERATION FUNCTION
# ─────────────────────────────────────────────────────────────
def generate_all_reports():
    """
    Master function that orchestrates the full report generation pipeline:
      1. Load and aggregate data from energy_log.csv
      2. Generate CSV summary report
      3. Generate Matplotlib charts
      4. Embed charts into a styled PDF report
    """
    print(Fore.CYAN + "\n[INFO] Smart Home Energy Monitor - Report Generator")
    print("=" * 55)

    try:
        print("  [INFO] Loading energy log data...")
        df, daily_df = load_and_aggregate()
        app_summary  = load_appliance_summary(df)

        print(f"  [INFO] Loaded {len(df)} readings across {len(daily_df)} day(s)")

        os.makedirs(REPORT_DIR, exist_ok=True)

        print("  [INFO] Generating CSV report...")
        generate_csv_report(daily_df)

        print("  [INFO] Generating charts...")
        generate_charts(df, daily_df, app_summary)

        print("  [INFO] Generating PDF report...")
        generate_pdf_report(df, daily_df, app_summary)

        print(Fore.GREEN + "\n[OK] Report generation complete!")
        print(f"  CSV  -> {CSV_REPORT}")
        print(f"  PDF  -> {PDF_REPORT}" + Style.RESET_ALL)

    except FileNotFoundError as e:
        print(Fore.RED + f"\n[ERR] Error: {e}" + Style.RESET_ALL)
    except Exception as e:
        print(Fore.RED + f"\n[ERR] Unexpected error: {e}" + Style.RESET_ALL)
        raise


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    generate_all_reports()
