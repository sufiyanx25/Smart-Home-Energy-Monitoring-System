# -*- coding: utf-8 -*-
"""
==============================================================
Smart Home Energy Monitoring System
File:    python_simulation/simulator.py
Purpose: Virtual simulation of 5 household appliances.
         Generates realistic AC voltage/current readings,
         calculates power, energy, and cost, logs to CSV,
         and triggers alerts when consumption exceeds limits.
=============================================================="""

# No stdout wrapping required since prints are 100% ASCII-safe

import csv
import os
import time
import random
import threading
from datetime import datetime
from colorama import Fore, Style, init

# Initialize colorama for colored terminal output (cross-platform)
init(autoreset=True)

# ─────────────────────────────────────────────────────────────
# CONSTANTS & CONFIGURATION
# ─────────────────────────────────────────────────────────────
TARIFF_RATE_INR     = 6.0          # Indian electricity rate: ₹6 per kWh
POWER_ALERT_W       = 3000.0       # Alert threshold: 3000W total
MAX_RUN_HOURS       = 2.0          # Alert if any appliance runs > 2 hours
DAILY_COST_LIMIT    = 50.0         # Alert if estimated daily cost > ₹50

# CSV log file path (relative to project root)
LOG_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'energy_log.csv')

# CSV column headers
CSV_HEADERS = [
    'Timestamp', 'Appliance', 'Status', 'Voltage_V', 'Current_A',
    'Power_W', 'Energy_kWh', 'Cost_INR', 'Alert'
]

# ─────────────────────────────────────────────────────────────
# APPLIANCE CLASS
# ─────────────────────────────────────────────────────────────
class Appliance:
    """
    Represents a single household appliance with realistic
    power consumption modeling.

    Attributes:
        name (str):      Display name of the appliance.
        wattage (float): Rated wattage when running (W).
        status (bool):   Whether the appliance is currently ON.
        run_hours (float): Total hours the appliance has been running.
        energy_kwh (float): Total energy consumed (kWh).
        cost_inr (float): Total cost accumulated (₹).
    """

    def __init__(self, name: str, wattage: float, status: bool = True):
        """
        Initialize an appliance.

        Args:
            name (str):     Appliance name.
            wattage (float): Rated power consumption in Watts.
            status (bool):   Initial on/off state.
        """
        self.name       = name
        self.wattage    = wattage
        self.status     = status
        self.run_hours  = 0.0
        self.energy_kwh = 0.0
        self.cost_inr   = 0.0
        self._start_time = time.time() if status else None

    def toggle(self):
        """Toggle appliance on or off and reset/start run timer."""
        self.status = not self.status
        if self.status:
            self._start_time = time.time()
        else:
            self._start_time = None

    def get_current_power(self) -> float:
        """
        Get realistic instantaneous power consumption.
        Adds ±5% random variation to simulate real-world fluctuation.
        Returns 0 if appliance is OFF.
        """
        if not self.status:
            return 0.0
        # Add ±5% noise to simulate real-world fluctuation
        variation = random.uniform(-0.05, 0.05)
        return self.wattage * (1 + variation)

    def update_energy(self, delta_seconds: float = 1.0):
        """
        Update accumulated energy and cost for this appliance.

        Args:
            delta_seconds (float): Time elapsed since last update (seconds).
        """
        if not self.status:
            return
        # Power in Watts × time in hours = Wh → convert to kWh
        power_w = self.get_current_power()
        delta_kwh = power_w * (delta_seconds / 3600.0) / 1000.0
        self.energy_kwh += delta_kwh
        self.cost_inr    = self.energy_kwh * TARIFF_RATE_INR
        self.run_hours  += delta_seconds / 3600.0

    def get_status_str(self) -> str:
        """Return a colored ON/OFF status string for terminal display."""
        if self.status:
            return Fore.GREEN + "ON " + Style.RESET_ALL
        return Fore.RED + "OFF" + Style.RESET_ALL


# ─────────────────────────────────────────────────────────────
# SIMULATOR CLASS
# ─────────────────────────────────────────────────────────────
class EnergySimulator:
    """
    Main simulation engine that manages all appliances,
    generates sensor readings, logs data, and triggers alerts.
    """

    def __init__(self):
        """Initialize the simulator with 5 household appliances."""
        self.appliances = [
            Appliance("Fan",             90,    True),   # Ceiling fan — always on
            Appliance("Air Conditioner", 1500,  False),  # AC — initially off
            Appliance("Refrigerator",    150,   True),   # Fridge — always running
            Appliance("Washing Machine", 500,   False),  # Washer — initially off
            Appliance("Geyser",          2000,  False),  # Water heater — initially off
        ]
        self.total_energy_kwh = 0.0   # Cumulative kWh for all appliances
        self.total_cost_inr   = 0.0   # Cumulative cost ₹ for all appliances
        self.alert_active     = False
        self.alert_message    = ""
        self.running          = False
        self._ensure_csv()

    def _ensure_csv(self):
        """Create the CSV log file with headers if it doesn't exist."""
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        if not os.path.exists(LOG_FILE):
            with open(LOG_FILE, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(CSV_HEADERS)

    def get_voltage(self) -> float:
        """
        Simulate realistic AC RMS voltage.
        Indian standard: 230V nominal, ±5% variation (218V–242V).
        """
        return round(random.uniform(225.0, 235.0), 1)

    def get_total_power(self) -> float:
        """Calculate the sum of all active appliance powers in Watts."""
        return sum(a.get_current_power() for a in self.appliances)

    def check_alerts(self, total_power: float) -> tuple[bool, str]:
        """
        Check all alert conditions and return alert status.

        Conditions checked:
          1. Total power exceeds POWER_ALERT_W (3000W)
          2. Any appliance has been running > MAX_RUN_HOURS (2 hours)
          3. Estimated daily cost would exceed DAILY_COST_LIMIT (₹50)

        Args:
            total_power (float): Current total power consumption in W.

        Returns:
            Tuple of (alert_active: bool, alert_message: str)
        """
        # Condition 1: Overload
        if total_power > POWER_ALERT_W:
            return True, f"[ALERT] OVERLOAD: {total_power:.1f}W exceeds {POWER_ALERT_W:.0f}W threshold!"
 
        # Condition 2: Appliance run-time exceeded
        for a in self.appliances:
            if a.status and a.run_hours > MAX_RUN_HOURS:
                return True, f"[ALERT] RUNTIME ALERT: {a.name} has run for {a.run_hours:.1f} hours!"
 
        # Condition 3: Daily cost projection
        # Project cost based on current average hourly spend
        daily_cost_estimate = self.total_cost_inr * (24.0 / max(0.001, sum(
            a.run_hours for a in self.appliances if a.run_hours > 0
        )))
        if daily_cost_estimate > DAILY_COST_LIMIT:
            return True, f"[ALERT] COST ALERT: Daily cost estimate Rs. {daily_cost_estimate:.2f} > Rs. {DAILY_COST_LIMIT:.0f} limit!"

        return False, ""

    def _log_to_csv(self, timestamp: str, voltage: float,
                    total_power: float, alert: bool):
        """
        Append current readings for all appliances to the CSV log.

        Args:
            timestamp (str):    ISO 8601 timestamp string.
            voltage (float):    Simulated RMS voltage.
            total_power (float): Total power consumption (W).
            alert (bool):       Whether an alert is currently active.
        """
        with open(LOG_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            for a in self.appliances:
                power_w  = a.get_current_power()
                current_a = power_w / voltage if voltage > 0 else 0.0
                writer.writerow([
                    timestamp,
                    a.name,
                    "ON" if a.status else "OFF",
                    voltage,
                    round(current_a, 3),
                    round(power_w, 2),
                    round(a.energy_kwh, 6),
                    round(a.cost_inr, 4),
                    alert
                ])

    def _print_live_table(self, timestamp: str, voltage: float,
                          total_power: float, total_current: float):
        """
        Print a formatted real-time table to the terminal showing
        all appliance states and system totals.
        """
        print(Fore.CYAN + "\n" + "=" * 65)
        print(f" * SMART HOME ENERGY MONITOR  |  {timestamp}")
        print("=" * 65)
        print(f" {'Appliance':<20} {'Status':<8} {'Power(W)':<12} {'Energy(kWh)':<14} {'Cost(Rs)'}")
        print("-" * 65)

        for a in self.appliances:
            power_w = a.get_current_power()
            print(f" {a.name:<20} {a.get_status_str():<8} "
                  f"{power_w:<12.1f} {a.energy_kwh:<14.4f} {a.cost_inr:.2f}")

        print("-" * 65)
        print(f" {'TOTALS':<20} {'':8} {total_power:<12.1f} "
              f"{self.total_energy_kwh:<14.4f} {self.total_cost_inr:.2f}")
        print("=" * 65)
        print(f" Grid Voltage: {voltage}V  |  Total Current: {total_current:.2f}A")

        if self.alert_active:
            print(Fore.RED + f"\n {self.alert_message}")
        else:
            print(Fore.GREEN + "\n [OK] System Normal - All readings within limits")

        print(Style.RESET_ALL)

    def _random_appliance_toggle(self):
        """
        Randomly toggle appliances on/off every 30 seconds to
        simulate realistic household usage patterns throughout the day.
        """
        # Toggle AC and Washing Machine occasionally
        for a in self.appliances:
            if a.name in ["Air Conditioner", "Washing Machine", "Geyser"]:
                if random.random() < 0.1:   # 10% chance of toggle each cycle
                    a.toggle()

    def run(self, duration_seconds: int = None, interval: float = 1.0):
        """
        Start the simulation loop.

        Args:
            duration_seconds (int): Run for N seconds then stop.
                                    None = run indefinitely until Ctrl+C.
            interval (float):       Seconds between readings. Default: 1.
        """
        self.running = True
        elapsed = 0
        toggle_counter = 0

        print(Fore.YELLOW + "\n[SIM] Smart Home Energy Simulator - Starting...")
        print(f"   Tariff Rate: Rs{TARIFF_RATE_INR}/kWh  |  Alert Threshold: {POWER_ALERT_W}W")
        print("   Press Ctrl+C to stop.\n" + Style.RESET_ALL)

        try:
            while self.running:
                # ── Get timestamp ──
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

                # ── Update all appliance energy counters ──
                for a in self.appliances:
                    a.update_energy(delta_seconds=interval)

                # ── Calculate system totals ──
                voltage       = self.get_voltage()
                total_power   = self.get_total_power()
                total_current = total_power / voltage if voltage > 0 else 0.0
                self.total_energy_kwh = sum(a.energy_kwh for a in self.appliances)
                self.total_cost_inr   = sum(a.cost_inr   for a in self.appliances)

                # ── Check alerts ──
                self.alert_active, self.alert_message = self.check_alerts(total_power)

                # ── Print live table ──
                self._print_live_table(timestamp, voltage, total_power, total_current)

                # ── Log to CSV ──
                self._log_to_csv(timestamp, voltage, total_power, self.alert_active)

                # ── Random appliance toggling (every 30 cycles) ──
                toggle_counter += 1
                if toggle_counter >= 30:
                    toggle_counter = 0
                    self._random_appliance_toggle()

                # ── Check duration limit ──
                elapsed += interval
                if duration_seconds and elapsed >= duration_seconds:
                    print(Fore.YELLOW + f"\n[DONE] Simulation complete ({duration_seconds}s)")
                    break

                time.sleep(interval)

        except KeyboardInterrupt:
            print(Fore.YELLOW + "\n\n[STOP] Simulation stopped by user (Ctrl+C)")
        finally:
            self.running = False

    def get_summary(self) -> dict:
        """
        Return a dictionary with the current simulation summary.
        Used by other modules (dashboard, report generator).
        """
        return {
            'appliances': [
                {
                    'name':       a.name,
                    'status':     a.status,
                    'wattage':    a.wattage,
                    'power_w':    a.get_current_power(),
                    'energy_kwh': a.energy_kwh,
                    'cost_inr':   a.cost_inr,
                    'run_hours':  a.run_hours,
                }
                for a in self.appliances
            ],
            'total_power_w':    self.get_total_power(),
            'total_energy_kwh': self.total_energy_kwh,
            'total_cost_inr':   self.total_cost_inr,
            'alert_active':     self.alert_active,
            'alert_message':    self.alert_message,
            'voltage':          self.get_voltage(),
        }


# ─────────────────────────────────────────────────────────────
# STANDALONE ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    sim = EnergySimulator()
    sim.run()  # Run indefinitely until Ctrl+C
