"""
==============================================================
Smart Home Energy Monitoring System
File:    data/generate_sample_data.py
Purpose: Generates 7 days of realistic household energy
         consumption data with time-of-day patterns.
         Saves to data/sample_energy_data.csv
==============================================================
Usage:   python data/generate_sample_data.py
         (or via Option 7 in main.py menu)
==============================================================
"""

import sys
import io

# No stdout wrapping required since prints are 100% ASCII-safe

import csv
import os
import random
from datetime import datetime, timedelta

# ─────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────
OUTPUT_FILE  = os.path.join(os.path.dirname(__file__), 'sample_energy_data.csv')
DAYS         = 7
INTERVAL_MIN = 1       # Reading interval in minutes
TARIFF_INR   = 6.0     # ₹ per kWh
START_DATE   = datetime.now() - timedelta(days=DAYS)

CSV_HEADERS = [
    'Timestamp', 'Appliance', 'Status', 'Voltage_V', 'Current_A',
    'Power_W', 'Energy_kWh', 'Cost_INR', 'Alert', 'Hour', 'Day_of_Week'
]

# ─────────────────────────────────────────────────────────────
# TIME-OF-DAY USAGE PROFILES
# ─────────────────────────────────────────────────────────────
# Each appliance has an on-probability for each hour (0–23).
# Values represent the likelihood of being active that hour.
USAGE_PROFILES = {
    'Fan': {
        h: 0.9 if 8 <= h <= 22 else 0.3  # On most of the day
        for h in range(24)
    },
    'Air Conditioner': {
        **{h: 0.0 for h in range(24)},    # Base: off
        **{h: 0.8 for h in range(13, 18)},  # Peak afternoon: on
        **{h: 0.6 for h in range(22, 24)},  # Late evening: moderate
        **{h: 0.4 for h in range(0, 3)},    # Overnight: low
    },
    'Refrigerator': {
        h: 1.0 for h in range(24)         # Always on (compressor cycles, but approximated as constant)
    },
    'Washing Machine': {
        **{h: 0.0 for h in range(24)},
        **{h: 0.7 for h in range(9, 12)},   # Morning laundry window
        **{h: 0.3 for h in range(17, 19)},  # Evening occasional use
    },
    'Geyser': {
        **{h: 0.0 for h in range(24)},
        **{h: 0.9 for h in range(6, 8)},    # Morning hot water
        **{h: 0.5 for h in range(19, 21)},  # Evening bath
    },
}

# Appliance wattage ratings
WATTAGES = {
    'Fan':            90,
    'Air Conditioner': 1500,
    'Refrigerator':   150,
    'Washing Machine': 500,
    'Geyser':         2000,
}


def generate_sample_data():
    """
    Generate 7 days of realistic energy data with time-of-day
    patterns and write it to data/sample_energy_data.csv.

    Algorithm:
      1. Iterate every minute over 7 days.
      2. For each minute, determine each appliance's on/off status
         based on its hourly usage probability.
      3. Simulate realistic voltage ± noise.
      4. Calculate power, accumulated energy, and cost.
      5. Write each record to the CSV.
    """
    print(f"\n[INFO] Generating {DAYS} days of sample energy data...")
    print(f"    From: {START_DATE.strftime('%Y-%m-%d')}  ->  "
          f"To: {(START_DATE + timedelta(days=DAYS)).strftime('%Y-%m-%d')}")
    print(f"    Interval: {INTERVAL_MIN} minute(s)")
    print(f"    Output: {OUTPUT_FILE}\n")

    # Per-appliance accumulated energy
    energy_acc = {name: 0.0 for name in WATTAGES}

    total_minutes = DAYS * 24 * 60 // INTERVAL_MIN
    rows_written  = 0

    with open(OUTPUT_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADERS)

        for minute_offset in range(total_minutes):
            current_dt  = START_DATE + timedelta(minutes=minute_offset * INTERVAL_MIN)
            hour         = current_dt.hour
            day_of_week  = current_dt.strftime('%A')   # e.g., 'Monday'
            timestamp    = current_dt.strftime('%Y-%m-%d %H:%M:%S')

            # Realistic voltage variation
            voltage     = round(random.uniform(225.0, 235.0), 1)
            total_power = 0.0

            for app_name, wattage in WATTAGES.items():
                # Determine on/off using hourly probability profile
                prob    = USAGE_PROFILES[app_name].get(hour, 0.0)
                status  = random.random() < prob

                if status:
                    # Power with ±5% noise
                    noise   = random.uniform(-0.05, 0.05)
                    power_w = wattage * (1 + noise)
                else:
                    power_w = 0.0

                total_power += power_w

                current_a = power_w / voltage if voltage > 0 and power_w > 0 else 0.0
                delta_kwh  = power_w * (INTERVAL_MIN / 60.0) / 1000.0
                energy_acc[app_name] += delta_kwh
                cost_inr = energy_acc[app_name] * TARIFF_INR
                alert    = total_power > 3000.0

                writer.writerow([
                    timestamp,
                    app_name,
                    'ON' if status else 'OFF',
                    voltage,
                    round(current_a, 3),
                    round(power_w, 2),
                    round(energy_acc[app_name], 6),
                    round(cost_inr, 4),
                    alert,
                    hour,
                    day_of_week,
                ])
                rows_written += 1

            # Show progress every 6 hours
            if minute_offset % 360 == 0:
                progress = (minute_offset / total_minutes) * 100
                day_num  = minute_offset // (24 * 60 // INTERVAL_MIN) + 1
                print(f"  [{progress:5.1f}%] Day {day_num}/{DAYS}: {timestamp}  "
                      f"Total Power: {total_power:.0f}W")

    total_kwh  = sum(energy_acc.values())
    total_cost = total_kwh * TARIFF_INR

    print(f"\n[OK] Sample data generation complete!")
    print(f"  Rows written:   {rows_written:,}")
    print(f"  Total energy:   {total_kwh:.4f} kWh")
    print(f"  Total cost:     Rs. {total_cost:.2f}")
    print(f"  File saved to:  {OUTPUT_FILE}\n")


if __name__ == '__main__':
    generate_sample_data()
