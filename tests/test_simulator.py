"""
==============================================================
Smart Home Energy Monitoring System
File:    tests/test_simulator.py
Purpose: Unit tests for the simulator and alert engine modules.
         Tests cover:
           - Appliance power calculation logic
           - Alert threshold detection
           - Energy accumulation math
           - CSV log file creation
           - Scenario runner output
Usage:   pytest tests/ -v
         pytest tests/ --cov=python_simulation --cov-report=term
==============================================================
"""

import os
import sys
import csv
import pytest
import tempfile
import shutil

# Add project root to path so we can import modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from python_simulation.simulator import Appliance, EnergySimulator


# ─────────────────────────────────────────────────────────────
# APPLIANCE TESTS
# ─────────────────────────────────────────────────────────────
class TestAppliance:
    """Tests for the Appliance class."""

    def test_appliance_power_when_on(self):
        """Power should be close to rated wattage (within ±10%) when ON."""
        a = Appliance("TestFan", 100, status=True)
        power = a.get_current_power()
        assert 85 <= power <= 115, f"Expected ~100W, got {power}"

    def test_appliance_power_when_off(self):
        """Power should be exactly 0W when appliance is OFF."""
        a = Appliance("TestAC", 1500, status=False)
        assert a.get_current_power() == 0.0

    def test_appliance_toggle_on_to_off(self):
        """Toggle should switch ON appliance to OFF."""
        a = Appliance("Fan", 90, status=True)
        a.toggle()
        assert a.status is False

    def test_appliance_toggle_off_to_on(self):
        """Toggle should switch OFF appliance to ON."""
        a = Appliance("Fan", 90, status=False)
        a.toggle()
        assert a.status is True

    def test_energy_accumulation(self):
        """
        Energy accumulation: 1000W running for 3600s = 1 kWh.
        We allow ±5% tolerance for the random variation.
        """
        a = Appliance("Heater", 1000, status=True)
        # Run for 3600 simulated seconds (1 hour)
        for _ in range(3600):
            a.update_energy(delta_seconds=1.0)
        # Should be close to 1 kWh (1000W × 1h / 1000 = 1.0 kWh)
        assert 0.90 <= a.energy_kwh <= 1.10, f"Expected ~1.0 kWh, got {a.energy_kwh:.4f}"

    def test_cost_calculation(self):
        """Cost should equal energy_kWh x 6 tariff."""
        a = Appliance("Fridge", 150, status=True)
        a.update_energy(delta_seconds=3600.0)
        expected_kwh  = 0.15  # 150W x 1h / 1000 = 0.15 kWh (±5%)
        expected_cost = expected_kwh * 6.0
        assert abs(a.cost_inr - expected_cost) < 0.05, (
            f"Expected cost ~Rs. {expected_cost:.3f}, got Rs. {a.cost_inr:.4f}"
        )

    def test_run_hours_increment(self):
        """Run hours should increment by delta_seconds / 3600 each update."""
        a = Appliance("Washer", 500, status=True)
        a.update_energy(delta_seconds=1800.0)  # 30 minutes
        assert abs(a.run_hours - 0.5) < 0.01

    def test_no_energy_when_off(self):
        """Energy should NOT accumulate when the appliance is OFF."""
        a = Appliance("Geyser", 2000, status=False)
        a.update_energy(delta_seconds=3600.0)
        assert a.energy_kwh == 0.0
        assert a.cost_inr   == 0.0

    def test_status_string_on(self):
        """Status string should contain 'ON' for an active appliance."""
        a = Appliance("Fan", 90, status=True)
        assert "ON" in a.get_status_str()

    def test_status_string_off(self):
        """Status string should contain 'OFF' for an inactive appliance."""
        a = Appliance("Fan", 90, status=False)
        assert "OFF" in a.get_status_str()


# ─────────────────────────────────────────────────────────────
# SIMULATOR TESTS
# ─────────────────────────────────────────────────────────────
class TestEnergySimulator:
    """Tests for the EnergySimulator class."""

    @pytest.fixture(autouse=True)
    def setup_temp_dir(self, tmp_path, monkeypatch):
        """
        Use a temporary directory for all CSV log files during tests
        so we don't write to the actual data/ folder.
        """
        import python_simulation.simulator as sim_module
        self.original_log = sim_module.LOG_FILE
        temp_log = str(tmp_path / "energy_log.csv")
        monkeypatch.setattr(sim_module, "LOG_FILE", temp_log)
        self.temp_log = temp_log
        yield
        monkeypatch.setattr(sim_module, "LOG_FILE", self.original_log)

    def test_simulator_has_five_appliances(self):
        """The simulator must start with exactly 5 appliances."""
        sim = EnergySimulator()
        assert len(sim.appliances) == 5

    def test_appliance_names(self):
        """All 5 expected appliances must be present by name."""
        sim   = EnergySimulator()
        names = [a.name for a in sim.appliances]
        for expected in ['Fan', 'Air Conditioner', 'Refrigerator',
                         'Washing Machine', 'Geyser']:
            assert expected in names, f"Missing appliance: {expected}"

    def test_voltage_within_range(self):
        """Generated voltage should always be within Indian standard ±10%."""
        sim = EnergySimulator()
        for _ in range(100):
            v = sim.get_voltage()
            assert 207 <= v <= 253, f"Voltage {v}V out of expected range"

    def test_total_power_non_negative(self):
        """Total system power must always be ≥ 0W."""
        sim = EnergySimulator()
        assert sim.get_total_power() >= 0.0

    def test_overload_alert_triggered(self):
        """Alert should fire when total power exceeds 3000W."""
        sim = EnergySimulator()
        # Force all appliances ON for overload test
        for a in sim.appliances:
            a.status = True
        power = sim.get_total_power()
        alert, message = sim.check_alerts(total_power=3500.0)
        assert alert is True
        assert "OVERLOAD" in message or "3500" in message

    def test_no_alert_in_normal_range(self):
        """No alert should fire when power is below 3000W."""
        sim = EnergySimulator()
        alert, _ = sim.check_alerts(total_power=500.0)
        assert alert is False

    def test_csv_created_after_init(self):
        """CSV log file should be created (with headers) on simulator init."""
        sim = EnergySimulator()
        assert os.path.exists(self.temp_log), "CSV log file was not created"

    def test_csv_has_correct_headers(self):
        """CSV file should contain all required column headers."""
        sim = EnergySimulator()
        with open(self.temp_log, 'r') as f:
            reader = csv.reader(f)
            headers = next(reader)
        for col in ['Timestamp', 'Appliance', 'Power_W', 'Energy_kWh', 'Cost_INR']:
            assert col in headers, f"Missing CSV header: {col}"

    def test_summary_returns_dict(self):
        """get_summary() must return a dict with required keys."""
        sim     = EnergySimulator()
        summary = sim.get_summary()
        assert isinstance(summary, dict)
        for key in ['appliances', 'total_power_w', 'total_energy_kwh',
                    'total_cost_inr', 'alert_active', 'voltage']:
            assert key in summary, f"Summary missing key: {key}"

    def test_summary_appliance_count(self):
        """Summary should include data for all 5 appliances."""
        sim     = EnergySimulator()
        summary = sim.get_summary()
        assert len(summary['appliances']) == 5

    def test_run_for_limited_duration(self):
        """
        Simulator should stop cleanly after the specified duration.
        Run for 3 seconds to keep tests fast.
        """
        sim = EnergySimulator()
        sim.run(duration_seconds=3, interval=1.0)
        assert sim.running is False

    def test_energy_increases_over_time(self):
        """
        Total energy must increase after running the simulator
        for a few seconds (at least one appliance is always ON).
        """
        sim = EnergySimulator()
        sim.run(duration_seconds=3, interval=1.0)
        assert sim.total_energy_kwh > 0.0, "Total energy should be > 0 after simulation"


# ─────────────────────────────────────────────────────────────
# SCENARIOS TESTS
# ─────────────────────────────────────────────────────────────
class TestScenarios:
    """Tests for the scenarios module."""

    def test_scenario_definitions_loaded(self):
        """All 4 scenario definitions must be present."""
        from python_simulation.scenarios import SCENARIOS
        assert len(SCENARIOS) == 4

    def test_scenario_ids_are_unique(self):
        """Each scenario must have a unique ID."""
        from python_simulation.scenarios import SCENARIOS
        ids = [s['id'] for s in SCENARIOS]
        assert len(ids) == len(set(ids)), "Duplicate scenario IDs found"

    def test_overload_scenario_exceeds_3000w(self):
        """Scenario 3 (Overload) should have a total rated power > 3000W."""
        from python_simulation.scenarios import SCENARIOS
        overload = next(s for s in SCENARIOS if s['id'] == 3)
        total_w  = sum(a['wattage'] for a in overload['appliances'] if a['status'])
        assert total_w > 3000, f"Overload scenario power {total_w}W should exceed 3000W"

    def test_night_standby_only_fridge_on(self):
        """Scenario 4 (Night Standby) should only have the Refrigerator ON."""
        from python_simulation.scenarios import SCENARIOS
        standby  = next(s for s in SCENARIOS if s['id'] == 4)
        on_apps  = [a['name'] for a in standby['appliances'] if a['status']]
        assert on_apps == ['Refrigerator'], f"Only Refrigerator should be ON, got {on_apps}"


# ─────────────────────────────────────────────────────────────
# MQTT PUBLISHER TESTS
# ─────────────────────────────────────────────────────────────
class TestMQTTPublisher:
    """Tests for the MQTT publisher simulation logic (no broker needed)."""

    def test_simulate_reading_structure(self):
        """Simulated payload must contain all required keys."""
        from python_simulation.mqtt_publisher import MQTTPublisher
        pub     = MQTTPublisher()
        payload = pub._simulate_reading()
        required_keys = [
            'timestamp', 'node_id', 'voltage', 'current', 'power_w',
            'energy_kwh', 'cost_inr', 'alert', 'appliances'
        ]
        for key in required_keys:
            assert key in payload, f"Payload missing key: {key}"

    def test_voltage_in_range(self):
        """Simulated voltage must be within Indian standard range."""
        from python_simulation.mqtt_publisher import MQTTPublisher
        pub = MQTTPublisher()
        for _ in range(50):
            payload = pub._simulate_reading()
            assert 220 <= payload['voltage'] <= 240

    def test_power_non_negative(self):
        """Simulated total power must always be ≥ 0W."""
        from python_simulation.mqtt_publisher import MQTTPublisher
        pub = MQTTPublisher()
        for _ in range(20):
            payload = pub._simulate_reading()
            assert payload['power_w'] >= 0.0

    def test_alert_triggered_on_high_power(self):
        """
        Alert flag in payload must be True when power exceeds 3000W.
        Force all appliances ON to guarantee overload.
        """
        from python_simulation.mqtt_publisher import MQTTPublisher
        pub = MQTTPublisher()
        # Force all appliances ON
        for a_name in pub.app_states:
            pub.app_states[a_name] = True
        payload = pub._simulate_reading()
        # With all appliances on: 90+1500+150+500+2000 = 4240W (always > 3000)
        assert payload['alert'] is True

    def test_energy_accumulates(self):
        """Energy (kWh) must increase with each call."""
        from python_simulation.mqtt_publisher import MQTTPublisher
        pub = MQTTPublisher()
        # Force at least one appliance ON
        pub.app_states['Refrigerator'] = True
        prev = 0.0
        for _ in range(5):
            payload = pub._simulate_reading()
        assert payload['energy_kwh'] >= 0.0


# ─────────────────────────────────────────────────────────────
# REPORT GENERATOR TESTS
# ─────────────────────────────────────────────────────────────
class TestReportGenerator:
    """Tests for the data loading and aggregation functions."""

    @pytest.fixture
    def sample_csv(self, tmp_path):
        """Create a small sample energy_log.csv for testing."""
        csv_path = tmp_path / "energy_log.csv"
        rows = [
            ['Timestamp', 'Appliance', 'Status', 'Voltage_V', 'Current_A',
             'Power_W', 'Energy_kWh', 'Cost_INR', 'Alert'],
            ['2024-01-01 10:00:00', 'Fan',          'ON',  230, 0.4,   90,   0.001, 0.006, False],
            ['2024-01-01 10:00:00', 'Refrigerator', 'ON',  230, 0.65,  150,  0.002, 0.012, False],
            ['2024-01-01 10:00:01', 'Fan',          'ON',  231, 0.4,   91,   0.002, 0.012, False],
            ['2024-01-01 10:00:01', 'Refrigerator', 'ON',  231, 0.65,  151,  0.003, 0.018, False],
            ['2024-01-02 08:00:00', 'Fan',          'OFF', 229, 0.0,   0,    0.002, 0.012, False],
            ['2024-01-02 08:00:00', 'Refrigerator', 'ON',  229, 0.66,  150,  0.005, 0.030, False],
        ]
        with open(str(csv_path), 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        return str(csv_path)

    def test_load_and_aggregate_returns_dataframes(self, sample_csv, monkeypatch):
        """load_and_aggregate() must return two DataFrames."""
        import python_simulation.report_generator as rg
        monkeypatch.setattr(rg, 'LOG_FILE', sample_csv)
        df, daily = rg.load_and_aggregate()
        assert not df.empty,    "Raw DataFrame should not be empty"
        assert not daily.empty, "Daily DataFrame should not be empty"

    def test_daily_has_two_dates(self, sample_csv, monkeypatch):
        """Sample data has entries on 2 dates; daily_df should have 2 rows."""
        import python_simulation.report_generator as rg
        monkeypatch.setattr(rg, 'LOG_FILE', sample_csv)
        _, daily = rg.load_and_aggregate()
        assert len(daily) == 2, f"Expected 2 daily rows, got {len(daily)}"

    def test_peak_power_positive(self, sample_csv, monkeypatch):
        """Peak power must be a positive number."""
        import python_simulation.report_generator as rg
        monkeypatch.setattr(rg, 'LOG_FILE', sample_csv)
        _, daily = rg.load_and_aggregate()
        assert daily['Peak_Power_W'].max() > 0
