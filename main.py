# -*- coding: utf-8 -*-
"""
==============================================================
Smart Home Energy Monitoring System
File:    main.py (Root Entry Point)
Purpose: Interactive menu system for launching all project
         modules. Supports running the simulator, dashboard,
         alert engine, MQTT publisher, and report generator
         individually or all together.
==============================================================
Usage:   python main.py
==============================================================
"""

import os
import sys
import io
import time
import threading

# No stdout wrapping required since prints are 100% ASCII-safe

from colorama import Fore, Style, init
init(autoreset=True)

# Add python_simulation to the import path
sys.path.insert(0, os.path.dirname(__file__))

# ─────────────────────────────────────────────────────────────
# BANNER & MENU  (pure ASCII box-drawing — safe on all terminals)
# ─────────────────────────────────────────────────────────────
BANNER = f"""
{Fore.CYAN}+==============================================================+
|                                                              |
|    [*]  Smart Home Energy Monitoring System  [*]             |
|                                                              |
|    IoT Course Project  |  Student Portfolio                  |
|    ESP32 + ACS712 + MQTT  |  Python Simulation + Dash        |
|                                                              |
+==============================================================+{Style.RESET_ALL}
"""

MENU = f"""
{Fore.YELLOW}+----------------------------------------------------------+
|                   SELECT AN OPTION                       |
+----------------------------------------------------------+
|  {Fore.WHITE}1{Fore.YELLOW}  ->  Run Simulation Only                              |
|  {Fore.WHITE}2{Fore.YELLOW}  ->  Run Dashboard Only  (browser: localhost:8050)    |
|  {Fore.WHITE}3{Fore.YELLOW}  ->  Run Simulation + Dashboard Together              |
|  {Fore.WHITE}4{Fore.YELLOW}  ->  Run MQTT Publisher                               |
|  {Fore.WHITE}5{Fore.YELLOW}  ->  Generate Report (CSV + PDF)                      |
|  {Fore.WHITE}6{Fore.YELLOW}  ->  Run All 4 Test Scenarios                         |
|  {Fore.WHITE}7{Fore.YELLOW}  ->  Generate Sample Data (7 days)                    |
|  {Fore.WHITE}8{Fore.YELLOW}  ->  Run Alert Engine                                 |
|  {Fore.WHITE}9{Fore.YELLOW}  ->  Run Everything Together                           |
|  {Fore.WHITE}0{Fore.YELLOW}  ->  Exit                                              |
+----------------------------------------------------------+{Style.RESET_ALL}
"""


# ─────────────────────────────────────────────────────────────
# MODULE LAUNCHERS
# ─────────────────────────────────────────────────────────────
def run_simulation():
    """Launch the energy simulator (runs until Ctrl+C)."""
    from python_simulation.simulator import EnergySimulator
    sim = EnergySimulator()
    sim.run()


def run_dashboard():
    """Launch the Plotly Dash web dashboard on port 8050."""
    print(Fore.CYAN + "\n[>>] Starting dashboard at http://127.0.0.1:8050")
    print("     Open that URL in your browser.\n" + Style.RESET_ALL)
    from python_simulation.dashboard import app
    app.run(debug=False, port=8050, use_reloader=False)


def run_simulation_and_dashboard():
    """
    Run simulator in a background thread and launch the
    Dash dashboard in the main thread simultaneously.
    The simulator writes CSV data; the dashboard reads it live.
    """
    print(Fore.CYAN + "\n[>>] Starting Simulation + Dashboard together...")
    print("     Dashboard -> http://127.0.0.1:8050")
    print("     Press Ctrl+C to stop both.\n" + Style.RESET_ALL)

    # Simulator runs in a daemon thread (auto-killed when main exits)
    sim_thread = threading.Thread(target=run_simulation, daemon=True, name='SimThread')
    sim_thread.start()

    # Give simulator 2 seconds to create the CSV before dashboard reads it
    time.sleep(2)

    # Dashboard blocks the main thread
    run_dashboard()


def run_mqtt():
    """Launch the MQTT telemetry publisher."""
    from python_simulation.mqtt_publisher import MQTTPublisher
    pub = MQTTPublisher()
    pub.run()


def generate_report():
    """Generate CSV + PDF energy usage reports from the log data."""
    from python_simulation.report_generator import generate_all_reports
    generate_all_reports()


def run_scenarios():
    """Run all 4 predefined simulation scenarios (4 x 30 seconds)."""
    from python_simulation.scenarios import run_all_scenarios
    run_all_scenarios()


def generate_sample_data():
    """Generate 7 days of realistic synthetic energy data."""
    import importlib.util
    script = os.path.join(os.path.dirname(__file__), 'data', 'generate_sample_data.py')
    if os.path.exists(script):
        spec   = importlib.util.spec_from_file_location("generate_sample_data", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.generate_sample_data()
    else:
        print(Fore.RED + f"[ERR] Script not found: {script}")


def run_alert_engine():
    """Launch the standalone alert monitoring engine."""
    from python_simulation.alert_engine import AlertEngine
    engine = AlertEngine()
    engine.run()


def run_everything():
    """
    Launch simulator + alert engine in background threads,
    then start the dashboard in the main thread.
    """
    print(Fore.CYAN + "\n[>>] Starting ALL modules simultaneously...")
    print("     Dashboard -> http://127.0.0.1:8050")
    print("     Press Ctrl+C to stop all.\n" + Style.RESET_ALL)

    sim_thread = threading.Thread(target=run_simulation, daemon=True, name='SimThread')
    sim_thread.start()

    alert_thread = threading.Thread(target=run_alert_engine, daemon=True, name='AlertThread')
    alert_thread.start()

    time.sleep(3)   # Let simulator create data first
    run_dashboard()


# ─────────────────────────────────────────────────────────────
# MAIN MENU LOOP
# ─────────────────────────────────────────────────────────────
def main():
    """Display the interactive menu and dispatch user choices."""
    print(BANNER)

    handlers = {
        '1': run_simulation,
        '2': run_dashboard,
        '3': run_simulation_and_dashboard,
        '4': run_mqtt,
        '5': generate_report,
        '6': run_scenarios,
        '7': generate_sample_data,
        '8': run_alert_engine,
        '9': run_everything,
    }

    while True:
        print(MENU)
        try:
            choice = input(f"{Fore.WHITE}Enter option (0-9): {Style.RESET_ALL}").strip()
        except (KeyboardInterrupt, EOFError):
            try:
                sys.__stdout__.write("\n\nExiting... Goodbye!\n")
                sys.__stdout__.flush()
            except BaseException:
                pass
            sys.exit(0)

        if choice == '0':
            try:
                sys.__stdout__.write("\nExiting... Goodbye!\n")
                sys.__stdout__.flush()
            except BaseException:
                pass
            sys.exit(0)
        elif choice in handlers:
            try:
                handlers[choice]()
            except KeyboardInterrupt:
                print(Fore.YELLOW + "\n\n[STOP] Module stopped. Returning to menu...")
                time.sleep(1)
            except ImportError as e:
                print(Fore.RED + f"\n[ERR] Import error: {e}")
                print("      Run:  pip install -r requirements.txt\n")
            except Exception as e:
                print(Fore.RED + f"\n[ERR] {e}\n")
        else:
            print(Fore.RED + f"  Invalid option '{choice}'. Please enter 0-9.")


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    main()
