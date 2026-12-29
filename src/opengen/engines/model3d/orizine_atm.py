"""
Exact Orizine Self-Service Print ATM 3D Assembly — Orange & Black Retail Theme.
Features:
- Matte black & Orizine Orange chassis inspired by ORIZINE KIOSK (a360.co/4AMCQlZ)
- Small 10" display + physical 4x3 tactile numeric keypad (PIN entry -> live A4 flow)
- High-detail parented sub-assemblies for clean Single-Part Close-Up inspection
- Exact hardware BOM & wiring from ATM_HARDWARE_BOM_REPORT.md & hardware_supervisor.py
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from opengen.engines.model3d.hardware_parts import (
    add_esp32_s3_board,
    add_fan_120mm,
    add_kyocera_ma4000x,
    add_opto_isolation_board,
    add_ptc_heater_assembly,
    add_raspberry_pi_5,
    add_router_unit,
    add_stepper_motor,
    add_tmc2209_driver,
    make_box,
)
from opengen.engines.model3d.specs import (
    AnimationClipSpec,
    AnimationKeyframeSpec,
    AnimationTrackSpec,
    BuildStepSpec,
    CameraPresetSpec,
    ConnectionPathSpec,
    GeometryPartSpec,
    HardnessSpec,
    MaterialSpec,
    SceneAssemblySpec,
    SceneNodeSpec,
    ZoneSpec,
)


def _atm_materials() -> Dict[str, MaterialSpec]:
    return {
        "kiosk_black": MaterialSpec("kiosk_black", (0.07, 0.08, 0.10, 1.0), metallic=0.35, roughness=0.45),
        "kiosk_orange": MaterialSpec("kiosk_orange", (0.96, 0.42, 0.06, 1.0), metallic=0.22, roughness=0.34, emissive=(0.08, 0.02, 0.0)),
        "steel_frame": MaterialSpec("steel_frame", (0.14, 0.17, 0.22, 1.0), metallic=0.72, roughness=0.38),
        "aluminum": MaterialSpec("aluminum", (0.76, 0.79, 0.83, 1.0), metallic=0.88, roughness=0.28),
        "thermal_foam": MaterialSpec("thermal_foam", (0.90, 0.54, 0.15, 1.0), metallic=0.0, roughness=0.72),
        "kyocera_body": MaterialSpec("kyocera_body", (0.88, 0.89, 0.90, 1.0), metallic=0.05, roughness=0.45),
        "kyocera_dark": MaterialSpec("kyocera_dark", (0.14, 0.15, 0.18, 1.0), metallic=0.12, roughness=0.50),
        "screen_glow": MaterialSpec(
            "screen_glow", (0.05, 0.12, 0.18, 1.0), metallic=0.1, roughness=0.15, emissive=(0.18, 0.08, 0.02)
        ),
        "qr_plate": MaterialSpec("qr_plate", (0.98, 0.98, 0.99, 1.0), metallic=0.0, roughness=0.28),
        "estop_red": MaterialSpec(
            "estop_red", (0.88, 0.12, 0.14, 1.0), metallic=0.1, roughness=0.30, emissive=(0.25, 0.02, 0.02)
        ),
        "safety_yellow": MaterialSpec("safety_yellow", (0.96, 0.78, 0.10, 1.0), metallic=0.15, roughness=0.35),
        "pcb_green": MaterialSpec("pcb_green", (0.07, 0.48, 0.24, 1.0), metallic=0.25, roughness=0.38),
        "pcb_dark": MaterialSpec("pcb_dark", (0.08, 0.20, 0.36, 1.0), metallic=0.25, roughness=0.38),
        "tmc_purple": MaterialSpec("tmc_purple", (0.40, 0.18, 0.62, 1.0), metallic=0.22, roughness=0.38),
        "copper_heat": MaterialSpec(
            "copper_heat", (0.88, 0.36, 0.14, 1.0), metallic=0.62, roughness=0.34, emissive=(0.28, 0.06, 0.01)
        ),
        "paper_stack": MaterialSpec("paper_stack", (0.97, 0.97, 0.95, 1.0), metallic=0.0, roughness=0.80),
        "sensor_cyan": MaterialSpec(
            "sensor_cyan", (0.05, 0.75, 0.88, 1.0), metallic=0.2, roughness=0.3, emissive=(0.04, 0.26, 0.32)
        ),
        "rubber_black": MaterialSpec("rubber_black", (0.07, 0.07, 0.08, 1.0), metallic=0.0, roughness=0.80),
        "wire_ac": MaterialSpec("wire_ac", (0.94, 0.22, 0.22, 1.0), metallic=0.1, roughness=0.45, emissive=(0.22, 0.02, 0.02)),
        "wire_dc24": MaterialSpec("wire_dc24", (0.98, 0.56, 0.08, 1.0), metallic=0.1, roughness=0.45, emissive=(0.18, 0.08, 0.0)),
        "wire_serial": MaterialSpec("wire_serial", (0.20, 0.78, 0.98, 1.0), metallic=0.1, roughness=0.42, emissive=(0.04, 0.18, 0.28)),
        "wire_lan": MaterialSpec("wire_lan", (0.16, 0.84, 0.46, 1.0), metallic=0.1, roughness=0.42, emissive=(0.02, 0.20, 0.08)),
        "wire_io": MaterialSpec("wire_io", (0.72, 0.38, 0.98, 1.0), metallic=0.1, roughness=0.42, emissive=(0.12, 0.04, 0.22)),
        "path_paper": MaterialSpec("path_paper", (0.95, 0.97, 1.0, 1.0), metallic=0.0, roughness=0.35, emissive=(0.15, 0.18, 0.22)),
    }


def _cable_category_material(category: str) -> str:
    return {
        "ac_power": "wire_ac",
        "dc_power": "wire_dc24",
        "data_serial": "wire_serial",
        "data_lan": "wire_lan",
        "sensor_io": "wire_io",
        "paper_path": "path_paper",
    }.get(category, "wire_serial")


class OrizineAtmBlueprint:
    """
    Orange & Black Orizine Print ATM Digital Twin (680 x 1458 x 876 mm)
    with small screen + tactile 4x3 keypad (PIN -> live A4 flow) and detailed single-part views.
    """

    ENCLOSURE_W_MM = 680.0
    ENCLOSURE_H_MM = 1458.0
    ENCLOSURE_D_MM = 876.0

    @classmethod
    def build(cls, input_tier: str = "custom_elevator") -> SceneAssemblySpec:
        nodes: List[SceneNodeSpec] = []

        # --- 1. Base Plinth, Recessed Casters & Frame ---
        nodes.append(make_box(
            "Base_Plate", "Steel Base Plinth", "Power & Cooling", "kiosk_black",
            (680.0, 26.0, 876.0), (0.0, 42.0, 0.0), bevel_mm=3.0, explode_mm=(0.0, -80.0, 0.0),
            bom_ref="BOM-7.4 Base Plate",
            plain_role="Thick steel bottom platform carrying the printer, paper stack, and electronics.",
            location_text="Bottom floor of the ATM cabinet.",
            plain_connections=("Bolts to the 4 corner frame posts and 4 recessed casters.",),
            why_it_matters="Keeps the 60+ kg machine steady during 40 ppm printing.",
            focus_view="isometric_hero",
        ))
        for idx, (fx, fz) in enumerate(((-282.0, 382.0), (282.0, 382.0), (-282.0, -382.0), (282.0, -382.0)), 1):
            nodes.append(SceneNodeSpec(
                node_id=f"Recessed_Foot_{idx}", label=f"Recessed Locking Caster #{idx}",
                subsystem="Enclosure", material="rubber_black",
                geometry=GeometryPartSpec("cylinder", (26.0, 28.0, 0.0), HardnessSpec(bevel_mm=0.0), segments=20),
                translation_mm=(fx, 14.0, fz), explode_vector_mm=(0.0, -110.0, 0.0), bom_ref="BOM-7.4 Recessed Casters",
            ))

        for idx, (cx, cz) in enumerate(((-325.0, 423.0), (325.0, 423.0), (-325.0, -423.0), (325.0, -423.0)), 1):
            nodes.append(make_box(
                f"Frame_Pillar_{idx}", f"Orange Corner Pillar Trim #{idx}", "Enclosure", "kiosk_orange",
                (26.0, 1345.0, 26.0), (cx, 725.0, cz), bevel_mm=2.0,
                explode_mm=(cx * 0.25, 0.0, cz * 0.2), bom_ref="BOM-7.1 Frame",
            ))

        for side, sx in (("Left", -338.0), ("Right", 338.0)):
            nodes.append(make_box(
                f"Side_Panel_{side}", f"{side} Matte Black Side Panel (Orange Stripe)", "Outside Kiosk", "kiosk_black",
                (4.0, 1345.0, 868.0), (sx, 725.0, 0.0), bevel_mm=2.5,
                explode_mm=(sx * 0.75, 0.0, 0.0), bom_ref="BOM-7.1 Enclosure",
                plain_role=f"{side} matte black kiosk side panel with Orizine Orange branding and lower cooling air vents.",
                location_text=f"{side} outer wall, 12.8 cm clear of the Kyocera printer.",
                plain_connections=("Lower Side Intake -> Feeds cool room air across the printer side fans.",),
                why_it_matters="12.8 cm side spacing keeps the printer strictly below 32.5°C.",
                focus_view="isometric_hero",
            ))
            nodes.append(make_box(
                f"Side_Vent_{side}", f"{side} Filtered Cooling Intake", "Power & Cooling", "kiosk_orange",
                (6.0, 140.0, 280.0), (sx, 580.0, 20.0), bevel_mm=1.0,
                explode_mm=(sx * 0.8, 0.0, 0.0),
            ))

        nodes.append(make_box(
            "Top_Cap_Body6", "Orange & Black ORIZINE Top Crown", "Outside Kiosk", "kiosk_orange",
            (686.0, 88.0, 882.0), (0.0, 1414.0, 0.0), bevel_mm=8.0,
            explode_mm=(0.0, 180.0, 0.0), bom_ref="BOM-7.1 Top Cap",
            plain_role="Bold orange-and-black top crown displaying 'ORIZINE PRINT ATM' and shielding the upper exhaust fans.",
            location_text="Top of the ATM (141 cm height).",
            plain_connections=("Sits directly above the 2x 120mm Rear Exhaust Fans.",),
            why_it_matters="High-visibility orange branding draws walk-in customers.",
            focus_view="front_kiosk",
        ))

        # --- 2. Orange & Black Front Panels, Small Screen + Tactile Keypad, Pickup Slot, QR, ESTOP ---
        nodes.append(SceneNodeSpec(
            node_id="Front_Door_Hinge", label="Front Service Door Hinge",
            subsystem="Enclosure", material="kiosk_orange", translation_mm=(-334.0, 345.0, 434.0),
        ))
        nodes.append(make_box(
            "Enclosure_Door_Front", "Lower Black Front Service Door (QR + Guide)", "Outside Kiosk", "kiosk_black",
            (668.0, 625.0, 18.0), (334.0, 0.0, 0.0), bevel_mm=5.0, parent="Front_Door_Hinge",
            explode_mm=(0.0, 0.0, 250.0), bom_ref="BOM-7.2 Front Service Door",
            plain_role="Lockable lower door holding the QR plate and 3-step guide. Swings open 110° for fast A4 paper refills.",
            location_text="Lower front face of the ATM.",
            plain_connections=("Opens forward so staff can pull Cassette 1 out 38 cm.",),
            why_it_matters="Protects paper stock while allowing 30-second refills.",
            focus_view="front_kiosk",
        ))
        nodes.append(make_box(
            "Front_Upper_Fascia", "Upper Black Front Panel (Screen, Keypad & Pickup)", "Outside Kiosk", "kiosk_black",
            (668.0, 710.0, 20.0), (0.0, 1015.0, 434.0), bevel_mm=5.0, explode_mm=(0.0, 30.0, 220.0),
            meta={"zone": "zone_kiosk"},
        ))
        nodes.append(SceneNodeSpec(
            node_id="Rear_Door_Hinge", label="Rear Maintenance Door Hinge",
            subsystem="Enclosure", material="kiosk_orange", translation_mm=(332.0, 705.0, -434.0),
        ))
        nodes.append(make_box(
            "Enclosure_Door_Rear", "Rear Maintenance Door", "Enclosure", "kiosk_black",
            (664.0, 1320.0, 18.0), (-332.0, 0.0, 0.0), bevel_mm=4.0, parent="Rear_Door_Hinge",
            explode_mm=(0.0, 0.0, -250.0), bom_ref="BOM-7.3 Rear Maintenance Door",
        ))

        # Small 10" Display (Left-Center Upper Front) + Physical 4x3 Keypad (Right of Small Screen)
        nodes.append(make_box(
            "Kiosk_Touchscreen_Bezel", "Small 10\" Status & A4 Flow Screen",
            "Outside Kiosk", "kiosk_orange", (265.0, 175.0, 24.0), (-85.0, 1170.0, 442.0),
            rot_deg=(-12.0, 0.0, 0.0), bevel_mm=4.0, explode_mm=(0.0, 60.0, 290.0),
            bom_ref="BOM-1.2 Small 10in Screen",
            plain_role="Compact customer screen. Shows Phone/PIN entry, then switches live to an animated A4 Paper Flow progress view once your PIN is accepted.",
            location_text="Upper-left front panel at 117 cm height, tilted slightly upward.",
            plain_connections=(
                "HDMI Video Cable <- Driven by Raspberry Pi 5.",
                "5V Power <- Fed from the UPS-backed 5V/5A adapter.",
            ),
            why_it_matters="Compact screen keeps cost & heat low while showing customers every stage of their A4 print live.",
            focus_view="front_kiosk", anatomy_group="kiosk_ui", callout_label="10\" Status & A4 Flow Screen",
            meta={"zone": "zone_kiosk", "interface": "HDMI -> Pi 5"},
        ))
        nodes.append(make_box(
            "Kiosk_Touchscreen_Display", "Active Small Screen Panel (PIN -> A4 Flow)",
            "Kiosk UI", "screen_glow", (236.0, 145.0, 4.0), (0.0, 0.0, 12.0),
            bevel_mm=0.5, parent="Kiosk_Touchscreen_Bezel", anatomy_group="kiosk_ui",
        ))

        # Physical 4x3 Tactile Numeric Keypad (Right of Small Screen)
        kp_root = "Kiosk_Keypad_Module"
        nodes.append(make_box(
            kp_root, "4x3 Physical PIN Keypad",
            "Outside Kiosk", "kyocera_dark", (132.0, 175.0, 22.0), (145.0, 1170.0, 442.0),
            rot_deg=(-12.0, 0.0, 0.0), bevel_mm=3.5, explode_mm=(30.0, 60.0, 290.0),
            bom_ref="BOM-1.2 Tactile Keypad",
            plain_role="Rugged 12-button numeric keypad (0–9, Clear, Enter) where users punch in their Phone Number & 6-digit PIN to start printing.",
            location_text="Upper-right front panel right beside the small 10\" screen.",
            plain_connections=("USB HID Cable -> Sends keypresses straight into Raspberry Pi 5.",),
            why_it_matters="Physical tactile keys work reliably even with wet fingers or outdoor glare.",
            focus_view="front_kiosk", anatomy_group="kiosk_ui", callout_label="4x3 Physical Keypad -> Pi 5 USB",
        ))
        for r_idx in range(4):
            for c_idx in range(3):
                is_go = (r_idx == 3 and c_idx == 2)
                is_clr = (r_idx == 3 and c_idx == 0)
                mat = "kiosk_orange" if is_go else ("estop_red" if is_clr else "aluminum")
                kx = -34.0 + c_idx * 34.0
                ky = 48.0 - r_idx * 32.0
                nodes.append(make_box(
                    f"{kp_root}_Key_{r_idx}_{c_idx}", f"Keypad Key ({r_idx},{c_idx})",
                    "Outside Kiosk", mat, (25.0, 22.0, 8.0), (kx, ky, 13.0),
                    bevel_mm=1.2, parent=kp_root, anatomy_group="kiosk_ui",
                ))

        # QR Plate & Pickup Slot
        nodes.append(make_box(
            "Kiosk_QR_Plate", "Walk-In QR Scan Plate (orizine.in/atm)",
            "Outside Kiosk", "qr_plate", (215.0, 215.0, 6.0), (0.0, 515.0, 446.0),
            bevel_mm=2.0, explode_mm=(0.0, 10.0, 290.0), bom_ref="BOM-1.5 QR Plate",
            plain_role="Large QR code plate. Customers scan this on their phone to upload PDFs/Word/PPT and pay via Razorpay.",
            location_text="Center of the lower black front door, right below the pickup slot.",
            plain_connections=("No wires — opens https://orizine.in/atm on any phone camera.",),
            why_it_matters="Lets walk-in users upload and pay in 30 seconds before typing their PIN on the keypad.",
            focus_view="front_kiosk", anatomy_group="kiosk_ui", callout_label="Walk-In QR Plate",
            meta={"zone": "zone_kiosk", "asset": "public/atm_qr_code.png"},
        ))

        nodes.append(make_box(
            "Pickup_Slot_Frame", "'COLLECT YOUR PRINTS HERE' Pickup Slot", "Outside Kiosk", "kiosk_orange",
            (315.0, 72.0, 26.0), (0.0, 765.0, 442.0), bevel_mm=3.0,
            explode_mm=(0.0, 0.0, 260.0),
            plain_role="Orange-trimmed customer print pickup window in the middle of the front panel.",
            location_text="Middle-center front face at 76.5 cm height.",
            plain_connections=("Connects directly to the Tilt-Drop Pickup Floor & Printer Exit.",),
            why_it_matters="Hands finished A4 pages safely to the customer while keeping internal mechanisms locked.",
            focus_view="front_kiosk", anatomy_group="exit_diverter", callout_label="Customer Print Slot",
        ))

        nodes.append(make_box(
            "EStop_Collar", "E-STOP Safety Collar", "Heat & Safety", "safety_yellow",
            (54.0, 54.0, 10.0), (-255.0, 825.0, 446.0), bevel_mm=1.5,
            explode_mm=(-60.0, 20.0, 290.0), bom_ref="BOM-2.4 ESTOP", anatomy_group="thermal_heater",
        ))
        nodes.append(SceneNodeSpec(
            node_id="Kiosk_EStop", label="Emergency Stop Button (ESTOP)",
            subsystem="Heat & Safety", material="estop_red",
            geometry=GeometryPartSpec("cylinder", (18.0, 24.0, 0.0), HardnessSpec(bevel_mm=0.0), axis="z"),
            translation_mm=(-255.0, 825.0, 460.0), explode_vector_mm=(-60.0, 20.0, 310.0),
            telemetry_key="estopActive", bom_ref="BOM-2.4 ESTOP",
            plain_role="Big red emergency safety button. Pressing it stops all motors and turns off the paper heater immediately.",
            location_text="Middle-left front panel for instant reach.",
            plain_connections=("Safety Loop Wire -> Cuts 24V power and alerts the ESP32-S3 board.",),
            why_it_matters="Mandatory physical safety shutoff.",
            focus_view="front_kiosk", anatomy_group="thermal_heater", callout_label="ESTOP (24V Safety Cut)",
            metadata={"zone": "zone_kiosk"},
        ))

        # --- 3. Zone C: Thermal Barrier Deck, High-Detail Finned PTC Heater, Safety Chain & Paper Elevator ---
        nodes.append(make_box(
            "Thermal_Barrier_Deck", "Thermal Insulation Divider Deck",
            "Heat & Safety", "thermal_foam", (616.0, 20.0, 640.0), (0.0, 435.0, 75.0), bevel_mm=1.5,
            explode_mm=(0.0, -40.0, 0.0), bom_ref="BOM-4.1 Thermal Barrier Deck",
            plain_role="Insulated divider shelf keeping warm dry paper air (32–40°C) below from heating up the laser printer (<32.5°C) above.",
            location_text="Horizontal divider shelf across the lower-middle cabinet (43.5 cm up).",
            plain_connections=("Physical thermal barrier between Pre-Heater below and Printer above.",),
            why_it_matters="Keeps paper dry without causing printer overheating.",
            focus_view="left_thermal_cutaway", anatomy_group="thermal_heater", callout_label="Thermal Divider (<32.5°C Guard)",
            meta={"zone": "zone_thermal"},
        ))
        add_ptc_heater_assembly(nodes, (0.0, 76.0, -100.0), (0.0, -90.0, -60.0))

        nodes.append(make_box(
            "Safety_KSD301_Fuse", "Thermal Cutout Switch (55°C + 72°C Fuse)",
            "Heat & Safety", "estop_red", (46.0, 22.0, 28.0), (145.0, 86.0, -100.0), bevel_mm=0.6,
            explode_mm=(40.0, -90.0, -60.0), bom_ref="BOM-4.4 Hardware Safety Chain",
            plain_role="Mechanical thermal safety cutout. Physically opens the heater circuit at 55°C (and permanently at 72°C).",
            location_text="Mounted right beside the 24V PTC Heater fins.",
            plain_connections=("Wired directly in series on the 24V heater power line.",),
            why_it_matters="Zero-software fire protection backup.",
            focus_view="left_thermal_cutaway", anatomy_group="thermal_heater", callout_label="KSD301 55°C + 72°C Fuse",
            meta={"zone": "zone_thermal"},
        ))
        nodes.append(make_box(
            "Sensor_SHT45_Chamber", "SHT45 Sensor #1 (Paper Chamber Temp/RH)",
            "Heat & Safety", "sensor_cyan", (24.0, 14.0, 24.0), (-195.0, 240.0, 40.0), bevel_mm=0.5,
            telemetry_key="paperChamberTempC", bom_ref="BOM-4.3 SHT45 Chamber",
            plain_role="Digital temperature & humidity sensor inside the lower paper drawer.",
            location_text="Left inner wall of the lower heated paper chamber.",
            plain_connections=("I2C Sensor Wire -> Reports chamber °C & % RH to ESP32-S3.",),
            why_it_matters="Controls Eco-Band heating (30°C idle, 38°C when printing).",
            focus_view="left_thermal_cutaway", anatomy_group="thermal_heater", callout_label="SHT45 #1 (38°C Chamber)",
            meta={"zone": "zone_thermal"},
        ))
        nodes.append(make_box(
            "Sensor_SHT45_Ambient", "SHT45 Sensor #2 (Printer Bay Temp Guard)",
            "Heat & Safety", "sensor_cyan", (24.0, 14.0, 24.0), (-235.0, 680.0, 90.0), bevel_mm=0.5,
            telemetry_key="printerAmbientTempC", bom_ref="BOM-4.3 SHT45 Ambient",
            plain_role="Watches the air temperature right beside the Kyocera printer to ensure it stays strictly below 32.5°C.",
            location_text="Left side of the printer bay near the Kyocera cooling intake (YC2).",
            plain_connections=("I2C Sensor Wire -> Reports printer bay temperature to ESP32-S3.",),
            why_it_matters="Pauses printing automatically if cooling fans ever get blocked.",
            focus_view="left_thermal_cutaway", anatomy_group="printer_core", callout_label="SHT45 #2 (<32.5°C Watch)",
            meta={"zone": "zone_printer"},
        ))

        nodes.append(make_box(
            "Input_Elevator_Stack", "2,000-Sheet A4 Paper Stack",
            "Printing & Paper", "paper_stack", (220.0, 220.0, 305.0), (0.0, 218.0, 105.0),
            bevel_mm=0.8, tier="custom_elevator", explode_mm=(0.0, -120.0, 90.0),
            telemetry_key="elevatorPositionPct", bom_ref="BOM-3.3 Bulk Paper",
            plain_role="High-capacity 2,000-sheet virgin 80 g/m² A4 paper stack (4 reams).",
            location_text="Lower-front paper elevator tray beneath the thermal divider.",
            plain_connections=("Rides upward on the Elevator Plate -> Feeds into Flap #1 & Printer.",),
            why_it_matters="8x larger capacity than a stock 250-sheet tray.",
            focus_view="left_thermal_cutaway", anatomy_group="input_elevator", callout_label="2,000-Sheet A4 Stack",
            meta={"zone": "zone_thermal"},
        ))
        nodes.append(make_box(
            "Input_Elevator_Platform", "Elevator Lift Plate + Height Sensors",
            "Printing & Paper", "aluminum", (250.0, 14.0, 330.0), (0.0, 100.0, 105.0),
            bevel_mm=1.0, tier="custom_elevator", explode_mm=(0.0, -150.0, 90.0),
            telemetry_key="elevatorHeightMm", bom_ref="BOM-3.3 Lift Assembly",
            anatomy_group="input_elevator", callout_label="Lift Plate (±1mm Limit)",
        ))
        add_stepper_motor(
            nodes, "Input_NEMA23_Screw", "NEMA 23 Paper Lift Motor",
            "Printing & Paper", 57.0, 76.0, (0.0, 118.0, -85.0),
            tier="custom_elevator", explode_mm=(0.0, -130.0, -60.0), bom_ref="BOM-3.3 NEMA 23",
            anatomy_group="input_elevator", callout_label="NEMA 23 Lift Motor",
        )
        nodes[-3].plain_role = "Strong NEMA 23 stepper motor turning the threaded steel lead screw to lift the 2,000-sheet paper stack smoothly."
        nodes[-3].location_text = "Bottom center behind the paper stack inside the lower chamber."
        nodes[-3].plain_connections = ("Motor Cable <- Driven by TMC2209 Chip #1.", "Lead Screw -> Lifts Elevator Plate along dual linear guide rails.")
        nodes[-3].why_it_matters = "Keeps the top sheet aligned at the exact pickup height."
        nodes[-3].focus_view = "left_thermal_cutaway"

        nodes.append(SceneNodeSpec(
            node_id="Input_Lead_Screw_Rod", label="Elevator Threaded Lift Rod",
            subsystem="Printing & Paper", material="aluminum",
            geometry=GeometryPartSpec("cylinder", (6.5, 240.0, 0.0), HardnessSpec(bevel_mm=0.0), segments=14),
            translation_mm=(0.0, 175.0, 0.0), parent="Input_NEMA23_Screw", tier="custom_elevator",
            anatomy_group="input_elevator", callout_label="Acme Lead Screw",
        ))
        nodes.append(make_box(
            "Input_Lead_Nut", "Brass Lead-Screw Lift Bracket",
            "Printing & Paper", "kiosk_orange", (44.0, 22.0, 48.0), (0.0, 102.0, -72.0),
            bevel_mm=1.0, tier="custom_elevator", anatomy_group="input_elevator", callout_label="Lead Nut -> Lift Plate",
        ))
        for r_side, rx in (("L", -115.0), ("R", 115.0)):
            nodes.append(SceneNodeSpec(
                node_id=f"Input_Guide_Rail_{r_side}", label=f"Elevator Chrome Guide Rail {r_side}",
                subsystem="Printing & Paper", material="aluminum",
                geometry=GeometryPartSpec("cylinder", (6.0, 290.0, 0.0), HardnessSpec(bevel_mm=0.0), segments=12),
                translation_mm=(rx, 210.0, -60.0), tier="custom_elevator", anatomy_group="input_elevator",
            ))
        nodes.append(make_box(
            "Input_Flap1_Diverter", "Flap #1 Double-Sheet Guard & Kick-Back",
            "Printing & Paper", "kiosk_orange", (220.0, 12.0, 65.0), (0.0, 392.0, 240.0),
            rot_deg=(12.0, 0.0, 0.0), bevel_mm=0.8, tier="custom_elevator",
            telemetry_key="doubleFeedDetected", bom_ref="BOM-3.3 Flap #1",
            plain_role="Stage-1 anti-jam gate. Kicks double-fed pages into the scrap tray BEFORE they enter the printer.",
            location_text="Top-front of the bulk paper stack.",
            plain_connections=("Servo + Ultrasonic Wires <-> Controlled by ESP32-S3 (`PRE_FEED_REJECT`).",),
            why_it_matters="Stops double-sheet jams before paper ever reaches the printer.",
            focus_view="left_thermal_cutaway", anatomy_group="input_elevator", callout_label="Flap #1 Double-Feed Guard",
        ))
        nodes.append(make_box(
            "Input_Scrap_Tray", "Pre-Feed Scrap Tray (30-Sheet Max)",
            "Printing & Paper", "kiosk_black", (230.0, 42.0, 110.0), (0.0, 345.0, 325.0),
            bevel_mm=1.0, tier="custom_elevator", explode_mm=(0.0, -60.0, 160.0),
            bom_ref="BOM-3.3 Input Scrap Tray", anatomy_group="input_elevator", callout_label="Input Scrap Tray (30s)",
        ))
        for p_idx, py in enumerate((318.0, 434.0), 1):
            nodes.append(make_box(
                f"Printer_PF1100_{p_idx}", f"Kyocera PF-1100 Drawer #{p_idx} (250 Sheets)",
                "Printing & Paper", "kyocera_body", (417.0, 112.0, 520.0), (0.0, py, 95.0),
                bevel_mm=2.5, tier="pf1100", explode_mm=(0.0, -40.0 * p_idx, 120.0),
                bom_ref="BOM-3.2 PF-1100",
            ))

        # --- 4. Zone B: Kyocera ECOSYS MA4000x ---
        printer_base_y = 465.0 if input_tier != "pf1100" else 497.0
        add_kyocera_ma4000x(nodes, printer_base_y=printer_base_y)

        # --- 5. Zone D: Coupled Exit Diverter Mechanism, Pickup Bay & Rear Reject Bin ---
        exit_y = printer_base_y + 320.0
        nodes.append(make_box(
            "Output_Flags_Omron", "2x Omron Optical Exit Sensors (Left/Right)",
            "Printing & Paper", "sensor_cyan", (230.0, 22.0, 26.0), (0.0, exit_y + 18.0, 286.0),
            bevel_mm=0.5, tier="motorized_diverter", bom_ref="BOM-5.1 Exit Optical Flags",
            plain_role="Two slotted light-beam switches at the printer exit slot checking that every page clears straight and on time.",
            location_text="Right at the Kyocera MA4000x paper exit throat (78.5 cm height).",
            plain_connections=("Signal Wires -> Cleaned by the 74HC14 board and counted by ESP32-S3 (`PAGE_EXITED`).",),
            why_it_matters="Detects crooked exits (>15ms skew) and triggers automatic page reprint recovery.",
            focus_view="exit_throat_macro", anatomy_group="exit_diverter", callout_label="2x Omron Exit Flags",
            meta={"zone": "zone_diverter"},
        ))
        nodes.append(SceneNodeSpec(
            node_id="Output_Omron_Beam", label="Optical Exit Sensor Beam",
            subsystem="Printing & Paper", material="sensor_cyan",
            geometry=GeometryPartSpec("cylinder", (2.0, 220.0, 0.0), HardnessSpec(bevel_mm=0.0), axis="x", segments=10),
            translation_mm=(0.0, exit_y + 12.0, 286.0), tier="motorized_diverter", anatomy_group="exit_diverter",
        ))
        nodes.append(SceneNodeSpec(
            node_id="Output_Pinch_NEMA17", label="Silicone Exit Pinch Rollers",
            subsystem="Printing & Paper", material="rubber_black",
            geometry=GeometryPartSpec("cylinder", (14.0, 260.0, 0.0), HardnessSpec(bevel_mm=0.0), axis="x"),
            translation_mm=(0.0, exit_y, 312.0), tier="motorized_diverter", bom_ref="BOM-5.2 Output Pinch Transport",
            anatomy_group="exit_diverter", callout_label="Silicone Exit Pinch Rollers",
        ))
        for b_side, bx in (("L", -124.0), ("R", 124.0)):
            nodes.append(make_box(
                f"Output_Bearing_{b_side}", f"Roller Bearing Block {b_side}",
                "Printing & Paper", "aluminum", (14.0, 34.0, 34.0), (bx, exit_y, 312.0),
                bevel_mm=0.6, tier="motorized_diverter", anatomy_group="exit_diverter",
            ))
        nodes.append(make_box(
            "Output_Drive_Belt", "GT2 Timing Belt (NEMA 17 -> Rollers)",
            "Printing & Paper", "kiosk_orange", (40.0, 12.0, 36.0), (140.0, exit_y, 312.0),
            bevel_mm=0.5, tier="motorized_diverter", anatomy_group="exit_diverter",
            callout_label="GT2 Belt Drive",
        ))
        add_stepper_motor(
            nodes, "Output_NEMA17_Motor", "NEMA 17 Exit Roller Motor",
            "Printing & Paper", 42.0, 40.0, (158.0, exit_y - 34.0, 312.0),
            tier="motorized_diverter", bom_ref="BOM-5.2 NEMA 17",
            anatomy_group="exit_diverter", callout_label="NEMA 17 Exit Motor",
        )
        nodes[-3].plain_role = "Fast NEMA 17 motor driving the silicone exit pinch rollers via GT2 belt to pull finished sheets cleanly—or reverse skewed sheets."
        nodes[-3].location_text = "Mounted right beside the printer exit slot, belted to the exit pinch rollers."
        nodes[-3].plain_connections=("GT2 Timing Belt -> Turns the Silicone Exit Pinch Rollers.", "Motor Cable <- Driven by TMC2209 Chip #2.")
        nodes[-3].why_it_matters = "Delays pulling until 2-sided duplex reversal completes inside the printer."
        nodes[-3].focus_view = "exit_throat_macro"

        nodes.append(make_box(
            "Output_Flap2_Diverter", "Flap #2 Exit Diverter Gate",
            "Printing & Paper", "kiosk_orange", (240.0, 10.0, 68.0), (0.0, exit_y - 6.0, 340.0),
            rot_deg=(-10.0, 0.0, 0.0), bevel_mm=0.8, tier="motorized_diverter", bom_ref="BOM-5.3 Diverter Gate Flap #2",
            plain_role="Traffic switch flap. Good pages go forward to the customer; crooked or unclaimed pages go backward down the Rear Reject Chute.",
            location_text="Between the printer exit rollers and the front pickup slot.",
            plain_connections=("Servo Wire <- Controlled by ESP32-S3.",),
            why_it_matters="Keeps Customer A's uncollected pages from mixing with Customer B's job.",
            focus_view="exit_throat_macro", anatomy_group="exit_diverter", callout_label="Flap #2 Diverter Gate",
        ))
        nodes.append(make_box(
            "Pickup_Bay_TiltFloor", "Tilt-Drop Pickup Floor (Load Cell + IR)",
            "Outside Kiosk", "aluminum", (265.0, 12.0, 185.0), (0.0, exit_y - 36.0, 368.0),
            bevel_mm=1.2, explode_mm=(0.0, -20.0, 200.0), telemetry_key="exitTrayOccupied",
            bom_ref="BOM-5.4 Customer Pickup Bay",
            plain_role="Motorized tray floor with a 1kg weight sensor (HX711) and IR beam. Knows when you take your prints and clears forgotten piles after 90–120s.",
            location_text="Just inside the 'COLLECT YOUR PRINTS HERE' slot.",
            plain_connections=("Load Cell + IR Wires -> Sends `TRAY_CLEARED` to ESP32-S3.",),
            why_it_matters="Protects privacy and keeps the slot clear for the next customer.",
            focus_view="exit_throat_macro", anatomy_group="exit_diverter", callout_label="Tilt-Drop Tray (HX711 Load Cell)",
            meta={"zone": "zone_diverter"},
        ))
        nodes.append(SceneNodeSpec(
            node_id="Rear_Reject_Chute", label="Rear Reject Slide Chute",
            subsystem="Printing & Paper", material="aluminum",
            geometry=GeometryPartSpec("chute", (240.0, 52.0, 320.0), HardnessSpec(wall_thickness_mm=2.5), slope_drop_mm=240.0),
            translation_mm=(-120.0, 540.0, -210.0), tier="motorized_diverter",
            explode_vector_mm=(-90.0, 0.0, -180.0), bom_ref="BOM-5.3 Rear Reject Chute",
            anatomy_group="exit_diverter", callout_label="35° Rear Reject Chute",
        ))
        nodes.append(make_box(
            "Rear_Reject_Bin", "Rear Reject Bin (+ Fullness Laser)",
            "Printing & Paper", "kiosk_black", (275.0, 310.0, 240.0), (-145.0, 205.0, -270.0),
            bevel_mm=2.0, tier="motorized_diverter", explode_mm=(-100.0, -40.0, -200.0),
            telemetry_key="rejectBinPct", bom_ref="BOM-5.3 Rear Reject Bin",
            plain_role="Removable rear bin catching rejected or abandoned sheets. Uses a VL53L0X laser sensor to warn Admin at 95% full.",
            location_text="Lower-left rear cavity behind the printer.",
            plain_connections=("VL53L0X ToF Laser -> Reports bin % full over I2C to ESP32-S3.",),
            why_it_matters="Prevents rejected sheets from backing up into the chute.",
            focus_view="rear_backplane", anatomy_group="exit_diverter", callout_label="Rear Reject Bin (VL53L0X)",
            meta={"zone": "zone_diverter"},
        ))

        # --- 6. Animated Active A4 Paper Sheet ---
        nodes.append(make_box(
            "Paper_Sheet_Active", "Animated A4 Print Sheet (80 g/m²)",
            "Printing & Paper", "paper_stack", (210.0, 2.0, 297.0), (0.0, 330.0, 105.0),
            bevel_mm=0.2,
        ))

        # --- 7. Zone E: Rear-Facing Aluminum Electronics Backplane + DIN Rails ---
        nodes.append(make_box(
            "Electronics_Backplane", "Rear Aluminum Electronics Plate",
            "Brains & Chips", "aluminum", (560.0, 350.0, 8.0), (0.0, 1145.0, -252.0),
            bevel_mm=1.5, explode_mm=(0.0, 40.0, -160.0), bom_ref="BOM-7.1 Electronics Backplane",
            anatomy_group="rear_brains", meta={"zone": "zone_compute"},
        ))
        for r_idx, ry in enumerate((1235.0, 1075.0), 1):
            nodes.append(make_box(
                f"Backplane_DIN_Rail_{r_idx}", f"Aluminum DIN Rail #{r_idx}",
                "Brains & Chips", "steel_frame", (520.0, 14.0, 8.0), (0.0, ry, -258.0),
                bevel_mm=0.5, anatomy_group="rear_brains",
            ))
        add_raspberry_pi_5(nodes, (-195.0, 1235.0, -262.0), (-40.0, 40.0, -190.0))
        add_router_unit(nodes, (-15.0, 1230.0, -272.0), (0.0, 40.0, -190.0))
        nodes.append(make_box(
            "PSU_24V_10A", "24V / 10A Power Supply (Motors & Heater)",
            "Power & Cooling", "aluminum", (195.0, 110.0, 50.0), (165.0, 1230.0, -282.0),
            bevel_mm=1.5, explode_mm=(40.0, 40.0, -190.0), bom_ref="BOM-6.3 24V/10A PSU",
            plain_role="Industrial 24V DC power supply feeding all stepper motors, servos, exhaust fans, and the paper pre-heater.",
            location_text="Upper-right corner of the rear electronics plate.",
            plain_connections=("AC In <- Protected by the 600VA UPS.", "24V Out -> Feeds TMC2209s, Fans & PTC Heater."),
            why_it_matters="Separates noisy motor power from the 5V Raspberry Pi.",
            focus_view="rear_backplane", anatomy_group="power_cooling", callout_label="24V/10A Industrial PSU",
            meta={"zone": "zone_compute"},
        ))
        nodes.append(make_box(
            "PSU_5V_5A_PD", "5V / 5A Power Supply (Pi 5 & Screen)",
            "Power & Cooling", "kyocera_dark", (95.0, 62.0, 32.0), (-195.0, 1075.0, -274.0),
            bevel_mm=1.0, explode_mm=(-40.0, 20.0, -190.0), bom_ref="BOM-6.3 5V/5A PSU",
            plain_role="Dedicated 5V/5A USB-C power adapter for Raspberry Pi 5, small screen, and keypad.",
            location_text="Lower-left corner of the rear electronics plate, right below Pi 5.",
            plain_connections=("AC In <- Plugged into the 600VA UPS.", "5V Out -> Powers Pi 5 & Screen."),
            why_it_matters="Prevents low-voltage brownouts during busy print queues.",
            focus_view="rear_backplane", anatomy_group="power_cooling", callout_label="5V/5A Pi PSU",
            meta={"zone": "zone_compute"},
        ))
        add_esp32_s3_board(nodes, (-30.0, 1075.0, -262.0), (0.0, 20.0, -190.0))
        add_tmc2209_driver(nodes, 1, "NEMA 23 Paper Lift", (58.0, 1095.0, -262.0), (20.0, 20.0, -190.0))
        add_tmc2209_driver(nodes, 2, "NEMA 17 Exit Pinch", (86.0, 1095.0, -262.0), (20.0, 20.0, -190.0))
        add_tmc2209_driver(nodes, 3, "Reverse Kick-Back", (114.0, 1095.0, -262.0), (20.0, 20.0, -190.0))
        add_opto_isolation_board(nodes, (200.0, 1075.0, -262.0), (40.0, 20.0, -190.0))

        nodes.append(make_box(
            "UPS_600VA_Unit", "600-1000VA Battery Backup (UPS)",
            "Power & Cooling", "kyocera_dark", (155.0, 215.0, 240.0), (195.0, 155.0, -270.0),
            bevel_mm=2.5, explode_mm=(100.0, -40.0, -200.0), bom_ref="BOM-6.1..6.2 UPS",
            plain_role="Battery backup keeping Pi 5, Router, Screen, Keypad & ESP32-S3 alive during brief power cuts.",
            location_text="Lower-right rear corner on the base plinth.",
            plain_connections=("AC In <- Rear 16A Inlet.", "UPS Out -> Powers 5V/5A PSU, 24V/10A PSU & Router (NEVER the Printer!)."),
            why_it_matters="Laser printers draw 1,100W surges that overload small UPS boxes.",
            focus_view="rear_backplane", anatomy_group="power_cooling", callout_label="600VA UPS (DC Only)",
            meta={"zone": "zone_compute"},
        ))
        nodes.append(make_box(
            "AC_Inlet_16A_Surge", "Main 16A Wall Power Inlet & Breaker",
            "Power & Cooling", "estop_red", (95.0, 55.0, 34.0), (210.0, 75.0, -420.0),
            bevel_mm=1.0, explode_mm=(100.0, -50.0, -220.0), bom_ref="BOM-6.1 16A AC Surge",
            plain_role="Recessed heavy-duty 16A wall power inlet + surge breaker.",
            location_text="Bottom-right rear panel.",
            plain_connections=("Direct 16A Line -> Feeds Kyocera Printer.", "UPS Line -> Feeds 600VA Battery Backup."),
            why_it_matters="Clean single wall cord with dedicated 16A protection.",
            focus_view="rear_backplane", anatomy_group="power_cooling", callout_label="16A AC Surge Inlet",
            meta={"zone": "zone_compute"},
        ))
        for fan_idx, fx in enumerate((-125.0, 125.0), 1):
            add_fan_120mm(nodes, fan_idx, (fx, 1345.0, -408.0), (fx * 0.3, 80.0, -240.0))

        # --- 8. Zones & Routed 3D Wiring Paths ---
        zones = [
            ZoneSpec("zone_kiosk", "Zone A · Outside Customer Face", "#f97316", (0.0, 950.0, 440.0), (668.0, 900.0, 80.0),
                     "Orange & black customer face: Small 10\" screen, 4x3 Keypad, Pickup Slot, QR Plate & ESTOP.", ()),
            ZoneSpec("zone_printer", "Zone B · Printer Engine Core", "#22c55e", (0.0, 685.0, 76.0), (640.0, 460.0, 460.0),
                     "Kyocera ECOSYS MA4000x centered with 128mm side airflow channels.", ()),
            ZoneSpec("zone_thermal", "Zone C · Thermal & Paper Lift", "#f59e0b", (0.0, 235.0, 85.0), (620.0, 405.0, 640.0),
                     "Insulated divider keeps 32–40°C warm dry paper below and cool printer above.", ()),
            ZoneSpec("zone_diverter", "Zone D · Exit Diverter & Reject", "#ec4899", (-30.0, 520.0, 60.0), (420.0, 620.0, 760.0),
                     "Omron exit sensors -> NEMA 17 rollers -> Flap #2 -> Pickup Slot or Rear Reject Bin.", ()),
            ZoneSpec("zone_compute", "Zone E · Brains & Power Backplane", "#a855f7", (0.0, 760.0, -260.0), (580.0, 1320.0, 240.0),
                     "Rear electronics plate: Pi 5, Router, ESP32-S3, 3x TMC2209, 74HC14 optos, PSUs, UPS & Fans.", ()),
        ]

        connections = [
            ConnectionPathSpec(
                "wire_ac_printer", "16A Wall Power -> Printer", "ac_power", "#ef4444",
                "AC_Inlet_16A_Surge", "Printer_MA4000x_Body", "Dedicated 16A Surge Line (Bypasses UPS for 1,100W Fuser)",
                ((210.0, 75.0, -405.0), (260.0, 75.0, -180.0), (260.0, 540.0, -180.0), (160.0, 540.0, -120.0)), radius_mm=4.5,
            ),
            ConnectionPathSpec(
                "wire_ac_to_ups", "16A Wall Power -> 600VA UPS", "ac_power", "#ef4444",
                "AC_Inlet_16A_Surge", "UPS_600VA_Unit", "16A Surge -> 600VA Battery Backup",
                ((210.0, 75.0, -405.0), (195.0, 75.0, -330.0), (195.0, 155.0, -270.0)), radius_mm=4.0,
            ),
            ConnectionPathSpec(
                "wire_ups_to_psus", "UPS -> 24V & 5V Power Supplies", "dc_power", "#f59e0b",
                "UPS_600VA_Unit", "PSU_24V_10A", "Protected UPS Outlet -> Backplane Power Bricks",
                ((195.0, 260.0, -270.0), (255.0, 260.0, -260.0), (255.0, 1230.0, -280.0), (165.0, 1230.0, -282.0)), radius_mm=4.0,
            ),
            ConnectionPathSpec(
                "wire_24v_heater", "24V Power -> Paper Pre-Heater (via Safety Cutoff)", "dc_power", "#f59e0b",
                "PSU_24V_10A", "PreHeater_PTC_24V", "24V 60W PTC Heater via KSD301 55°C + 72°C Fuse",
                ((165.0, 1175.0, -280.0), (285.0, 1175.0, -265.0), (285.0, 76.0, -245.0), (145.0, 86.0, -100.0), (0.0, 76.0, -100.0)), radius_mm=3.2,
            ),
            ConnectionPathSpec(
                "wire_pi_esp32_usb", "USB Cable: Pi 5 <-> ESP32-S3", "data_serial", "#38bdf8",
                "Compute_Pi5", "MCU_ESP32_S3_Board", "USB-CDC Serial (/dev/ttyACM0 @ 115200 JSON)",
                ((-162.0, 1245.0, -270.0), (-115.0, 1245.0, -270.0), (-115.0, 1075.0, -270.0), (-78.0, 1075.0, -268.0)), radius_mm=3.0,
            ),
            ConnectionPathSpec(
                "wire_pi_screen_hdmi", "HDMI Cable: Pi 5 -> Small 10\" Screen", "data_serial", "#38bdf8",
                "Compute_Pi5", "Kiosk_Touchscreen_Bezel", "HDMI Display Feed (PIN -> Live A4 Paper Flow)",
                ((-195.0, 1265.0, -268.0), (-290.0, 1265.0, -268.0), (-290.0, 1170.0, 415.0), (-85.0, 1170.0, 425.0)), radius_mm=3.2,
            ),
            ConnectionPathSpec(
                "wire_pi_keypad_usb", "USB HID Cable: Keypad -> Pi 5", "data_serial", "#38bdf8",
                "Kiosk_Keypad_Module", "Compute_Pi5", "USB Numeric Keypad Input",
                ((145.0, 1170.0, 425.0), (290.0, 1170.0, 415.0), (290.0, 1280.0, -268.0), (-195.0, 1255.0, -268.0)), radius_mm=2.6,
            ),
            ConnectionPathSpec(
                "wire_lan_printer", "Ethernet: Pi 5 <-> Router <-> Printer", "data_lan", "#22c55e",
                "Compute_Pi5", "Printer_MA4000x_Body", "Gigabit LAN Cable (IPP 631 / SNMP 161 / PJL 9100)",
                ((-162.0, 1220.0, -270.0), (-15.0, 1230.0, -272.0), (-15.0, 620.0, -238.0), (0.0, 620.0, -125.0)), radius_mm=3.0,
            ),
            ConnectionPathSpec(
                "wire_opto_exit", "Sensor Wire: 74HC14 -> Exit Flags & Flap #2", "sensor_io", "#a855f7",
                "Opto_74HC14_Board", "Output_Flags_Omron", "Optical Exit Flag Signals & Flap #2 Control",
                ((200.0, 1045.0, -268.0), (285.0, 1045.0, -268.0), (285.0, 800.0, 290.0), (115.0, 803.0, 286.0)), radius_mm=2.8,
            ),
            ConnectionPathSpec(
                "wire_estop_loop", "Safety Wire: Front ESTOP -> ESP32-S3", "ac_power", "#ef4444",
                "Kiosk_EStop", "MCU_ESP32_S3_Board", "Hardware 24V Cut + Instant ESP32-S3 Alert",
                ((-255.0, 825.0, 435.0), (-295.0, 825.0, 410.0), (-295.0, 1040.0, -268.0), (-30.0, 1040.0, -268.0)), radius_mm=2.8,
            ),
            ConnectionPathSpec(
                "path_a4_paper", "A4 Paper Flow Path (Elevator -> Pickup)", "paper_path", "#e2e8f0",
                "Input_Elevator_Stack", "Pickup_Bay_TiltFloor", "Paper Path: Elevator -> Flap #1 -> Printer -> Exit -> Tray",
                ((0.0, 320.0, 105.0), (0.0, 410.0, 235.0), (0.0, 560.0, 235.0), (0.0, 785.0, 285.0), (0.0, 755.0, 410.0)), radius_mm=5.0,
            ),
        ]

        for cp in connections:
            nodes.append(SceneNodeSpec(
                node_id=f"Cable_{cp.path_id}",
                label=cp.label,
                subsystem="Wiring & Paths",
                material=_cable_category_material(cp.category),
                geometry=GeometryPartSpec("tube", (cp.radius_mm, 0.0, 0.0), segments=10, waypoints_mm=cp.waypoints_mm),
                metadata={"path_id": cp.path_id, "category": cp.category, "protocol": cp.protocol_or_spec,
                          "source_node": cp.source_node, "target_node": cp.target_node},
            ))

        build_steps = [
            BuildStepSpec(
                1, "step_frame", "1. Base Plinth & Orange/Black Frame", "zone_printer",
                ("Base_Plate", "Recessed_Foot_1", "Recessed_Foot_2", "Recessed_Foot_3", "Recessed_Foot_4",
                 "Frame_Pillar_1", "Frame_Pillar_2", "Frame_Pillar_3", "Frame_Pillar_4", "Side_Panel_Left", "Side_Panel_Right", "Top_Cap_Body6"),
                "Bolt 4x casters under Base_Plate, erect the orange corner posts, black side panels & top orange crown.",
                "Verify level floor anchor & 128mm side clearance",
            ),
            BuildStepSpec(
                2, "step_thermal", "2. Thermal Divider, 24V Heater & Paper Lift", "zone_thermal",
                ("Thermal_Barrier_Deck", "PreHeater_PTC_24V", "Safety_KSD301_Fuse", "Sensor_SHT45_Chamber",
                 "Input_Elevator_Stack", "Input_Elevator_Platform", "Input_NEMA23_Screw",
                 "Input_Flap1_Diverter", "Input_Scrap_Tray"),
                "Install the orange thermal divider deck; mount the finned 24V heater + safety fuses + NEMA 23 paper lift below it.",
                "Warm chamber 32–40°C while keeping upper bay <32.5°C",
            ),
            BuildStepSpec(
                3, "step_backplane", "3. Rear Brains Plate (Pi 5, ESP32-S3, Power)", "zone_compute",
                ("Electronics_Backplane", "Compute_Pi5", "Network_Gigabit_Router", "MCU_ESP32_S3_Board",
                 "TMC2209_Driver_1", "TMC2209_Driver_2", "TMC2209_Driver_3", "Opto_74HC14_Board",
                 "PSU_24V_10A", "PSU_5V_5A_PD", "UPS_600VA_Unit", "AC_Inlet_16A_Surge",
                 "Exhaust_Fan_120mm_1", "Exhaust_Fan_120mm_2"),
                "Mount Pi 5, Router, ESP32-S3, 3x TMC2209, 74HC14 board, and PSUs facing the rear door.",
                "Pi 5 <-> ESP32-S3 USB-CDC heartbeat check",
            ),
            BuildStepSpec(
                4, "step_printer", "4. Seat Kyocera Printer & Ethernet Cable", "zone_printer",
                ("Printer_MA4000x_Body", "Printer_Cassette1", "Sensor_SHT45_Ambient"),
                "Place Kyocera MA4000x on the thermal deck, clip SHT45 #2 nearby, connect Gigabit Ethernet + 16A AC.",
                "Test IPP/SNMP printer status readout",
            ),
            BuildStepSpec(
                5, "step_diverter", "5. Exit Sensors, Flap #2 & Rear Reject Bin", "zone_diverter",
                ("Output_Flags_Omron", "Output_Pinch_NEMA17", "Output_NEMA17_Motor", "Output_Flap2_Diverter",
                 "Pickup_Bay_TiltFloor", "Rear_Reject_Chute", "Rear_Reject_Bin"),
                "Mount Omron exit flags + pinch rollers + Flap #2 at printer exit, leading to Pickup Slot & Rear Reject Bin.",
                "Test skew reject diversion into Rear Bin",
            ),
            BuildStepSpec(
                6, "step_kiosk", "6. Small Screen, 4x3 Keypad, QR & ESTOP", "zone_kiosk",
                ("Enclosure_Door_Front", "Enclosure_Door_Rear", "Front_Upper_Fascia", "Kiosk_Touchscreen_Bezel",
                 "Kiosk_Keypad_Module", "Kiosk_QR_Plate", "Pickup_Slot_Frame", "EStop_Collar", "Kiosk_EStop"),
                "Fit orange/black front panels, small 10\" screen, 4x3 tactile keypad, QR plate, and red ESTOP.",
                "Enter PIN on keypad -> verify A4 paper flow on screen",
            ),
        ]

        cameras = [
            CameraPresetSpec("isometric_hero", "Isometric Hero", (1620.0, 1480.0, 1780.0), (0.0, 720.0, 0.0)),
            CameraPresetSpec("front_kiosk", "Front ATM View", (0.0, 820.0, 2280.0), (0.0, 760.0, 0.0), orthographic=True),
            CameraPresetSpec("wiring_view", "Wiring & Paths View", (-1550.0, 1180.0, -1650.0), (0.0, 700.0, 0.0)),
            CameraPresetSpec("rear_backplane", "Rear Brains & Power", (0.0, 820.0, -2180.0), (0.0, 780.0, -150.0), orthographic=True),
            CameraPresetSpec("left_thermal_cutaway", "Left Inside Cutaway", (-2080.0, 720.0, 0.0), (0.0, 680.0, 0.0), orthographic=True),
            CameraPresetSpec("right_airflow", "Right Inside Cutaway", (2080.0, 720.0, 0.0), (0.0, 680.0, 0.0), orthographic=True),
            CameraPresetSpec("exit_throat_macro", "Exit & Pickup Close-Up", (680.0, 960.0, 920.0), (0.0, 775.0, 320.0)),
            CameraPresetSpec("exploded_bom", "Exploded Parts View", (2150.0, 1650.0, 2150.0), (0.0, 720.0, 0.0)),
        ]

        animations = [
            AnimationClipSpec("Print_Cycle_Demo", "Full Print Cycle (A4 Flow)", 3.6, [
                AnimationTrackSpec("Input_Elevator_Platform", [
                    AnimationKeyframeSpec(0.0, translation_delta_mm=(0.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(0.7, translation_delta_mm=(0.0, 40.0, 0.0)),
                    AnimationKeyframeSpec(3.6, translation_delta_mm=(0.0, 0.0, 0.0)),
                ]),
                AnimationTrackSpec("Paper_Sheet_Active", [
                    AnimationKeyframeSpec(0.0, translation_delta_mm=(0.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(0.8, translation_delta_mm=(0.0, 95.0, 130.0)),
                    AnimationKeyframeSpec(1.8, translation_delta_mm=(0.0, 260.0, 130.0)),
                    AnimationKeyframeSpec(2.7, translation_delta_mm=(0.0, 458.0, 185.0)),
                    AnimationKeyframeSpec(3.6, translation_delta_mm=(0.0, 428.0, 305.0)),
                ]),
            ]),
            AnimationClipSpec("Reject_Skew_Demo", "Anti-Jam Skew Reject (Flap #2)", 2.8, [
                AnimationTrackSpec("Output_Flap2_Diverter", [
                    AnimationKeyframeSpec(0.0, rotation_deg=(-10.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(0.8, rotation_deg=(38.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(2.2, rotation_deg=(38.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(2.8, rotation_deg=(-10.0, 0.0, 0.0)),
                ]),
                AnimationTrackSpec("Paper_Sheet_Active", [
                    AnimationKeyframeSpec(0.0, translation_delta_mm=(0.0, 458.0, 180.0)),
                    AnimationKeyframeSpec(0.9, translation_delta_mm=(-120.0, 458.0, -50.0)),
                    AnimationKeyframeSpec(1.9, translation_delta_mm=(-135.0, 120.0, -310.0)),
                    AnimationKeyframeSpec(2.8, translation_delta_mm=(-145.0, -100.0, -360.0)),
                ]),
            ]),
            AnimationClipSpec("Open_Front_Door", "Open Front Door", 2.0, [
                AnimationTrackSpec("Front_Door_Hinge", [
                    AnimationKeyframeSpec(0.0, rotation_deg=(0.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(1.0, rotation_deg=(0.0, -110.0, 0.0)),
                    AnimationKeyframeSpec(2.0, rotation_deg=(0.0, 0.0, 0.0)),
                ]),
            ]),
            AnimationClipSpec("Pull_Cassette_35cm", "Refill Paper Tray (38cm Pull)", 2.4, [
                AnimationTrackSpec("Front_Door_Hinge", [
                    AnimationKeyframeSpec(0.0, rotation_deg=(0.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(0.6, rotation_deg=(0.0, -110.0, 0.0)),
                    AnimationKeyframeSpec(1.8, rotation_deg=(0.0, -110.0, 0.0)),
                    AnimationKeyframeSpec(2.4, rotation_deg=(0.0, 0.0, 0.0)),
                ]),
                AnimationTrackSpec("Printer_Cassette1", [
                    AnimationKeyframeSpec(0.0, translation_delta_mm=(0.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(0.6, translation_delta_mm=(0.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(1.2, translation_delta_mm=(0.0, 0.0, 380.0)),
                    AnimationKeyframeSpec(1.8, translation_delta_mm=(0.0, 0.0, 0.0)),
                    AnimationKeyframeSpec(2.4, translation_delta_mm=(0.0, 0.0, 0.0)),
                ]),
            ]),
        ]

        clearance_checks = [
            ("Printer_MA4000x_Body", "Side_Panel_Left", 100.0),
            ("Printer_MA4000x_Body", "Side_Panel_Right", 100.0),
            ("Printer_MA4000x_Body", "Thermal_Barrier_Deck", 15.0),
            ("Thermal_Barrier_Deck", "Input_Elevator_Stack", 40.0),
            ("Rear_Reject_Bin", "UPS_600VA_Unit", 100.0),
            ("Rear_Reject_Bin", "Printer_MA4000x_Body", 10.0),
            ("Kiosk_Touchscreen_Bezel", "Printer_MA4000x_Body", 180.0),
            ("Compute_Pi5", "Network_Gigabit_Router", 30.0),
            ("MCU_ESP32_S3_Board", "Opto_74HC14_Board", 80.0),
        ]

        optimal_fit_notes = [
            {"zone": "Zone B · Cooling", "fit": "680mm cabinet gives 128mm side airflow around the 417mm Kyocera MA4000x (<32.5°C)."},
            {"zone": "Zone C · Thermal", "fit": "20mm insulated divider at Y=435mm separates 32–40°C paper bay from cool printer above."},
            {"zone": "Zone E · Backplane", "fit": "560×350mm aluminum plate aligns Pi 5, Router, ESP32-S3, TMC2209s, 74HC14 & PSUs cleanly."},
        ]

        qr_asset = Path(r"F:\orizine\orizine\public\atm_qr_code.png")
        embedded_textures = {"Kiosk_QR_Plate": str(qr_asset)} if qr_asset.exists() else {}

        return SceneAssemblySpec(
            name="OrizinePrintATM_MA4000x",
            description="Orizine Print ATM — Orange & Black Theme, Small Screen + Keypad (PIN -> A4 Flow) & Solo Part Studio",
            materials=_atm_materials(),
            nodes=nodes,
            cameras=cameras,
            animations=animations,
            clearance_checks=clearance_checks,
            optimal_fit_notes=optimal_fit_notes,
            zones=zones,
            connections=connections,
            build_steps=build_steps,
            embedded_textures=embedded_textures,
        )
