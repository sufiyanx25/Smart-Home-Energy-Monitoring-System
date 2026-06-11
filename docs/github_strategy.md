# GitHub Strategy & Verification Checklist

This document outlines the strategy for hosting the **Smart Home Energy Monitoring System** on GitHub as a high-quality portfolio piece, and details the proof-of-work screenshots checklist required to validate the project.

---

## 1. GitHub Repository Strategy

### Repository Naming & Description
*   **Repository Name:** `smart-home-energy-monitoring-system` (all lowercase, hyphenated, descriptive, and SEO-friendly).
*   **Repository Description:**
    > "An IoT-enabled energy monitoring system using an ESP32 and Python virtual simulation. Features real-time AC voltage/current sampling, power factor calculations, cost estimation, cloud dashboards (ThingSpeak/Blynk), overcurrent fail-safe alerts, and local CSV logging."
*   **Repository Visibility:** Public
*   **Add README:** No (we will push our custom README.md from the local workspace).
*   **Add .gitignore:** Yes (select the template for `Arduino` or `Python`, and customize it).
*   **License:** MIT License (allows open collaboration and showcases professional code handling).

---

### GitHub Tags & Topics (Enhances Discoverability)
Add the following topics to your repository settings page:
`iot`, `esp32`, `energy-monitoring`, `smart-home`, `arduino`, `python-simulation`, `thingspeak`, `blynk`, `mqtt`, `embedded-systems`, `sensors`, `cost-estimation`, `proof-of-work`, `student-project`.

---

### Commit Roadmap & Commits Pattern
To demonstrate structured, professional engineering workflows, avoid pushing your entire project in a single commit. Use this 7-step commit sequence:

```
[Init Project] ---> [Add Schema] ---> [Add Firmware] ---> [Add Simulation] ---> [Add Alerts] ---> [Add Reports] ---> [Update Docs]
```

#### Commit Plan
1.  **Commit 1: Repository Initialization & Folder Structure**
    *   *Commit Message:* `chore: initialize repository and set up directory structure`
    *   *Files Added:* Placeholder folders, `requirements.txt`, `.gitignore`, and initial markdown docs in `docs/`.
2.  **Commit 2: Hardware Wiring Documentation**
    *   *Commit Message:* `docs: add detailed circuit schematic and safety wiring guide`
    *   *Files Added:* `docs/hardware_and_wiring.md` updates, circuit diagrams.
3.  **Commit 3: ESP32 Hardware Firmware (Part 2)**
    *   *Commit Message:* `feat(firmware): implement AC RMS sampling and power calculations`
    *   *Files Added:* `arduino_code/arduino_code.ino` (firmware logic, sensor drivers).
4.  **Commit 4: Python Simulation Engine (Part 2)**
    *   *Commit Message:* `feat(simulation): add virtual sensor generator and calculations`
    *   *Files Added:* `main.py`, simulation helper classes.
5.  **Commit 5: Cloud Dashboard & IoT Integrations (Part 2)**
    *   *Commit Message:* `feat(iot): integrate ThingSpeak/Blynk API and MQTT publisher`
    *   *Files Added:* IoT clients in firmware and simulation.
6.  **Commit 6: Alert Engine & Fail-Safe Interlock (Part 2)**
    *   *Commit Message:* `feat(alerts): add buzzer, red LED, and relay overcurrent cut-off`
    *   *Files Added:* Alert control logic, safety interrupts.
7.  **Commit 7: Data Logging & Report Generator (Part 2)**
    *   *Commit Message:* `feat(logging): log telemetry to CSV and add PDF report generator`
    *   *Files Added:* CSV helpers, Jinja2/Matplotlib reporting scripts.
8.  **Commit 8: Final Polish & Comprehensive README**
    *   *Commit Message:* `docs: finalize README.md with screenshots and user guides`
    *   *Files Added:* Root `README.md` and screenshot assets in `images/`.

---

## 2. Proof-of-Work Verification Checklist

To validate your project for evaluators, recruiters, or course instructors, you must capture visual proof of each component. Save these screenshots in your local `images/` directory and reference them in your root `README.md`.

### Mandatory Proof Screenshots

#### 1. Workspace Folder Structure
*   **What to capture:** A screenshot of your VS Code file explorer pane showing all folders (`arduino_code/`, `python_simulation/`, `docs/`, `dashboard/`, etc.) expanded to prove clean organization.
*   **Filename:** `images/proof_folder_structure.png`

#### 2. Hardware Circuit Diagram / Schematic
*   **What to capture:** A schematic image designed in Fritzing, Tinkercad, or EasyEDA showing all connections (ESP32, SCT-013, ZMPT101B, OLED, Relay, Buzzer, LEDs).
*   **Filename:** `images/proof_circuit_diagram.png`

#### 3. Local Hardware Test (Serial Monitor)
*   **What to capture:** The Arduino IDE Serial Monitor output showing the raw readings:
    `Vrms: 231.2 V | Irms: 1.42 A | Active Power: 318.4 W | PF: 0.97`
*   **Filename:** `images/proof_serial_monitor.png`

#### 4. Simulated Energy Output
*   **What to capture:** Running `main.py` in the terminal and capturing the CLI output of simulated current, voltage, active power, and accumulated cost logs.
*   **Filename:** `images/proof_simulation_cli.png`

#### 5. Cloud Dashboard Charts (ThingSpeak / Blynk)
*   **What to capture:** The ThingSpeak or Blynk channel view in a web browser showing real-time updating line charts for Active Power, Daily kWh, and estimated costs.
*   **Filename:** `images/proof_cloud_dashboard.png`

#### 6. High-Consumption / Overcurrent Alert
*   **What to capture:** A screenshot of the alert notification on your phone or email client (e.g., "WARNING: Overcurrent detected on Phase 1! Current: 12.4A. Disconnecting load via relay...").
*   **Filename:** `images/proof_alert_notification.png`

#### 7. Local CSV Telemetry Log
*   **What to capture:** The CSV file (`data/energy_log.csv`) opened in Excel or VS Code, showing neatly structured time-series rows.
*   **Filename:** `images/proof_csv_log.png`

#### 8. PDF Energy Usage Report
*   **What to capture:** The PDF or PNG chart generated by the Python report utility, showing weekly appliance breakdowns and peak-hour consumption.
*   **Filename:** `images/proof_pdf_report.png`

#### 9. Live GitHub Repository Preview
*   **What to capture:** The landing page of your public GitHub repository, showcasing the repo description, badges, topics list, and a clean README layout.
*   **Filename:** `images/proof_github_repo.png`
