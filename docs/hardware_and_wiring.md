# Hardware Components & Circuit Diagram Guide

This document describes all hardware modules used in the **Smart Home Energy Monitoring System**, details the text-based circuit wiring schematics, and outlines essential safety guidelines.

---

## 1. Hardware Components

### Core Controllers and Communication
*   **ESP32 Microcontroller:** A powerful 32-bit dual-core processor operating at 240 MHz. It has built-in 2.4 GHz Wi-Fi and Bluetooth, making it ideal for cloud-connected IoT systems. It features 12-bit Analog-to-Digital Converters (ADCs) to sample sensor inputs.
*   **Wi-Fi Connectivity (ESP32 On-board):** Used to connect the local edge node to the Internet, enabling communication with cloud brokers via HTTP POST or MQTT.
*   **Power Supply (5V/2A DC):** Provides regulated 5V power to the ESP32, sensors, relay, display, and buzzer. The ESP32 step-down converter outputs 3.3V to power logic components.

### Current and Voltage Sensors
*   **ACS712 Current Sensor Module:** An analog current sensor based on the Hall Effect. The AC current flows through the onboard copper conduction path, generating a magnetic field that the Hall IC converts into a proportional voltage output.
    *   *Note:* Requires cutting the hot wire to insert the sensor in series. Provides up to 2.1 kVRMS voltage isolation. Available in 5A, 20A, and 30A variants.
*   **SCT-013-050 Current Clamp (Non-Invasive):** A Split-Core Current Transformer (CT). It clamps around a single isolated AC line (the hot wire). The AC current flowing through the main wire acts as the primary winding, inducing a proportional current in the CT's secondary winding.
    *   *Note:* The "050" model has an internal burden resistor and outputs a regulated 0V - 1V AC voltage, making it safe to interface with microcontrollers through a bias circuit.
*   **ZMPT101B Voltage Sensor Module:** An active single-phase AC voltage transformer. It isolates the high AC voltage and down-samples it to a low-voltage AC wave (0V - 5V or 0V - 3.3V) that can be read by an ADC pin. It has an on-board operational amplifier for signal calibration.
*   **PZEM-004T-v3 Multi-function Power Module:** A dedicated industrial-grade digital metrology module. It contains an integrated processor that samples voltage and current directly, calculating Voltage, Current, Active Power, Frequency, Power Factor, and Active Energy (kWh). It communicates via a TTL UART interface.
    *   *Why it's preferred:* It handles all mathematical calculations on-board with 0.5% accuracy and features physical optocoupler isolation to prevent high voltage from reaching the ESP32.
*   **ADS1115 External ADC Module:** A high-precision 16-bit Analog-to-Digital Converter with an I2C interface. The ESP32's built-in ADC is highly non-linear (especially below 0.5V and above 3.0V). Using the ADS1115 ensures accurate current and voltage waveform resolution.
*   **RS-485 Modbus Transceiver Module (MAX485):** A driver chip that converts TTL logic signals (from the ESP32 UART) to differential RS-485 communication lines. This allows Modbus RTU communication over long distances (up to 1200m) to interface with commercial energy meters.

### Control and Local Indication
*   **Relay Module (5V Active Low):** An electromagnetic switch. By sending a digital signal (HIGH/LOW) from the ESP32, users can open or close the relay contacts, turning high-power household appliances (up to 10A / 250V AC) ON or OFF remotely.
*   **I2C LCD (16x2) or OLED (0.96" SSD1306):** Displays local real-time values (Voltage, Current, Power, cumulative Cost) directly at the switchboard location.
*   **Buzzer (5V Active):** Emits an audible warning sound when current levels exceed safe thresholds (overcurrent alert).
*   **LED Indicators:**
    *   *Green LED:* Indicates system status (Wi-Fi connected, normal operation).
    *   *Red LED:* Indicates high consumption or alert states.

---

## 2. Circuit Diagram & Wiring Specifications

To prevent hardware damage, ensure all connections are routed correctly. Below are detailed wiring instructions.

### 2.1 Power Supply Setup
1. Connect the **5V DC regulated output** of the power supply to the **VIN (5V) pin** of the ESP32.
2. Connect the **GND** of the power supply to the **GND pin** of the ESP32.
3. Use the **3.3V pin** of the ESP32 to power 3.3V-compatible modules (OLED, ADS1115). Use the external **5V rail** to power the relay and active buzzer.

---

### 2.2 Configuration 1: Basic Analog Sensor Interface (ACS712 + ZMPT101B + LCD)

```
        +-------------------------------------------------------+
        |                     ESP32 Pinout                      |
        |                                                       |
        |  [GND]   [3V3]   [GPIO34]   [GPIO35]   [GPIO21] [GPIO22]|
        +----+-------+---------+----------+----------+--------+-+
             |       |         |          |          |        |
             |       |         |          |          |        |
    +--------v-------v---+     |          |          |        |
    |  ZMPT101B Voltage  |     |          |          |        |
    |  VCC   GND   OUT   |     |          |          |        |
    |  [5V]  [GND] [Pin]-+-----+          |          |        |
    +--------------------+                |          |        |
                                          |          |        |
    +--------------------+                |          |        |
    |   ACS712 Current   |                |          |        |
    |  VCC   GND   OUT   |                |          |        |
    |  [5V]  [GND] [Pin]-+----------------+          |        |
    +--------------------+                           |        |
                                                     |        |
    +--------------------+                           |        |
    |    I2C LCD/OLED    |                           |        |
    |  VCC   GND   SDA   | <-------------------------+        |
    |  [3V3] [GND] SCL   | <----------------------------------+
    +--------------------+
```

#### Detailed Connection Table (Analog Configuration)

| Source Module | Source Pin | Target Module / Pin (ESP32) | Connection Purpose |
| :--- | :--- | :--- | :--- |
| **ACS712 (Current)** | VCC | External 5V Rail | Power supply for Hall IC |
| | GND | System GND | Common ground reference |
| | OUT | GPIO35 (ADC1_CH7) | Analog current waveform output |
| **ZMPT101B (Voltage)**| VCC | External 5V Rail | Power supply for Op-Amp |
| | GND | System GND | Common ground reference |
| | OUT | GPIO34 (ADC1_CH6) | Analog voltage waveform output |
| **I2C LCD / OLED** | VCC | ESP32 3.3V (OLED) or 5V (LCD)| Display power supply |
| | GND | System GND | Common ground reference |
| | SDA | GPIO21 (SDA) | Data line for I2C communication |
| | SCL | GPIO22 (SCL) | Clock line for I2C communication |
| **5V Relay Module** | VCC | External 5V Rail | Relay coil activation power |
| | GND | System GND | Common ground reference |
| | IN | GPIO25 | Digital control trigger (active low) |
| **Active Buzzer** | Pos (+) | GPIO26 | Digital output control (alarm) |
| | Neg (-) | System GND | Ground connection |
| **LED Indicators** | Green LED (+) | GPIO18 (via 220Ω resistor) | Wi-Fi status indicator |
| | Red LED (+) | GPIO19 (via 220Ω resistor) | Over-threshold alarm indicator |
| | LEDs (-) | System GND | Common ground reference |

---

### 2.3 Configuration 2: High-Precision Metrology Interface (PZEM-004T + ADS1115 + Relays)

For more accurate measurements, we bypass the internal ESP32 ADC by using the **ADS1115 (16-bit I2C ADC)** for analog clamp sensors, or use the digital **PZEM-004T-v3 module**.

```
    +---------------+         I2C Bus          +------------------+
    |               | <----------------------> | ADS1115 (16-bit) |
    |     ESP32     | (GPIO21 / GPIO22)        | A0: CT Clamp     |
    |               |                          | A1: ZMPT101B     |
    |               |                          +------------------+
    |               |      UART2 (TTL RX/TX)   +------------------+
    |               | <----------------------> | PZEM-004T-v3 IC  |
    +---------------+   (GPIO16 / GPIO17)      +------------------+
```

#### Detailed Connection Table (PZEM-004T Metrology Option)

| Source Module | Source Pin | Target Module / Pin (ESP32) | Connection Purpose |
| :--- | :--- | :--- | :--- |
| **PZEM-004T-v3** | VCC (Logic) | ESP32 5V Pin | Logic board power supply |
| | GND | System GND | Common ground reference |
| | RX | GPIO17 (TX2) | Serial transmit from ESP32 to PZEM |
| | TX | GPIO16 (RX2) | Serial receive from PZEM to ESP32 |
| | L / N (Mains) | AC Mains Line/Neutral | Direct voltage sampling terminal |
| | CT Clamp | Current Transformer | Connects to PZEM sensor input port |

---

## 3. High-Voltage Electrical Safety Guidelines

> [!CAUTION]
> **SAFETY FIRST: WORKING WITH MAINS ELECTRICITY IS DANGEROUS**
> 120V/230V AC mains voltage can cause severe injuries, electric shock, or death. Students and developers must read and strictly adhere to the following safety precautions.

### 3.1 Non-Invasive Measurement Strategy (Highly Recommended for Students)
*   **Use Split-Core Current Clamps (SCT-013):** Do not cut, strip, or splice high-voltage AC wires. The SCT-013 current clamp works by surrounding the insulation jacket of a single phase wire. It relies on electromagnetic induction, meaning there is **zero direct electrical contact** with high voltage.
*   **Low-Voltage Wall Adapter Method:** Instead of wiring a ZMPT101B sensor directly to the 230V mains, plug a safe, isolated **9V AC-AC step-down transformer (wall adapter)** into an outlet. This converts the high-voltage mains to a safe low-voltage AC wave (e.g., 9V RMS) which can be routed to the analog sensor circuit without hazard.

### 3.2 Physical Isolation & Wiring Safety
1.  **Never work on live circuits:** Disconnect power cords and switch off circuit breakers before handling any high-voltage connections.
2.  **Separate AC and DC zones:** Keep your high-voltage AC wiring physically separated from the low-voltage DC microcontroller boards. Mount AC connections inside a secure, plastic, non-conductive terminal box.
3.  **Use heat-shrink tubing:** Insulate all exposed AC connections (on relay terminals, switches, and fuse holders) with heat-shrink tubing. Never leave bare high-voltage copper exposed.
4.  **Install a fuse:** Wire a quick-blow fuse (rated according to maximum expected current, e.g., 5A) in series with the AC hot line to prevent short-circuits.
5.  **Use optocouplers:** If you must connect high-voltage circuits to digital logic (e.g. using a PZEM-004T), ensure the communication interface utilizes optical isolation (optocouplers) to protect the controller.
