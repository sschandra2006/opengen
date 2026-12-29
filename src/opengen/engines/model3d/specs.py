"""
Canonical 3D Scene, Hardness, Material, Camera, and Animation Specifications.
All dimensional inputs are normalized to metric glTF 2.0 (1.0 unit = 1.0 meter).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


MM = 0.001


@dataclass(frozen=True)
class MaterialSpec:
    """PBR metallic-roughness material specification."""

    name: str
    base_color: Tuple[float, float, float, float] = (0.75, 0.77, 0.80, 1.0)
    metallic: float = 0.2
    roughness: float = 0.45
    emissive: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    alpha_mode: str = "OPAQUE"
    double_sided: bool = False


@dataclass(frozen=True)
class HardnessSpec:
    """Hard-surface geometry and structural tolerance rules for CAD/glTF usability."""

    bevel_mm: float = 1.0
    sharp_angle_deg: float = 35.0
    wall_thickness_mm: float = 2.0
    min_clearance_mm: float = 2.0
    collision_group: str = "static"


@dataclass(frozen=True)
class GeometryPartSpec:
    """Parametric primitive/shell geometry descriptor."""

    kind: str  # "box" | "shell" | "cylinder" | "chute" | "tube"
    size_mm: Tuple[float, float, float]  # (width_x, height_y, depth_z) or (radius, height, 0)
    hardness: HardnessSpec = field(default_factory=HardnessSpec)
    segments: int = 24
    axis: str = "y"
    open_faces: Tuple[str, ...] = ()  # for shell: e.g. ("front", "back")
    slope_drop_mm: float = 0.0  # for chute
    waypoints_mm: Tuple[Tuple[float, float, float], ...] = ()  # for tube


@dataclass(frozen=True)
class ZoneSpec:
    """Spatial subsystem zone envelope for 3D visualization & thermal/safety boundaries."""

    zone_id: str
    label: str
    color_hex: str
    center_mm: Tuple[float, float, float]
    size_mm: Tuple[float, float, float]
    summary: str
    rules: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ConnectionPathSpec:
    """Routed 3D wire, bus, paper, or airflow path linking two BOM nodes."""

    path_id: str
    label: str
    category: str  # "ac_power" | "dc_power" | "data_serial" | "data_lan" | "sensor_io" | "paper_path" | "airflow"
    color_hex: str
    source_node: str
    target_node: str
    protocol_or_spec: str
    waypoints_mm: Tuple[Tuple[float, float, float], ...]
    radius_mm: float = 3.0


@dataclass(frozen=True)
class BuildStepSpec:
    """Real-time hardware assembly and bench-test step."""

    step_num: int
    step_id: str
    title: str
    zone_id: str
    highlight_nodes: Tuple[str, ...]
    instructions: str
    test_command: str = ""


@dataclass
class SceneNodeSpec:
    """Named hierarchical 3D component node with BOM/telemetry metadata."""

    node_id: str
    label: str
    subsystem: str
    material: str
    geometry: Optional[GeometryPartSpec] = None
    translation_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    parent: Optional[str] = None
    tier: str = "all"  # "all" | "stock" | "pf1100" | "custom_elevator" | "motorized_diverter"
    explode_vector_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    telemetry_key: Optional[str] = None
    bom_ref: Optional[str] = None
    plain_role: str = ""
    location_text: str = ""
    plain_connections: Tuple[str, ...] = ()
    why_it_matters: str = ""
    focus_view: str = ""
    anatomy_group: str = ""
    dissect_delta_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    callout_label: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CameraPresetSpec:
    """Named camera bookmark for All-Views compatibility."""

    preset_id: str
    label: str
    position_mm: Tuple[float, float, float]
    target_mm: Tuple[float, float, float]
    orthographic: bool = False
    clip_x_mm: Optional[float] = None


@dataclass(frozen=True)
class AnimationKeyframeSpec:
    """Single keyframe for deterministic glTF node transform animation."""

    time_s: float
    translation_delta_mm: Optional[Tuple[float, float, float]] = None
    rotation_deg: Optional[Tuple[float, float, float]] = None
    scale: Optional[Tuple[float, float, float]] = None


@dataclass(frozen=True)
class AnimationTrackSpec:
    """Animates one named node across keyframes."""

    node_id: str
    keyframes: List[AnimationKeyframeSpec]


@dataclass(frozen=True)
class AnimationClipSpec:
    """Named glTF animation clip."""

    name: str
    label: str
    duration_s: float
    tracks: List[AnimationTrackSpec]


@dataclass
class SceneAssemblySpec:
    """Complete multi-part parametric 3D assembly."""

    name: str
    description: str
    materials: Dict[str, MaterialSpec]
    nodes: List[SceneNodeSpec]
    cameras: List[CameraPresetSpec]
    animations: List[AnimationClipSpec]
    clearance_checks: List[Tuple[str, str, float]] = field(default_factory=list)
    optimal_fit_notes: List[Dict[str, Any]] = field(default_factory=list)
    zones: List[ZoneSpec] = field(default_factory=list)
    connections: List[ConnectionPathSpec] = field(default_factory=list)
    build_steps: List[BuildStepSpec] = field(default_factory=list)
    embedded_textures: Dict[str, str] = field(default_factory=dict)  # node_id -> local image path
