"""
==============================================================
Smart Home Energy Monitoring System
File:    python_simulation/alert_engine.py
Purpose: Standalone alert monitoring engine.
         Continuously reads the energy log CSV and checks for:
           1. Total power > 3000W (overload)
           2. Any appliance running > 2 hours
           3. Estimated daily cost > ₹50
         Saves triggered alerts to data/alerts_log.csv.
==============================================================
"""

import sys
import io

# No stdout wrapping required since prints are 100% ASCII-safe

init(autoreset=True)

# ─────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────
LOG_FILE       = os.path.join(os.path.dirname(__file__), '..', 'data', 'energy_log.csv')
ALERTS_FILE    = os.path.join(os.path.dirname(__file__), '..', 'data', 'alerts_log.csv')
POWER_LIMIT_W  = 3000.0    # Overload threshold (Watts)
MAX_RUN_HOURS  = 2.0       # Max continuous runtime per appliance (hours)
DAILY_COST_INR = 50.0      # Max estimated daily electricity cost (₹)
CHECK_INTERVAL = 2.0       # Seconds between alert checks

ALERT_CSV_HEADERS = ['Timestamp', 'Alert_Type', 'Appliance', 'Value', 'Threshold', 'Message']


# ─────────────────────────────────────────────────────────────
# ALERT ENGINE CLASS
# ─────────────────────────────────────────────────────────────
class AlertEngine:
    """
    Continuously monitors energy data from the CSV log file and
    raises alerts when safety/cost thresholds are exceeded.

    Alert types:
      - OVERLOAD:      Total power exceeds POWER_LIMIT_W
      - RUNTIME:       Appliance running for > MAX_RUN_HOURS
      - DAILY_COST:    Estimated daily spend > DAILY_COST_INR
    """

    def __init__(self):
        """Initialize the alert engine and prepare the alerts log file."""
        self._ensure_alerts_csv()
        self.alert_history = {}   # Track when each alert was last raised (to prevent spam)
        self.running       = False
        self.total_alerts  = 0

    def _ensure_alerts_csv(self):
        """Create the alerts CSV file with headers if it doesn't exist."""
        os.makedirs(os.path.dirname(ALERTS_FILE), exist_ok=True)
        if not os.path.exists(ALERTS_FILE):
            with open(ALERTS_FILE, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(ALERT_CSV_HEADERS)

    def _load_latest_data(self) -> pd.DataFrame:
        """
        Load the last 100 rows from the energy log CSV to analyze
        current conditions and recent runtime history.

        Returns:
            pd.DataFrame or empty DataFrame if file missing.
        """
        if not os.path.exists(LOG_FILE):
            return pd.DataFrame()
        try:
            df = pd.read_csv(LOG_FILE, tail=100 if hasattr(pd, 'read_csv') else None)
            # Read last N rows manually (tail isn't a read_csv param — use skiprows)
            row_count = sum(1 for _ in open(LOG_FILE)) - 1  # exclude header
            skip      = max(0, row_count - 100)
            df = pd.read_csv(LOG_FILE, skiprows=range(1, skip + 1))
            df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
            df['Power_W']   = pd.to_numeric(df['Power_W'],   errors='coerce').fillna(0)
            df['Cost_INR']  = pd.to_numeric(df['Cost_INR'],  errors='coerce').fillna(0)
            return df
        except Exception as e:
            print(f"[AlertEngine] CSV read error: {e}")
            return pd.DataFrame()

    def _raise_alert(self, alert_type: str, appliance: str,
                     value: float, threshold: float, message: str):
        """
        Log an alert to the CSV file and print it to the terminal.
        Implements a 60-second cool-down per alert type to prevent spam.

        Args:
            alert_type (str):  Category of alert (OVERLOAD, RUNTIME, DAILY_COST).
            appliance (str):   Affected appliance name (or 'ALL').
            value (float):     Measured value that triggered the alert.
            threshold (float): The limit that was exceeded.
            message (str):     Human-readable alert description.
        """
        now     = datetime.now()
        cool_key = f"{alert_type}_{appliance}"

        # Enforce 60-second cool-down between repeated alerts of same type
        if cool_key in self.alert_history:
            seconds_since = (now - self.alert_history[cool_key]).total_seconds()
            if seconds_since < 60:
                return   # Still in cool-down period

        self.alert_history[cool_key] = now
        self.total_alerts += 1

        timestamp_str = now.strftime('%Y-%m-%d %H:%M:%S')

        # ── Terminal output ──
        print(Fore.RED + "\n" + "!" * 60)
        print(f"  [ALERT] [{alert_type}]  at {timestamp_str}")
        print(f"  {message}")
        print(f"  Value: {value:.2f}  |  Threshold: {threshold:.2f}")
        print("!" * 60 + Style.RESET_ALL)

        # ── Write to CSV ──
        with open(ALERTS_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([timestamp_str, alert_type, appliance,
                             round(value, 2), round(threshold, 2), message])

    def _check_overload(self, df: pd.DataFrame):
        """
        Check if total system power exceeds the overload threshold.

        Args:
            df: Latest rows from the energy log.
        """
        if df.empty:
            return
        # Get the most recent timestamp's total power
        latest_ts    = df['Timestamp'].max()
        latest_rows  = df[df['Timestamp'] == latest_ts]
        total_power  = latest_rows['Power_W'].sum()

        if total_power > POWER_LIMIT_W:
            self._raise_alert(
                alert_type = 'OVERLOAD',
                appliance  = 'ALL',
                value      = total_power,
                threshold  = POWER_LIMIT_W,
                message    = f"Total power {total_power:.1f}W exceeds {POWER_LIMIT_W:.0f}W safety limit! Disconnect high-wattage appliances."
            )

    def _check_runtime(self, df: pd.DataFrame):
        """
        Check if any appliance has been continuously running for
        more than MAX_RUN_HOURS hours.

        Args:
            df: Latest rows from the energy log.
        """
        if df.empty:
            return

        for appliance in df['Appliance'].unique():
            app_df = df[df['Appliance'] == appliance].sort_values('Timestamp')
            # Count how many consecutive ON records exist
            on_records = app_df[app_df['Status'] == 'ON']
            if on_records.empty:
                continue

            # Estimate run time: each row represents ~1 second of data
            run_seconds = len(on_records)   # 1 row ≈ 1 second interval
            run_hours   = run_seconds / 3600.0

            if run_hours > MAX_RUN_HOURS:
                self._raise_alert(
                    alert_type = 'RUNTIME',
                    appliance  = appliance,
                    value      = run_hours,
                    threshold  = MAX_RUN_HOURS,
                    message    = f"{appliance} has been running for {run_hours:.1f} hours. Consider switching it off."
                )

    def _check_daily_cost(self, df: pd.DataFrame):
        """
        Project estimated daily cost based on current spend rate.
        Alerts if the projected 24-hour cost exceeds DAILY_COST_INR.

        Args:
            df: Latest rows from the energy log.
        """
        if df.empty:
            return

        total_cost = df['Cost_INR'].max()  # Cumulative cost so far
        if total_cost <= 0:
            return

        # Calculate how many hours of data are in the log
        time_span_seconds = (df['Timestamp'].max() - df['Timestamp'].min()).total_seconds()
        if time_span_seconds < 60:
            return   # Not enough data to project

        cost_per_hour      = total_cost / (time_span_seconds / 3600.0)
        projected_daily    = cost_per_hour * 24.0

        if projected_daily > DAILY_COST_INR:
            self._raise_alert(
                alert_type = 'DAILY_COST',
                appliance  = 'ALL',
                value      = projected_daily,
                threshold  = DAILY_COST_INR,
                message    = f"Projected daily cost Rs. {projected_daily:.2f} exceeds Rs. {DAILY_COST_INR:.0f} budget. Reduce usage."
            )

    def _print_status(self, df: pd.DataFrame):
        """
        Print a brief status line to the terminal every check cycle.

        Args:
            df: Latest log data.
        """
        if df.empty:
            print(Fore.YELLOW + "[AlertEngine] Waiting for log data from simulator...")
            return

        latest_ts   = df['Timestamp'].max()
        latest_rows = df[df['Timestamp'] == latest_ts]
        total_power = latest_rows['Power_W'].sum()
        total_cost  = df['Cost_INR'].max()

        status_color = Fore.RED if total_power > POWER_LIMIT_W else Fore.GREEN
        print(status_color +
              f"[{datetime.now().strftime('%H:%M:%S')}] "
              f"Total Power: {total_power:.1f}W / {POWER_LIMIT_W:.0f}W  |  "
              f"Cumulative Cost: Rs. {total_cost:.4f}  |  "
              f"Total Alerts Fired: {self.total_alerts}")

    def run(self, duration_seconds: int = None):
        """
        Start the alert monitoring loop.

        Args:
            duration_seconds (int): Run for N seconds. None = indefinite.
        """
        self.running = True
        elapsed = 0

        print(Fore.CYAN + "\n[INFO] Alert Engine started")
        print(f"   Overload limit:    {POWER_LIMIT_W:.0f} W")
        print(f"   Max runtime:       {MAX_RUN_HOURS:.0f} hours")
        print(f"   Daily cost limit:  Rs. {DAILY_COST_INR:.0f}")
        print(f"   Alerts log:        {ALERTS_FILE}")
        print(f"   Press Ctrl+C to stop.\n" + Style.RESET_ALL)

        try:
            while self.running:
                df = self._load_latest_data()

                # Run all checks
                self._check_overload(df)
                self._check_runtime(df)
                self._check_daily_cost(df)
                self._print_status(df)

                elapsed += CHECK_INTERVAL
                if duration_seconds and elapsed >= duration_seconds:
                    break

                time.sleep(CHECK_INTERVAL)

        except KeyboardInterrupt:
            print(Fore.YELLOW + "\n[STOP] Alert Engine stopped by user")
        finally:
            self.running = False
            print(f"[AlertEngine] Session complete. {self.total_alerts} alerts logged to {ALERTS_FILE}")


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    engine = AlertEngine()
    engine.run()
