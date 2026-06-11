# Arduino / ESP32 Firmware — Flashing Guide

## Prerequisites

### Software
| Tool | Version | Download |
|:-----|:--------|:---------|
| Arduino IDE | 2.x (recommended) | https://www.arduino.cc/en/software |
| ESP32 Board Core | ≥ 2.0.11 (Espressif Systems) | Via Arduino IDE Board Manager |
| CP210x USB Driver | Latest | https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers |

### Arduino Libraries (install via Library Manager)
| Library | Author | Purpose |
|:--------|:-------|:--------|
| `PubSubClient` | Nick O'Leary | MQTT client |
| `ArduinoJson` | Benoit Blanchon | JSON serialization |
| `Adafruit SSD1306` | Adafruit | OLED driver |
| `Adafruit GFX Library` | Adafruit | Graphics primitives |
| `Adafruit ADS1X15` | Adafruit | ADS1115 ADC driver |
| `PZEM-004T-v30` | Jakub Mandula | PZEM metrology module |
| `EmonLib` | OpenEnergyMonitor | RMS energy monitoring helpers |

---

## Step-by-Step Flashing Instructions

### Step 1 — Install ESP32 Board Core
1. Open Arduino IDE → **File → Preferences**
2. In "Additional Board Manager URLs", add:
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
3. Go to **Tools → Board → Boards Manager**
4. Search `esp32` → Install **"esp32 by Espressif Systems"** (v2.x)

### Step 2 — Configure Credentials
> ⚠️ **IMPORTANT:** Never commit real credentials to GitHub!

Create a `secrets.h` file in `arduino_code/` (already in `.gitignore`):
```cpp
// arduino_code/secrets.h  ← DO NOT COMMIT THIS FILE
#define WIFI_SSID      "YourActualWiFiName"
#define WIFI_PASSWORD  "YourActualWiFiPass"
#define MQTT_BROKER_IP "192.168.1.100"
```
Then `#include "secrets.h"` at the top of `main.cpp` and remove the hardcoded values.

### Step 3 — Select Board Settings
Go to **Tools** and configure:
| Setting | Value |
|:--------|:------|
| Board | ESP32 Dev Module |
| Upload Speed | 921600 |
| CPU Frequency | 240 MHz (WiFi/BT) |
| Flash Frequency | 80 MHz |
| Flash Mode | QIO |
| Flash Size | 4MB (32Mb) |
| Partition Scheme | Default 4MB with spiffs |
| Port | COM# (check Device Manager on Windows) |

### Step 4 — Upload Firmware
1. Hold the **BOOT** button on your ESP32.
2. Click **Upload (→)** in Arduino IDE.
3. Release BOOT when you see `Connecting......____`
4. Wait for `Done uploading.`

### Step 5 — Verify Operation
1. Open **Tools → Serial Monitor**
2. Set baud rate to **115200**
3. Press the **EN (Reset)** button on the ESP32
4. You should see:
   ```
   ===== Smart Home Energy Monitor — ESP32 =====
   Firmware v2.0.0 | Initialising...
   [OLED] Initialised OK
   [ADS1115] Initialised OK
   [NVS] Restored energy: 0.0000 kWh
   [WiFi] Connecting to 'YourSSID'.......... Connected! IP: 192.168.1.104
   [MQTT] Connecting to broker 192.168.1.100:1883... Connected!
   [OTA] Ready. Hostname: energy-monitor-esp32
   [BOOT] Initialisation complete. Entering main loop.
   ```

---

## OTA (Wireless) Updates

After the first wired flash, you can update wirelessly:
1. Ensure the ESP32 is powered and connected to Wi-Fi.
2. In Arduino IDE → **Tools → Port → Network Ports** → select `energy-monitor-esp32`.
3. Click Upload normally.
4. Enter the OTA password: `energy_ota_pass`

---

## Troubleshooting

| Problem | Cause | Solution |
|:--------|:------|:---------|
| `Failed to connect to ESP32` | Boot mode not triggered | Hold BOOT button during upload |
| `A fatal error occurred: Failed to write` | Wrong flash settings | Ensure Flash Size = 4MB |
| `PZEM: No valid data` | UART wiring wrong | Check GPIO16/17 connections |
| OLED blank | I2C address mismatch | Try address `0x3D` instead of `0x3C` |
| `MQTT: Failed (rc=-2)` | Broker unreachable | Check broker IP and port |
| Readings always 0 | Sensor not powered | Check 5V supply to ACS712/ZMPT101B |

---

## Library Dependencies Tree
```
main.cpp
├── WiFi.h              (ESP32 built-in)
├── PubSubClient.h      (install via Library Manager)
├── ArduinoOTA.h        (ESP32 built-in)
├── Preferences.h       (ESP32 built-in — NVS)
├── Wire.h              (ESP32 built-in — I2C)
├── Adafruit_GFX.h      (install via Library Manager)
├── Adafruit_SSD1306.h  (install via Library Manager)
├── Adafruit_ADS1X15.h  (install via Library Manager)
├── PZEM004Tv30.h       (install via Library Manager)
└── ArduinoJson.h       (install via Library Manager)
```
