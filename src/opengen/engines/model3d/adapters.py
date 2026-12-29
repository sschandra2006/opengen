"""
Optional & Rust Toolchain Adapters for OpenGen 3D Visualization Engine:
- ScultaAdapter (wrong-nebula/sculta, successor to Forma)
- HullyeahConditioner (wrong-nebula/hullyeah mesh conditioning & collision hulls)
- BonedryRigger (wrong-nebula/bonedry kinematics & rigging)
- JolteonRenderer (wrong-nebula/jolteon OpenPBR lookdev)
- FreeCadMacroBridge (Headless FreeCADCmd OCCT STEP/DXF/STL generation)
- PolyHavenBridge, MaterialMakerBridge, BlendRelayBridge, MagnitudeProfile
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from opengen.engines.model3d.geometry import validate_assembly_hardness
from opengen.engines.model3d.specs import MM, SceneAssemblySpec
from opengen.hardware.bootstrap import ToolchainBootstrapper
from opengen.hardware.capabilities import CapabilityMatrix


def _resolve_tool(name: str) -> Optional[str]:
    return ToolchainBootstrapper.resolve_binary(name)


class ScultaAdapter:
    """B-rep & CSG headless CAD bridge supporting Sculta (and legacy Forma)."""

    @classmethod
    def resolve(cls) -> Optional[str]:
        return _resolve_tool("sculta") or _resolve_tool("forma")

    @classmethod
    def emit_recipe(cls, assembly: SceneAssemblySpec, output_path: Path) -> str:
        """Emits a declarative Sculta-Pipe script representing all solid nodes."""
        lines = [
            f"# Sculta Parametric Recipe: {assembly.name}",
            "# Units: meters (converted from mm BOM specifications)",
        ]
        for n in assembly.nodes:
            if n.geometry is None:
                continue
            sx, sy, sz = (round(v * MM, 4) for v in n.geometry.size_mm)
            tx, ty, tz = (round(v * MM, 4) for v in n.translation_mm)
            b = round(n.geometry.hardness.bevel_mm * MM, 4)
            kind = n.geometry.kind
            if kind == "cylinder":
                expr = f"cyl {sx} {sy} | move {tx} {ty} {tz}"
            elif kind == "shell":
                w = round(n.geometry.hardness.wall_thickness_mm * MM, 4)
                expr = f"box {sx} {sy} {sz} | shell {w} | move {tx} {ty} {tz}"
            else:
                expr = f"box {sx} {sy} {sz} | bevel {b} | move {tx} {ty} {tz}"
            lines.append(f"{n.node_id} = {expr}  # {n.label}")
        output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return str(output_path)


class HullyeahConditioner:
    """Mesh conditioning, sharp-normal hardening, and clearance/collision validation."""

    @classmethod
    def is_available(cls) -> bool:
        return _resolve_tool("hullyeah") is not None

    @classmethod
    def condition_glb(cls, glb_path: Path, assembly: SceneAssemblySpec) -> Dict[str, Any]:
        hardness = validate_assembly_hardness(assembly)
        cli = _resolve_tool("hullyeah")
        if cli and glb_path.exists():
            res = subprocess.run([cli, "check", str(glb_path)], capture_output=True, text=True, timeout=30)
            return {"backend": "hullyeah_rust", "returncode": res.returncode, **hardness}
        return {"backend": "opengen_numpy_hardness", **hardness}


class BonedryRigger:
    """Deterministic kinematics & glTF clip compiler (wrong-nebula/bonedry compatible)."""

    @classmethod
    def is_available(cls) -> bool:
        return _resolve_tool("bonedry") is not None

    @classmethod
    def summarize_rig(cls, assembly: SceneAssemblySpec) -> Dict[str, Any]:
        return {
            "backend": "bonedry_rust" if cls.is_available() else "opengen_gltf_kinematics",
            "clips": [
                {"name": c.name, "label": c.label, "duration_s": c.duration_s, "tracks": len(c.tracks)}
                for c in assembly.animations
            ],
        }


class JolteonRenderer:
    """Headless OpenPBR lookdev bridge (wrong-nebula/jolteon + WebGL fallback)."""

    @classmethod
    def is_available(cls) -> bool:
        return _resolve_tool("jolteon") is not None

    @classmethod
    def render_views(cls, glb_path: Path, out_dir: Path, cameras: List[str]) -> Dict[str, Any]:
        cli = _resolve_tool("jolteon")
        out_dir.mkdir(parents=True, exist_ok=True)
        if cli and glb_path.exists():
            rendered: List[str] = []
            for cam in cameras:
                png = out_dir / f"{cam}.png"
                res = subprocess.run(
                    [cli, "render", str(glb_path), "--camera", cam, "--out", str(png)],
                    capture_output=True, text=True, timeout=60,
                )
                if res.returncode == 0 and png.exists():
                    rendered.append(str(png))
            return {"backend": "jolteon_rust", "rendered_files": rendered}
        return {"backend": "threejs_webgl_fallback", "rendered_files": []}


class FreeCadMacroBridge:
    """Generates headless FreeCADCmd OCCT Python script for B-rep STEP/DXF fabrication."""

    @classmethod
    def is_available(cls) -> bool:
        return (_resolve_tool("freecadcmd") or _resolve_tool("FreeCADCmd")) is not None

    @classmethod
    def emit_macro(cls, assembly: SceneAssemblySpec, macro_path: Path) -> str:
        lines = [
            "# Headless FreeCADCmd Macro (OpenCASCADE B-rep -> STEP & Tessellated STL)",
            "# Run: freecadcmd " + macro_path.name,
            "import FreeCAD, Part, Mesh",
            f"doc = FreeCAD.newDocument({assembly.name!r})",
            "solids = []",
        ]
        for n in assembly.nodes:
            if n.geometry is None:
                continue
            sx, sy, sz = n.geometry.size_mm
            tx, ty, tz = n.translation_mm
            # Map OpenGen Y-up to FreeCAD Z-up cleanly
            if n.geometry.kind == "cylinder":
                lines.append(
                    f"_s = Part.makeCylinder({sx:.2f}, {sy:.2f}, FreeCAD.Vector({tx:.2f}, {-tz:.2f}, {ty - sy*0.5:.2f}))"
                )
            else:
                lines.append(
                    f"_s = Part.makeBox({sx:.2f}, {sz:.2f}, {sy:.2f}, FreeCAD.Vector({tx - sx*0.5:.2f}, {-tz - sz*0.5:.2f}, {ty - sy*0.5:.2f}))"
                )
            lines.extend([
                f"_obj = doc.addObject('Part::Feature', {n.node_id!r})",
                "_obj.Shape = _s",
                "solids.append(_obj)",
            ])
        step_out = str(macro_path.with_suffix(".step")).replace("\\", "/")
        stl_out = str(macro_path.with_name(f"{macro_path.stem}_occt.stl")).replace("\\", "/")
        lines.extend([
            "doc.recompute()",
            f"Part.export(solids, {step_out!r})",
            f"Mesh.export(solids, {stl_out!r})",
        ])
        macro_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return str(macro_path)


class MagnitudeProfile:
    """Computes local VRAM/RAM/SSD offloading recommendations via CapabilityMatrix."""

    @staticmethod
    def recommend(vram_mb: int = 4096) -> Dict[str, Any]:
        snap = CapabilityMatrix.snapshot()
        return {
            "vram_budget_mb": vram_mb,
            "hybrid_offload_recommended": vram_mb <= 6144,
            "magnitude_repo": "magnitudedev/magnitude",
            "ollama_online": snap.get("ollama_online", False),
            "strategy": "zero_vram_rust_cad_local + offloaded_neural_optional",
        }


class PolyHavenBridge:
    """Zero-key CC0 PBR/HDRI endpoint metadata for Three.js/Blender lookdev."""

    API_BASE = "https://api.polyhaven.com"

    @classmethod
    def recommended_atm_materials(cls) -> Dict[str, str]:
        return {
            "enclosure_steel": "painted_metal_02",
            "thermal_diffuser": "brushed_metal_01",
            "studio_hdri": "studio_small_09",
        }


class MaterialMakerBridge:
    """Headless CLI wrapper for RodZill4/material-maker (.ptex -> PBR maps)."""

    @classmethod
    def build_export_command(cls, ptex_path: str, out_dir: str, target: str = "Blender") -> List[str]:
        return ["material_maker", "--export-material", "--target", target, "-o", out_dir, ptex_path]
