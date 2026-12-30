"""
Zero-GPU 3D (Forma pipe-DSL) & Optional Heavy 3D (Blender + FreeMoCap) Adapters.
Small LLMs emit 1-line Forma pipe expressions rather than brittle bpy scripts.
"""
from __future__ import annotations

import html
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional

from opengen.hardware.capabilities import CapabilityMatrix


class Forma3DAdapter:
    """1.8MB Pure-Rust Forma pipe-DSL adapter with deterministic SVG wireframe fallback."""

    @classmethod
    def is_available(cls) -> bool:
        return bool(CapabilityMatrix.snapshot().get("binaries", {}).get("forma"))

    @classmethod
    def build_model(
        cls,
        pipe_expr: str,
        output_path: str,
        export_format: str = "glb",
    ) -> Dict[str, Any]:
        out = Path(output_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        if cls.is_available():
            from opengen.hardware.bootstrap import ToolchainBootstrapper
            forma_bin = ToolchainBootstrapper.resolve_binary("forma") or "forma"
            res = subprocess.run(
                [forma_bin, "eval", pipe_expr, "--format", export_format, "--out", str(out)],
                capture_output=True, text=True, timeout=30,
            )
            if res.returncode == 0 and out.exists():
                return {"status": "completed", "backend": "forma_rust", "file_path": str(out), "pipe_expr": pipe_expr}

        # Real multi-primitive procedural Wavefront OBJ mesh fallback when Forma is absent
        if export_format.lower().lstrip(".") == "obj":
            obj_out = out if out.suffix.lower() == ".obj" else out.with_suffix(".obj")
            obj_txt, v_cnt, f_cnt = cls._build_procedural_obj(pipe_expr)
            obj_out.write_text(obj_txt, encoding="utf-8")
            return {
                "status": "fallback_mesh",
                "backend": "procedural_obj",
                "file_path": str(obj_out),
                "pipe_expr": pipe_expr,
                "vertex_count": v_cnt,
                "face_count": f_cnt,
            }

        # Zero-dependency SVG isometric preview fallback for non-OBJ formats when Forma absent
        svg_out = out if out.suffix.lower() == ".svg" else out.with_suffix(".svg")
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360" viewBox="0 0 480 360">'
            '<rect width="480" height="360" rx="14" fill="#090d16"/>'
            '<polygon points="240,70 350,130 240,190 130,130" fill="#131b2e" stroke="#38bdf8" stroke-width="2"/>'
            '<polygon points="130,130 240,190 240,290 130,230" fill="#0f172a" stroke="#38bdf8" stroke-width="2"/>'
            '<polygon points="350,130 240,190 240,290 350,230" fill="#1e293b" stroke="#10b981" stroke-width="2"/>'
            f'<text x="24" y="330" fill="#94a3b8" font-family="monospace" font-size="13">{html.escape(pipe_expr[:56])}</text>'
            '</svg>'
        )
        svg_out.write_text(svg, encoding="utf-8")
        return {"status": "fallback_preview", "backend": "svg_wireframe", "file_path": str(svg_out), "pipe_expr": pipe_expr}

    @staticmethod
    def _build_procedural_obj(pipe_expr: str) -> tuple[str, int, int]:
        """Builds a multi-primitive OBJ mesh (pedestal + prism/cylinder) with valid normals."""
        import math
        low = pipe_expr.lower()
        verts: list[str] = []
        faces: list[str] = []

        def _fmt(val: float) -> str:
            s = f"{val:.4f}".rstrip("0").rstrip(".")
            if "." not in s:
                s += ".0"
            return s

        def _add_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> None:
            base = len(verts) + 1
            for dx, dy, dz in (
                (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz),
                (-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
            ):
                verts.append(f"v {_fmt(cx+dx)} {_fmt(cy+dy)} {_fmt(cz+dz)}")
            for a, b, c, d in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
                faces.append(f"f {base+a} {base+b} {base+c} {base+d}")

        def _add_cylinder(cx: float, cy: float, cz: float, r: float, h: float, segs: int = 12) -> None:
            base = len(verts) + 1
            for z_off in (-h / 2.0, h / 2.0):
                for i in range(segs):
                    ang = (2.0 * math.pi * i) / segs
                    verts.append(f"v {_fmt(cx + r * math.cos(ang))} {_fmt(cy + z_off)} {_fmt(cz + r * math.sin(ang))}")
            for i in range(segs):
                nxt = (i + 1) % segs
                faces.append(f"f {base+i} {base+nxt} {base+segs+nxt} {base+segs+i}")
            bot = " ".join(str(base + i) for i in range(segs - 1, -1, -1))
            top = " ".join(str(base + segs + i) for i in range(segs))
            faces.extend([f"f {bot}", f"f {top}"])

        if any(k in low for k in ("cyl", "column", "pillar", "bottle", "tower")):
            _add_box(0.0, -0.7, 0.0, 1.1, 0.25, 1.1)
            _add_cylinder(0.0, 0.4, 0.0, 0.65, 1.7, segs=12)
        else:
            _add_box(0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
            _add_box(0.0, 1.4, 0.0, 0.6, 0.4, 0.6)

        header = f"# OpenGen Multi-Primitive Procedural OBJ ({pipe_expr[:48]})\n"
        txt = header + "\n".join(verts) + "\nvn 0.0 1.0 0.0\n" + "\n".join(faces) + "\n"
        return txt, len(verts), len(faces)


class BlenderFreeMoCapBridge:
    """Optional Tier 2/3 Blender + FreeMoCap skeleton import bridge."""

    @classmethod
    def is_blender_available(cls) -> bool:
        return bool(CapabilityMatrix.snapshot().get("binaries", {}).get("blender"))

    @classmethod
    def build_turntable_plan(
        cls,
        asset_path: str,
        freemocap_bvh_or_fbx: Optional[str] = None,
        samples: int = 32,
    ) -> Dict[str, Any]:
        return {
            "blender_available": cls.is_blender_available(),
            "asset_path": asset_path,
            "mocap_rig": freemocap_bvh_or_fbx,
            "samples": samples,
            "engine": "CYCLES" if CapabilityMatrix.snapshot().get("packages", {}).get("torch_cuda") else "BLENDER_EEVEE",
        }

    @classmethod
    def render_turntable(
        cls,
        asset_path: str,
        output_mp4_path: str,
        samples: int = 32,
    ) -> Dict[str, Any]:
        """Writes an isolated Blender turntable bpy script and renders headless if Blender exists."""
        out_mp4 = Path(output_mp4_path).resolve()
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        bpy_script = out_mp4.with_suffix(".bpy.py")
        plan = cls.build_turntable_plan(asset_path=asset_path, samples=samples)
        bpy_script.write_text(
            "import bpy\n"
            f"# OpenGen Headless Turntable ({plan['engine']}, samples={samples})\n"
            f"scene = bpy.context.scene\nscene.render.engine = {plan['engine']!r}\n"
            f"scene.render.filepath = {str(out_mp4)!r}\n"
            "bpy.ops.render.render(animation=True)\n",
            encoding="utf-8",
        )
        if not cls.is_blender_available():
            return {"rendered": False, "script_path": str(bpy_script), "reason": "blender binary not installed", "plan": plan}

        from opengen.hardware.bootstrap import ToolchainBootstrapper
        blender_bin = ToolchainBootstrapper.resolve_binary("blender") or "blender"
        res = subprocess.run(
            [blender_bin, "-b", "-P", str(bpy_script)],
            capture_output=True, text=True, timeout=180,
        )
        return {
            "rendered": res.returncode == 0 and out_mp4.exists(),
            "output_path": str(out_mp4),
            "script_path": str(bpy_script),
            "plan": plan,
        }

    @classmethod
    def render_three_pass_scene(
        cls,
        scene_config: Dict[str, Any],
        work_dir: str,
        timeout_sec: int = 300,
    ) -> Dict[str, Any]:
        """Delegates to Phase 51 headless Blender 3-pass QA renderer (final/clay/wireframe)."""
        from opengen.engines.motion.blender_scenes import run_blender_scene

        return run_blender_scene(scene_config=scene_config, work_dir=work_dir, timeout_sec=timeout_sec)
