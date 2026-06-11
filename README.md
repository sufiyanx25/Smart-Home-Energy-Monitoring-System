# ⚡ Smart Home Energy Monitoring System

<div align="center">

![IoT](https://img.shields.io/badge/IoT-Energy%20Monitoring-blue?style=for-the-badge&logo=arduino)
![ESP32](https://img.shields.io/badge/Platform-ESP32-red?style=for-the-badge&logo=espressif)
![Python](https://img.shields.io/badge/Simulation-Python%203.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![ThingSpeak](https://img.shields.io/badge/Dashboard-ThingSpeak%20%7C%20Blynk-0FA0CE?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active%20Development-brightgreen?style=for-the-badge)
![Course](https://img.shields.io/badge/IoT%20Course-Student%20Project-orange?style=for-the-badge)

**A full-stack IoT system for real-time household energy monitoring, cost estimation, and automated overcurrent alerting.**

*Supports both physical ESP32 hardware and a complete Python virtual simulation.*

[📖 Documentation](#documentation) • [🔌 Hardware Guide](#hardware-components) • [🚀 Quick Start](#quick-start) • [📊 Dashboard](#dashboard-preview) • [💼 Industry Relevance](#industry-relevance)

</div>

---

## 📋 Table of Contents
1. [Overview](#overview)
2. [Problem Statement](#problem-statement)
3. [System Architecture](#system-architecture)
4. [Features](#features)
5. [Hardware Components](#hardware-components)
6. [Tech Stack](#tech-stack)
7. [Folder Structure](#folder-structure)
8. [Setup Instructions](#setup-instructions)
9. [How to Run](#how-to-run)
10. [Dashboard Preview](#dashboard-preview)
11. [Sample Output](#sample-output)
12. [Screenshots](#screenshots)
13. [Industry Relevance](#industry-relevance)
14. [Future Improvements](#future-improvements)
15. [Documentation](#documentation)
16. [License](#license)

---

## 🔍 Overview

The **Smart Home Energy Monitoring System** is an IoT project that uses an **ESP32 microcontroller** paired with **non-invasive AC current clamps** and a **voltage transformer** to continuously measure household electrical consumption. It calculates real power (Watts), energy consumed (kWh), power factor, and estimated electricity cost — sending all data to a cloud dashboard for visualization and automated alerting.

For students and developers without physical hardware, a **complete Python simulation** mirrors the ESP32's behavior, generates realistic AC telemetry, runs all calculations, and publishes to the same cloud endpoints — making this project 100% demonstrable in any environment.

```
Current Sensor  ──►  ESP32  ──►  Energy Calculation  ──►  Cloud Dashboard  ──►  Alert Engine  ──►  Energy Report
    │                  │                  │                       │                   │                  │
 SCT-013 /         Dual-Core         RMS Voltage,           ThingSpeak /         Buzzer, LED,       CSV + PDF
 ACS712            Xtensa LX6        RMS Current,            Blynk App            Relay Trip,        Reports
 ZMPT101B          240 MHz           Active Power,           (Live Charts)        Email/Push         (Weekly +
                   Wi-Fi             PF, kWh, Cost           ──► MQTT            Notifications       Monthly)
```

---

## ❗ Problem Statement

Modern households pay electricity bills without knowing which appliances are wasting power. Mechanical energy meters reveal only a total monthly figure — too late to act, too vague to improve. This creates three critical problems:

1. **Invisible Waste:** Standby power from idle electronics ("vampire loads") can account for 5–10% of total electricity bills — all invisible to users.
2. **No Early Warning:** A failing refrigerator compressor or a faulty water heater element draws excessive current — a fire risk that goes entirely undetected.
3. **No Behavioral Feedback:** Without real-time data, there is no incentive or mechanism to change energy-wasting habits.

> **This system solves all three problems** by providing always-on monitoring, real-time cost visibility, and automated safety alerts.

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         PHYSICAL LAYER (Sensing)                        │
│                                                                         │
│   [AC Mains Supply]                                                     │
│        │                                                                │
│        ├── SCT-013-050 CT Clamp ──► Analog Current Signal              │
│        └── ZMPT101B Voltage Sensor ──► Analog Voltage Signal           │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ Analog Waveforms
┌────────────────────────────────▼────────────────────────────────────────┐
│                        EDGE PROCESSING (ESP32)                          │
│                                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │ ADC Sampling │  │  RMS Calc.   │  │ Active Power │  │ kWh + Cost │ │
│  │ (12-bit, ADC1│  │  Irms, Vrms  │  │ P = avg(v×i) │  │ Estimation │ │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └─────┬──────┘ │
│         └─────────────────┴─────────────────┴────────────────┘        │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ Wi-Fi (HTTP/MQTT)
┌────────────────────────────────▼────────────────────────────────────────┐
│                         CLOUD & ALERT LAYER                             │
│                                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │  ThingSpeak  │  │    Blynk     │  │ Alert Engine │  │  CSV + PDF │ │
│  │  Dashboard   │  │  Mobile App  │  │ (Threshold   │  │  Logging   │ │
│  │  (Charts)    │  │  (Gauges)    │  │  Comparator) │  │  Reports   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

**Data Flow — Five Processing Stages:**

| Stage | Component | Operation | Output |
|:------|:----------|:----------|:-------|
| 1. Input | CT Clamp + Voltage Sensor | Sample AC waveforms | Raw ADC integers |
| 2. Compute | ESP32 (EmonLib) | RMS, Active Power, PF | Float values (W, V, A, PF) |
| 3. Accumulate | ESP32 (Timer-based) | Integrate P × Δt | kWh counter |
| 4. Transmit | ESP32 Wi-Fi | HTTP POST / MQTT Publish | JSON telemetry payload |
| 5. Visualize | ThingSpeak / Blynk | Cloud database + charts | Web + Mobile dashboards |

---

## ✨ Features

| Category | Feature |
|:---------|:--------|
| **Measurement** | Real-time RMS Voltage, RMS Current, Active Power (W), Apparent Power (VA), Power Factor |
| **Energy Tracking** | Cumulative daily, weekly, monthly kWh counter with non-volatile storage |
| **Cost Estimation** | Real-time electricity cost in local currency using configurable tiered tariff rates |
| **Safety Alerts** | Overcurrent detection with buzzer, LED, relay trip, and cloud push notifications |
| **Dashboard** | Live interactive charts on ThingSpeak and Blynk mobile app with gauge displays |
| **Data Logging** | Timestamped CSV telemetry log with all electrical parameters |
| **PDF Reports** | Python-generated weekly and monthly energy usage reports with usage graphs |
| **Virtual Simulation** | 100% Python software simulation — no hardware required for demonstration |
| **Multi-Tariff Support** | Configurable time-of-use (ToU) and tiered tariff pricing models |
| **OLED Display** | Local real-time readout at switchboard location (no internet dependency) |

---

## 🔌 Hardware Components

### Core Components (Option B — Recommended)

| Component | Model | Purpose | Approx. Cost |
|:----------|:------|:---------|:-------------|
| Microcontroller | ESP32 Dev Module | Edge processing + Wi-Fi | ₹350 / $4 |
| Current Sensor | ACS712-20A | Invasive analog current measurement | ₹80 / $1 |
| CT Current Clamp | SCT-013-050 | Non-invasive AC current sampling | ₹250 / $3 |
| Voltage Sensor | ZMPT101B | Isolated AC voltage sampling | ₹150 / $2 |
| Relay Module | 5V, 1-channel | Appliance ON/OFF control | ₹70 / $1 |
| OLED Display | SSD1306 0.96" I2C | Local real-time display | ₹150 / $2 |
| Buzzer | 5V Active | Audible overcurrent alarm | ₹20 / $0.25 |
| LED Indicators | 5mm Green + Red | Status and alert indicators | ₹10 / $0.10 |
| Power Supply | 5V/2A DC Adapter | Regulated power rail | ₹120 / $1.50 |

### Advanced Components (Option C — Extended)

| Component | Model | Purpose |
|:----------|:------|:--------|
| Precision ADC | ADS1115 (16-bit I2C) | High-accuracy analog sampling |
| Metrology Module | PZEM-004T-v3 | Integrated, isolated power measurement |
| RS-485 Module | MAX485 TTL Converter | Modbus RTU communication |

> For full component descriptions, wiring diagrams, and safety notes, see [docs/hardware_and_wiring.md](docs/hardware_and_wiring.md).

---

## 🛠️ Tech Stack

| Layer | Technology |
|:------|:-----------|
| Microcontroller | ESP32 (Espressif) with Arduino framework |
| Firmware Language | C++ (Arduino IDE / PlatformIO) |
| Simulation Language | Python 3.10+ |
| Cloud Dashboards | ThingSpeak, Blynk IoT |
| IoT Protocol | HTTP REST / MQTT (via PubSubClient) |
| Data Libraries | EmonLib (Arduino), Pandas, Matplotlib, NumPy |
| Reporting | Jinja2 (HTML templates), Matplotlib (charts) |
| Version Control | Git / GitHub |
| IDE | VS Code + Arduino IDE / PlatformIO |

---

## 📁 Folder Structure

```
Smart-Home-Energy-Monitoring-System/
│
├── arduino_code/               # ESP32/Arduino firmware (.ino) for hardware deployment
│   └── arduino_code.ino        # Main firmware file (sensor reading, Wi-Fi, alerts)
│
├── python_simulation/          # Virtual simulation replicating ESP32 behavior in Python
│   └── (simulation scripts — added in Part 2)
│
├── dashboard/                  # Cloud dashboard configuration files
│   └── (ThingSpeak channel config, Blynk templates — added in Part 2)
│
├── data/                       # CSV telemetry log files (auto-generated at runtime)
│   └── energy_log.csv          # Timestamped sensor + energy + cost records
│
├── outputs/                    # Generated chart images and simulation output files
│   └── (Matplotlib charts, simulation console logs — added in Part 2)
│
├── images/                     # Proof screenshots for README and GitHub showcase
│   └── (circuit diagram, dashboard, serial monitor, alert screenshots)
│
├── circuit_diagram/            # Circuit schematic files (Fritzing, PDF, or text-based)
│   └── (wiring schematics — added in Part 2)
│
├── reports/                    # Auto-generated PDF/HTML energy usage reports
│   └── (weekly + monthly reports — added in Part 2)
│
├── docs/                       # Comprehensive documentation files
│   ├── project_explanation.md  # Deep dive: explanation, industry relevance, tech stack
│   ├── hardware_and_wiring.md  # Component specs, pinout tables, safety notes
│   ├── implementation_phases.md# 10-phase project roadmap
│   ├── github_strategy.md      # Commit plan, topics, and screenshots checklist
│   └── interview_prep.md       # 10 professional Q&As for placement interviews
│
├── README.md                   # Root documentation (this file) — GitHub landing page
├── requirements.txt            # Python dependency list (pip install -r requirements.txt)
└── main.py                     # Python simulation entry point
```

---

## ⚙️ Setup Instructions

### Option A: Python Virtual Simulation (No Hardware Required)

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/smart-home-energy-monitoring-system.git
cd smart-home-energy-monitoring-system

# 2. Create and activate a Python virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Run the simulation
python main.py
```

### Option B: ESP32 Hardware Deployment

**Prerequisites:**
- Arduino IDE (v2.x) or VS Code + PlatformIO
- ESP32 Board Core (by Espressif Systems)
- CP210x or CH340 USB drivers for your ESP32 board

**Steps:**
1. Install the following Arduino libraries via Library Manager:
   - `EmonLib` (by OpenEnergyMonitor)
   - `Adafruit_SSD1306`
   - `PubSubClient` (for MQTT)
   - `BlynkSimpleEsp32` (if using Blynk)
2. Open `arduino_code/arduino_code.ino` in the Arduino IDE.
3. Configure your Wi-Fi credentials, API keys, and calibration constants in `arduino_code/config.h` (created in Part 2).
4. Select the correct board: **Tools → Board → ESP32 Dev Module**.
5. Select the correct COM port.
6. Click **Upload** and open the **Serial Monitor** at 115200 baud.

---

## ▶️ How to Run

### Python Simulation
```bash
python main.py
```
**Expected output:**
```
[2026-06-11 08:30:01] Vrms: 231.4 V | Irms: 1.85 A | Active Power: 421.3 W | PF: 0.98
[2026-06-11 08:30:01] Energy: 0.117 kWh | Cost: ₹0.35
[2026-06-11 08:30:02] [CLOUD] Data published to ThingSpeak ✓
[2026-06-11 08:30:02] [LOG] Data written to data/energy_log.csv ✓
```

### Hardware (ESP32 Serial Monitor at 115200 baud)
```
Connecting to Wi-Fi......OK (IP: 192.168.1.104)
Vrms: 229.8 V  |  Irms: 1.42 A  |  P: 318.4 W  |  PF: 0.97
Energy: 0.089 kWh  |  Cost: ₹0.27
[ThingSpeak] POST OK — HTTP 200
```

---

## 📊 Dashboard Preview

> *The following screenshots will be added after hardware/simulation deployment in Part 2.*

| View | Description |
|:-----|:------------|
| `images/proof_cloud_dashboard.png` | Live ThingSpeak channel with Active Power chart and Energy counter |
| `images/proof_blynk_mobile.png` | Blynk mobile app showing gauges for Voltage, Current, Power |
| `images/proof_alert_notification.png` | Push notification alert for overcurrent detection |

---

## 📈 Sample Output

### CSV Log (`data/energy_log.csv`)
```csv
Timestamp,Vrms_V,Irms_A,ActivePower_W,ApparentPower_VA,PowerFactor,Energy_kWh,EstCost_INR
2026-06-11 08:00:00,230.4,1.42,318.3,327.2,0.97,0.0884,0.27
2026-06-11 08:00:15,231.1,1.45,324.1,335.1,0.97,0.0897,0.27
2026-06-11 08:00:30,229.8,1.41,316.2,324.2,0.97,0.0906,0.27
2026-06-11 08:00:45,230.7,2.10,471.5,484.5,0.97,0.0937,0.28  ← Fan turned on
2026-06-11 08:01:00,230.2,2.11,472.8,485.7,0.97,0.0968,0.29
```

### Alert Log
```
[ALERT] 2026-06-11 22:15:03 — OVERCURRENT DETECTED!
  Irms: 12.4 A (Threshold: 10.0 A)
  Action: Relay TRIPPED — Load disconnected
  Notification: Email sent to user@example.com
  Notification: Push alert sent to Blynk app
  System: Awaiting manual reset
```

---

## 🖼️ Screenshots

> *Will be populated during Part 2 (Implementation) with actual capture images.*

| Screenshot | File | Description |
|:-----------|:-----|:------------|
| Folder Structure | `images/proof_folder_structure.png` | VS Code workspace layout |
| Circuit Diagram | `images/proof_circuit_diagram.png` | ESP32 + sensor wiring schematic |
| Serial Monitor | `images/proof_serial_monitor.png` | Live hardware readings |
| Simulation CLI | `images/proof_simulation_cli.png` | Python simulation output |
| Cloud Dashboard | `images/proof_cloud_dashboard.png` | ThingSpeak live charts |
| Alert Notification | `images/proof_alert_notification.png` | Email/push notification |
| CSV Log | `images/proof_csv_log.png` | Telemetry data log |
| PDF Report | `images/proof_pdf_report.png` | Weekly energy usage report |
| GitHub Preview | `images/proof_github_repo.png` | Repository landing page |

---

## 🏭 Industry Relevance

This project demonstrates competencies directly applicable to several growing industries:

| Industry | Application | Market Size (2025 est.) |
|:---------|:------------|:------------------------|
| **Smart Home Automation** | Per-room energy monitoring, intelligent scheduling | USD 135 Billion |
| **Smart Metering / Utilities** | Advanced Metering Infrastructure (AMI) rollouts | USD 28 Billion |
| **Building Energy Management (BMS)** | HVAC sub-metering, carbon reporting | USD 11 Billion |
| **Industrial IoT (IIoT)** | Motor health monitoring, power factor correction | USD 225 Billion |
| **Solar Energy** | Self-consumption optimization, net-metering | USD 373 Billion |
| **EV Charging Infrastructure** | Load balancing, demand forecasting | USD 42 Billion |

**Key Technical Skills Demonstrated:**
- Embedded systems programming (ESP32, C++)
- Analog signal processing (RMS calculation, AC sampling)
- IoT cloud integration (HTTP/MQTT, REST APIs)
- Data engineering (CSV logging, Pandas analysis)
- Dashboard development (ThingSpeak, Blynk)
- Safety-critical system design (fail-safe relay, hysteresis)

---

## 🔮 Future Improvements

1. **Non-Intrusive Load Monitoring (NILM):** Identify individual appliances from a single-point energy signal using machine learning models.
2. **TinyML Anomaly Detection:** Deploy a TensorFlow Lite model on the ESP32 to detect abnormal consumption patterns entirely at the edge.
3. **Predictive Maintenance:** Alert users when an appliance begins drawing 15–20% more power than its historical baseline — indicating impending failure.
4. **Solar PV Integration:** Add a second monitoring channel to track rooftop solar generation and calculate net energy balance.
5. **Three-Phase Monitoring:** Extend the system to monitor industrial three-phase AC supply with three CT clamps and a three-phase metrology IC.
6. **Voice Assistant Integration:** Connect to Amazon Alexa / Google Home to answer queries like *"How much energy has the AC consumed today?"*
7. **Blockchain-Based Metering:** Use a distributed ledger to create tamper-proof energy records for peer-to-peer energy trading.

---

## 📚 Documentation

| Document | Description |
|:---------|:------------|
| [Project Explanation](docs/project_explanation.md) | Detailed explanation, industry relevance, and tech stack analysis |
| [Hardware & Wiring](docs/hardware_and_wiring.md) | Component specs, pinout tables, circuit connections, safety notes |
| [Implementation Phases](docs/implementation_phases.md) | 10-phase project roadmap with tasks, outputs, and common mistakes |
| [GitHub Strategy](docs/github_strategy.md) | Commit plan, topics, screenshot checklist |
| [Interview Preparation](docs/interview_prep.md) | 10 professional Q&As for placements and viva-voce |

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

```
MIT License

Copyright (c) 2026 Smart Home Energy Monitoring System

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

<div align="center">

Made with ❤️ as an IoT Course Project | Part 1 of 2 — Documentation Complete

⭐ *If this project helped you, consider starring the repository!* ⭐

</div>
