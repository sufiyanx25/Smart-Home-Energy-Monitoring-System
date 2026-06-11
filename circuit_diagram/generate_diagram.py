"""
==============================================================
Smart Home Energy Monitoring System
File:    circuit_diagram/generate_diagram.py
Purpose: Generates a professional circuit diagram image using
         Matplotlib showing all component connections for the
         ESP32-based energy monitoring system.
         Saves as circuit_diagram/circuit_diagram.png
==============================================================
Usage:   python circuit_diagram/generate_diagram.py
==============================================================
"""

import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# ─────────────────────────────────────────────────────────────
# OUTPUT PATH
# ─────────────────────────────────────────────────────────────
OUTPUT_DIR  = os.path.dirname(__file__)
OUTPUT_FILE = os.path.join(OUTPUT_DIR, 'circuit_diagram.png')

# ─────────────────────────────────────────────────────────────
# COLOR PALETTE
# ─────────────────────────────────────────────────────────────
COLORS = {
    'bg':       '#0f172a',
    'card':     '#1e293b',
    'border':   '#334155',
    'esp32':    '#1d4ed8',   # Blue — microcontroller
    'sensor':   '#15803d',   # Green — sensors
    'output':   '#b45309',   # Amber — actuators/outputs
    'cloud':    '#6d28d9',   # Purple — cloud
    'power':    '#dc2626',   # Red — power lines
    'ground':   '#64748b',   # Slate — ground lines
    'data':     '#0891b2',   # Cyan — data lines
    'text':     '#f1f5f9',
    'muted':    '#94a3b8',
    'white':    '#ffffff',
    'yellow':   '#facc15',
}


def draw_component(ax, x: float, y: float, width: float, height: float,
                   label: str, sublabel: str, color: str):
    """
    Draw a rounded-rectangle component block with a label.

    Args:
        ax:        Matplotlib axis.
        x, y:      Center position of the block.
        width, height: Block dimensions.
        label:     Primary label (component name).
        sublabel:  Secondary label (model/detail).
        color:     Fill color of the block.
    """
    box = FancyBboxPatch(
        (x - width / 2, y - height / 2),
        width, height,
        boxstyle="round,pad=0.02",
        linewidth=2,
        edgecolor=COLORS['white'],
        facecolor=color,
        alpha=0.9,
        zorder=3,
    )
    ax.add_patch(box)
    ax.text(x, y + 0.04, label,
            ha='center', va='center', fontsize=8.5, fontweight='bold',
            color=COLORS['white'], zorder=4)
    ax.text(x, y - 0.04, sublabel,
            ha='center', va='center', fontsize=6.5,
            color=COLORS['yellow'], zorder=4)


def draw_wire(ax, x1: float, y1: float, x2: float, y2: float,
              color: str, label: str = '', style: str = '-'):
    """
    Draw a connection wire between two components with an optional label.

    Args:
        ax:        Matplotlib axis.
        x1, y1:   Start coordinates.
        x2, y2:   End coordinates.
        color:     Wire color.
        label:     Optional pin name / signal label near midpoint.
        style:     Line style ('-' solid, '--' dashed, ':' dotted).
    """
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(
                    arrowstyle='->', color=color,
                    lw=2, linestyle=style,
                    connectionstyle='arc3,rad=0.0',
                ), zorder=2)
    if label:
        mx = (x1 + x2) / 2
        my = (y1 + y2) / 2
        ax.text(mx, my + 0.015, label,
                ha='center', va='bottom', fontsize=5.5,
                color=color, zorder=5)


def generate_diagram():
    """
    Generate and save the complete circuit diagram as a PNG image.

    Layout (approximate positions):
      Top row:    AC Mains → SCT-013 Clamp → ACS712
      Middle:     ESP32 (center) ← ADS1115 ← ZMPT101B
      Left:       PZEM-004T → (UART) → ESP32
      Right:      ESP32 → OLED, LED, Buzzer, Relay
      Bottom:     ESP32 → Wi-Fi → Cloud / ThingSpeak
    """
    fig, ax = plt.subplots(figsize=(16, 10), facecolor=COLORS['bg'])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_facecolor(COLORS['bg'])
    ax.axis('off')

    # ── Title ──────────────────────────────────────────────────
    ax.text(0.5, 0.965,
            '⚡ Smart Home Energy Monitoring System — Circuit Diagram',
            ha='center', va='top', fontsize=14, fontweight='bold',
            color=COLORS['yellow'])
    ax.text(0.5, 0.940,
            'ESP32 + ACS712/SCT-013 + ZMPT101B + ADS1115 + PZEM-004T + SSD1306 OLED + Relay + Buzzer',
            ha='center', va='top', fontsize=8, color=COLORS['muted'])

    # ── AC Mains ───────────────────────────────────────────────
    draw_component(ax, 0.08, 0.75, 0.10, 0.07,
                   'AC MAINS', '230V / 50Hz', COLORS['power'])

    # ── SCT-013 CT Clamp ───────────────────────────────────────
    draw_component(ax, 0.24, 0.82, 0.11, 0.06,
                   'SCT-013-050', 'Non-invasive CT', COLORS['sensor'])

    # ── ACS712 Current Sensor ──────────────────────────────────
    draw_component(ax, 0.24, 0.68, 0.11, 0.06,
                   'ACS712-20A', 'Hall Effect Sensor', COLORS['sensor'])

    # ── ZMPT101B Voltage Sensor ────────────────────────────────
    draw_component(ax, 0.24, 0.55, 0.11, 0.06,
                   'ZMPT101B', 'Voltage Transformer', COLORS['sensor'])

    # ── ADS1115 ADC ────────────────────────────────────────────
    draw_component(ax, 0.42, 0.68, 0.10, 0.06,
                   'ADS1115', '16-bit I2C ADC', COLORS['sensor'])

    # ── PZEM-004T ──────────────────────────────────────────────
    draw_component(ax, 0.08, 0.50, 0.11, 0.07,
                   'PZEM-004T-v3', 'Metrology IC', COLORS['sensor'])

    # ── ESP32 (Center — Larger) ────────────────────────────────
    draw_component(ax, 0.58, 0.62, 0.14, 0.22,
                   'ESP32', 'Dev Module\n240MHz / Wi-Fi', COLORS['esp32'])

    # ── SSD1306 OLED ───────────────────────────────────────────
    draw_component(ax, 0.78, 0.83, 0.10, 0.06,
                   'SSD1306 OLED', '0.96" I2C Display', COLORS['output'])

    # ── Relay Module ───────────────────────────────────────────
    draw_component(ax, 0.78, 0.70, 0.10, 0.06,
                   'Relay Module', '5V Active-LOW', COLORS['output'])

    # ── Active Buzzer ──────────────────────────────────────────
    draw_component(ax, 0.78, 0.57, 0.10, 0.06,
                   'Active Buzzer', '5V Alert', COLORS['output'])

    # ── LED Indicators ─────────────────────────────────────────
    draw_component(ax, 0.78, 0.44, 0.10, 0.06,
                   'LED Indicators', 'Green + Red', COLORS['output'])

    # ── Wi-Fi / Cloud ──────────────────────────────────────────
    draw_component(ax, 0.58, 0.20, 0.14, 0.07,
                   'Wi-Fi (Built-in)', '2.4 GHz 802.11 b/g/n', COLORS['cloud'])

    draw_component(ax, 0.58, 0.09, 0.14, 0.06,
                   'Cloud Dashboard', 'ThingSpeak / Blynk', COLORS['cloud'])

    # ── 5V Power Supply ────────────────────────────────────────
    draw_component(ax, 0.58, 0.88, 0.10, 0.05,
                   '5V/2A Power', 'DC Regulated', COLORS['power'])

    # ── WIRES & CONNECTIONS ───────────────────────────────────

    # AC Mains → SCT-013 (hot wire passes through clamp)
    draw_wire(ax, 0.13, 0.78, 0.185, 0.82, COLORS['power'], 'Hot Wire')
    # AC Mains → ACS712 (in-line)
    draw_wire(ax, 0.13, 0.72, 0.185, 0.68, COLORS['power'], 'Series')
    # AC Mains → ZMPT101B (voltage sampling via wall adapter)
    draw_wire(ax, 0.13, 0.75, 0.185, 0.55, COLORS['power'], 'V-Sample')

    # SCT-013 → ADS1115 A0 (analog output)
    draw_wire(ax, 0.295, 0.82, 0.37, 0.70, COLORS['data'], 'A0: 0-1V')
    # ACS712 → ESP32 GPIO35 (analog output)
    draw_wire(ax, 0.295, 0.68, 0.51, 0.64, COLORS['data'], 'GPIO35')
    # ZMPT101B → ADS1115 A1
    draw_wire(ax, 0.295, 0.55, 0.37, 0.67, COLORS['data'], 'A1')

    # ADS1115 → ESP32 via I2C
    draw_wire(ax, 0.47, 0.68, 0.51, 0.64, COLORS['data'], 'I2C SDA/SCL')

    # PZEM-004T → ESP32 via UART2
    draw_wire(ax, 0.135, 0.50, 0.51, 0.60, COLORS['data'], 'UART2 RX/TX')

    # ESP32 → OLED (I2C)
    draw_wire(ax, 0.65, 0.70, 0.73, 0.83, COLORS['data'], 'I2C GPIO21/22')
    # ESP32 → Relay (GPIO25)
    draw_wire(ax, 0.65, 0.64, 0.73, 0.70, COLORS['data'], 'GPIO25')
    # ESP32 → Buzzer (GPIO26)
    draw_wire(ax, 0.65, 0.60, 0.73, 0.57, COLORS['data'], 'GPIO26')
    # ESP32 → LEDs (GPIO18/19)
    draw_wire(ax, 0.65, 0.56, 0.73, 0.44, COLORS['data'], 'GPIO18/19')

    # Power Supply → ESP32 (VIN)
    draw_wire(ax, 0.58, 0.855, 0.58, 0.73, COLORS['power'], '5V VIN')

    # ESP32 → Wi-Fi (internal)
    draw_wire(ax, 0.58, 0.51, 0.58, 0.235, COLORS['cloud'], 'Wi-Fi TX/RX')
    # Wi-Fi → Cloud
    draw_wire(ax, 0.58, 0.165, 0.58, 0.12, COLORS['cloud'], 'MQTT / HTTP')

    # ── LEGEND ─────────────────────────────────────────────────
    legend_items = [
        mpatches.Patch(facecolor=COLORS['power'],  label='Power / High-Voltage'),
        mpatches.Patch(facecolor=COLORS['sensor'], label='Sensors (Input)'),
        mpatches.Patch(facecolor=COLORS['esp32'],  label='Microcontroller (ESP32)'),
        mpatches.Patch(facecolor=COLORS['output'], label='Actuators / Output Devices'),
        mpatches.Patch(facecolor=COLORS['cloud'],  label='Cloud / Connectivity'),
        mpatches.Patch(facecolor=COLORS['data'],   label='Data / Signal Lines (I2C/UART/GPIO)'),
    ]
    ax.legend(handles=legend_items, loc='lower left',
              bbox_to_anchor=(0.01, 0.01),
              fontsize=7, framealpha=0.8,
              facecolor=COLORS['card'], edgecolor=COLORS['border'],
              labelcolor=COLORS['text'])

    # ── Safety Warning ─────────────────────────────────────────
    ax.text(0.5, 0.02,
            '⚠  Safety Note: Use SCT-013 non-invasive clamps. Never expose bare AC wires. '
            'Students: use a 9V AC wall adapter for voltage sampling, NOT direct mains.',
            ha='center', va='bottom', fontsize=7,
            color=COLORS['power'],
            bbox=dict(boxstyle='round,pad=0.3', facecolor='#450a0a', edgecolor=COLORS['power'], alpha=0.8))

    # ── Save ───────────────────────────────────────────────────
    plt.tight_layout()
    plt.savefig(OUTPUT_FILE, dpi=150, bbox_inches='tight',
                facecolor=COLORS['bg'], edgecolor='none')
    plt.close()

    print(f"\n✅  Circuit diagram saved to: {OUTPUT_FILE}")


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("🔌  Generating circuit diagram...")
    generate_diagram()
