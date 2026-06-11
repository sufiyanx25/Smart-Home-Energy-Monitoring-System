"""
==============================================================
Smart Home Energy Monitoring System
File:    python_simulation/mqtt_publisher.py
Purpose: Simulates the ESP32 MQTT telemetry pipeline in Python.
         Generates realistic energy data and publishes it to an
         MQTT broker every second as a JSON payload.
         Includes reconnect logic and colored terminal output.
==============================================================
Topic:   home/energy/node1/c1
Payload: {voltage, current, power, energy, cost, alert, timestamp}
==============================================================
"""

import sys
import io

# No stdout wrapping required since prints are 100% ASCII-safe

import json
import os
import time
import random
import threading
from datetime import datetime
import paho.mqtt.client as mqtt
from colorama import Fore, Style, init

init(autoreset=True)

# ─────────────────────────────────────────────────────────────
# MQTT CONFIGURATION
# ─────────────────────────────────────────────────────────────
BROKER_HOST    = os.environ.get('MQTT_BROKER', 'localhost')
BROKER_PORT    = int(os.environ.get('MQTT_PORT', 1883))
TOPIC_ENERGY   = 'home/energy/node1/c1'
TOPIC_STATUS   = 'home/energy/node1/status'
CLIENT_ID      = 'python_energy_simulator'
PUBLISH_INTERVAL = 1.0   # Seconds between publishes

# Simulated device parameters
VOLTAGE_NOMINAL  = 230.0   # Nominal Indian AC voltage
TARIFF_INR       = 6.0     # ₹ per kWh
POWER_ALERT_W    = 3000.0  # Alert threshold

# ─────────────────────────────────────────────────────────────
# MQTT PUBLISHER CLASS
# ─────────────────────────────────────────────────────────────
class MQTTPublisher:
    """
    Simulates an ESP32 energy monitoring node and publishes
    sensor data to an MQTT broker.

    Features:
      - Automatic reconnection on broker disconnect.
      - Publishes a JSON telemetry payload every second.
      - Simulates 5 appliances and realistic load variation.
      - Prints published data to the terminal with color coding.
    """

    # Simulated appliances (name, wattage, active probability)
    APPLIANCES = [
        {'name': 'Fan',              'wattage': 90,   'prob': 0.9},
        {'name': 'AirConditioner',   'wattage': 1500, 'prob': 0.5},
        {'name': 'Refrigerator',     'wattage': 150,  'prob': 1.0},
        {'name': 'WashingMachine',   'wattage': 500,  'prob': 0.3},
        {'name': 'Geyser',           'wattage': 2000, 'prob': 0.2},
    ]

    def __init__(self):
        """Initialize the MQTT publisher and connect to the broker."""
        self.client       = mqtt.Client(client_id=CLIENT_ID, clean_session=True)
        self.connected    = False
        self.running      = False
        self.publish_count = 0
        self.energy_wh    = 0.0   # Accumulated energy (Wh)

        # Appliance states: randomly initialize based on probability
        self.app_states = {
            a['name']: (random.random() < a['prob'])
            for a in self.APPLIANCES
        }

        # MQTT event handlers
        self.client.on_connect    = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_publish    = self._on_publish

        # Set Last Will and Testament (LWT) — auto-sent on unexpected disconnect
        self.client.will_set(TOPIC_STATUS, payload='offline', qos=1, retain=True)

    # ── MQTT Callbacks ─────────────────────────────────────────
    def _on_connect(self, client, userdata, flags, rc):
        """Called when the client successfully connects to the broker."""
        if rc == 0:
            self.connected = True
            client.publish(TOPIC_STATUS, 'online', qos=1, retain=True)
            print(Fore.GREEN +
                  f"[MQTT] Connected to broker {BROKER_HOST}:{BROKER_PORT} [OK]")
        else:
            self.connected = False
            reason = {
                1: 'Protocol version refused',
                2: 'Client ID rejected',
                3: 'Server unavailable',
                4: 'Bad credentials',
                5: 'Not authorized',
            }.get(rc, f'Unknown error (rc={rc})')
            print(Fore.RED + f"[MQTT] Connection FAILED: {reason}")

    def _on_disconnect(self, client, userdata, rc):
        """Called when the client disconnects from the broker."""
        self.connected = False
        if rc != 0:
            print(Fore.YELLOW +
                  f"[MQTT] Unexpected disconnect (rc={rc}) -- will retry...")

    def _on_publish(self, client, userdata, mid):
        """Called when a QoS 0 publish is complete."""
        pass  # Silently acknowledged

    # ── Data Simulation ────────────────────────────────────────
    def _simulate_reading(self) -> dict:
        """
        Generate a realistic energy reading by simulating
        active appliances and applying ±5% random variation.

        Returns:
            dict with voltage, current, power, energy, cost, alert,
            appliance states, and timestamp.
        """
        # Randomly toggle some appliances for variation
        if random.random() < 0.03:   # 3% chance per second
            app = random.choice(self.APPLIANCES)
            prob = app['prob']
            self.app_states[app['name']] = random.random() < prob

        # Calculate total power from active appliances
        total_power = 0.0
        appliance_data = {}
        for a in self.APPLIANCES:
            if self.app_states[a['name']]:
                # Add ±5% noise to each appliance's wattage
                noise  = random.uniform(0.95, 1.05)
                power  = a['wattage'] * noise
                total_power += power
                appliance_data[a['name']] = {'status': 'ON', 'power_w': round(power, 1)}
            else:
                appliance_data[a['name']] = {'status': 'OFF', 'power_w': 0.0}

        # Voltage simulation: Indian standard 230V ± 5%
        voltage  = round(random.uniform(225.0, 235.0), 1)
        current  = round(total_power / voltage, 3) if voltage > 0 else 0.0
        pf       = round(random.uniform(0.92, 0.99), 2)   # Typical PF for mixed loads

        # Accumulate energy: P(W) × Δt(1s) / 3,600,000 → kWh
        delta_kwh      = total_power * (PUBLISH_INTERVAL / 3600000.0)
        self.energy_wh += total_power * (PUBLISH_INTERVAL / 3600.0)
        energy_kwh     = self.energy_wh / 1000.0
        cost_inr       = round(energy_kwh * TARIFF_INR, 4)

        alert = total_power > POWER_ALERT_W

        return {
            'timestamp':    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'node_id':      CLIENT_ID,
            'voltage':      voltage,
            'current':      current,
            'power_w':      round(total_power, 2),
            'apparent_w':   round(voltage * current, 2),
            'power_factor': pf,
            'energy_kwh':   round(energy_kwh, 6),
            'cost_inr':     cost_inr,
            'alert':        alert,
            'appliances':   appliance_data,
        }

    def _print_payload(self, payload: dict):
        """
        Print the published payload to the terminal with color coding.

        Args:
            payload (dict): The MQTT telemetry payload.
        """
        alert_color = Fore.RED if payload['alert'] else Fore.GREEN
        alert_icon  = "[ALERT]" if payload['alert'] else "[OK]"
 
        active_apps = [name for name, d in payload['appliances'].items()
                       if d['status'] == 'ON']
 
        print(f"\n{Fore.CYAN}[#{self.publish_count:04d}] {payload['timestamp']}{Style.RESET_ALL}")
        print(f"  Voltage: {Fore.YELLOW}{payload['voltage']:.1f} V{Style.RESET_ALL}  |  "
              f"Current: {Fore.YELLOW}{payload['current']:.3f} A{Style.RESET_ALL}  |  "
              f"Power: {Fore.YELLOW}{payload['power_w']:.1f} W{Style.RESET_ALL}")
        print(f"  Energy:  {Fore.BLUE}{payload['energy_kwh']:.6f} kWh{Style.RESET_ALL}  |  "
              f"Cost: {Fore.BLUE}Rs. {payload['cost_inr']:.4f}{Style.RESET_ALL}  |  "
              f"PF: {payload['power_factor']:.2f}")
        print(f"  Active:  {Fore.GREEN}{', '.join(active_apps) or 'None'}{Style.RESET_ALL}")
        print(f"  Alert:   {alert_color}{alert_icon} {'YES - overload!' if payload['alert'] else 'No'}{Style.RESET_ALL}")
        print(f"  Topic:   {TOPIC_ENERGY}")

    def connect(self) -> bool:
        """
        Attempt to connect to the MQTT broker.

        Returns:
            bool: True if connection was initiated successfully.
        """
        try:
            print(f"[MQTT] Connecting to {BROKER_HOST}:{BROKER_PORT}...")
            self.client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
            self.client.loop_start()   # Start background thread for network handling
            # Wait up to 5 seconds for connection confirmation
            for _ in range(10):
                if self.connected:
                    return True
                time.sleep(0.5)
            print(Fore.YELLOW + "[MQTT] Connection timeout -- running in offline mode")
            return False
        except Exception as e:
            print(Fore.YELLOW + f"[MQTT] Could not connect: {e}")
            print(Fore.YELLOW + "[MQTT] Running in offline mode (data will still print)")
            return False

    def _reconnect_loop(self):
        """
        Background thread that periodically attempts to reconnect
        to the MQTT broker if the connection is lost.
        """
        while self.running:
            time.sleep(30)
            if not self.connected and self.running:
                print(Fore.YELLOW + "[MQTT] Attempting reconnect...")
                try:
                    self.client.reconnect()
                    time.sleep(2)
                except Exception as e:
                    print(Fore.RED + f"[MQTT] Reconnect failed: {e}")

    def run(self, duration_seconds: int = None):
        """
        Start the MQTT publishing loop.

        Args:
            duration_seconds (int): Publish for N seconds. None = indefinitely.
        """
        self.running = True
        self.connect()

        # Start reconnect watchdog thread
        reconnect_thread = threading.Thread(target=self._reconnect_loop, daemon=True)
        reconnect_thread.start()

        print(Fore.CYAN + "\n[INFO] MQTT Publisher running")
        print(f"   Broker: {BROKER_HOST}:{BROKER_PORT}")
        print(f"   Topic:  {TOPIC_ENERGY}")
        print(f"   Rate:   {PUBLISH_INTERVAL}s  |  Ctrl+C to stop\n" + Style.RESET_ALL)

        elapsed = 0
        try:
            while self.running:
                payload = self._simulate_reading()
                self.publish_count += 1

                # Publish JSON payload
                json_payload = json.dumps(payload, ensure_ascii=False)
                if self.connected:
                    result = self.client.publish(TOPIC_ENERGY, json_payload, qos=0)
                    status = "Published [OK]" if result.rc == 0 else f"Failed (rc={result.rc})"
                else:
                    status = "Offline (not published)"

                self._print_payload(payload)
                print(f"  Status: {Fore.GREEN if 'Published' in status else Fore.YELLOW}{status}{Style.RESET_ALL}")

                elapsed += PUBLISH_INTERVAL
                if duration_seconds and elapsed >= duration_seconds:
                    break

                time.sleep(PUBLISH_INTERVAL)

        except KeyboardInterrupt:
            print(Fore.YELLOW + "\n\n[STOP] Publisher stopped by user (Ctrl+C)")
        finally:
            self.running = False
            self.client.publish(TOPIC_STATUS, 'offline', retain=True)
            self.client.loop_stop()
            self.client.disconnect()
            print(f"[MQTT] Session complete. Published {self.publish_count} messages.")


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    publisher = MQTTPublisher()
    publisher.run()
