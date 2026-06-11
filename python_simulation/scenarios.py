"""
==============================================================
Smart Home Energy Monitoring System
File:    python_simulation/scenarios.py
Purpose: Runs 4 predefined simulation scenarios to demonstrate
         different usage patterns. Each scenario runs for 30
         seconds and saves output to a dedicated CSV file.
==============================================================
Scenarios:
  1. Normal Home Usage     — Fan + Fridge running
  2. High Usage            — AC + Geyser + Washing Machine
  3. Overload Condition    — All appliances ON (> 3000W)
  4. Night Standby         — Only Refrigerator running
==============================================================
"""

import sys
import io

# No stdout wrapping required since prints are 100% ASCII-safe

import os
import csv
import time
import random
from datetime import datetime
from colorama import Fore, Style, init

init(autoreset=True)

# ─────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────
DATA_DIR          = os.path.join(os.path.dirname(__file__), '..', 'data')
SCENARIO_DURATION = 30      # seconds per scenario
INTERVAL          = 1.0     # seconds per reading
TARIFF_INR        = 6.0     # ₹ per kWh


# ─────────────────────────────────────────────────────────────
# SCENARIO DEFINITIONS
# ─────────────────────────────────────────────────────────────
SCENARIOS = [
    {
        'id':          1,
        'name':        'Normal Home Usage',
        'description': 'Fan and Refrigerator running — typical mid-day household load.',
        'filename':    'scenario_1_normal.csv',
        'appliances': [
            {'name': 'Fan',           'wattage': 90,   'status': True},
            {'name': 'Air Conditioner','wattage': 1500, 'status': False},
            {'name': 'Refrigerator',  'wattage': 150,  'status': True},
            {'name': 'Washing Machine','wattage': 500,  'status': False},
            {'name': 'Geyser',        'wattage': 2000, 'status': False},
        ]
    },
    {
        'id':          2,
        'name':        'High Usage',
        'description': 'AC, Geyser, and Washing Machine all running together — peak morning scenario.',
        'filename':    'scenario_2_high_usage.csv',
        'appliances': [
            {'name': 'Fan',           'wattage': 90,   'status': False},
            {'name': 'Air Conditioner','wattage': 1500, 'status': True},
            {'name': 'Refrigerator',  'wattage': 150,  'status': True},
            {'name': 'Washing Machine','wattage': 500,  'status': True},
            {'name': 'Geyser',        'wattage': 2000, 'status': True},
        ]
    },
    {
        'id':          3,
        'name':        'Overload Condition',
        'description': 'All appliances active simultaneously — total power exceeds 3000W safety limit.',
        'filename':    'scenario_3_overload.csv',
        'appliances': [
            {'name': 'Fan',           'wattage': 90,   'status': True},
            {'name': 'Air Conditioner','wattage': 1500, 'status': True},
            {'name': 'Refrigerator',  'wattage': 150,  'status': True},
            {'name': 'Washing Machine','wattage': 500,  'status': True},
            {'name': 'Geyser',        'wattage': 2000, 'status': True},
        ]
    },
    {
        'id':          4,
        'name':        'Night Standby',
        'description': 'Only Refrigerator running — minimal overnight standby load.',
        'filename':    'scenario_4_night_standby.csv',
        'appliances': [
            {'name': 'Fan',           'wattage': 90,   'status': False},
            {'name': 'Air Conditioner','wattage': 1500, 'status': False},
            {'name': 'Refrigerator',  'wattage': 150,  'status': True},
            {'name': 'Washing Machine','wattage': 500,  'status': False},
            {'name': 'Geyser',        'wattage': 2000, 'status': False},
        ]
    },
]

CSV_HEADERS = [
    'Timestamp', 'Scenario', 'Appliance', 'Status',
    'Voltage_V', 'Current_A', 'Power_W', 'Energy_kWh', 'Cost_INR', 'Alert'
]


# ─────────────────────────────────────────────────────────────
# SCENARIO RUNNER FUNCTION
# ─────────────────────────────────────────────────────────────
def run_scenario(scenario: dict):
    """
    Execute a single simulation scenario.

    This function simulates the specified appliance configuration
    for SCENARIO_DURATION seconds, writing readings every INTERVAL
    seconds to a CSV file in the data/ directory.

    Args:
        scenario (dict): Scenario definition from SCENARIOS list.
    """
    scen_id   = scenario['id']
    name      = scenario['name']
    desc      = scenario['description']
    filename  = os.path.join(DATA_DIR, scenario['filename'])
    apps      = scenario['appliances']

    print(Fore.CYAN + f"\n{'=' * 60}")
    print(f"  [RUN] Scenario {scen_id}: {name}")
    print(f"  [INFO] {desc}")
    print(f"  [TIME] Duration: {SCENARIO_DURATION}s  |  Interval: {INTERVAL}s")
    print(f"  [FILE] Output: {filename}")
    print('=' * 60 + Style.RESET_ALL)

    # Compute theoretical total power for this scenario
    theoretical_power = sum(a['wattage'] for a in apps if a['status'])
    print(f"  Theoretical Load: {theoretical_power}W | " +
          (Fore.RED + "OVERLOAD!" if theoretical_power > 3000 else Fore.GREEN + "Within limits") +
          Style.RESET_ALL)

    # ── Prepare CSV file ──
    os.makedirs(DATA_DIR, exist_ok=True)
    energy_acc = {a['name']: 0.0 for a in apps}   # Per-appliance accumulated kWh

    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADERS)

        # ── Simulation Loop ──
        for tick in range(SCENARIO_DURATION):
            timestamp   = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            voltage     = round(random.uniform(225.0, 235.0), 1)
            alert_flag  = False

            row_data = []
            total_power = 0.0

            for a in apps:
                if a['status']:
                    # Apply ±5% power variation for realism
                    noise   = random.uniform(-0.05, 0.05)
                    power_w = a['wattage'] * (1 + noise)
                else:
                    power_w = 0.0

                total_power       += power_w
                current_a          = power_w / voltage if (voltage > 0 and power_w > 0) else 0.0
                delta_kwh          = power_w * (INTERVAL / 3600.0) / 1000.0
                energy_acc[a['name']] += delta_kwh
                cost_inr           = energy_acc[a['name']] * TARIFF_INR

                row_data.append([
                    timestamp, name, a['name'],
                    'ON' if a['status'] else 'OFF',
                    voltage,
                    round(current_a, 3),
                    round(power_w, 2),
                    round(energy_acc[a['name']], 6),
                    round(cost_inr, 4),
                    'Pending'   # Will be updated after total_power check
                ])

            # ── Determine alert status ──
            alert_flag = total_power > 3000.0
            for row in row_data:
                row[9] = alert_flag   # Update alert column

            # ── Write all rows ──
            writer.writerows(row_data)

            # ── Terminal progress ──
            bar_length   = 20
            filled       = int(bar_length * (tick + 1) / SCENARIO_DURATION)
            progress_bar = '#' * filled + '-' * (bar_length - filled)
            alert_str    = Fore.RED + "[ALERT]" if alert_flag else Fore.GREEN + "[OK]"
 
            print(f"\r  [{progress_bar}] {tick + 1:2d}/{SCENARIO_DURATION}s  "
                  f"Total: {total_power:.0f}W  {alert_str}{Style.RESET_ALL}",
                  end='', flush=True)

            time.sleep(INTERVAL)

    # ── Final summary ──
    total_energy = sum(energy_acc.values())
    total_cost   = total_energy * TARIFF_INR
    print(f"\n  [INFO] Scenario complete! "
          f"Total energy: {total_energy:.6f} kWh  |  "
          f"Cost: Rs. {total_cost:.4f}")
    print(Fore.GREEN + f"  [OK] Data saved to {filename}" + Style.RESET_ALL)


# ─────────────────────────────────────────────────────────────
# MAIN FUNCTION
# ─────────────────────────────────────────────────────────────
def run_all_scenarios():
    """
    Execute all 4 scenarios sequentially and print a summary report.
    Total runtime: ~120 seconds (4 × 30 seconds).
    """
    print(Fore.YELLOW + """
+----------------------------------------------------------+
|     Smart Home Energy Monitor - Scenario Runner          |
|     4 Scenarios x 30 seconds each                        |
+----------------------------------------------------------+
""" + Style.RESET_ALL)

    results = []
    for scenario in SCENARIOS:
        run_scenario(scenario)
        results.append(scenario)
        print()

    # ── Summary ──
    print(Fore.CYAN + "\n" + "=" * 60)
    print("  [OK] All Scenarios Complete!")
    print("  Output files saved to data/ folder:")
    for s in SCENARIOS:
        print(f"    -> data/{s['filename']}")
    print("=" * 60 + Style.RESET_ALL)


def run_single_scenario(scenario_id: int):
    """
    Run a single scenario by ID (1–4).

    Args:
        scenario_id (int): Scenario number to run.
    """
    scenario = next((s for s in SCENARIOS if s['id'] == scenario_id), None)
    if not scenario:
        print(Fore.RED + f"Scenario {scenario_id} not found. Valid IDs: 1–4")
        return
    run_scenario(scenario)


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    run_all_scenarios()
