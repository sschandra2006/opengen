"""
OpenGen 3D Visualization Engine Orchestrator (Model3DEngine).
Combines Hard-Surface CAD geometry, Hullyeah-style edge/clearance validation,
Bonedry kinematics, binary glTF 2.0 (.glb), OBJ/STL, Sculta/FreeCAD recipes,
and the self-contained All-Views Interactive Three.js Viewer.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from opengen.engines.model3d.adapters import (
    BonedryRigger,
    FreeCadMacroBridge,
    HullyeahConditioner,
    JolteonRenderer,
    MagnitudeProfile,
    ScultaAdapter,
)
from opengen.engines.model3d.diagram_bridge import AssemblyDiagramBridge
from opengen.engines.model3d.glb_exporter import GlbSceneBuilder
from opengen.engines.model3d.orizine_atm import OrizineAtmBlueprint
from opengen.engines.model3d.specs import (
    GeometryPartSpec,
    HardnessSpec,
    MaterialSpec,
    SceneAssemblySpec,
    SceneNodeSpec,
)
from opengen.engines.model3d.viewer import Viewer3DBuilder


class Model3DEngine:
    """High-level OpenGen 3D engine supporting parametric assemblies & All-Views delivery."""

    @classmethod
    def build_assembly(
        cls,
        assembly: SceneAssemblySpec,
        output_dir: str | Path,
        export_viewer: bool = True,
        stem: Optional[str] = None,
    ) -> Dict[str, Any]:
        out_root = Path(output_dir).resolve()
        out_root.mkdir(parents=True, exist_ok=True)
        base_name = stem or assembly.name.lower()

        glb_path = out_root / f"{base_name}.glb"
        obj_path = out_root / f"{base_name}.obj"
        stl_path = out_root / f"{base_name}.stl"
        sculta_path = out_root / f"{base_name}.sculta"
        freecad_path = out_root / f"{base_name}_freecad.py"
        diagram_path = out_root / f"{base_name}_diagram.svg"
        manifest_path = out_root / f"{base_name}_manifest.json"
        viewer_path = out_root / f"{base_name}_viewer.html"

        glb_info = GlbSceneBuilder.export_glb(assembly, glb_path)
        cad_info = GlbSceneBuilder.export_obj_and_stl(assembly, obj_path, stl_path)
        hardness_info = HullyeahConditioner.condition_glb(glb_path, assembly)
        rig_info = BonedryRigger.summarize_rig(assembly)
        ScultaAdapter.emit_recipe(assembly, sculta_path)
        FreeCadMacroBridge.emit_macro(assembly, freecad_path)
        AssemblyDiagramBridge.render_wiring_svg(assembly, diagram_path)
        GlbSceneBuilder.export_manifest(assembly, hardness_info, manifest_path)

        viewer_out: Optional[str] = None
        if export_viewer:
            viewer_out = Viewer3DBuilder.build_html(
                glb_path=glb_path,
                manifest_path=manifest_path,
                output_html_path=viewer_path,
                title=f"{assembly.name} — Hardware Digital Twin & Wiring Studio",
                diagram_svg_path=diagram_path,
            )

        return {
            "status": "completed",
            "backend": "opengen_model3d",
            "assembly_name": assembly.name,
            "glb_path": str(glb_path),
            "obj_path": cad_info["obj_path"],
            "mtl_path": cad_info["mtl_path"],
            "stl_path": cad_info["stl_path"],
            "sculta_recipe_path": str(sculta_path),
            "freecad_macro_path": str(freecad_path),
            "diagram_svg_path": str(diagram_path),
            "manifest_path": str(manifest_path),
            "viewer_html_path": viewer_out,
            "geometry_stats": glb_info,
            "hardness_validation": hardness_info,
            "rigging": rig_info,
            "magnitude_profile": MagnitudeProfile.recommend(),
            "jolteon_available": JolteonRenderer.is_available(),
        }

    @classmethod
    def build_orizine_atm(
        cls,
        output_dir: str | Path,
        input_tier: str = "custom_elevator",
        export_viewer: bool = True,
    ) -> Dict[str, Any]:
        """Builds the complete Orizine Print ATM 3D digital twin and optimal-fit package."""
        assembly = OrizineAtmBlueprint.build(input_tier=input_tier)
        return cls.build_assembly(
            assembly=assembly,
            output_dir=output_dir,
            export_viewer=export_viewer,
            stem="orizine_atm_kiosk",
        )

    @classmethod
    def build_quick_glb(cls, label: str, output_path: str | Path, size_mm: tuple[float, float, float] = (400.0, 400.0, 400.0)) -> Dict[str, Any]:
        """Generates a single hard-surface beveled .glb asset for lightweight requests."""
        out = Path(output_path).resolve()
        asm = SceneAssemblySpec(
            name=label[:32] or "OpenGenPart",
            description=label,
            materials={"steel": MaterialSpec("steel", (0.25, 0.35, 0.48, 1.0), metallic=0.7, roughness=0.35)},
            nodes=[SceneNodeSpec(
                node_id="Primary_Part",
                label=label,
                subsystem="Core",
                material="steel",
                geometry=GeometryPartSpec("box", size_mm, HardnessSpec(bevel_mm=2.0)),
                translation_mm=(0.0, size_mm[1] * 0.5, 0.0),
            )],
            cameras=[],
            animations=[],
        )
        return GlbSceneBuilder.export_glb(asm, out)
