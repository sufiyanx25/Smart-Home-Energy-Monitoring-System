/**
 * ============================================================
 * Smart Home Energy Monitoring System — ESP32 Firmware
 * File:    main.cpp
 * Author:  IoT Course Project (Student Portfolio)
 * Version: 2.0.0
 * Target:  ESP32 Dev Module (ESP-WROOM-32)
 * IDE:     Arduino IDE 2.x / PlatformIO
 * ============================================================
 *
 * FEATURES:
 *   - Dual-channel AC energy measurement via ACS712 + ZMPT101B
 *   - High-precision measurement via PZEM-004T-v3 (UART/Modbus)
 *   - 16-bit ADC precision using ADS1115 over I2C
 *   - RMS Voltage, RMS Current, Active Power, Power Factor, kWh
 *   - Cost estimation with tiered Indian electricity tariff (₹/kWh)
 *   - MQTT JSON telemetry to broker (home/energy/node1/c1)
 *   - Wi-Fi Station mode with robust auto-reconnect watchdog
 *   - OTA (Over-The-Air) firmware update via Arduino OTA
 *   - NVS (Non-Volatile Storage) for calibration constants and
 *     accumulated kWh across power cycles
 *   - SSD1306 OLED local display (I2C)
 *   - Active buzzer & RGB LED indicators
 *   - Relay-based load cut-off on overcurrent detection
 *
 * WIRING SUMMARY (see docs/hardware_and_wiring.md for full tables):
 *   ACS712 OUT      → GPIO35 (ADC1_CH7)
 *   ZMPT101B OUT    → GPIO34 (ADC1_CH6)
 *   ADS1115 SDA     → GPIO21
 *   ADS1115 SCL     → GPIO22
 *   PZEM-004T RX    → GPIO17 (UART2 TX)
 *   PZEM-004T TX    → GPIO16 (UART2 RX)
 *   OLED SDA        → GPIO21
 *   OLED SCL        → GPIO22
 *   RELAY IN        → GPIO25 (Active LOW)
 *   BUZZER          → GPIO26
 *   LED GREEN       → GPIO18
 *   LED RED         → GPIO19
 * ============================================================
 */

// ─────────────────────────────────────────────────────────────
// LIBRARY INCLUDES
// ─────────────────────────────────────────────────────────────
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClient.h>
#include <PubSubClient.h>           // MQTT client
#include <ArduinoOTA.h>             // Over-The-Air updates
#include <Preferences.h>            // NVS (Non-Volatile Storage)
#include <Wire.h>                   // I2C bus (OLED + ADS1115)
#include <Adafruit_GFX.h>          // OLED graphics base
#include <Adafruit_SSD1306.h>      // SSD1306 OLED driver
#include <Adafruit_ADS1X15.h>      // ADS1115 16-bit ADC
#include <PZEM004Tv30.h>           // PZEM-004T metrology module
#include <ArduinoJson.h>            // JSON payload construction

// ─────────────────────────────────────────────────────────────
// USER CONFIGURATION  ← EDIT THESE BEFORE FLASHING
// ─────────────────────────────────────────────────────────────
// Wi-Fi credentials — NEVER commit real values; use secrets.h
#define WIFI_SSID         "YOUR_WIFI_SSID"
#define WIFI_PASSWORD     "YOUR_WIFI_PASSWORD"

// MQTT broker settings
#define MQTT_BROKER_IP    "192.168.1.100"   // IP of your MQTT broker
#define MQTT_PORT         1883
#define MQTT_CLIENT_ID    "esp32_energy_node1"
#define MQTT_TOPIC        "home/energy/node1/c1"
#define MQTT_STATUS_TOPIC "home/energy/node1/status"

// Electricity cost settings (Indian tiered tariff)
#define TARIFF_SLAB1_KWH  100.0f   // First 100 kWh
#define TARIFF_SLAB1_RATE 3.00f    // ₹ 3.00 per kWh
#define TARIFF_SLAB2_KWH  300.0f   // Next 200 kWh
#define TARIFF_SLAB2_RATE 5.00f    // ₹ 5.00 per kWh
#define TARIFF_SLAB3_RATE 7.00f    // ₹ 7.00 per kWh above 300

// Safety thresholds
#define OVERCURRENT_THRESHOLD_A 10.0f   // Amps — trip relay above this
#define OVERVOLTAGE_THRESHOLD_V 260.0f  // Volts — alert above this
#define UNDERCOLTAGE_THRESHOLD_V 180.0f // Volts — alert below this

// Calibration constants (adjust after physical calibration)
#define VCAL              234.26f   // Voltage calibration ratio
#define ICAL              60.606f   // Current calibration ratio
#define PHASE_SHIFT       1.7f      // Phase correction (degrees)

// ADC / Sampling config
#define ADC_SAMPLES       1480      // Samples per RMS calculation cycle
#define ADC_RESOLUTION    4096.0f   // 12-bit ESP32 ADC
#define ADC_VREF          3.3f      // ESP32 ADC reference voltage

// GPIO Pin assignments
#define PIN_CURRENT_ADC   35        // ACS712 analog output
#define PIN_VOLTAGE_ADC   34        // ZMPT101B analog output
#define PIN_RELAY         25        // Relay control (active LOW)
#define PIN_BUZZER        26        // Active buzzer
#define PIN_LED_GREEN     18        // Green status LED
#define PIN_LED_RED       19        // Red alert LED

// OLED Display dimensions
#define OLED_WIDTH        128
#define OLED_HEIGHT       64
#define OLED_I2C_ADDR     0x3C

// Publishing interval
#define PUBLISH_INTERVAL_MS 15000   // 15 seconds (ThingSpeak free limit)
#define DISPLAY_INTERVAL_MS 2000    // 2 seconds display refresh
#define RECONNECT_INTERVAL_MS 30000 // 30 seconds Wi-Fi watchdog

// ─────────────────────────────────────────────────────────────
// OBJECT INSTANTIATION
// ─────────────────────────────────────────────────────────────
WiFiClient   wifiClient;
PubSubClient mqttClient(wifiClient);
Preferences  nvs;                       // NVS storage object
Adafruit_SSD1306 oled(OLED_WIDTH, OLED_HEIGHT, &Wire, -1);
Adafruit_ADS1115 ads;                   // ADS1115 16-bit ADC
HardwareSerial pzemSerial(2);           // UART2 for PZEM-004T
PZEM004Tv30  pzem(pzemSerial, 16, 17);  // PZEM object

// ─────────────────────────────────────────────────────────────
// GLOBAL STATE VARIABLES
// ─────────────────────────────────────────────────────────────
// Measurement results
float g_vrms      = 0.0f;   // RMS Voltage (V)
float g_irms      = 0.0f;   // RMS Current (A)
float g_activePow = 0.0f;   // Active Power (W)
float g_appPow    = 0.0f;   // Apparent Power (VA)
float g_pf        = 0.0f;   // Power Factor
float g_energy_wh = 0.0f;   // Accumulated energy (Wh)
float g_energy_kwh= 0.0f;   // Accumulated energy (kWh)
float g_cost_inr  = 0.0f;   // Estimated cost (₹)

// Timestamps for non-blocking timers
unsigned long g_lastPublish   = 0;
unsigned long g_lastDisplay   = 0;
unsigned long g_lastReconnect = 0;
unsigned long g_lastSample    = 0;

// Flags
bool g_alertActive = false;
bool g_wifiOk      = false;
bool g_mqttOk      = false;

// ─────────────────────────────────────────────────────────────
// FUNCTION PROTOTYPES
// ─────────────────────────────────────────────────────────────
void     connectWifi();
void     connectMqtt();
void     wifiReconnectWatchdog();
void     initOTA();
void     initNVS();
void     sampleRmsAnalog();
void     readPZEM();
float    calcCost(float kwh);
void     publishMqtt();
void     updateDisplay();
void     checkThresholds();
void     triggerAlert(const char* reason);
void     clearAlert();
void     mqttCallback(char* topic, byte* payload, unsigned int length);
void     displayStatusLine(const char* key, float value, const char* unit);

// ─────────────────────────────────────────────────────────────
// SETUP
// ─────────────────────────────────────────────────────────────
void setup() {
    Serial.begin(115200);
    Serial.println("\n\n===== Smart Home Energy Monitor — ESP32 =====");
    Serial.println("Firmware v2.0.0 | Initialising...");

    // --- GPIO Initialization ---
    pinMode(PIN_RELAY,     OUTPUT);
    pinMode(PIN_BUZZER,    OUTPUT);
    pinMode(PIN_LED_GREEN, OUTPUT);
    pinMode(PIN_LED_RED,   OUTPUT);

    // Safe defaults: relay closed (load connected), alerts off
    digitalWrite(PIN_RELAY,     LOW);   // LOW = relay ON (normally-closed path)
    digitalWrite(PIN_BUZZER,    LOW);
    digitalWrite(PIN_LED_GREEN, LOW);
    digitalWrite(PIN_LED_RED,   LOW);

    // --- ADC Configuration ---
    // ESP32 ADC: set attenuation to 11 dB for 0-3.3V full-scale range
    analogSetAttenuation(ADC_11db);
    analogSetWidth(12);   // 12-bit resolution

    // --- I2C Bus Init ---
    Wire.begin(21, 22);   // SDA=GPIO21, SCL=GPIO22

    // --- OLED Display Init ---
    if (!oled.begin(SSD1306_SWITCHCAPVCC, OLED_I2C_ADDR)) {
        Serial.println("[OLED] Init FAILED — check wiring!");
    } else {
        oled.clearDisplay();
        oled.setTextSize(1);
        oled.setTextColor(SSD1306_WHITE);
        oled.setCursor(0, 0);
        oled.println("Energy Monitor v2.0");
        oled.println("Initialising...");
        oled.display();
        Serial.println("[OLED] Initialised OK");
    }

    // --- ADS1115 16-bit ADC Init ---
    if (!ads.begin()) {
        Serial.println("[ADS1115] NOT found — falling back to ESP32 ADC");
    } else {
        // Set gain for ±4.096V range → 1-bit = 0.125 mV
        ads.setGain(GAIN_ONE);
        Serial.println("[ADS1115] Initialised OK");
    }

    // --- PZEM-004T Init ---
    pzemSerial.begin(9600, SERIAL_8N1, 16, 17);
    Serial.println("[PZEM] Serial port open at 9600 baud");

    // --- NVS (Non-Volatile Storage) Init ---
    initNVS();

    // --- Wi-Fi Connection ---
    connectWifi();

    // --- MQTT Setup ---
    mqttClient.setServer(MQTT_BROKER_IP, MQTT_PORT);
    mqttClient.setCallback(mqttCallback);
    mqttClient.setKeepAlive(60);
    connectMqtt();

    // --- OTA Update Init ---
    initOTA();

    // Signal ready: green LED on, short beep
    digitalWrite(PIN_LED_GREEN, HIGH);
    digitalWrite(PIN_BUZZER, HIGH);
    delay(100);
    digitalWrite(PIN_BUZZER, LOW);

    Serial.println("[BOOT] Initialisation complete. Entering main loop.");
}

// ─────────────────────────────────────────────────────────────
// MAIN LOOP
// ─────────────────────────────────────────────────────────────
void loop() {
    unsigned long now = millis();

    // ── OTA Handler (must be called in every loop iteration) ──
    ArduinoOTA.handle();

    // ── MQTT Keep-alive & Reconnect ──
    if (!mqttClient.connected()) {
        g_mqttOk = false;
        connectMqtt();
    }
    mqttClient.loop();

    // ── Wi-Fi Watchdog ──
    if (now - g_lastReconnect >= RECONNECT_INTERVAL_MS) {
        g_lastReconnect = now;
        wifiReconnectWatchdog();
    }

    // ── Sensor Sampling (every loop iteration for RMS accuracy) ──
    sampleRmsAnalog();   // Samples ESP32 analog ADC for RMS

    // ── Read PZEM-004T metrology module ──
    readPZEM();

    // ── Threshold / Alert Check ──
    checkThresholds();

    // ── OLED Display Update ──
    if (now - g_lastDisplay >= DISPLAY_INTERVAL_MS) {
        g_lastDisplay = now;
        updateDisplay();
        // Print to Serial Monitor as well
        Serial.printf("[DATA] Vrms: %.1fV | Irms: %.3fA | P: %.1fW | PF: %.2f | E: %.4fkWh | Cost: ₹%.2f\n",
                      g_vrms, g_irms, g_activePow, g_pf, g_energy_kwh, g_cost_inr);
    }

    // ── MQTT Publish ──
    if (now - g_lastPublish >= PUBLISH_INTERVAL_MS && g_mqttOk) {
        g_lastPublish = now;
        publishMqtt();
    }
}

// ─────────────────────────────────────────────────────────────
// Wi-Fi CONNECTION
// ─────────────────────────────────────────────────────────────
/**
 * connectWifi()
 * Connects to the configured SSID. Blocks until connected or
 * times out after 30 seconds (then continues in offline mode).
 */
void connectWifi() {
    Serial.printf("[WiFi] Connecting to '%s'", WIFI_SSID);
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

    int attempts = 0;
    while (WiFi.status() != WL_CONNECTED && attempts < 30) {
        delay(1000);
        Serial.print(".");
        attempts++;
    }

    if (WiFi.status() == WL_CONNECTED) {
        g_wifiOk = true;
        Serial.printf("\n[WiFi] Connected! IP: %s\n", WiFi.localIP().toString().c_str());
        digitalWrite(PIN_LED_GREEN, HIGH);
    } else {
        g_wifiOk = false;
        Serial.println("\n[WiFi] Connection FAILED — operating in offline mode");
    }
}

/**
 * wifiReconnectWatchdog()
 * Called periodically to detect and recover from Wi-Fi drops.
 */
void wifiReconnectWatchdog() {
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("[WiFi] Disconnected — attempting reconnect...");
        g_wifiOk = false;
        WiFi.disconnect();
        WiFi.reconnect();
        // Wait up to 10 seconds
        for (int i = 0; i < 10 && WiFi.status() != WL_CONNECTED; i++) {
            delay(1000);
        }
        if (WiFi.status() == WL_CONNECTED) {
            g_wifiOk = true;
            Serial.println("[WiFi] Reconnected OK");
        }
    }
}

// ─────────────────────────────────────────────────────────────
// MQTT CONNECTION & CALLBACK
// ─────────────────────────────────────────────────────────────
/**
 * connectMqtt()
 * Attempts to connect to the MQTT broker. Publishes an online
 * status message on successful connection.
 */
void connectMqtt() {
    if (!g_wifiOk) return;   // No point trying without Wi-Fi

    Serial.printf("[MQTT] Connecting to broker %s:%d...", MQTT_BROKER_IP, MQTT_PORT);
    // Connect with Last Will and Testament (LWT) for offline detection
    if (mqttClient.connect(MQTT_CLIENT_ID, nullptr, nullptr,
                           MQTT_STATUS_TOPIC, 0, true, "offline")) {
        g_mqttOk = true;
        mqttClient.publish(MQTT_STATUS_TOPIC, "online", true);
        Serial.println(" Connected!");
    } else {
        g_mqttOk = false;
        Serial.printf(" Failed (rc=%d) — will retry\n", mqttClient.state());
    }
}

/**
 * mqttCallback()
 * Called when a subscribed topic receives a message.
 * Can be used to receive remote commands (e.g., relay control).
 */
void mqttCallback(char* topic, byte* payload, unsigned int length) {
    // Convert payload bytes to string
    char msg[length + 1];
    memcpy(msg, payload, length);
    msg[length] = '\0';

    Serial.printf("[MQTT] Received on '%s': %s\n", topic, msg);

    // Example: handle remote relay command
    if (String(topic).endsWith("/cmd")) {
        if (String(msg) == "relay_off") {
            digitalWrite(PIN_RELAY, HIGH);  // HIGH = relay OFF
            Serial.println("[CMD] Relay turned OFF remotely");
        } else if (String(msg) == "relay_on") {
            digitalWrite(PIN_RELAY, LOW);
            Serial.println("[CMD] Relay turned ON remotely");
        }
    }
}

// ─────────────────────────────────────────────────────────────
// OTA INITIALIZATION
// ─────────────────────────────────────────────────────────────
/**
 * initOTA()
 * Sets up ArduinoOTA handlers for wireless firmware updates.
 * Access via: arduino-cli upload --port <IP> (or PlatformIO OTA)
 */
void initOTA() {
    ArduinoOTA.setHostname("energy-monitor-esp32");
    ArduinoOTA.setPassword("energy_ota_pass");  // OTA update password

    ArduinoOTA.onStart([]() {
        Serial.println("[OTA] Starting firmware update...");
        // Safely save accumulated energy before update
        nvs.begin("energy", false);
        nvs.putFloat("wh_total", g_energy_wh);
        nvs.end();
    });
    ArduinoOTA.onEnd([]() {
        Serial.println("\n[OTA] Update complete!");
    });
    ArduinoOTA.onProgress([](unsigned int progress, unsigned int total) {
        Serial.printf("[OTA] Progress: %u%%\r", (progress / (total / 100)));
    });
    ArduinoOTA.onError([](ota_error_t error) {
        Serial.printf("[OTA] Error[%u]: ", error);
        if      (error == OTA_AUTH_ERROR)    Serial.println("Auth Failed");
        else if (error == OTA_BEGIN_ERROR)   Serial.println("Begin Failed");
        else if (error == OTA_CONNECT_ERROR) Serial.println("Connect Failed");
        else if (error == OTA_RECEIVE_ERROR) Serial.println("Receive Failed");
        else if (error == OTA_END_ERROR)     Serial.println("End Failed");
    });

    ArduinoOTA.begin();
    Serial.println("[OTA] Ready. Hostname: energy-monitor-esp32");
}

// ─────────────────────────────────────────────────────────────
// NVS — NON-VOLATILE STORAGE
// ─────────────────────────────────────────────────────────────
/**
 * initNVS()
 * Opens the NVS namespace and restores the accumulated energy
 * counter from the last power cycle. Also loads calibration values.
 */
void initNVS() {
    nvs.begin("energy", false);   // namespace="energy", read-write

    // Restore accumulated energy (survives power cuts)
    g_energy_wh  = nvs.getFloat("wh_total", 0.0f);
    g_energy_kwh = g_energy_wh / 1000.0f;
    Serial.printf("[NVS] Restored energy: %.4f kWh\n", g_energy_kwh);

    // Optionally load stored calibration overrides
    float stored_vcal = nvs.getFloat("vcal", VCAL);
    float stored_ical = nvs.getFloat("ical", ICAL);
    Serial.printf("[NVS] Calibration — VCAL: %.2f, ICAL: %.2f\n", stored_vcal, stored_ical);

    nvs.end();
}

// ─────────────────────────────────────────────────────────────
// RMS ANALOG SAMPLING (ESP32 ADC / ACS712 + ZMPT101B)
// ─────────────────────────────────────────────────────────────
/**
 * sampleRmsAnalog()
 * Samples the analog voltage and current waveforms from the
 * ZMPT101B and ACS712 sensors using the ESP32's built-in 12-bit ADC.
 *
 * Algorithm:
 *  1. Read N samples at high speed to cover multiple AC cycles.
 *  2. Calculate DC bias (midpoint offset) of each signal.
 *  3. Subtract bias to isolate AC component.
 *  4. Compute sum-of-squares → RMS via square root.
 *  5. Apply calibration constant to convert to real-world units.
 *  6. Calculate instantaneous power (v[k] × i[k]) and average → Active Power.
 *  7. Integrate power over time for kWh accumulation.
 */
void sampleRmsAnalog() {
    static unsigned long lastSampleTime = 0;
    unsigned long now = millis();

    // Accumulate samples over a fixed time window (20ms = one 50Hz cycle)
    static double sumV    = 0, sumI    = 0;
    static double sumVsq  = 0, sumIsq  = 0;
    static double sumP    = 0;
    static int    sampleCount = 0;
    static double vBias   = ADC_VREF / 2.0;  // Initial estimate: midpoint
    static double iBias   = ADC_VREF / 2.0;

    // Read raw ADC values (0-4095 for 12-bit)
    int rawV = analogRead(PIN_VOLTAGE_ADC);
    int rawI = analogRead(PIN_CURRENT_ADC);

    // Convert to volts
    double sampleV = (rawV / ADC_RESOLUTION) * ADC_VREF;
    double sampleI = (rawI / ADC_RESOLUTION) * ADC_VREF;

    // Low-pass filter to track DC bias (floating mid-point)
    vBias = (vBias + sampleV) / 2.0;
    iBias = (iBias + sampleI) / 2.0;

    // Remove DC offset to isolate AC component
    double filtV = sampleV - vBias;
    double filtI = sampleI - iBias;

    // Accumulate for RMS and active power calculation
    sumVsq += filtV * filtV;
    sumIsq += filtI * filtI;
    sumP   += filtV * filtI;
    sampleCount++;

    // After collecting enough samples (roughly one full AC cycle)
    if (sampleCount >= ADC_SAMPLES) {
        // Calculate elapsed time for energy integration
        unsigned long elapsed_ms = now - lastSampleTime;
        lastSampleTime = now;

        // RMS Voltage and Current
        double vrmsRaw = sqrt(sumVsq / sampleCount);
        double irmsRaw = sqrt(sumIsq / sampleCount);

        // Apply calibration coefficients to convert to real-world values
        g_vrms      = (float)(vrmsRaw * VCAL);
        g_irms      = (float)(irmsRaw * ICAL);

        // Active Power: average of instantaneous v×i products
        double activePow_raw = sumP / sampleCount;
        g_activePow = (float)(activePow_raw * VCAL * ICAL);

        // Apparent Power: Vrms × Irms
        g_appPow = g_vrms * g_irms;

        // Power Factor: ratio of active to apparent power
        if (g_appPow > 0) {
            g_pf = g_activePow / g_appPow;
            g_pf = constrain(g_pf, -1.0f, 1.0f);  // Clamp to valid range
        } else {
            g_pf = 0.0f;
        }

        // Energy Integration: E_wh += P(W) × t(s) / 3600
        if (elapsed_ms > 0 && elapsed_ms < 10000) {  // Sanity check on elapsed time
            float delta_wh = g_activePow * (elapsed_ms / 1000.0f) / 3600.0f;
            g_energy_wh  += delta_wh;
            g_energy_kwh  = g_energy_wh / 1000.0f;
        }

        // Save to NVS every ~5 minutes (300 RMS cycles)
        static int saveCounter = 0;
        if (++saveCounter >= 300) {
            saveCounter = 0;
            nvs.begin("energy", false);
            nvs.putFloat("wh_total", g_energy_wh);
            nvs.end();
        }

        // Cost estimation with tiered tariff
        g_cost_inr = calcCost(g_energy_kwh);

        // Reset accumulators for next window
        sumVsq = sumIsq = sumP = 0;
        sampleCount = 0;
    }
}

// ─────────────────────────────────────────────────────────────
// PZEM-004T METROLOGY MODULE READING
// ─────────────────────────────────────────────────────────────
/**
 * readPZEM()
 * Reads all electrical parameters from the PZEM-004T-v3 module.
 * The PZEM calculates all values internally with high accuracy (0.5%).
 * It communicates via UART at 9600 baud.
 *
 * If PZEM data is valid, it OVERRIDES the analog sensor calculations
 * because PZEM is more accurate.
 */
void readPZEM() {
    float v = pzem.voltage();
    float i = pzem.current();
    float p = pzem.power();
    float e = pzem.energy();     // kWh (accumulated in PZEM chip)
    float f = pzem.frequency();
    float pf = pzem.pf();

    // Check if readings are valid (NaN check)
    if (!isnan(v) && !isnan(i) && !isnan(p)) {
        g_vrms      = v;
        g_irms      = i;
        g_activePow = p;
        g_appPow    = v * i;
        g_pf        = pf;
        // Use PZEM's on-board kWh counter if valid
        if (!isnan(e)) {
            g_energy_kwh = e;
            g_energy_wh  = e * 1000.0f;
        }
        g_cost_inr = calcCost(g_energy_kwh);
        Serial.printf("[PZEM] V:%.1fV I:%.3fA P:%.1fW E:%.4fkWh F:%.1fHz PF:%.2f\n",
                      v, i, p, e, f, pf);
    } else {
        Serial.println("[PZEM] No valid data — using analog ADC values");
    }
}

// ─────────────────────────────────────────────────────────────
// ELECTRICITY COST ESTIMATION
// ─────────────────────────────────────────────────────────────
/**
 * calcCost()
 * Calculates the estimated electricity cost using a tiered tariff
 * model typical of Indian residential billing (INR).
 *
 * @param kwh  Total energy consumed in kWh
 * @return     Estimated cost in Indian Rupees (₹)
 */
float calcCost(float kwh) {
    float cost = 0.0f;

    if (kwh <= TARIFF_SLAB1_KWH) {
        cost = kwh * TARIFF_SLAB1_RATE;
    } else if (kwh <= TARIFF_SLAB2_KWH) {
        cost  = TARIFF_SLAB1_KWH * TARIFF_SLAB1_RATE;
        cost += (kwh - TARIFF_SLAB1_KWH) * TARIFF_SLAB2_RATE;
    } else {
        cost  = TARIFF_SLAB1_KWH * TARIFF_SLAB1_RATE;
        cost += (TARIFF_SLAB2_KWH - TARIFF_SLAB1_KWH) * TARIFF_SLAB2_RATE;
        cost += (kwh - TARIFF_SLAB2_KWH) * TARIFF_SLAB3_RATE;
    }

    return cost;
}

// ─────────────────────────────────────────────────────────────
// MQTT PUBLISHING
// ─────────────────────────────────────────────────────────────
/**
 * publishMqtt()
 * Constructs a JSON payload and publishes it to the MQTT broker.
 *
 * Payload format:
 * {
 *   "voltage": 231.4,
 *   "current": 1.85,
 *   "apparent_w": 428.1,
 *   "active_w": 418.3,
 *   "power_factor": 0.98,
 *   "wh_total": 117.4,
 *   "kwh_total": 0.1174,
 *   "cost_inr": 0.35,
 *   "alert": false,
 *   "timestamp": 1749644640
 * }
 */
void publishMqtt() {
    // Use ArduinoJson to safely construct the payload
    StaticJsonDocument<256> doc;
    doc["voltage"]      = round(g_vrms * 10) / 10.0;
    doc["current"]      = round(g_irms * 1000) / 1000.0;
    doc["apparent_w"]   = round(g_appPow * 10) / 10.0;
    doc["active_w"]     = round(g_activePow * 10) / 10.0;
    doc["power_factor"] = round(g_pf * 100) / 100.0;
    doc["wh_total"]     = round(g_energy_wh * 10) / 10.0;
    doc["kwh_total"]    = round(g_energy_kwh * 10000) / 10000.0;
    doc["cost_inr"]     = round(g_cost_inr * 100) / 100.0;
    doc["alert"]        = g_alertActive;
    doc["node_id"]      = MQTT_CLIENT_ID;

    char payload[256];
    serializeJson(doc, payload);

    bool ok = mqttClient.publish(MQTT_TOPIC, payload, false);
    Serial.printf("[MQTT] Published to '%s': %s [%s]\n",
                  MQTT_TOPIC, payload, ok ? "OK" : "FAIL");
}

// ─────────────────────────────────────────────────────────────
// OLED DISPLAY UPDATE
// ─────────────────────────────────────────────────────────────
/**
 * updateDisplay()
 * Refreshes the SSD1306 OLED with the latest energy values.
 * Alternates between two screen pages every 2 seconds.
 */
void updateDisplay() {
    static bool page = false;
    oled.clearDisplay();
    oled.setCursor(0, 0);
    oled.setTextSize(1);

    if (!page) {
        // Page 1: Voltage, Current, Power
        oled.println("-- Energy Monitor --");
        oled.printf("V: %6.1f V\n", g_vrms);
        oled.printf("I: %6.3f A\n", g_irms);
        oled.printf("P: %6.1f W\n", g_activePow);
        oled.printf("PF:%5.2f\n", g_pf);
        if (g_alertActive) { oled.println("!! ALERT ACTIVE !!"); }
    } else {
        // Page 2: Energy and Cost
        oled.println("-- Energy & Cost --");
        oled.printf("E: %.4f kWh\n", g_energy_kwh);
        oled.printf("Cost: Rs %.2f\n", g_cost_inr);
        oled.printf("WiFi: %s\n", g_wifiOk ? "OK" : "OFFLINE");
        oled.printf("MQTT: %s\n", g_mqttOk ? "OK" : "DOWN");
    }

    oled.display();
    page = !page;
}

// ─────────────────────────────────────────────────────────────
// SAFETY THRESHOLD CHECKING
// ─────────────────────────────────────────────────────────────
/**
 * checkThresholds()
 * Evaluates measured values against safety limits.
 * Triggers or clears alerts based on comparison results.
 */
void checkThresholds() {
    bool shouldAlert = false;
    char reason[64] = "";

    // Overcurrent check
    if (g_irms > OVERCURRENT_THRESHOLD_A) {
        shouldAlert = true;
        snprintf(reason, sizeof(reason), "OVERCURRENT: %.2fA > %.1fA limit", g_irms, OVERCURRENT_THRESHOLD_A);
    }
    // Overvoltage check
    else if (g_vrms > OVERVOLTAGE_THRESHOLD_V) {
        shouldAlert = true;
        snprintf(reason, sizeof(reason), "OVERVOLTAGE: %.1fV > %.1fV limit", g_vrms, OVERVOLTAGE_THRESHOLD_V);
    }
    // Undervoltage check
    else if (g_vrms > 10 && g_vrms < UNDERCOLTAGE_THRESHOLD_V) {
        shouldAlert = true;
        snprintf(reason, sizeof(reason), "UNDERVOLTAGE: %.1fV < %.1fV limit", g_vrms, UNDERCOLTAGE_THRESHOLD_V);
    }

    if (shouldAlert) {
        triggerAlert(reason);
    } else if (g_alertActive) {
        clearAlert();
    }
}

/**
 * triggerAlert()
 * Activates the buzzer, red LED, and trips the safety relay.
 * @param reason  Human-readable description of the alert cause.
 */
void triggerAlert(const char* reason) {
    if (!g_alertActive) {
        g_alertActive = true;
        Serial.printf("[ALERT] *** %s ***\n", reason);

        // Disconnect load via relay (HIGH = relay OFF on active-LOW modules)
        digitalWrite(PIN_RELAY, HIGH);
        // Activate audible alarm
        digitalWrite(PIN_BUZZER, HIGH);
        // Red LED on, green LED off
        digitalWrite(PIN_LED_RED,   HIGH);
        digitalWrite(PIN_LED_GREEN, LOW);

        // Publish alert to MQTT
        if (g_mqttOk) {
            char alertPayload[128];
            snprintf(alertPayload, sizeof(alertPayload), "{\"alert\":true,\"reason\":\"%s\"}", reason);
            mqttClient.publish(MQTT_STATUS_TOPIC, alertPayload);
        }
    }
}

/**
 * clearAlert()
 * Resets all alert indicators and reconnects the load via relay.
 */
void clearAlert() {
    g_alertActive = false;
    Serial.println("[ALERT] Condition cleared — resetting");

    digitalWrite(PIN_RELAY,     LOW);    // Relay ON (load reconnected)
    digitalWrite(PIN_BUZZER,    LOW);
    digitalWrite(PIN_LED_RED,   LOW);
    digitalWrite(PIN_LED_GREEN, HIGH);

    if (g_mqttOk) {
        mqttClient.publish(MQTT_STATUS_TOPIC, "{\"alert\":false}");
    }
}
