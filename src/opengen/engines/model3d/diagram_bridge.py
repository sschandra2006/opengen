"""
DesignDiagram Bridge for OpenGen 3D Visualization Engine.
Reuses OpenGen's DiagramEngine design-world palette & layout concepts to produce
both a standalone SVG wiring/zone topology diagram and interactive diagram metadata
synced node-for-node with the 3D scene.
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any, Dict, List

from opengen.engines.image.diagram_engine import DiagramEngine
from opengen.engines.model3d.specs import SceneAssemblySpec
from opengen.engines.ui.design_worlds import get_design_world


class AssemblyDiagramBridge:
    """Renders a zoned hardware architecture & wiring diagram via OpenGen DiagramEngine."""

    @classmethod
    def render_wiring_svg(
        cls,
        assembly: SceneAssemblySpec,
        output_svg_path: Path,
        design_world: str = "obsidian_fintech",
    ) -> str:
        """
        Generates a rich zoned SVG schematic showing every hardware node, bus,
        power split (16A AC vs 600VA UPS vs 24V/5V), and serial/LAN link.
        """
        pal = get_design_world(design_world)
        # Fallback to DiagramEngine.render_svg for generic assemblies without zones
        if not assembly.zones or not assembly.connections:
            nodes = [{"label": n.label[:36], "sub": n.subsystem} for n in assembly.nodes[:6]]
            return DiagramEngine.render_svg(
                nodes=nodes,
                diagram_type="architecture",
                title=f"{assembly.name} Architecture",
                design_world=design_world,
                output_svg_path=str(output_svg_path),
            )

        w, h = 1160, 680
        parts: List[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            f'<rect width="{w}" height="{h}" rx="14" fill="{pal["bg"]}"/>',
            f'<text x="28" y="36" fill="{pal["text"]}" font-family="{pal["heading_font"]}, sans-serif" font-size="18" font-weight="700">{html.escape(assembly.name)} — Zoned Hardware, Power &amp; Signal Topology</text>',
            f'<text x="28" y="56" fill="{pal["muted"]}" font-family="{pal["body_font"]}, sans-serif" font-size="12">Click any zone/block in the 3D Studio to inspect exact XYZ coordinates, cables, and BOM telemetry</text>',
        ]

        # Fixed clean 5-zone topology boxes aligned to real hardware architecture
        zone_boxes = [
            ("zone_kiosk", "ZONE A · Customer Kiosk (+Z Front)", "#38bdf8", 28, 76, 330, 175, [
                ("Kiosk_Touchscreen_Bezel", "15.6\" Touch (20° Tilt @ 122cm)", "HDMI + USB-HID"),
                ("Kiosk_QR_Plate", "QR Entry Plate (orizine.in/atm)", "Walk-in Upload"),
                ("Kiosk_EStop", "Latching ESTOP Button", "24V Coil + MCU Int"),
            ]),
            ("zone_compute", "ZONE E · Compute, MCU & Power (Rear)", "#a855f7", 390, 76, 420, 315, [
                ("Compute_Pi5", "Raspberry Pi 5 + NVMe SSD", "CUPS / IPP / SNMP / Kiosk"),
                ("Network_Gigabit_Router", "Gigabit Router + 4G Failover", "LAN / Cloud HTTPS"),
                ("MCU_ESP32_S3_Board", "ESP32-S3 Supervisor", "USB-CDC /dev/ttyACM0 115200"),
                ("Opto_74HC14_Board", "74HC14 + Optocouplers + 3x TMC2209", "STEP/DIR & 3.3V<->24V Iso"),
                ("UPS_600VA_Unit", "600VA UPS + 5V/5A + 24V/10A PSU", "Dual Rail Power Split"),
            ]),
            ("zone_printer", "ZONE B · Print Engine Core (Center)", "#22c55e", 840, 76, 292, 235, [
                ("Printer_MA4000x_Body", "Kyocera ECOSYS MA4000x", "40ppm A4 · 16A AC Direct"),
                ("Printer_Cassette1", "Cassette 1 / Optional 2x PF-1100", "250–750s · Pull >35cm"),
                ("Sensor_SHT45_Ambient", "SHT45 #2 + 2x 120mm Exhaust Fans", "Guard <32.5°C (YC2)"),
            ]),
            ("zone_thermal", "ZONE C · Isolated Thermal & Input Bay", "#f59e0b", 28, 286, 330, 365, [
                ("Thermal_Barrier_Deck", "20mm Insulated Barrier @ Y=435mm", "Seals <32.5°C Above"),
                ("PreHeater_PTC_24V", "24V 60W PTC + KSD301 55°C + 72°C Fuse", "32–40°C Chamber Only"),
                ("Input_NEMA23_Screw", "NEMA 23 Lead-Screw + VL53L0X ToF", "2,000+ Sheets (±1mm)"),
                ("Input_Flap1_Diverter", "Ultrasonic Double-Feed + Flap #1", "Pre-Feed Kick -> Scrap"),
            ]),
            ("zone_diverter", "ZONE D · Post-Fuser Diverter & Pickup", "#ec4899", 840, 346, 292, 305, [
                ("Output_Flags_Omron", "2x Omron EE-SX Optical Flags", ">15ms Skew + Trail Edge"),
                ("Output_Pinch_NEMA17", "NEMA 17 Bi-Dir Pinch + Flap #2", "Duplex-Aware Delay"),
                ("Pickup_Bay_TiltFloor", "Pickup Bay (HX711 + IR + Tilt Floor)", "90-120s Auto-Purge"),
                ("Rear_Reject_Bin", "35° Reject Chute + Bin + VL53L0X", "Locks >=95% Full"),
            ]),
        ]

        block_centers: Dict[str, tuple[int, int]] = {}
        for zid, ztitle, zcol, zx, zy, zw, zh, items in zone_boxes:
            parts.append(
                f'<rect x="{zx}" y="{zy}" width="{zw}" height="{zh}" rx="12" '
                f'fill="{pal["surface"]}" stroke="{zcol}" stroke-width="2" data-zone="{zid}"/>'
            )
            parts.append(
                f'<text x="{zx + 14}" y="{zy + 24}" fill="{zcol}" font-family="{pal["heading_font"]}, sans-serif" '
                f'font-size="12" font-weight="700">{html.escape(ztitle)}</text>'
            )
            cur_y = zy + 38
            bh = 46 if len(items) <= 4 else 44
            for nid, title_txt, sub_txt in items:
                parts.append(
                    f'<g class="diag-node" data-node="{nid}" style="cursor:pointer">'
                    f'<rect x="{zx + 12}" y="{cur_y}" width="{zw - 24}" height="{bh}" rx="8" '
                    f'fill="{pal["bg"]}" stroke="{pal["border"]}" stroke-width="1.2"/>'
                    f'<text x="{zx + 22}" y="{cur_y + 19}" fill="{pal["text"]}" font-family="{pal["heading_font"]}, sans-serif" font-size="11.5" font-weight="600">{html.escape(title_txt)}</text>'
                    f'<text x="{zx + 22}" y="{cur_y + 35}" fill="{pal["muted"]}" font-family="{pal["body_font"]}, sans-serif" font-size="10">{html.escape(sub_txt)}</text>'
                    f'</g>'
                )
                block_centers[nid] = (zx + zw // 2, cur_y + bh // 2)
                cur_y += bh + 8

        # Protocol & Wiring Legend Box (Bottom Center)
        parts.append(
            f'<rect x="390" y="420" width="420" height="231" rx="12" fill="{pal["surface"]}" stroke="{pal["border"]}" stroke-width="1.5"/>'
            f'<text x="406" y="444" fill="{pal["text"]}" font-family="{pal["heading_font"]}, sans-serif" font-size="12" font-weight="700">VERIFIED SIGNAL, POWER &amp; MECHANICAL PATHS</text>'
        )
        legend_rows = [
            ("#ef4444", "16A AC Mains -> MA4000x (1,000W Fuser, BYPASSES UPS) + UPS Input"),
            ("#f59e0b", "24V / 10A DC Rail -> TMC2209 Steppers, Servos, Fans, PTC Heater"),
            ("#38bdf8", "USB-CDC Serial (/dev/ttyACM0, 115200 JSON) -> Pi 5 <-> ESP32-S3"),
            ("#22c55e", "Gigabit Ethernet -> Pi 5 <-> Router <-> MA4000x (IPP 631 / SNMP 161 / PJL 9100)"),
            ("#a855f7", "3.3V Isolated Sensor/Opto Bus -> 74HC14, EE-SX, SHT45, VL53L0X, HX711"),
            ("#e2e8f0", "A4 Paper Path -> Elevator -> Flap #1 -> MA4000x -> Pinch -> Flap #2 -> Pickup/Reject"),
        ]
        for idx, (col, desc) in enumerate(legend_rows):
            ly = 470 + idx * 28
            parts.append(f'<line x1="408" y1="{ly - 4}" x2="438" y2="{ly - 4}" stroke="{col}" stroke-width="4" stroke-linecap="round"/>')
            parts.append(f'<text x="448" y="{ly}" fill="{pal["text"]}" font-family="{pal["body_font"]}, sans-serif" font-size="10.5">{html.escape(desc)}</text>')

        # Clean inter-zone connector lines
        wires = [
            ("Kiosk_Touchscreen_Bezel", "Compute_Pi5", "#38bdf8", "HDMI + USB-HID"),
            ("Kiosk_EStop", "MCU_ESP32_S3_Board", "#ef4444", "24V Safety Cut"),
            ("Network_Gigabit_Router", "Printer_MA4000x_Body", "#22c55e", "LAN 631/161/9100"),
            ("UPS_600VA_Unit", "PreHeater_PTC_24V", "#f59e0b", "24V + KSD301"),
            ("Opto_74HC14_Board", "Output_Flags_Omron", "#a855f7", "74HC14 Int"),
            ("Printer_MA4000x_Body", "Output_Flags_Omron", "#e2e8f0", "A4 Exit Throat"),
        ]
        for src, dst, col, _lbl in wires:
            if src in block_centers and dst in block_centers:
                x1, y1 = block_centers[src]
                x2, y2 = block_centers[dst]
                mx = (x1 + x2) // 2
                parts.append(
                    f'<path d="M {x1} {y1} C {mx} {y1}, {mx} {y2}, {x2} {y2}" '
                    f'fill="none" stroke="{col}" stroke-width="2" stroke-opacity="0.55" stroke-dasharray="5 3"/>'
                )

        parts.append("</svg>")
        svg = "\n".join(parts)
        output_svg_path.parent.mkdir(parents=True, exist_ok=True)
        output_svg_path.write_text(svg, encoding="utf-8")
        return svg
