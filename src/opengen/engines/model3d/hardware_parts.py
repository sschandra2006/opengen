"""
Reusable High-Detail Multi-Part 3D Hardware Sub-Assembly Builders.
Includes internal anatomy layers (dissect_delta_mm), functional group bindings
(anatomy_group), and 3D in-world callout labels (callout_label) for PC-Anatomy-style
and Digitalist-style multi-scale exploration inside the overall ATM.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from opengen.engines.model3d.specs import (
    GeometryPartSpec,
    HardnessSpec,
    SceneNodeSpec,
)


def make_box(
    node_id: str,
    label: str,
    subsystem: str,
    material: str,
    size_mm: Tuple[float, float, float],
    pos_mm: Tuple[float, float, float],
    *,
    rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel_mm: float = 0.8,
    parent: Optional[str] = None,
    tier: str = "all",
    explode_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    telemetry_key: Optional[str] = None,
    bom_ref: Optional[str] = None,
    plain_role: str = "",
    location_text: str = "",
    plain_connections: Tuple[str, ...] = (),
    why_it_matters: str = "",
    focus_view: str = "",
    anatomy_group: str = "",
    dissect_delta_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    callout_label: str = "",
    meta: Optional[Dict[str, Any]] = None,
) -> SceneNodeSpec:
    return SceneNodeSpec(
        node_id=node_id,
        label=label,
        subsystem=subsystem,
        material=material,
        geometry=GeometryPartSpec("box", size_mm, HardnessSpec(bevel_mm=bevel_mm, sharp_angle_deg=35.0)),
        translation_mm=pos_mm,
        rotation_deg=rot_deg,
        parent=parent,
        tier=tier,
        explode_vector_mm=explode_mm,
        telemetry_key=telemetry_key,
        bom_ref=bom_ref,
        plain_role=plain_role,
        location_text=location_text,
        plain_connections=plain_connections,
        why_it_matters=why_it_matters,
        focus_view=focus_view,
        anatomy_group=anatomy_group,
        dissect_delta_mm=dissect_delta_mm,
        callout_label=callout_label,
        metadata=meta or {},
    )


def add_raspberry_pi_5(
    nodes: List[SceneNodeSpec],
    pos_mm: Tuple[float, float, float],
    explode_mm: Tuple[float, float, float],
) -> None:
    """High-detail Raspberry Pi 5 with Level-3 dissectable heatsink & NVMe HAT layers."""
    root = "Compute_Pi5"
    grp = "rear_brains"
    nodes.append(make_box(
        root, "Raspberry Pi 5 (Mini-Computer Brain)",
        "Brains & Chips", "pcb_green", (85.0, 56.0, 2.0), pos_mm,
        rot_deg=(0.0, 180.0, 0.0), bevel_mm=0.4, explode_mm=explode_mm, bom_ref="BOM-1.1 Host Controller Pi",
        plain_role="The mini-computer brain inside the ATM. Runs the customer screen, checks paid orders online, and sends A4 PDFs to the printer.",
        location_text="Upper-left corner of the rear aluminum electronics plate (behind the rear maintenance door).",
        plain_connections=(
            "Micro-HDMI + USB -> Runs forward to the small front Screen & Keypad.",
            "Gigabit Ethernet (RJ45) -> Plugs into the Router right next to it.",
            "USB 3.0 Cable -> Plugs down into the ESP32-S3 Motor/Sensor Board.",
            "USB-C Power <- Receives steady 5V/5A power from the UPS-backed supply.",
        ),
        why_it_matters="Protected by the battery backup (UPS) so sudden power cuts never corrupt queued customer orders.",
        focus_view="rear_backplane", anatomy_group=grp, callout_label="Pi 5 Brain (CUPS + Kiosk UI)",
        meta={"ports": "Gigabit RJ45, 2x USB 3.0, 2x micro-HDMI, USB-C 5V/5A PD, PCIe M.2 NVMe", "zone": "zone_compute"},
    ))
    nodes.append(make_box(
        f"{root}_SoC", "Broadcom BCM2712 Quad-Core CPU", "Brains & Chips", "kyocera_dark",
        (17.0, 17.0, 2.4), (0.0, 2.0, 2.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
        callout_label="Quad-Core CPU",
    ))
    nodes.append(make_box(
        f"{root}_SinkBase", "Broadcom SoC Heatsink Base", "Brains & Chips", "aluminum",
        (36.0, 32.0, 4.0), (0.0, 2.0, 4.0), bevel_mm=0.3, parent=root, anatomy_group=grp,
        dissect_delta_mm=(0.0, 0.0, 26.0), callout_label="Active Cooler Heatsink",
    ))
    for i, fy in enumerate((-9.0, -3.0, 3.0, 9.0), 1):
        nodes.append(make_box(
            f"{root}_Fin{i}", f"Cooling Fin #{i}", "Brains & Chips", "aluminum",
            (34.0, 2.2, 6.0), (0.0, 2.0 + fy, 9.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
            dissect_delta_mm=(0.0, 0.0, 26.0),
        ))
    nodes.append(make_box(
        f"{root}_NVMe", "M.2 NVMe SSD Boot Drive", "Brains & Chips", "kyocera_dark",
        (48.0, 22.0, 3.0), (-12.0, -14.0, 12.0), bevel_mm=0.3, parent=root, anatomy_group=grp,
        dissect_delta_mm=(0.0, 0.0, 48.0), callout_label="NVMe SSD (SQLite Queue)",
    ))
    nodes.append(make_box(
        f"{root}_NVMeGold", "NVMe M.2 Gold Connector", "Brains & Chips", "safety_yellow",
        (5.0, 20.0, 3.5), (12.0, -14.0, 12.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
        dissect_delta_mm=(0.0, 0.0, 48.0),
    ))
    nodes.append(make_box(
        f"{root}_GPIOBase", "40-Pin GPIO Plastic Base", "Brains & Chips", "kyocera_dark",
        (51.0, 5.2, 2.5), (-8.0, 23.0, 2.2), bevel_mm=0.2, parent=root, anatomy_group=grp,
    ))
    nodes.append(make_box(
        f"{root}_GPIOPins", "40-Pin Gold Header Pins", "Brains & Chips", "safety_yellow",
        (49.0, 3.2, 6.0), (-8.0, 23.0, 6.0), bevel_mm=0.1, parent=root, anatomy_group=grp,
        callout_label="40-Pin GPIO",
    ))
    nodes.append(make_box(
        f"{root}_RJ45", "Gigabit Ethernet RJ45 Jack", "Brains & Chips", "aluminum",
        (16.0, 16.0, 14.0), (33.5, -15.0, 8.0), bevel_mm=0.3, parent=root, anatomy_group=grp,
        callout_label="Gigabit LAN -> Router",
    ))
    nodes.append(make_box(
        f"{root}_USB3", "Dual USB 3.0 Stack (Blue)", "Brains & Chips", "sensor_cyan",
        (15.0, 13.0, 15.0), (33.5, 4.0, 8.5), bevel_mm=0.3, parent=root, anatomy_group=grp,
        callout_label="USB -> ESP32-S3",
    ))
    nodes.append(make_box(
        f"{root}_USB2", "Dual USB 2.0 Stack", "Brains & Chips", "aluminum",
        (15.0, 13.0, 15.0), (33.5, 19.0, 8.5), bevel_mm=0.3, parent=root, anatomy_group=grp,
    ))
    nodes.append(make_box(
        f"{root}_USBC_Pwr", "USB-C 5V/5A Power Port", "Brains & Chips", "aluminum",
        (9.0, 6.0, 4.0), (-30.0, -24.0, 3.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
        callout_label="5V/5A UPS Power",
    ))
    nodes.append(make_box(
        f"{root}_HDMI", "Micro-HDMI Display Port", "Brains & Chips", "aluminum",
        (7.5, 6.0, 4.0), (-15.0, -24.0, 3.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
        callout_label="HDMI -> 10\" Screen",
    ))


def add_esp32_s3_board(
    nodes: List[SceneNodeSpec],
    pos_mm: Tuple[float, float, float],
    explode_mm: Tuple[float, float, float],
) -> None:
    """High-detail ESP32-S3 Supervisor carrier PCB with dissectable RF shield."""
    root = "MCU_ESP32_S3_Board"
    grp = "rear_brains"
    nodes.append(make_box(
        root, "ESP32-S3 Supervisor Board (Real-Time Controller)",
        "Brains & Chips", "pcb_dark", (110.0, 74.0, 2.0), pos_mm,
        rot_deg=(0.0, 180.0, 0.0), bevel_mm=0.5, explode_mm=explode_mm, bom_ref="BOM-2.1 ESP32-S3 MCU",
        plain_role="Fast hardware reflexes chip. Watches sensors in milliseconds, drives motors, controls the paper warmer, and cuts power on ESTOP.",
        location_text="Center of the lower row on the rear aluminum electronics plate.",
        plain_connections=(
            "USB-C Cable <- Receives print commands from Raspberry Pi 5 (/dev/ttyACM0).",
            "Motor Pins -> Drives the 3 purple TMC2209 Motor Driver chips beside it.",
            "Top Screw Terminals <- Reads Temp/Humidity (SHT45), Paper Height (VL53L0X), and Exit Flags.",
            "Bottom Safety Header <- Monitors the red Front Emergency Stop button.",
        ),
        why_it_matters="Guarantees millisecond timing so pages never collide in the 40 ppm exit path.",
        focus_view="rear_backplane", anatomy_group=grp, callout_label="ESP32-S3 Real-Time MCU",
        meta={"protocol": "USB-CDC JSON: PRE_PRINT_CHECK, START_JOB, HEARTBEAT, PAGE_EXITED, REJECT_SHEET", "zone": "zone_compute"},
    ))
    nodes.append(make_box(
        f"{root}_Silicon", "ESP32-S3 Dual-Core Silicon Die", "Brains & Chips", "kyocera_dark",
        (12.0, 12.0, 2.0), (0.0, 12.0, 2.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
        callout_label="ESP32-S3 Core Die",
    ))
    nodes.append(make_box(
        f"{root}_Shield", "ESP32-S3-WROOM Metallic RF Shield", "Brains & Chips", "aluminum",
        (24.0, 18.0, 4.2), (0.0, 12.0, 3.8), bevel_mm=0.3, parent=root, anatomy_group=grp,
        dissect_delta_mm=(0.0, 0.0, 26.0), callout_label="EMI RF Shield",
    ))
    nodes.append(make_box(
        f"{root}_Ant", "Wi-Fi/BLE PCB Antenna Tip", "Brains & Chips", "kyocera_dark",
        (24.0, 7.0, 2.2), (0.0, 24.5, 2.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
    ))
    nodes.append(make_box(
        f"{root}_USBC", "USB-C CDC Serial Port", "Brains & Chips", "aluminum",
        (10.0, 8.0, 4.0), (-49.0, 0.0, 3.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
        callout_label="USB-CDC <- Pi 5",
    ))
    nodes.append(make_box(
        f"{root}_LED", "Power & Heartbeat Status LED", "Brains & Chips", "kiosk_orange",
        (4.0, 4.0, 3.0), (-34.0, 12.0, 2.5), bevel_mm=0.2, parent=root, anatomy_group=grp,
    ))
    for i, bx in enumerate((-32.0, -20.0), 1):
        nodes.append(make_box(
            f"{root}_Btn{i}", f"RST/BOOT Tactile Button #{i}", "Brains & Chips", "aluminum",
            (4.5, 4.5, 3.0), (bx, -10.0, 2.5), bevel_mm=0.2, parent=root, anatomy_group=grp,
        ))
    for tid, ty in (("Top", 30.0), ("Bot", -30.0)):
        nodes.append(make_box(
            f"{root}_Term{tid}", f"{tid} Screw Terminal Block", "Brains & Chips", "pcb_green",
            (84.0, 10.0, 9.0), (0.0, ty, 5.5), bevel_mm=0.3, parent=root, anatomy_group=grp,
            callout_label="I2C & Sensor Bus" if tid == "Top" else "STEP/DIR & ESTOP Bus",
        ))
        for si in range(6):
            nodes.append(make_box(
                f"{root}_Screw{tid}{si}", f"Terminal Screw #{si+1}", "Brains & Chips", "aluminum",
                (4.0, 4.0, 2.0), (-35.0 + si * 14.0, ty, 10.2), bevel_mm=0.2, parent=root, anatomy_group=grp,
            ))


def add_tmc2209_driver(
    nodes: List[SceneNodeSpec],
    idx: int,
    role: str,
    pos_mm: Tuple[float, float, float],
    explode_mm: Tuple[float, float, float],
) -> None:
    """High-detail TMC2209 silent stepper driver module with dissectable heatsink."""
    root = f"TMC2209_Driver_{idx}"
    grp = "rear_brains"
    nodes.append(make_box(
        root, f"TMC2209 Motor Chip #{idx} ({role})",
        "Brains & Chips", "tmc_purple", (20.0, 26.0, 2.0), pos_mm,
        rot_deg=(0.0, 180.0, 0.0), bevel_mm=0.3, explode_mm=explode_mm, bom_ref="BOM-2.2 TMC2209",
        plain_role=f"Silent motor power chip turning tiny signals from the ESP32-S3 into smooth movement for the {role}.",
        location_text=f"Mounted neatly next to the ESP32-S3 on the lower rear electronics plate (slot #{idx}).",
        plain_connections=(
            "Control Signal <- Plugs into ESP32-S3 STEP/DIR pins.",
            "24V Power <- Fed from the 24V Industrial Power Supply.",
            f"Motor Cable -> Runs directly to the {role} motor.",
        ),
        why_it_matters="Keeps motor movement whisper-quiet in public lobbies and protects against stalls.",
        focus_view="rear_backplane", anatomy_group=grp, callout_label=f"TMC2209 #{idx} ({role})",
        meta={"driver": "TMC2209 StealthChop2 STEP/DIR", "role": role, "zone": "zone_compute"},
    ))
    nodes.append(make_box(
        f"{root}_SinkBase", f"TMC2209 Heatsink Base #{idx}", "Brains & Chips", "sensor_cyan",
        (13.0, 13.0, 3.0), (0.0, 2.0, 2.5), bevel_mm=0.2, parent=root, anatomy_group=grp,
        dissect_delta_mm=(0.0, 0.0, 18.0),
    ))
    for f_i, fx in enumerate((-4.0, 0.0, 4.0), 1):
        nodes.append(make_box(
            f"{root}_Fin{f_i}", f"Heatsink Fin #{f_i}", "Brains & Chips", "sensor_cyan",
            (2.0, 12.0, 5.0), (fx, 2.0, 6.2), bevel_mm=0.1, parent=root, anatomy_group=grp,
            dissect_delta_mm=(0.0, 0.0, 18.0),
        ))
    nodes.append(make_box(
        f"{root}_Pot", f"Current Limit Trimpot #{idx}", "Brains & Chips", "aluminum",
        (3.5, 3.5, 2.0), (5.0, -8.0, 2.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
    ))
    for px in (-8.5, 8.5):
        nodes.append(make_box(
            f"{root}_Pins_{int(px)}", "Header Pin Row", "Brains & Chips", "safety_yellow",
            (2.0, 22.0, 4.0), (px, 0.0, -2.5), bevel_mm=0.1, parent=root, anatomy_group=grp,
        ))


def add_opto_isolation_board(
    nodes: List[SceneNodeSpec],
    pos_mm: Tuple[float, float, float],
    explode_mm: Tuple[float, float, float],
) -> None:
    """High-detail 74HC14 Schmitt-trigger + 4ch Optocoupler isolation board."""
    root = "Opto_74HC14_Board"
    grp = "rear_brains"
    nodes.append(make_box(
        root, "74HC14 Signal Shield & Safety Isolator",
        "Brains & Chips", "pcb_green", (78.0, 56.0, 2.0), pos_mm,
        rot_deg=(0.0, 180.0, 0.0), bevel_mm=0.4, explode_mm=explode_mm, bom_ref="BOM-2.3 74HC14 + Opto",
        plain_role="Electrical bodyguard board. Separates high-power 24V motors/heaters from the delicate 3.3V ESP32-S3 chip using optical light-beam isolators.",
        location_text="Lower-right corner of the rear aluminum electronics plate.",
        plain_connections=(
            "Sensor Wires <- Cleans noisy signals from the Exit Optical Flags.",
            "Safety Link <-> Isolates 24V Heater & Motor power from 3.3V ESP32-S3.",
        ),
        why_it_matters="Prevents motor electrical spikes from ever damaging the ESP32-S3 or Raspberry Pi.",
        focus_view="rear_backplane", anatomy_group=grp, callout_label="74HC14 + Opto Isolation",
        meta={"isolation": "Galvanic 24V actuators/heater <-> 3.3V ESP32-S3 interrupts", "zone": "zone_compute"},
    ))
    for i, ox in enumerate((-22.0, -7.0, 8.0, 23.0), 1):
        nodes.append(make_box(
            f"{root}_IC{i}", f"Optocoupler DIP IC #{i}",
            "Brains & Chips", "kyocera_dark", (8.0, 11.0, 4.0), (ox, 4.0, 3.0),
            bevel_mm=0.2, parent=root, anatomy_group=grp,
            dissect_delta_mm=(0.0, 0.0, 16.0),
        ))
        nodes.append(make_box(
            f"{root}_LED{i}", f"Channel Indicator LED #{i}",
            "Brains & Chips", "kiosk_orange", (2.8, 2.8, 2.2), (ox, -7.0, 2.2),
            bevel_mm=0.1, parent=root, anatomy_group=grp,
        ))
    nodes.append(make_box(
        f"{root}_TermL", "3.3V MCU Side Terminal", "Brains & Chips", "sensor_cyan",
        (6.0, 42.0, 8.0), (-34.0, 0.0, 5.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
        callout_label="3.3V Clean -> ESP32",
    ))
    nodes.append(make_box(
        f"{root}_TermR", "24V Field Side Terminal", "Brains & Chips", "kiosk_orange",
        (6.0, 42.0, 8.0), (34.0, 0.0, 5.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
        callout_label="24V Field Sensors",
    ))


def add_router_unit(
    nodes: List[SceneNodeSpec],
    pos_mm: Tuple[float, float, float],
    explode_mm: Tuple[float, float, float],
) -> None:
    """High-detail Gigabit Router + 4G/5G Failover."""
    root = "Network_Gigabit_Router"
    grp = "rear_brains"
    nodes.append(make_box(
        root, "Gigabit Internet Router (+ 4G/5G Backup)",
        "Brains & Chips", "kyocera_dark", (130.0, 85.0, 28.0), pos_mm,
        bevel_mm=1.5, explode_mm=explode_mm, bom_ref="BOM-1.4 Networking",
        plain_role="Connects the ATM to the internet (or SIM failover) and creates a reliable cable link between Raspberry Pi 5 and Kyocera Printer.",
        location_text="Top-center of the rear electronics plate, between Pi 5 and 24V Power Supply.",
        plain_connections=(
            "LAN Port 1 <-> Ethernet cable to Raspberry Pi 5.",
            "LAN Port 2 <-> Ethernet cable down to Kyocera MA4000x Printer.",
            "WAN / SIM <-> Internet link to orizine.in & Razorpay.",
        ),
        why_it_matters="Wired Ethernet avoids flaky USB printer drops and reads live toner & jam status.",
        focus_view="rear_backplane", anatomy_group=grp, callout_label="Gigabit Router (Pi <-> Printer)",
        meta={"ports": "LAN1->Pi5, LAN2->MA4000x(631/161/9100), WAN->Cloud", "zone": "zone_compute"},
    ))
    for idx, ax in enumerate((-45.0, 45.0), 1):
        nodes.append(SceneNodeSpec(
            node_id=f"{root}_Ant{idx}", label=f"Failover Antenna #{idx}",
            subsystem="Brains & Chips", material="rubber_black",
            geometry=GeometryPartSpec("cylinder", (4.0, 95.0, 0.0), HardnessSpec(bevel_mm=0.0), segments=12),
            translation_mm=(ax, 78.0, 0.0), parent=root, anatomy_group=grp,
        ))
    for pi in range(4):
        nodes.append(make_box(
            f"{root}_Port{pi+1}", f"Gigabit RJ45 Port #{pi+1}", "Brains & Chips",
            "kiosk_orange" if pi == 0 else "safety_yellow",
            (13.0, 10.0, 4.0), (-36.0 + pi * 24.0, -34.0, -14.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
        ))
    nodes.append(make_box(
        f"{root}_StatusBar", "Router Link LED Strip", "Brains & Chips", "sensor_cyan",
        (80.0, 4.0, 3.0), (0.0, 26.0, -14.0), bevel_mm=0.2, parent=root, anatomy_group=grp,
    ))


def add_ptc_heater_assembly(
    nodes: List[SceneNodeSpec],
    pos_mm: Tuple[float, float, float],
    explode_mm: Tuple[float, float, float],
) -> None:
    """High-detail 24V 60W PTC Ceramic Heater with dissectable diffuser fins."""
    root = "PreHeater_PTC_24V"
    grp = "thermal_heater"
    nodes.append(make_box(
        root, "24V Paper Pre-Heater & Finned Diffuser",
        "Heat & Safety", "aluminum", (220.0, 14.0, 110.0), pos_mm,
        bevel_mm=1.0, explode_mm=explode_mm, telemetry_key="paperChamberTempC",
        bom_ref="BOM-4.2 PTC Heater Assembly",
        plain_role="Gentle ceramic air warmer with aluminum heat fins keeping stored A4 paper warm and dry (32–40°C) below the insulated divider.",
        location_text="Bottom floor of the lower insulated paper drawer, behind the paper stack.",
        plain_connections=(
            "24V Power <- Fed from 24V/10A PSU through 55°C KSD301 & 72°C safety cutouts.",
            "Temp Feedback -> Monitored by SHT45 Sensor #1 & ESP32-S3 Eco-Band PID.",
        ),
        why_it_matters="Removes room moisture curl — the #1 cause of A4 paper jams.",
        focus_view="left_thermal_cutaway", anatomy_group=grp, callout_label="24V 60W PTC Heater",
        meta={"zone": "zone_thermal", "safety": "KSD301 55°C + 72°C Fuse"},
    ))
    nodes.append(make_box(
        f"{root}_CeramicCore", "24V PTC Ceramic Element Core", "Heat & Safety", "copper_heat",
        (140.0, 14.0, 45.0), (0.0, 12.0, 0.0), bevel_mm=0.5, parent=root, anatomy_group=grp,
        callout_label="PTC Ceramic Core (38°C)",
    ))
    for i in range(7):
        nodes.append(make_box(
            f"{root}_Fin{i+1}", f"Diffuser Fin #{i+1}", "Heat & Safety", "kiosk_orange",
            (4.0, 22.0, 96.0), (-90.0 + i * 30.0, 16.0, 0.0), bevel_mm=0.3, parent=root, anatomy_group=grp,
            dissect_delta_mm=(0.0, 42.0, 0.0),
        ))


def add_kyocera_ma4000x(
    nodes: List[SceneNodeSpec],
    printer_base_y: float,
) -> None:
    """
    High-detail Kyocera ECOSYS MA4000x with internal PC-Anatomy-style dissection layer
    (30mm OPC Drum, Fuser Heater Roller, Pressure Roller, Registration Roller, YC2 sensor).
    """
    root = "Printer_MA4000x_Body"
    grp = "printer_core"
    body_center_y = printer_base_y + 185.0
    nodes.append(make_box(
        root,
        "Kyocera ECOSYS MA4000x Laser Printer",
        "Printing & Paper", "kyocera_body", (417.0, 310.0, 412.0), (0.0, body_center_y, 76.0),
        bevel_mm=4.0, explode_mm=(0.0, 60.0, 0.0), bom_ref="BOM-1.3 Kyocera MA4000x",
        plain_role="Heavy-duty A4 black-and-white laser printer (40 ppm, auto-duplex). Contains internal OPC Drum, Developer, and 1,000W Fuser Belt.",
        location_text="Center bay above the orange thermal divider deck with 12.8 cm airflow gap on both sides.",
        plain_connections=(
            "Ethernet Cable <- Receives print jobs from Router / Pi 5.",
            "Power Plug <- Plugs straight into 16A Wall Surge Strip (NEVER into small UPS).",
            "Paper Feed <- Pulls dry A4 sheets from Cassette 1 or lower Bulk Elevator.",
            "Paper Exit -> Pushes finished pages out the front throat into Exit Sensors & Pinch Rollers.",
        ),
        why_it_matters="Reversing the internal motor damages the 30mm OPC drum & fuser—so jam recovery happens externally downstream.",
        focus_view="left_thermal_cutaway", anatomy_group=grp, callout_label="Kyocera MA4000x (40ppm)",
        meta={"ambient_limit_c": 32.5, "side_clearance_mm": 128.0, "ports": "Gigabit RJ45 (IPP 631 / SNMP 161 / PJL 9100)", "zone": "zone_printer"},
    ))
    nodes.append(make_box(
        f"{root}_ScannerDeck", "MA4000x Upper Scanner & Lid", "Printing & Paper", "kyocera_body",
        (417.0, 68.0, 404.0), (0.0, 212.0, -2.0), bevel_mm=3.0, parent=root, anatomy_group=grp,
        dissect_delta_mm=(0.0, 85.0, 0.0),
    ))
    nodes.append(make_box(
        f"{root}_BridgeL", "Exit Cavity Left Pillar", "Printing & Paper", "kyocera_dark",
        (68.0, 52.0, 380.0), (-174.0, 160.0, 0.0), bevel_mm=1.5, parent=root, anatomy_group=grp,
        dissect_delta_mm=(-25.0, 55.0, 0.0),
    ))
    nodes.append(make_box(
        f"{root}_BridgeR", "Exit Cavity Right Pillar", "Printing & Paper", "kyocera_dark",
        (68.0, 52.0, 380.0), (174.0, 160.0, 0.0), bevel_mm=1.5, parent=root, anatomy_group=grp,
        dissect_delta_mm=(25.0, 55.0, 0.0),
    ))
    nodes.append(make_box(
        f"{root}_SideVentL", "Left Intake Louvers (YC2)", "Printing & Paper", "kiosk_orange",
        (6.0, 130.0, 180.0), (-209.0, -20.0, 0.0), bevel_mm=0.5, parent=root, anatomy_group=grp,
        callout_label="YC2 Cooling Intake (<32.5°C)",
    ))
    nodes.append(make_box(
        f"{root}_OpPanel", "MA4000x Top Operator Panel", "Printing & Paper", "kyocera_dark",
        (210.0, 26.0, 85.0), (0.0, 256.0, 150.0), rot_deg=(-18.0, 0.0, 0.0), bevel_mm=1.5, parent=root,
        anatomy_group=grp, dissect_delta_mm=(0.0, 95.0, 25.0),
    ))
    # Internal Printer Anatomy (revealed when outer Printer body goes translucent during Micro-Dissect!)
    nodes.append(SceneNodeSpec(
        node_id=f"{root}_OPC_Drum", label="Internal 30mm OPC Drum",
        subsystem="Printing & Paper", material="sensor_cyan",
        geometry=GeometryPartSpec("cylinder", (18.0, 250.0, 0.0), HardnessSpec(bevel_mm=0.0), axis="x", segments=20),
        translation_mm=(0.0, -15.0, 30.0), parent=root, anatomy_group=grp, callout_label="30mm OPC Drum (One-Way)",
    ))
    nodes.append(SceneNodeSpec(
        node_id=f"{root}_Fuser_Roller", label="Internal Fuser Heater Belt (1,000W)",
        subsystem="Printing & Paper", material="copper_heat",
        geometry=GeometryPartSpec("cylinder", (20.0, 250.0, 0.0), HardnessSpec(bevel_mm=0.0), axis="x", segments=20),
        translation_mm=(0.0, 85.0, -55.0), parent=root, anatomy_group=grp, callout_label="Fuser Heater Nip",
    ))
    nodes.append(SceneNodeSpec(
        node_id=f"{root}_Reg_Roller", label="Internal Registration Roller (YC16-4)",
        subsystem="Printing & Paper", material="aluminum",
        geometry=GeometryPartSpec("cylinder", (11.0, 240.0, 0.0), HardnessSpec(bevel_mm=0.0), axis="x", segments=16),
        translation_mm=(0.0, -75.0, 90.0), parent=root, anatomy_group=grp, callout_label="Registration YC16-4",
    ))
    nodes.append(make_box(
        "Printer_Cassette1", "Stock Cassette 1 (250 Sheets)",
        "Printing & Paper", "kyocera_dark", (360.0, 92.0, 340.0), (0.0, printer_base_y + 52.0, 118.0),
        bevel_mm=2.0, explode_mm=(0.0, 0.0, 240.0), bom_ref="BOM-3.1 Cassette 1", anatomy_group=grp,
    ))


def add_stepper_motor(
    nodes: List[SceneNodeSpec],
    node_id: str,
    label: str,
    subsystem: str,
    size_mm: float,
    length_mm: float,
    pos_mm: Tuple[float, float, float],
    *,
    tier: str = "all",
    explode_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    bom_ref: Optional[str] = None,
    anatomy_group: str = "",
    callout_label: str = "",
) -> None:
    """Adds a detailed NEMA 17/23 stepper motor body + aluminum endbell + shaft coupler."""
    nodes.append(make_box(
        node_id, label, subsystem, "kyocera_dark",
        (size_mm, length_mm, size_mm), pos_mm,
        bevel_mm=1.5, tier=tier, explode_mm=explode_mm, bom_ref=bom_ref,
        anatomy_group=anatomy_group, callout_label=callout_label,
    ))
    nodes.append(make_box(
        f"{node_id}_Flange", f"{label} Mounting Flange", subsystem, "aluminum",
        (size_mm + 6.0, 7.0, size_mm + 6.0), (0.0, length_mm * 0.5 + 3.5, 0.0),
        bevel_mm=0.6, parent=node_id, tier=tier, anatomy_group=anatomy_group,
    ))
    nodes.append(SceneNodeSpec(
        node_id=f"{node_id}_Coupler", label=f"{label} Shaft Coupler",
        subsystem=subsystem, material="kiosk_orange",
        geometry=GeometryPartSpec("cylinder", (10.0, 22.0, 0.0), HardnessSpec(bevel_mm=0.0), segments=16),
        translation_mm=(0.0, length_mm * 0.5 + 16.0, 0.0), parent=node_id, tier=tier, anatomy_group=anatomy_group,
    ))


def add_fan_120mm(
    nodes: List[SceneNodeSpec],
    idx: int,
    pos_mm: Tuple[float, float, float],
    explode_mm: Tuple[float, float, float],
) -> None:
    """Adds a 120x120x25mm upper-rear exhaust fan with dissectable rotor hub & blades."""
    root = f"Exhaust_Fan_120mm_{idx}"
    grp = "power_cooling"
    nodes.append(make_box(
        root, f"120mm Rear Exhaust Fan #{idx}",
        "Power & Cooling", "kyocera_dark", (120.0, 120.0, 25.0), pos_mm,
        bevel_mm=1.5, explode_mm=explode_mm, bom_ref="BOM-6.4 120mm Exhaust Fans",
        plain_role=f"Pulls hot air from the laser printer and power supplies out the back top of the kiosk (Fan #{idx}).",
        location_text=f"Top-rear exhaust plenum just below the top cap (position #{idx}).",
        plain_connections=(
            "Power Cable <- Powered by the 24V / 10A Power Supply.",
            "Airflow <- Draws cool air from lower side vents up past the printer and out the rear.",
        ),
        why_it_matters="Guarantees the printer stays strictly below 32.5°C during continuous printing.",
        focus_view="rear_backplane", anatomy_group=grp, callout_label=f"120mm Exhaust Fan #{idx}",
        meta={"airflow_cfm": "~65 CFM exhaust", "zone": "zone_cooling"},
    ))
    nodes.append(SceneNodeSpec(
        node_id=f"{root}_Hub", label=f"120mm Fan Rotor Hub #{idx}",
        subsystem="Power & Cooling", material="aluminum",
        geometry=GeometryPartSpec("cylinder", (38.0, 27.0, 0.0), HardnessSpec(bevel_mm=0.0), axis="z", segments=20),
        translation_mm=(0.0, 0.0, 0.0), parent=root, anatomy_group=grp, dissect_delta_mm=(0.0, 0.0, -34.0),
    ))
    for b_idx, ang in enumerate((0.0, 45.0, 90.0, 135.0), 1):
        nodes.append(make_box(
            f"{root}_Blade{b_idx}", f"Fan Blade #{b_idx}", "Power & Cooling", "kiosk_orange",
            (102.0, 16.0, 4.0), (0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, ang),
            bevel_mm=0.3, parent=f"{root}_Hub", anatomy_group=grp,
        ))
