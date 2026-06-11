# 10-Phase Project Implementation Guide

This document outlines the step-by-step roadmap for building the **Smart Home Energy Monitoring System**. Each phase includes its primary objective, actionable tasks, expected outputs, and common implementation mistakes.

---

## Phase 1: Environment Setup

### Objective
Configure the local software workspace, compiler, libraries, virtual environment, and dependency packages for both embedded development and simulation.

### Tasks
1.  **IDE Setup:** Install VS Code and the Arduino IDE (or PlatformIO extension inside VS Code).
2.  **Board Core Installation:** Add the ESP32 Board Manager URL to the Arduino IDE and download the ESP32 package (by Espressif Systems).
3.  **Library Installation:** Download required Arduino libraries via the Library Manager:
    *   `EmonLib` (Energy Monitoring Library)
    *   `LiquidCrystal_I2C` or `Adafruit_SSD1306` (Display libraries)
    *   `PubSubClient` (MQTT) or `Blynk`
    *   `PZEM004Tv30` (if using PZEM sensor)
4.  **Python Environment:** Install Python (v3.10+). Create a virtual environment (`python -m venv venv`) and activate it.
5.  **Dependencies:** Install dependencies via `pip install -r requirements.txt`.

### Expected Output
- Compiling an empty sketch in Arduino IDE targeting "ESP32 Dev Module" succeeds.
- Python environment is active and running `python main.py` prints the placeholder output.

### Common Mistakes
*   **Wrong ESP32 Board Core:** Installing older community cores that lack support for specific pin functions or newer ESP32 variants.
*   **Python Virtual Environment Missed:** Installing python packages globally, which can lead to conflicts.
*   **Missing COM Port Drivers:** Forgetting to install CP210x or CH340 USB-to-UART bridge drivers, preventing the computer from flashing code to the board.

---

## Phase 2: Sensor Setup

### Objective
Connect and verify the hardware current/voltage sensors (or configure the Python simulation sensors) to acquire raw input signals.

### Tasks
1.  **Hardware Connection:** Connect the ACS712 current sensor (analog VCC, GND, OUT) to GPIO35 and ZMPT101B voltage sensor to GPIO34.
2.  **Analog Resolution Config:** Configure the ESP32 ADC resolution to 12-bit (0 - 4095 range) and set input attenuation (e.g. `analogSetAttenuation(ADC_11db)`).
3.  **Basic Read Script:** Write a simple test sketch to read analog raw ADC values continuously and print them to the Serial Plotter.
4.  **Simulation Configuration:** For virtual simulation, define range boundaries (e.g., simulated AC current range 0A - 15A, AC voltage 110V - 240V).

### Expected Output
- Serial Plotter shows a sinusoidal wave matching the AC supply frequency (50/60 Hz) when mains or AC wall transformer output is connected.

### Common Mistakes
*   **ESP32 ADC Non-Linearity:** Expecting a perfectly linear scale from the ESP32 built-in ADC. Values close to 0V and 3.3V compress, requiring calibration.
*   **Sensor VCC mismatch:** Connecting 5V sensors (like ACS712) directly to ESP32 inputs without checking if output signals exceed 3.3V (can damage pins).
*   **Clamping both wires:** Clamping an SCT-013 CT clamp around both the Hot and Neutral wires simultaneously. Their magnetic fields cancel out, resulting in a zero reading.

---

## Phase 3: Data Collection

### Objective
Sample analog signals at high frequencies and calculate root-mean-square (RMS) values to convert raw signals into meaningful electrical quantities.

### Tasks
1.  **Waveform Sampling:** Implement a sampling loop over a fixed time frame (e.g., 20 milliseconds, matching one full 50Hz AC cycle) to collect multiple readings.
2.  **DC Bias Removal:** Calculate and subtract the DC offset (nominally $V_{cc}/2$, or 1.65V for 3.3V systems) from the raw samples to isolate the AC component.
3.  **RMS Current Calculation:** Square each current sample, average the squares over the sampling period, and take the square root. Multiply by the calibration coefficient.
4.  **RMS Voltage Calculation:** Perform the same RMS calculation loop for the voltage channel.

### Expected Output
- Clean numeric readouts of $V_{rms}$ (e.g., 230.5V) and $I_{rms}$ (e.g., 1.45A) printed on the Serial Monitor every 1–2 seconds.

### Common Mistakes
*   **Insufficient Sampling Frequency:** Sampling too slowly, which violates the Nyquist rate and fails to accurately reconstruct the AC waveform.
*   **Integer Division Errors:** Performing calculations inside loops using standard integer types, which truncates values to zero. Ensure `float` types are used.

---

## Phase 4: Power Calculation

### Objective
Calculate Active Power (Real Power), Apparent Power, and Power Factor of the system.

### Tasks
1.  **Apparent Power ($S$):** Calculate the product of RMS voltage and RMS current:
    $$S = V_{rms} \times I_{rms}$$ (measured in Volt-Amperes, VA).
2.  **Active Power ($P$):** Calculate instantaneous power by multiplying voltage and current samples at each step, summing these products over the cycle, and dividing by the sample count:
    $$P = \frac{1}{N} \sum_{k=1}^{N} (v_k \times i_k)$$ (measured in Watts, W).
3.  **Power Factor ($PF$):** Calculate the ratio of Active Power to Apparent Power:
    $$PF = \frac{P}{S}$$
4.  **Verification:** Implement these mathematical formulas in both ESP32 C++ code and Python simulation files.

### Expected Output
- Real-time output: Active Power ($P$), Apparent Power ($S$), and Power Factor ($PF$) values updated on the Serial Monitor.

### Common Mistakes
*   **Phase Shift Issues:** Forgetting that analog sensors introduce phase shifts. If the voltage and current waveforms are not perfectly synchronized, the calculated Power Factor will be inaccurate.
*   **Conflating Apparent & Active Power:** Treating $P = V_{rms} \times I_{rms}$ as active power. This only holds true for purely resistive loads ($PF=1$). For inductive or capacitive loads, it calculates Apparent Power.

---

## Phase 5: Energy Consumption Calculation

### Objective
Integrate real-time Active Power over time to calculate cumulative energy consumption in kilowatt-hours (kWh).

### Tasks
1.  **Integration Logic:** Track the elapsed time ($\Delta t$) between consecutive power readings using the `millis()` function.
2.  **Watt-Hour Accumulation:** Multiply Active Power ($P$) by the elapsed time ($\Delta t$) and add it to a running sum:
    $$E_{accumulated} = E_{accumulated} + \left( P \times \frac{\Delta t}{3.6 \times 10^6} \right) \text{ kWh}$$
3.  **Non-Volatile Storage:** Save the accumulated energy value to the ESP32's non-volatile EEPROM/Preferences memory at regular intervals (e.g., every 5 minutes) to protect against power outages.

### Expected Output
- A continuously incrementing energy consumption counter (kWh) displayed locally on the LCD and output in simulation logs.

### Common Mistakes
*   **Variable Overflow:** Using low-precision data types that roll over or lose precision over long intervals. Use `double` precision variables.
*   **EEPROM wear-out:** Writing to EEPROM inside the main loop (every second). ESP32 flash cells endure around 100,000 write cycles. Writing too often will damage the memory cells.

---

## Phase 6: Cost Estimation

### Objective
Apply regional utility billing tariffs to convert energy consumption (kWh) into cost estimates, incorporating tiered pricing and Time-of-Use (ToU) logic.

### Tasks
1.  **Tariff Matrix definition:** Establish tariff rates. Implement a standard rate (e.g., $0.15 per kWh) or a tiered structure:
    *   First 100 kWh: $0.10/kWh
    *   Next 200 kWh: $0.15/kWh
    *   Above 300 kWh: $0.22/kWh
2.  **ToU Implementation (Optional/Advanced):** Interface with an NTP server to check the time of day. Apply higher peak rates during high-demand hours and lower rates off-peak.
3.  **Cost Calculator:** Multiply the current kWh bucket by the corresponding tariff rate inside the main processing loop.

### Expected Output
- Accurate calculation of estimated cost in real-time, displayed as currency (e.g., `$14.32` or `₹1250.00`).

### Common Mistakes
*   **Static Calculations:** Relying on a single static price variable that cannot adapt to complex regional pricing tiers.
*   **Timezone Discrepancies:** Failing to adjust NTP server time to local timezone offsets, leading to incorrect peak rate applications.

---

## Phase 7: Dashboard Integration

### Objective
Establish internet connectivity to transmit telemetry from the ESP32 or simulation script to cloud dashboards (ThingSpeak or Blynk) for visualization.

### Tasks
1.  **Wi-Fi Config:** Initialize the ESP32 Wi-Fi module in Station Mode (`WiFi.begin(SSID, PASSWORD)`).
2.  **Cloud Channel Configuration:** Create a channel on ThingSpeak. Configure fields for Voltage, Current, Active Power, and Cumulative Energy.
3.  **API Integration:** Write an HTTP POST request structure or import the ThingSpeak library.
4.  **Transmission Timer:** Implement a non-blocking transmission timer using `millis()`. Publish data updates at regular intervals (e.g., every 15 seconds for ThingSpeak Free tier).

### Expected Output
- Live graphs on the cloud dashboard updating with sensor values, accessible from any web browser or mobile app.

### Common Mistakes
*   **Blocking Delays:** Using `delay(15000)` to throttle updates. This halts all sensor sampling and calculations during the delay period. Use non-blocking timers instead.
*   **Exceeding API limits:** Attempting to publish data faster than the cloud provider allows (e.g., ThingSpeak limits free accounts to one post every 15 seconds). This results in dropped packets.

---

## Phase 8: Alert Generation

### Objective
Build an logic engine that compares measurements against safety thresholds and sends notifications via local indicators or cloud alert pipelines.

### Tasks
1.  **Local Threshold Checking:** Compare current values ($I_{rms}$) against a maximum safety rating (e.g., 10A).
2.  **Local Indicator Actuation:** Drive the physical buzzer and Red LED HIGH when a threshold is breached.
3.  **Relay Fail-Safe:** Trigger the relay to disconnect load power when an overcurrent event is detected.
4.  **Cloud Notifications:** Set up ThingSpeak React alerts, Webhooks, or Blynk Push Notifications to send emails or SMS alerts when safety boundaries are crossed.

### Expected Output
- Instant local alarm activation (buzzer/LED) and an email/SMS alert sent within seconds of an overcurrent trigger.

### Common Mistakes
*   **Threshold Bounce / Chatter:** Triggering notifications repeatedly due to minor signal noise near the threshold value. Implement **hysteresis** or a cool-down delay between notifications.
*   **Unsafe Relay Disconnections:** Attempting to switch high currents with undersized relays, which can cause contact welding.

---

## Phase 9: Data Logging

### Objective
Implement a local data logging system using CSV files (on the Python simulation side) and secure flash storage (on the ESP32 side) to enable offline analytics.

### Tasks
1.  **CSV Setup:** Define a structured log schema: `Timestamp, Voltage, Current, Active_Power, Energy_kWh, Est_Cost`.
2.  **Python File Logging:** Open a local CSV file in append mode. Write data records at regular intervals.
3.  **ESP32 SD Card Interfacing (Optional):** Integrate an SPI SD card module. Log sensor data locally to check for offline performance.
4.  **Data Graphing Script:** Write a short Python utility to parse the CSV logs and generate energy profile charts.

### Expected Output
- A `data/energy_log.csv` file populated with sequential timestamped telemetry entries.
- Static PNG plots of energy profiles generated in the `outputs/` folder.

### Common Mistakes
*   **File Handle Issues:** Keeping files open continuously, which can corrupt data in the event of an abrupt power loss. Open, write, and close files quickly.
*   **Memory exhaustion:** Accumulating data arrays in RAM instead of writing them directly to storage.

---

## Phase 10: GitHub Upload

### Objective
Package the workspace professionally and push the codebase to GitHub to establish a clean proof-of-work portfolio.

### Tasks
1.  **File Cleanup:** Ensure no credentials or Wi-Fi passwords are hardcoded. Use `secrets.h` templates or environment variables.
2.  **Gitignore Configuration:** Create a `.gitignore` file to exclude temporary IDE folders, Python virtual environments, and configuration secrets.
3.  **Commit Roadmap:** Initialize git locally and commit changes in logical steps with descriptive commit messages.
4.  **Repository Setup:** Create a public repository on GitHub, link the local repository, and push the main branch.

### Expected Output
- A public GitHub repository featuring a clean folder structure, detailed documentation files in `docs/`, and a comprehensive README.md.

### Common Mistakes
*   **Exposing Secrets:** Accidental upload of Wi-Fi credentials or Cloud API keys to a public repository.
*   **Monolithic commits:** Committing the entire project in a single "initial commit" instead of logical, incremental stages.
